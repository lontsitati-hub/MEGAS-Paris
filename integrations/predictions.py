from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .ai import gemini_daily_predictions, groq_daily_predictions, openrouter_daily_predictions
from .common import IntegrationError
from .sports import (
    fixtures_for_range,
    football_data_competition_matches,
    summarize_team_form,
)


def generate_daily_predictions() -> dict:
    """Prépare jusqu’à cinq prédictions à l’ouverture, sans inventer de match ni de forme."""
    today = datetime.now(timezone.utc).date()
    end = today + timedelta(days=29)
    schedule = fixtures_for_range(today.isoformat(), end.isoformat())
    now = datetime.now(timezone.utc)
    candidates = []
    for fixture in schedule["fixtures"]:
        if fixture["status"] not in {"SCHEDULED", "TIMED"}:
            continue
        try:
            kickoff = datetime.fromisoformat(str(fixture.get("kickoff_utc", "")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if kickoff.tzinfo is None or kickoff <= now:
            continue
        if not fixture.get("provider_id") or not fixture.get("competition_code"):
            continue
        if not str(fixture.get("home_team_id", "")).isdigit() or not str(fixture.get("away_team_id", "")).isdigit():
            continue
        candidates.append((kickoff, fixture))
    candidates.sort(key=lambda item: item[0])

    histories: dict[str, list[dict]] = {}
    contexts = []
    selected_fixtures = []
    attempted_competitions: set[str] = set()
    skipped_competitions = 0
    for _, fixture in candidates:
        competition_code = str(fixture["competition_code"])
        if competition_code not in histories and competition_code not in attempted_competitions:
            if len(attempted_competitions) >= 6:
                continue
            attempted_competitions.add(competition_code)
            try:
                histories[competition_code] = football_data_competition_matches(competition_code, today.year)
            except IntegrationError:
                skipped_competitions += 1
                continue
        if competition_code not in histories:
            continue
        home_form = summarize_team_form(str(fixture["home_team_id"]), histories[competition_code])
        away_form = summarize_team_form(str(fixture["away_team_id"]), histories[competition_code])
        if home_form["matches_count"] < 5 or away_form["matches_count"] < 5:
            continue
        contexts.append({
            "fixture_id": fixture["provider_id"],
            "match": {
                "competition": fixture["competition"],
                "country": fixture["country"],
                "kickoff_utc": fixture["kickoff_utc"],
                "home_team": fixture["home_team"],
                "away_team": fixture["away_team"],
            },
            "home_form_last_5": home_form,
            "away_form_last_5": away_form,
            "data_source": "football-data.org",
        })
        selected_fixtures.append(fixture)
        if len(contexts) == 5:
            break

    if not contexts:
        message = (
            "La source ne retourne pas de rencontre future dans les 30 prochains jours."
            if not candidates
            else "Aucun match ne dispose de cinq résultats récents vérifiés pour les deux équipes."
        )
        return {
            "date": today.isoformat(),
            "horizon_days": 30,
            "target_count": 5,
            "count": 0,
            "source": "football-data.org",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "message": message,
            "predictions": [],
        }

    generated = gemini_daily_predictions(contexts)
    analyses = generated["predictions"]
    second_analyses: dict[str, dict] = {}
    second_engine_available = False
    try:
        second_analyses = openrouter_daily_predictions(contexts)["predictions"]
        second_engine_available = True
    except IntegrationError:
        # La seconde opinion n'efface pas l'analyse Gemini déjà disponible.
        pass
    third_analyses: dict[str, dict] = {}
    third_engine_available = False
    try:
        third_analyses = groq_daily_predictions(contexts)["predictions"]
        third_engine_available = True
    except IntegrationError:
        # Une erreur Groq ne bloque pas les analyses déjà obtenues.
        pass
    predictions = []
    for fixture in selected_fixtures:
        analysis = analyses.get(fixture["provider_id"])
        if analysis is not None:
            predictions.append({
                "fixture": fixture,
                "analysis": analysis,
                "second_analysis": second_analyses.get(fixture["provider_id"]),
                "third_analysis": third_analyses.get(fixture["provider_id"]),
            })
    if len(predictions) < 5:
        message = (
            f"{len(predictions)} prédiction(s) sont étayées. Les sources ne fournissent pas "
            "assez de résultats récents pour en afficher cinq sans les inventer."
        )
    else:
        message = "Cinq analyses générées à partir des rencontres et résultats vérifiés."
    return {
        "date": today.isoformat(),
        "horizon_days": 30,
        "target_count": 5,
        "count": len(predictions),
        "source": "football-data.org + Gemini"
        + (" + OpenRouter" if second_engine_available else "")
        + (" + Groq" if third_engine_available else ""),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "message": message,
        "skipped_competitions": skipped_competitions,
        "predictions": predictions,
    }
