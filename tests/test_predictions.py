from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import integrations.predictions as predictions
from integrations.common import IntegrationError


class DailyPredictionGenerationTests(unittest.TestCase):
    def setUp(self):
        self.today = datetime.now(timezone.utc).date()
        self.fixtures = []
        self.history = []
        for index in range(5):
            home_id = str(100 + index * 2)
            away_id = str(101 + index * 2)
            kickoff = datetime.combine(self.today + timedelta(days=index + 1), datetime.min.time(), timezone.utc)
            self.fixtures.append({
                "provider": "football-data.org",
                "provider_id": str(9000 + index),
                "competition": "Premier League",
                "competition_code": "PL",
                "country": "England",
                "country_code": "ENG",
                "country_flag": "",
                "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
                "status": "SCHEDULED",
                "home_team": f"Home {index}",
                "home_team_id": home_id,
                "home_team_crest": "",
                "away_team": f"Away {index}",
                "away_team_id": away_id,
                "away_team_crest": "",
                "home_score": None,
                "away_score": None,
            })
            for result_number in range(5):
                match_date = (self.today - timedelta(days=result_number + 1)).isoformat()
                self.history.append({
                    "provider": "football-data.org",
                    "provider_id": f"h-{index}-{result_number}",
                    "competition": "Premier League",
                    "competition_code": "PL",
                    "country": "England",
                    "country_code": "ENG",
                    "country_flag": "",
                    "kickoff_utc": f"{match_date}T18:00:00Z",
                    "status": "FINISHED",
                    "home_team": f"Home {index}",
                    "home_team_id": home_id,
                    "away_team": f"Opponent H {index}",
                    "away_team_id": str(500 + index * 10 + result_number),
                    "home_score": 2,
                    "away_score": 0,
                })
                self.history.append({
                    "provider": "football-data.org",
                    "provider_id": f"a-{index}-{result_number}",
                    "competition": "Premier League",
                    "competition_code": "PL",
                    "country": "England",
                    "country_code": "ENG",
                    "country_flag": "",
                    "kickoff_utc": f"{match_date}T16:00:00Z",
                    "status": "FINISHED",
                    "home_team": f"Opponent A {index}",
                    "home_team_id": str(700 + index * 10 + result_number),
                    "away_team": f"Away {index}",
                    "away_team_id": away_id,
                    "home_score": 0,
                    "away_score": 1,
                })

    def _result(self, provider: str, choice: str):
        return {
            "provider": provider,
            "model": "test-model",
            "predictions": {
                fixture["provider_id"]: {
                    "prediction": choice,
                    "markets": {"goals_total": "OVER_2_5", "both_teams_score": "YES"},
                    "summary": f"Analyse vérifiée de {provider}.",
                }
                for fixture in self.fixtures
            },
        }

    def _inputs(self):
        return (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": self.fixtures}),
            patch.object(predictions, "football_data_competition_matches", return_value=self.history),
        )

    def test_three_engines_analyze_the_same_batch_and_keep_outputs_separate(self):
        with (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": self.fixtures}),
            patch.object(predictions, "football_data_competition_matches", return_value=self.history) as form_fetch,
            patch.object(predictions, "gemini_daily_predictions", return_value=self._result("gemini", "1")) as gemini,
            patch.object(predictions, "openrouter_daily_predictions", return_value=self._result("openrouter", "2")) as second_engine,
            patch.object(predictions, "groq_daily_predictions", return_value=self._result("groq", "N")) as third_engine,
        ):
            result = predictions.generate_daily_predictions()

        self.assertEqual(result["count"], 5)
        self.assertEqual(result["target_count"], 5)
        self.assertEqual(len(result["predictions"]), 5)
        self.assertEqual(result["predictions"][0]["analysis"]["prediction"], "1")
        self.assertEqual(result["predictions"][0]["second_analysis"]["prediction"], "2")
        self.assertEqual(result["predictions"][0]["third_analysis"]["prediction"], "N")
        self.assertEqual(result["source"], "football-data.org + Gemini + OpenRouter + Groq")
        form_fetch.assert_called_once()
        gemini.assert_called_once()
        second_engine.assert_called_once()
        third_engine.assert_called_once()
        self.assertEqual(gemini.call_args.args, second_engine.call_args.args)
        self.assertEqual(gemini.call_args.args, third_engine.call_args.args)
        self.assertEqual(len(gemini.call_args.args[0]), 5)

    def test_openrouter_failure_preserves_gemini_and_groq(self):
        with (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": self.fixtures}),
            patch.object(predictions, "football_data_competition_matches", return_value=self.history),
            patch.object(predictions, "gemini_daily_predictions", return_value=self._result("gemini", "1")),
            patch.object(predictions, "openrouter_daily_predictions", side_effect=IntegrationError("openrouter", "http_error", 429)),
            patch.object(predictions, "groq_daily_predictions", return_value=self._result("groq", "N")),
        ):
            result = predictions.generate_daily_predictions()

        self.assertEqual(result["count"], 5)
        self.assertEqual(result["predictions"][0]["analysis"]["prediction"], "1")
        self.assertIsNone(result["predictions"][0]["second_analysis"])
        self.assertEqual(result["predictions"][0]["third_analysis"]["prediction"], "N")
        self.assertEqual(result["source"], "football-data.org + Gemini + Groq")

    def test_groq_failure_preserves_gemini_and_openrouter(self):
        with (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": self.fixtures}),
            patch.object(predictions, "football_data_competition_matches", return_value=self.history),
            patch.object(predictions, "gemini_daily_predictions", return_value=self._result("gemini", "1")),
            patch.object(predictions, "openrouter_daily_predictions", return_value=self._result("openrouter", "2")),
            patch.object(predictions, "groq_daily_predictions", side_effect=IntegrationError("groq", "http_error", 401)),
        ):
            result = predictions.generate_daily_predictions()

        self.assertEqual(result["predictions"][0]["analysis"]["prediction"], "1")
        self.assertEqual(result["predictions"][0]["second_analysis"]["prediction"], "2")
        self.assertIsNone(result["predictions"][0]["third_analysis"])
        self.assertEqual(result["source"], "football-data.org + Gemini + OpenRouter")

    def test_insufficient_team_history_never_produces_a_prediction(self):
        short_history = self.history[:2]
        with (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": self.fixtures}),
            patch.object(predictions, "football_data_competition_matches", return_value=short_history),
            patch.object(predictions, "gemini_daily_predictions") as gemini,
            patch.object(predictions, "openrouter_daily_predictions") as second_engine,
            patch.object(predictions, "groq_daily_predictions") as third_engine,
        ):
            result = predictions.generate_daily_predictions()

        self.assertEqual(result["count"], 0)
        self.assertEqual(result["predictions"], [])
        gemini.assert_not_called()
        second_engine.assert_not_called()
        third_engine.assert_not_called()

    def test_no_real_future_matches_returns_empty_result(self):
        with (
            patch.object(predictions, "fixtures_for_range", return_value={"fixtures": []}),
            patch.object(predictions, "football_data_competition_matches") as form_fetch,
            patch.object(predictions, "gemini_daily_predictions") as gemini,
            patch.object(predictions, "openrouter_daily_predictions") as second_engine,
            patch.object(predictions, "groq_daily_predictions") as third_engine,
        ):
            result = predictions.generate_daily_predictions()

        self.assertEqual(result["count"], 0)
        self.assertEqual(result["predictions"], [])
        form_fetch.assert_not_called()
        gemini.assert_not_called()
        second_engine.assert_not_called()
        third_engine.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
