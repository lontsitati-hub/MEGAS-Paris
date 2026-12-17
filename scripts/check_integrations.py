#!/usr/bin/env python3
"""Contrôle live explicite des seuls fournisseurs actifs de MEGA PARIS."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrations.ai import test_gemini  # noqa: E402
from integrations.common import IntegrationError  # noqa: E402
from integrations.sports import (  # noqa: E402
    football_data_competitions,
    football_data_fixtures,
    thesportsdb_leagues,
    today_utc,
)


def run_check(label: str, callback) -> bool:
    try:
        result = callback()
        detail = []
        if isinstance(result, dict):
            if "fixtures" in result:
                detail.append(f"{len(result['fixtures'])} rencontres retournées")
            if "response_received" in result:
                detail.append("réponse de génération reçue")
        elif isinstance(result, list):
            detail.append(f"{len(result)} enregistrements reçus")
        print(f"OK — {label}" + (" : " + ", ".join(detail) if detail else ""))
        return True
    except IntegrationError as error:
        status = f" (HTTP {error.status_code})" if error.status_code else ""
        print(f"ÉCHEC — {label} : {error.code}{status}")
        return False
    except Exception as error:
        print(f"ÉCHEC — {label} : erreur locale {type(error).__name__}")
        return False


def main() -> int:
    date_ymd = today_utc()
    checks = [
        ("football-data.org / compétitions", football_data_competitions),
        ("football-data.org / matches du jour", lambda: {"fixtures": football_data_fixtures(date_ymd)}),
        ("TheSportsDB / ligues publiques", thesportsdb_leagues),
        ("Gemini / génération MEGA BOT", test_gemini),
    ]
    ok = True
    for label, callback in checks:
        ok = run_check(label, callback) and ok
    print(f"Vérification des services actifs terminée — date UTC {date_ymd}.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
