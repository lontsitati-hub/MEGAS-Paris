from __future__ import annotations

import os
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from .common import IntegrationError, request_json

FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"
THESPORTSDB_BASE = "https://www.thesportsdb.com/api/v1/json/123"
_COMPETITION_CACHE: dict[tuple[str, str], tuple[float, list[dict]]] = {}
_COMPETITION_LOCK = threading.Lock()
_COMPETITION_CACHE_TTL = 900


def _required_env(name: str, provider: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise IntegrationError(provider, "not_configured")
    return value


def _trusted_crest(value: object) -> str:
    if not isinstance(value, str):
        return ""
    parsed = urlsplit(value)
    if parsed.scheme != "https" or parsed.hostname != "crests.football-data.org":
        return ""
    if not parsed.path.startswith("/") or parsed.username or parsed.password:
        return ""
    return value


def _map_football_data_fixture(item: dict) -> dict:
    competition = item.get("competition") or {}
    area = item.get("area") or competition.get("area") or {}
    home = item.get("homeTeam") or {}
    away = item.get("awayTeam") or {}
    score = (item.get("score") or {}).get("fullTime") or {}
    return {
        "provider": "football-data.org",
        "provider_id": str(item.get("id", "")),
        "competition": str(competition.get("name", "")),
        "competition_code": str(competition.get("code", "")),
        "competition_emblem": _trusted_crest(competition.get("emblem")),
        "country": str(area.get("name", "")),
        "country_code": str(area.get("code", "")),
        "country_flag": _trusted_crest(area.get("flag")),
        "kickoff_utc": item.get("utcDate"),
        "status": str(item.get("status", "SCHEDULED")),
        "home_team": str(home.get("name", "")),
        "home_team_id": str(home.get("id", "")),
        "home_team_crest": _trusted_crest(home.get("crest")),
        "away_team": str(away.get("name", "")),
        "away_team_id": str(away.get("id", "")),
        "away_team_crest": _trusted_crest(away.get("crest")),
        "home_score": score.get("home"),
        "away_score": score.get("away"),
    }


def football_data_competitions() -> list[dict]:
    token = _required_env("FOOTBALL_DATA_API_TOKEN", "football-data.org")
    payload = request_json(
        "football-data.org",
        f"{FOOTBALL_DATA_BASE}/competitions",
        headers={"X-Auth-Token": token},
    )
    rows = payload.get("competitions") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise IntegrationError("football-data.org", "invalid_response")
    return rows


def football_data_fixtures(date_ymd: str) -> list[dict]:
    return football_data_fixtures_range(date_ymd, date_ymd)


def football_data_fixtures_range(date_from: str, date_to: str) -> list[dict]:
    try:
        start = date.fromisoformat(date_from)
        end = date.fromisoformat(date_to)
    except ValueError:
        raise IntegrationError("football-data.org", "invalid_date") from None
    if end < start or (end - start).days > 29:
        raise IntegrationError("football-data.org", "invalid_date_range")
    token = _required_env("FOOTBALL_DATA_API_TOKEN", "football-data.org")
    fixtures = []
    chunk_start = start
    while chunk_start <= end:
        chunk_end = min(end, chunk_start + timedelta(days=9))
        query = urlencode({"dateFrom": chunk_start.isoformat(), "dateTo": chunk_end.isoformat()})
        payload = request_json(
            "football-data.org",
            f"{FOOTBALL_DATA_BASE}/matches?{query}",
            headers={"X-Auth-Token": token},
        )
        rows = payload.get("matches") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise IntegrationError("football-data.org", "invalid_response")
        fixtures.extend(_map_football_data_fixture(row) for row in rows if isinstance(row, dict))
        chunk_start = chunk_end + timedelta(days=1)
    return fixtures


def football_data_competition_matches(competition_code: str, season_year: int) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9]{2,8}", competition_code):
        raise IntegrationError("football-data.org", "invalid_competition")
    if not isinstance(season_year, int) or not 2000 <= season_year <= 2100:
        raise IntegrationError("football-data.org", "invalid_season")
    cache_key = (competition_code, str(season_year))
    now = time.monotonic()
    with _COMPETITION_LOCK:
        cached = _COMPETITION_CACHE.get(cache_key)
    if cached and now - cached[0] < _COMPETITION_CACHE_TTL:
        return cached[1]

    token = _required_env("FOOTBALL_DATA_API_TOKEN", "football-data.org")
    query = urlencode({"season": season_year, "status": "FINISHED"})
    payload = request_json(
        "football-data.org",
        f"{FOOTBALL_DATA_BASE}/competitions/{competition_code}/matches?{query}",
        headers={"X-Auth-Token": token},
    )
    rows = payload.get("matches") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise IntegrationError("football-data.org", "invalid_response")
    matches = [_map_football_data_fixture(row) for row in rows if isinstance(row, dict)]
    with _COMPETITION_LOCK:
        _COMPETITION_CACHE[cache_key] = (time.monotonic(), matches)
    return matches


def summarize_team_form(team_id: str, matches: list[dict], *, limit: int = 5) -> dict:
    results = []
    for fixture in matches:
        home_score = fixture.get("home_score")
        away_score = fixture.get("away_score")
        if fixture.get("status") != "FINISHED" or not isinstance(home_score, int) or not isinstance(away_score, int):
            continue
        if fixture.get("home_team_id") == team_id:
            goals_for, goals_against = home_score, away_score
            opponent, venue = fixture.get("away_team", ""), "domicile"
        elif fixture.get("away_team_id") == team_id:
            goals_for, goals_against = away_score, home_score
            opponent, venue = fixture.get("home_team", ""), "extérieur"
        else:
            continue
        result = "V" if goals_for > goals_against else "N" if goals_for == goals_against else "D"
        results.append({
            "date": str(fixture.get("kickoff_utc") or "")[:10],
            "opponent": str(opponent),
            "venue": venue,
            "result": result,
            "goals_for": goals_for,
            "goals_against": goals_against,
        })
    results.sort(key=lambda row: row["date"], reverse=True)
    recent = results[:limit]
    return {
        "team_id": team_id,
        "matches_count": len(recent),
        "wins": sum(row["result"] == "V" for row in recent),
        "draws": sum(row["result"] == "N" for row in recent),
        "losses": sum(row["result"] == "D" for row in recent),
        "goals_for": sum(row["goals_for"] for row in recent),
        "goals_against": sum(row["goals_against"] for row in recent),
        "sequence": "-".join(row["result"] for row in recent),
        "matches": recent,
        "source": "football-data.org",
    }


def thesportsdb_leagues() -> list[dict]:
    """Charge les ligues depuis l’API publique gratuite documentée de TheSportsDB."""
    payload = request_json("thesportsdb", f"{THESPORTSDB_BASE}/all_leagues.php")
    rows = payload.get("leagues") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise IntegrationError("thesportsdb", "invalid_response")
    return rows


def fixtures_for_date(date_ymd: str) -> dict:
    """Utilise football-data.org, seul fournisseur actif des rencontres."""
    try:
        fixtures = football_data_fixtures(date_ymd)
    except IntegrationError:
        raise IntegrationError("sports", "all_sources_unavailable") from None
    return {
        "date": date_ymd,
        "source": "football-data.org",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "fixtures": fixtures,
    }


def fixtures_for_range(date_from: str, date_to: str) -> dict:
    try:
        fixtures = football_data_fixtures_range(date_from, date_to)
    except IntegrationError:
        raise IntegrationError("sports", "all_sources_unavailable") from None
    return {
        "date_from": date_from,
        "date_to": date_to,
        "source": "football-data.org",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "fixtures": fixtures,
    }


def today_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()
