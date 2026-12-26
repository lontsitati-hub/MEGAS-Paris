from __future__ import annotations

import http.client
import json
import os
import re
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode

import server


class ServerSecurityTests(unittest.TestCase):
    host: str
    port: int

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="mega-paris-test-")
        cls.admin_file = Path(cls.tmp.name) / "private" / "admin.json"
        os.environ["MEGA_ADMIN_CONFIG"] = str(cls.admin_file)
        server.save_admin_config("testadmin@gmail.com", "correct-horse-battery-staple", cls.admin_file)
        server.MegaHandler.sessions.clear()
        server.MegaHandler.failed_logins.clear()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.MegaHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.host = str(cls.httpd.server_address[0])
        cls.port = int(cls.httpd.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=3)
        os.environ.pop("MEGA_ADMIN_CONFIG", None)
        cls.tmp.cleanup()

    def request(self, method: str, path: str, *, body: str | bytes | None = None, headers: dict[str, str] | None = None):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=3)
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        payload = response.read()
        result = (response.status, dict(response.getheaders()), payload)
        conn.close()
        return result

    @staticmethod
    def csrf_from(body: bytes) -> str:
        match = re.search(rb'name="csrf" value="([^"]+)"', body)
        if not match:
            raise AssertionError("CSRF hidden input not found")
        return match.group(1).decode()

    @staticmethod
    def cookie_from(headers, name):
        set_cookie = headers.get("Set-Cookie", "")
        match = re.search(rf"(?:^|,\s*){re.escape(name)}=([^;,]+)", set_cookie)
        if not match:
            raise AssertionError(f"Cookie {name} not found")
        return match.group(1)

    def test_public_pages_and_allowlist(self):
        for path in ("/", "/index.html", "/mega-bot.html", "/assets/css/site.css", "/assets/css/prediction-access.css", "/assets/js/site.js", "/assets/js/prediction-access.js", "/assets/vendor/tesseract/v6.0.1/tesseract.min.js", "/resources/optimized/mega-bot-robot.webp", "/manus-routes.json"):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertIn("Content-Security-Policy", headers)
                self.assertNotIn("X-Frame-Options", headers)
                self.assertTrue(body)
                csp = headers["Content-Security-Policy"]
                self.assertIn("script-src 'self' 'wasm-unsafe-eval'", csp)
                self.assertNotIn("'unsafe-eval'", csp)
                if path.endswith("/tesseract.min.js"):
                    self.assertIn("max-age=31536000", headers.get("Cache-Control", ""))
                    self.assertIn("worker-src 'self' blob:", headers["Content-Security-Policy"])
        for path in ("/prototype-original/admin.html", "/README.md", "/database/schema.sql", "/admin/dashboard.html", "/../README.md"):
            with self.subTest(path=path):
                status, _, _ = self.request("GET", path)
                self.assertEqual(status, 404)

    def test_health_and_bad_sports_date(self):
        status, headers, body = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertIn(b'"database": "available"', body)

        status, _, body = self.request("GET", "/api/sports/today?date=not-a-date")
        self.assertEqual(status, 400)
        self.assertIn(b'"error": "invalid_date"', body)

        status, _, body = self.request("GET", "/api/sports/today?date=2000-01-01")
        self.assertEqual(status, 400)
        self.assertIn(b'"error": "invalid_date"', body)

    def test_daily_predictions_are_generated_automatically_and_cached(self):
        server._daily_prediction_cache.clear()
        result = {
            "date": server.today_utc(),
            "target_count": 5,
            "count": 5,
            "predictions": [{"id": str(index)} for index in range(5)],
            "message": "Cinq analyses générées.",
        }
        with patch.object(server, "generate_daily_predictions", return_value=result) as generate:
            for _ in range(2):
                status, headers, body = self.request("GET", "/api/predictions/daily")
                self.assertEqual(status, 200)
                self.assertIn("application/json", headers.get("Content-Type", ""))
                payload = json.loads(body)
                self.assertEqual(payload["predictions"], result["predictions"][:2])
                self.assertEqual(payload["count"], 2)
                self.assertEqual(payload["total_count"], 5)
                self.assertEqual(payload["locked_count"], 3)
                self.assertFalse(payload["access_unlocked"])
        generate.assert_called_once_with()

    def test_prediction_unlock_uses_ephemeral_cookie_and_rejects_image_upload(self):
        server._daily_prediction_cache.clear()
        server._prediction_access_grants.clear()
        result = {
            "date": server.today_utc(),
            "target_count": 5,
            "count": 5,
            "predictions": [{"id": str(index)} for index in range(5)],
            "message": "Cinq analyses générées.",
        }
        headers = {"Content-Type": "application/json", "X-Forwarded-Proto": "https"}
        with patch.object(server, "generate_daily_predictions", return_value=result) as generate:
            status, _, body = self.request("GET", "/api/predictions/daily")
            self.assertEqual(status, 200)
            self.assertEqual(len(json.loads(body)["predictions"]), 2)

            status, _, body = self.request(
                "POST", "/api/predictions/unlock",
                body=json.dumps({"brand": "1xbet", "promo_code": "LTAR1", "image": "not-accepted"}),
                headers=headers,
            )
            self.assertEqual(status, 400)
            self.assertIn(b'"error": "invalid_request"', body)

            status, response_headers, body = self.request(
                "POST", "/api/predictions/unlock",
                body=json.dumps({"brand": "1xbet", "promo_code": "LTAR1"}),
                headers=headers,
            )
            self.assertEqual(status, 200)
            self.assertIn(b'"unlocked": true', body)
            cookie = self.cookie_from(response_headers, "mega_prediction_access")
            self.assertIn("; HttpOnly", response_headers["Set-Cookie"])
            self.assertIn("; Secure", response_headers["Set-Cookie"])
            self.assertIn("SameSite=None", response_headers["Set-Cookie"])

            status, _, body = self.request(
                "GET", "/api/predictions/daily",
                headers={"Cookie": f"mega_prediction_access={cookie}"},
            )
            self.assertEqual(status, 200)
            payload = json.loads(body)
            self.assertEqual(payload["predictions"], result["predictions"])
            self.assertEqual(payload["locked_count"], 0)
            self.assertTrue(payload["access_unlocked"])
        generate.assert_called_once_with()

    def test_manual_prediction_route_is_removed(self):
        status, _, body = self.request(
            "POST", "/api/predictions/analyze",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 404)
        self.assertIn(b'"error": "not_found"', body)

    def test_prediction_and_bot_pages_have_separate_roles(self):
        status, _, home = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"/api/predictions/daily", self.request("GET", "/assets/js/site.js")[2])
        self.assertIn("Analyses du jour".encode(), home)
        self.assertLess(home.index(b'class="hero container"'), home.index(b'id="partenaires"'))
        self.assertLess(home.index(b'id="partenaires"'), home.index(b'id="pronostics"'))
        self.assertLess(home.index(b'id="show-more-predictions"'), home.index(b'id="prediction-access"'))
        self.assertIn(b'Voir plus', home)
        self.assertIn(b'hidden aria-labelledby="prediction-access-title"', home)
        access_script = self.request("GET", "/assets/js/prediction-access.js")[2]
        self.assertIn(b'panel.hidden = true;', access_script)
        self.assertIn(b"moreButton.addEventListener('click'", access_script)
        self.assertIn(b"focus({ preventScroll: true })", access_script)
        self.assertIn(b"panel.scrollIntoView({ block: 'start' })", access_script)
        self.assertNotIn('Vérifiez une capture pour afficher les autres analyses'.encode(), access_script)
        self.assertNotIn('lien d’inscription'.encode(), home.lower())
        self.assertIn(b'data-partner-link="1xbet"', home)
        self.assertIn(b'data-partner-link="melbet"', home)
        self.assertIn(b'id="daily-predictions-list"', home)
        self.assertNotIn("Objectif : 5 / jour".encode(), home)
        self.assertIn("Les analyses sportives restent séparées".encode(), home)
        self.assertIn("Aucun match ni pronostic fictif".encode(), self.request("GET", "/assets/js/site.js")[2])

        status, _, bot = self.request("GET", "/mega-bot.html")
        self.assertEqual(status, 200)
        self.assertIn("Mode d’emploi".encode(), bot)
        self.assertIn("Suggestions".encode(), bot)
        self.assertIn("questions pratiques".encode(), bot.lower())
        self.assertNotIn("bookmaker".encode(), bot.lower())
        self.assertNotIn("dépôt".encode(), bot.lower())

    def test_bot_rejects_invalid_payload_without_calling_provider(self):
        status, _, body = self.request(
            "POST", "/api/bot/chat", body='{"message":""}',
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertIn(b'"error": "invalid_text"', body)

    def test_retired_speech_route_is_not_found(self):
        status, _, body = self.request("POST", "/api/bot/speech")
        self.assertEqual(status, 404)
        self.assertIn(b'"error": "not_found"', body)

    def test_route_manifest_is_json(self):
        status, headers, body = self.request("GET", "/manus-routes.json")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        manifest = json.loads(body)
        self.assertEqual(manifest["routes"][0]["path"], "/")

    def test_admin_is_protected_and_login_csrf_is_required(self):
        status, headers, _ = self.request("GET", "/admin")
        self.assertEqual(status, 302)
        self.assertEqual(headers.get("Location"), "/admin/login")

        status, headers, body = self.request("GET", "/admin/login")
        self.assertEqual(status, 200)
        csrf = self.csrf_from(body)
        login_cookie = self.cookie_from(headers, "mega_login_csrf")

        status, _, _ = self.request(
            "POST", "/admin/login", body=urlencode({"email": "testadmin@gmail.com", "password": "correct-horse-battery-staple", "csrf": "wrong"}),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_login_csrf={login_cookie}"},
        )
        self.assertEqual(status, 403)

        status, headers, body = self.request(
            "POST", "/admin/login", body=urlencode({"email": "testadmin@gmail.com", "password": "incorrect", "csrf": csrf}),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_login_csrf={login_cookie}"},
        )
        self.assertEqual(status, 401)
        self.assertIn("incorrect", body.decode().lower())
        csrf = self.csrf_from(body)
        login_cookie = self.cookie_from(headers, "mega_login_csrf")

        status, headers, _ = self.request(
            "POST", "/admin/login", body=urlencode({"email": "testadmin@gmail.com", "password": "correct-horse-battery-staple", "csrf": csrf}),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_login_csrf={login_cookie}"},
        )
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("Location"), "/admin")
        session_cookie = self.cookie_from(headers, "mega_admin_session")

        with patch.object(server, "get_partner_links", return_value={"1xbet": "https://links.example.org/x", "melbet": None}):
            status, _, partner_payload = self.request("GET", "/api/partners")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(partner_payload)["partners"]["1xbet"], "https://links.example.org/x")

        with patch.object(server, "get_partner_links", return_value={"1xbet": None, "melbet": None}):
            status, _, dashboard = self.request("GET", "/admin", headers={"Cookie": f"mega_admin_session={session_cookie}"})
        self.assertEqual(status, 200)
        self.assertIn("Tableau de bord".encode(), dashboard)
        self.assertIn("testadmin@gmail.com".encode(), dashboard)
        self.assertIn("Gemini · réponses texte".encode(), dashboard)
        self.assertIn("aucune aide aux paris".encode(), dashboard)
        self.assertIn("football-data.org · TheSportsDB public".encode(), dashboard)
        self.assertNotIn(b"Groq", dashboard)
        self.assertNotIn(b"API-Football", dashboard)
        self.assertNotIn(b"ElevenLabs", dashboard)
        self.assertIn(b'name="partner_1xbet"', dashboard)
        self.assertIn(b'name="partner_melbet"', dashboard)

        dashboard_csrf = self.csrf_from(dashboard)
        partner_form = {
            "csrf": dashboard_csrf,
            "partner_1xbet": "http://insecure.example.org/signup",
            "partner_melbet": "https://links.example.org/melbet?promo=LTAR1",
        }
        status, _, invalid_partner_body = self.request(
            "POST", "/admin/partners", body=urlencode(partner_form),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_admin_session={session_cookie}"},
        )
        self.assertEqual(status, 400)
        self.assertIn("https://".encode(), invalid_partner_body)

        partner_form["partner_1xbet"] = "https://links.example.org/1xbet?promo=LTAR1"
        with patch.object(server, "save_partner_links", return_value={"1xbet": partner_form["partner_1xbet"], "melbet": partner_form["partner_melbet"]}) as save_links:
            status, headers, _ = self.request(
                "POST", "/admin/partners", body=urlencode(partner_form),
                headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_admin_session={session_cookie}"},
            )
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("Location"), "/admin?partners_saved=1")
        save_links.assert_called_once_with({"1xbet": partner_form["partner_1xbet"], "melbet": partner_form["partner_melbet"]})

        with patch.object(server, "get_partner_links", return_value={"1xbet": partner_form["partner_1xbet"], "melbet": partner_form["partner_melbet"]}):
            status, _, saved_dashboard = self.request("GET", "/admin?partners_saved=1", headers={"Cookie": f"mega_admin_session={session_cookie}"})
        self.assertEqual(status, 200)
        self.assertIn("Les liens ont été enregistrés.".encode(), saved_dashboard)

        status, _, payload = self.request("GET", "/admin/api/status", headers={"Cookie": f"mega_admin_session={session_cookie}"})
        self.assertEqual(status, 200)
        self.assertIn(b'"admin_auth": "active"', payload)
        self.assertNotIn(b'"elevenlabs"', payload)
        self.assertNotIn(b'"api_football"', payload)
        self.assertIn(b'"groq"', payload)
        self.assertIn("troisième analyse sportive indépendante".encode(), payload)
        self.assertIn(b'"football_data"', payload)
        self.assertIn(b'"thesportsdb"', payload)
        self.assertIn(b'"gemini"', payload)
        self.assertIn(b'"openrouter"', payload)
        self.assertNotIn(b'"grok"', payload)

        dashboard_csrf = self.csrf_from(dashboard)
        status, headers, _ = self.request(
            "POST", "/admin/logout", body=urlencode({"csrf": dashboard_csrf}),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Cookie": f"mega_admin_session={session_cookie}"},
        )
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("Location"), "/admin/login")
        status, headers, _ = self.request("GET", "/admin", headers={"Cookie": f"mega_admin_session={session_cookie}"})
        self.assertEqual(status, 302)

    def test_secure_cookie_flag_is_set_behind_https_proxy(self):
        status, headers, _ = self.request("GET", "/admin/login", headers={"X-Forwarded-Proto": "https"})
        self.assertEqual(status, 200)
        self.assertIn("; Secure", headers.get("Set-Cookie", ""))
        self.assertIn("SameSite=None", headers.get("Set-Cookie", ""))

    def test_password_is_hashed_not_stored_as_plaintext(self):
        raw = self.admin_file.read_text(encoding="utf-8")
        self.assertNotIn("correct-horse-battery-staple", raw)
        config = server.load_admin_config()
        self.assertIsNotNone(config)
        assert config is not None
        self.assertTrue(server.verify_password("correct-horse-battery-staple", config["password_hash"]))
        self.assertFalse(server.verify_password("wrong", config["password_hash"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
