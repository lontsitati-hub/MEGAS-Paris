from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

from integrations.ai import (
    BETTING_REFUSAL,
    PREDICTION_SYSTEM_PROMPT,
    chat,
    gemini_daily_predictions,
    grok_daily_predictions,
    groq_daily_predictions,
    openrouter_daily_predictions,
)
from integrations.common import IntegrationError


class MegaBotPolicyTests(unittest.TestCase):
    def test_betting_request_is_refused_without_calling_gemini(self):
        with patch("integrations.ai.gemini_chat") as gemini:
            result = chat("Quel pari choisir et quelle mise placer ?")

        self.assertEqual(result["provider"], "megabot-policy")
        self.assertEqual(result["text"], BETTING_REFUSAL)
        gemini.assert_not_called()

    def test_general_site_question_still_reaches_gemini(self):
        expected = {"provider": "gemini", "model": "test-model", "text": "Voici les fonctions du site."}
        with patch("integrations.ai.gemini_chat", return_value=expected) as gemini:
            result = chat("Comment fonctionne MEGA PARIS ?")

        self.assertEqual(result, expected)
        gemini.assert_called_once_with("Comment fonctionne MEGA PARIS ?")


class DailyGeminiAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.contexts = [{"fixture_id": "123", "match": {"home_team": "Club A", "away_team": "Club B"}}]
        self.response = {
            "predictions": [{
                "fixture_id": "123",
                "prediction": "1",
                "markets": {"goals_total": "OVER_2_5", "both_teams_score": "YES"},
                "summary": "Les scores récents favorisent une victoire à domicile et plusieurs buts.",
            }]
        }

    def test_batch_uses_distinct_prediction_prompt_and_validates_fixture_id(self):
        generated = {"provider": "gemini", "model": "flash-lite", "text": json.dumps(self.response, ensure_ascii=False)}
        with patch("integrations.ai._gemini_generate", return_value=generated) as call:
            result = gemini_daily_predictions(self.contexts)

        self.assertEqual(result["predictions"]["123"]["prediction"], "1")
        self.assertNotIn("confidence", result["predictions"]["123"])
        self.assertNotIn("confiance", PREDICTION_SYSTEM_PROMPT.lower())
        self.assertEqual(call.call_args.kwargs["system_prompt"], PREDICTION_SYSTEM_PROMPT)
        self.assertTrue(call.call_args.kwargs["json_response"])

    def test_invalid_or_missing_match_output_is_rejected(self):
        generated = {"provider": "gemini", "model": "flash-lite", "text": '{"predictions":[]}'}
        with patch("integrations.ai._gemini_generate", return_value=generated):
            with self.assertRaises(IntegrationError) as error:
                gemini_daily_predictions(self.contexts)
        self.assertEqual(error.exception.code, "invalid_analysis")


class DailyGrokAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.contexts = [{"fixture_id": "123", "match": {"home_team": "Club A", "away_team": "Club B"}}]
        self.response = {
            "predictions": [{
                "fixture_id": "123",
                "prediction": "N",
                "markets": {"goals_total": "UNDER_2_5", "both_teams_score": "NO"},
                "summary": "Les scores récents indiquent un match équilibré et peu de buts.",
            }]
        }

    def test_response_api_uses_bearer_secret_and_disables_provider_storage(self):
        from integrations.ai import _grok_generate

        provider_response = {
            "status": "completed",
            "model": "grok-4.7",
            "output": [{"type": "message", "content": [{"type": "output_text", "text": "OK"}]}],
        }
        with patch.dict(os.environ, {"GROK_API_KEY": "unit-test-key"}), patch(
            "integrations.ai.request_json", return_value=provider_response
        ) as request:
            result = _grok_generate("test", system_prompt="système", max_tokens=20)

        self.assertEqual(result["text"], "OK")
        self.assertEqual(request.call_args.args[1], "https://api.grok.com/v1/responses")
        self.assertEqual(request.call_args.kwargs["headers"], {"Authorization": "Bearer unit-test-key"})
        self.assertFalse(request.call_args.kwargs["payload"]["store"])
        self.assertEqual(request.call_args.kwargs["payload"]["max_output_tokens"], 20)

    def test_grok_predictions_validate_ids_and_keep_provider_distinct(self):
        generated = {"provider": "grok", "model": "grok-4.7", "text": json.dumps(self.response, ensure_ascii=False)}
        with patch("integrations.ai._grok_generate", return_value=generated) as call:
            result = grok_daily_predictions(self.contexts)

        self.assertEqual(result["provider"], "grok")
        self.assertEqual(result["predictions"]["123"]["prediction"], "N")
        self.assertEqual(call.call_args.kwargs["system_prompt"], PREDICTION_SYSTEM_PROMPT)

    def test_grok_invalid_fixture_response_is_rejected(self):
        generated = {"provider": "grok", "model": "grok-4.7", "text": '{"predictions":[]}'}
        with patch("integrations.ai._grok_generate", return_value=generated):
            with self.assertRaises(IntegrationError) as error:
                grok_daily_predictions(self.contexts)
        self.assertEqual(error.exception.provider, "grok")
        self.assertEqual(error.exception.code, "invalid_analysis")


class DailyOpenRouterAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.contexts = [{"fixture_id": "123", "match": {"home_team": "Club A", "away_team": "Club B"}}]
        self.response = {
            "predictions": [{
                "fixture_id": "123",
                "prediction": "2",
                "markets": {"goals_total": "OVER_2_5", "both_teams_score": "YES"},
                "summary": "Les scores récents favorisent légèrement l’équipe visiteuse.",
            }]
        }

    def test_openrouter_uses_free_router_and_structured_json(self):
        from integrations.ai import _openrouter_generate

        provider_response = {
            "model": "provider/model:free",
            "choices": [{"message": {"content": json.dumps(self.response, ensure_ascii=False)}}],
        }
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "unit-test-key"}), patch(
            "integrations.ai.request_json", return_value=provider_response
        ) as request:
            result = _openrouter_generate("test", system_prompt="système", max_tokens=100)

        self.assertEqual(result["provider"], "openrouter")
        self.assertEqual(result["model"], "provider/model:free")
        self.assertEqual(request.call_args.args[1], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(request.call_args.kwargs["headers"], {"Authorization": "Bearer unit-test-key"})
        self.assertEqual(request.call_args.kwargs["payload"]["model"], "openrouter/free")
        self.assertEqual(request.call_args.kwargs["payload"]["response_format"], {"type": "json_object"})

    def test_openrouter_daily_predictions_validate_fixture_ids(self):
        generated = {"provider": "openrouter", "model": "provider/model:free", "text": json.dumps(self.response, ensure_ascii=False)}
        with patch("integrations.ai._openrouter_generate", return_value=generated) as call:
            result = openrouter_daily_predictions(self.contexts)

        self.assertEqual(result["predictions"]["123"]["prediction"], "2")
        self.assertEqual(call.call_args.kwargs["system_prompt"], PREDICTION_SYSTEM_PROMPT)


class DailyGroqAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.contexts = [{"fixture_id": "123", "match": {"home_team": "Club A", "away_team": "Club B"}}]
        self.response = {
            "predictions": [{
                "fixture_id": "123",
                "prediction": "N",
                "markets": {"goals_total": "UNDER_2_5", "both_teams_score": "NO"},
                "summary": "Les scores récents indiquent un match serré et peu de buts.",
            }]
        }

    def test_groq_uses_openai_compatible_chat_json_without_paid_fallback(self):
        from integrations.ai import _groq_generate

        provider_response = {
            "model": "openai/gpt-oss-20b",
            "choices": [{"message": {"content": json.dumps(self.response, ensure_ascii=False)}}],
        }
        with patch.dict(os.environ, {"GROQ_API_KEY": "unit-test-key"}), patch(
            "integrations.ai.request_json", return_value=provider_response
        ) as request:
            result = _groq_generate("test", system_prompt="système", max_tokens=100)

        self.assertEqual(result["provider"], "groq")
        self.assertEqual(result["model"], "openai/gpt-oss-20b")
        self.assertEqual(request.call_args.args[1], "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(request.call_args.kwargs["headers"], {"Authorization": "Bearer unit-test-key"})
        self.assertEqual(request.call_args.kwargs["payload"]["model"], "openai/gpt-oss-20b")
        self.assertEqual(request.call_args.kwargs["payload"]["max_completion_tokens"], 100)
        self.assertEqual(request.call_args.kwargs["payload"]["response_format"], {"type": "json_object"})

    def test_groq_predictions_validate_compact_markets(self):
        generated = {"provider": "groq", "model": "openai/gpt-oss-20b", "text": json.dumps(self.response, ensure_ascii=False)}
        with patch("integrations.ai._groq_generate", return_value=generated) as call:
            result = groq_daily_predictions(self.contexts)

        self.assertEqual(result["predictions"]["123"]["prediction"], "N")
        self.assertEqual(result["predictions"]["123"]["markets"]["goals_total"], "UNDER_2_5")
        self.assertEqual(call.call_args.kwargs["system_prompt"], PREDICTION_SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
