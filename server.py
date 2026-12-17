#!/usr/bin/env python3
"""Serveur local MEGA PARIS avec accès administrateur côté serveur.

Le compte n'est jamais créé par défaut. L'administrateur configure son compte avec
`python3 server.py --set-admin`; le fichier de hachage est conservé hors du dossier web.
Ce serveur est destiné à la prévisualisation locale, pas à un déploiement Internet sans
reverse proxy HTTPS, base de données et durcissement complémentaire.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import threading
import time
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from integrations.ai import chat as ai_chat
from integrations.common import IntegrationError
from integrations.database import database_health
from integrations.partners import PartnerStoreUnavailable, PartnerValidationError, get_partner_links, save_partner_links
from integrations.predictions import generate_daily_predictions
from integrations.sports import fixtures_for_date, thesportsdb_leagues, today_utc

ROOT = Path(__file__).resolve().parent
SESSION_TTL = 60 * 60
PBKDF2_ITERATIONS = 600_000
MAX_BODY_BYTES = 16_384
MAX_JSON_BYTES = 8_192
FIXTURE_CACHE_TTL = 300
_fixture_cache: dict[str, tuple[float, dict]] = {}
_fixture_cache_lock = threading.Lock()
DAILY_PREDICTION_CACHE_TTL = 24 * 60 * 60
_daily_prediction_cache: dict[str, tuple[float, dict]] = {}
_daily_prediction_lock = threading.Lock()
MAX_PUBLIC_PREDICTIONS = 2
PREDICTION_ACCESS_TTL = 24 * 60 * 60
_prediction_access_grants: dict[str, tuple[str, float]] = {}
_prediction_access_lock = threading.Lock()

_STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/mega-bot.html": "mega-bot.html",
    "/assets/css/site.css": "assets/css/site.css",
    "/assets/css/prediction-access.css": "assets/css/prediction-access.css",
    "/assets/js/site.js": "assets/js/site.js",
    "/assets/js/prediction-access.js": "assets/js/prediction-access.js",
    "/assets/vendor/tesseract/v6.0.1/tesseract.min.js": "assets/vendor/tesseract/v6.0.1/tesseract.min.js",
    "/assets/vendor/tesseract/v6.0.1/worker.min.js": "assets/vendor/tesseract/v6.0.1/worker.min.js",
    "/assets/vendor/tesseract/v6.0.1/tesseract-core.wasm.js": "assets/vendor/tesseract/v6.0.1/tesseract-core.wasm.js",
    "/assets/vendor/tesseract/v6.0.1/tesseract-core-simd.wasm.js": "assets/vendor/tesseract/v6.0.1/tesseract-core-simd.wasm.js",
    "/assets/vendor/tesseract/v6.0.1/tesseract-core-lstm.wasm.js": "assets/vendor/tesseract/v6.0.1/tesseract-core-lstm.wasm.js",
    "/assets/vendor/tesseract/v6.0.1/tesseract-core-simd-lstm.wasm.js": "assets/vendor/tesseract/v6.0.1/tesseract-core-simd-lstm.wasm.js",
    "/assets/vendor/tesseract/v6.0.1/eng.traineddata.gz": "assets/vendor/tesseract/v6.0.1/eng.traineddata.gz",
    "/manus-routes.json": "manus-routes.json",
    "/resources/optimized/mega-paris-logo.webp": "resources/optimized/mega-paris-logo.webp",
    "/resources/optimized/hero-robot-smartphone.webp": "resources/optimized/hero-robot-smartphone.webp",
    "/resources/optimized/mega-bot-robot.webp": "resources/optimized/mega-bot-robot.webp",
}


def admin_config_path() -> Path:
    configured = os.environ.get("MEGA_ADMIN_CONFIG")
    path = Path(configured).expanduser() if configured else Path.home() / ".mega-paris" / "admin.json"
    path = path.resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("Le fichier d’identifiants admin doit rester hors du dossier public.")
    return path


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, dklen=32)
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, raw_iterations, salt_text, expected_text = encoded.split("$", 3)
        iterations = int(raw_iterations)
        if algorithm != "pbkdf2_sha256" or not 200_000 <= iterations <= 1_000_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(expected_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


def _normalize_admin_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 190 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Saisissez une adresse e-mail valide.")
    return email


def load_admin_config() -> dict | None:
    try:
        data = json.loads(admin_config_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("password_hash"), str):
            raw_email = data.get("email", data.get("username", ""))
            if isinstance(raw_email, str) and data["password_hash"].startswith("pbkdf2_sha256$"):
                try:
                    return {"email": _normalize_admin_email(raw_email), "password_hash": data["password_hash"]}
                except ValueError:
                    pass
    except (OSError, ValueError, json.JSONDecodeError):
        return None
    return None


def save_admin_config(email: str, password: str, path: Path | None = None) -> Path:
    email = _normalize_admin_email(email)
    if len(password) < 14:
        raise ValueError("Le mot de passe dédié au site doit contenir au moins 14 caractères.")
    target = (path or admin_config_path()).expanduser().resolve()
    if target == ROOT or ROOT in target.parents:
        raise ValueError("Le fichier d’identifiants admin doit rester hors du dossier public.")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        target.parent.chmod(0o700)
    except OSError:
        pass
    payload = {
        "email": email,
        "password_hash": hash_password(password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        temporary.chmod(0o600)
    except OSError:
        pass
    temporary.replace(target)
    try:
        target.chmod(0o600)
    except OSError:
        pass
    return target


def provider_config_status() -> dict[str, dict[str, str | bool]]:
    providers = {
        "football_data": ("FOOTBALL_DATA_API_TOKEN", "source active des fixtures"),
        "thesportsdb": ("", "enrichissement des ligues via l’API publique gratuite"),
        "gemini": ("GEMINI_API_KEY", "MEGA BOT et analyse sportive principale"),
        "openrouter": ("OPENROUTER_API_KEY", "seconde analyse sportive gratuite si disponible"),
        "groq": ("GROQ_API_KEY", "troisième analyse sportive indépendante si disponible"),
    }
    return {
        name: {"configured": not variable or bool(os.environ.get(variable, "").strip()), "role": role}
        for name, (variable, role) in providers.items()
    }


def daily_prediction_payload(payload: dict, access_unlocked: bool) -> dict:
    response = dict(payload)
    predictions = payload.get("predictions", [])
    predictions = predictions if isinstance(predictions, list) else []
    visible = predictions if access_unlocked else predictions[:MAX_PUBLIC_PREDICTIONS]
    response["predictions"] = visible
    response["count"] = len(visible)
    response["total_count"] = len(predictions)
    response["locked_count"] = max(0, len(predictions) - len(visible))
    response["access_unlocked"] = access_unlocked
    if response["locked_count"]:
        response["message"] = "Deux analyses du jour sont disponibles."
    return response


def _login_page(csrf: str, *, configured: bool, error: str = "") -> bytes:
    safe_error = f'<p class="notice" role="alert">{html.escape(error)}</p>' if error else ""
    if configured:
        detail = "Connectez-vous avec l’adresse Gmail administrateur et un mot de passe dédié à MEGA PARIS. Ce n’est ni votre mot de passe Gmail, ni une connexion Manus."
        disabled = ""
        button = '<button type="submit">Se connecter</button>'
    else:
        detail = "L’accès reste verrouillé. Le propriétaire doit d’abord créer l’adresse e-mail et le mot de passe dédié au site. Aucun compte par défaut ni connexion Manus n’est utilisé."
        disabled = " disabled"
        button = '<button type="submit" disabled>Connexion non configurée</button>'
    page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Mon espace — MEGA PARIS</title>
<style>
:root{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#102822;background:#f3faf7}}*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px}}main{{width:min(100%,440px);background:#fff;border:1px solid #c4e9db;border-radius:22px;padding:28px;box-shadow:0 14px 38px #073c3214}}h1{{margin:0 0 8px;color:#073c32}}p{{color:#53675f;line-height:1.5}}label{{display:block;font-weight:700;margin:16px 0 6px}}input{{width:100%;padding:12px;border:1px solid #d8e8e1;border-radius:10px;font:inherit}}button,.link{{display:inline-flex;align-items:center;justify-content:center;padding:12px 17px;border-radius:999px;font:inherit;font-weight:750;text-decoration:none}}button{{border:0;background:#073c32;color:#fff;margin-top:18px;width:100%;cursor:pointer}}button:disabled{{background:#82968d;cursor:not-allowed}}.link{{border:1px solid #d8e8e1;color:#073c32;margin-top:12px}}.notice{{background:#fff9ed;border:1px solid #e6ddc5;color:#66572f;padding:12px;border-radius:12px}}.status{{font-size:.86rem;color:#60736c}}:focus-visible{{outline:3px solid #0a916c;outline-offset:2px}}
</style></head><body><main><p class="status">ESPACE ADMINISTRATEUR</p><h1>Mon espace</h1><p>{html.escape(detail)}</p>{safe_error}<form method="post" action="/admin/login" autocomplete="on"><input type="hidden" name="csrf" value="{html.escape(csrf, quote=True)}"><label for="email">Adresse e-mail administrateur (Gmail)</label><input id="email" name="email" type="email" autocomplete="username" required maxlength="190"{disabled}><label for="password">Mot de passe</label><input id="password" name="password" type="password" autocomplete="current-password" required{disabled}>{button}</form><a class="link" href="/">Retour au site</a></main></body></html>"""
    return page.encode("utf-8")


def _dashboard_page(email: str, csrf: str, partner_links: dict | None = None, *, store_ready: bool = True, notice: str = "", error: str = "") -> bytes:
    safe_email = html.escape(email)
    partner_links = partner_links or {}
    safe_1xbet = html.escape(partner_links.get("1xbet") or "", quote=True)
    safe_melbet = html.escape(partner_links.get("melbet") or "", quote=True)
    disabled = "" if store_ready else " disabled"
    storage_note = "" if store_ready else '<p class="notice" role="status">Le stockage MySQL des liens n’est pas initialisé. Les champs sont désactivés; aucune destination de démonstration n’est créée.</p>'
    status_notice = f'<p class="notice ok" role="status">{html.escape(notice)}</p>' if notice else ""
    status_error = f'<p class="notice" role="alert">{html.escape(error)}</p>' if error else ""
    page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Mon espace — MEGA PARIS</title>
<style>
:root{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#102822;background:#f3faf7}}*{{box-sizing:border-box}}body{{margin:0}}header{{background:#073c32;color:#fff;padding:16px 24px;display:flex;justify-content:space-between;align-items:center;gap:16px}}header a{{color:#fff}}main{{width:min(100% - 32px,980px);margin:30px auto}}h1{{margin:0}}.muted{{color:#5e716a;line-height:1.5}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:20px 0}}.card{{background:#fff;border:1px solid #c4e9db;border-radius:16px;padding:18px}}.card strong{{display:block;margin-bottom:6px}}.status{{font-weight:800;color:#8a6b16}}.ok{{color:#087457}}.actions{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}button,a.button{{border:0;border-radius:999px;padding:11px 16px;background:#fff;color:#073c32;border:1px solid #b8d6c9;font:inherit;font-weight:750;text-decoration:none;cursor:pointer}}button:disabled{{background:#dfe8e3;color:#73847c;cursor:not-allowed}}.inline-form{{display:inline}}input[type=hidden]{{display:none}}.partner-form{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px}}.partner-form label{{display:block;font-weight:750;margin-bottom:6px}}.partner-form input[type=url]{{width:100%;min-height:44px;padding:10px 12px;border:1px solid #b8d6c9;border-radius:10px;font:inherit}}.partner-form button{{grid-column:1/-1;justify-self:start;background:#073c32;color:#fff;border-color:#073c32}}.notice{{background:#fff9ed;border:1px solid #e6ddc5;color:#66572f;padding:12px;border-radius:12px;line-height:1.5}}.notice.ok{{background:#eef9f3;border-color:#c4e9db;color:#087457}}:focus-visible{{outline:3px solid #0a916c;outline-offset:2px}}@media(max-width:620px){{header{{padding:14px 16px;align-items:flex-start;flex-direction:column}}main{{margin:20px auto}}.partner-form{{grid-template-columns:1fr}}.partner-form button{{grid-column:auto;width:100%}}}}
</style></head><body><header><div><strong>MEGA PARIS · Mon espace</strong><div>Session administrateur — {safe_email}</div></div><a href="/">Voir le site public</a></header><main><h1>Tableau de bord</h1><p class="muted">Ce tableau indique l’état de configuration des services. Les liens enregistrés sont utilisés tels quels sur les boutons d’inscription publics.</p><section class="grid"><article class="card"><strong>MEGA BOT</strong><span class="status">Gemini · réponses texte</span><p class="muted">Assistant d’information pratique. Il ne fournit aucune aide aux paris.</p></article><article class="card"><strong>Données sportives</strong><span class="status">football-data.org · TheSportsDB public</span><p class="muted">Rencontres via football-data.org et ligues via TheSportsDB; aucun match fictif n’est ajouté.</p></article><article class="card"><strong>Base Manus</strong><span class="ok">Sonde de santé en lecture seule</span><p class="muted">La vérification SQL ne modifie aucune donnée.</p></article></section><section class="card" aria-labelledby="partner-settings-title"><strong id="partner-settings-title">Liens d’inscription</strong><p class="muted">Ajoutez les URL officielles HTTPS fournies par 1XBET et MELBET. Les boutons publics restent inactifs tant qu’aucune URL n’est configurée.</p>{storage_note}{status_notice}{status_error}<form class="partner-form" method="post" action="/admin/partners"><input type="hidden" name="csrf" value="{html.escape(csrf, quote=True)}"><div><label for="partner-1xbet">URL d’inscription 1XBET</label><input id="partner-1xbet" name="partner_1xbet" type="url" inputmode="url" autocomplete="off" maxlength="2048" placeholder="https://…" value="{safe_1xbet}"{disabled}></div><div><label for="partner-melbet">URL d’inscription MELBET</label><input id="partner-melbet" name="partner_melbet" type="url" inputmode="url" autocomplete="off" maxlength="2048" placeholder="https://…" value="{safe_melbet}"{disabled}></div><button type="submit"{disabled}>Enregistrer les liens</button></form></section><div class="actions"><a class="button" href="/admin/api/status">État des clés et santé MySQL</a><a class="button" href="/mega-bot.html">Voir la page MEGA BOT</a><form class="inline-form" method="post" action="/admin/logout"><input type="hidden" name="csrf" value="{html.escape(csrf, quote=True)}"><button type="submit">Se déconnecter</button></form></div></main></body></html>"""
    return page.encode("utf-8")


class MegaHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MEGA-PARIS"
    sessions: dict[str, dict] = {}
    failed_logins: dict[str, list[float]] = {}
    state_lock = threading.Lock()

    def log_message(self, format: str, *args) -> None:
        # Ne jamais journaliser le corps d'une requête ni des identifiants.
        super().log_message(format, *args)

    def _secure_transport(self) -> bool:
        proto = self.headers.get("X-Forwarded-Proto", "").split(",", 1)[0].strip().lower()
        return proto == "https" or self.headers.get("Origin", "").startswith("https://")

    def _send(self, status: int, body: bytes = b"", content_type: str = "text/html; charset=utf-8", headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", (headers or {}).get("Cache-Control", "no-store"))
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://crests.football-data.org; media-src 'self' blob:; connect-src 'self'; worker-src 'self' blob:; form-action 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'self' https://*.manus.computer https://*.manus.im https://manus.im")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if headers:
            for key, value in headers.items():
                if key.lower() == "cache-control":
                    continue
                self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def _send_json(self, status: int, payload: dict, headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", headers)

    def _redirect(self, target: str, *, status: int = HTTPStatus.SEE_OTHER, cookie: str | None = None) -> None:
        headers = {"Location": target}
        if cookie:
            headers["Set-Cookie"] = cookie
        self._send(status, b"", headers=headers)

    def _cookie_value(self, name: str) -> str:
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
            morsel = jar.get(name)
            return morsel.value if morsel else ""
        except Exception:
            return ""

    def _session(self) -> tuple[str, dict] | tuple[None, None]:
        token = self._cookie_value("mega_admin_session")
        if not token:
            return None, None
        now = time.time()
        with self.state_lock:
            session = self.sessions.get(token)
            if not session:
                return None, None
            if session["expires"] <= now:
                self.sessions.pop(token, None)
                return None, None
            session["expires"] = now + SESSION_TTL
        return token, session

    def _csrf_valid(self, form: dict[str, list[str]], session: dict | None = None) -> bool:
        submitted = (form.get("csrf") or [""])[0]
        if session is not None:
            return bool(submitted) and hmac.compare_digest(submitted, session.get("csrf", ""))
        cookie_token = self._cookie_value("mega_login_csrf")
        return bool(submitted and cookie_token) and hmac.compare_digest(submitted, cookie_token)

    def _login_cookie(self, name: str, value: str, *, max_age: int = 900, path: str = "/admin") -> str:
        secure = self._secure_transport()
        same_site = "None" if secure else "Lax"
        cookie = f"{name}={value}; Path={path}; Max-Age={max_age}; HttpOnly; SameSite={same_site}"
        if secure:
            cookie += "; Secure"
        return cookie

    def _read_form(self) -> dict[str, list[str]] | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length <= 0 or length > MAX_BODY_BYTES:
            return None
        if "application/x-www-form-urlencoded" not in self.headers.get("Content-Type", ""):
            return None
        raw = self.rfile.read(length).decode("utf-8", errors="strict")
        return parse_qs(raw, keep_blank_values=True, max_num_fields=20)

    def _read_json(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length <= 0 or length > MAX_JSON_BYTES:
            return None
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return None
        try:
            value = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return value if isinstance(value, dict) else None

    def _limiter_key(self) -> str:
        return str(self.client_address[0])

    def _is_limited(self) -> bool:
        now = time.time()
        key = self._limiter_key()
        with self.state_lock:
            attempts = [t for t in self.failed_logins.get(key, []) if t > now - 900]
            self.failed_logins[key] = attempts
            return len(attempts) >= 5

    def _failed(self) -> None:
        with self.state_lock:
            self.failed_logins.setdefault(self._limiter_key(), []).append(time.time())

    def _api_rate_limited(self, bucket: str, limit: int, window: int = 600) -> bool:
        now = time.time()
        key = f"{bucket}:{self._limiter_key()}"
        with self.state_lock:
            attempts = [t for t in self.failed_logins.get(key, []) if t > now - window]
            self.failed_logins[key] = attempts
            if len(attempts) >= limit:
                return True
            attempts.append(now)
            self.failed_logins[key] = attempts
            return False

    def _prediction_access_valid(self) -> bool:
        token = self._cookie_value("mega_prediction_access")
        if not token:
            return False
        now = time.time()
        day = today_utc()
        with _prediction_access_lock:
            expired = [key for key, (_, expires_at) in _prediction_access_grants.items() if expires_at <= now]
            for key in expired:
                _prediction_access_grants.pop(key, None)
            grant = _prediction_access_grants.get(token)
        return bool(grant and grant[0] == day and grant[1] > now)

    def _login_page_response(self, status: int = HTTPStatus.OK, error: str = "") -> None:
        csrf = secrets.token_urlsafe(32)
        configured = load_admin_config() is not None
        cookie = self._login_cookie("mega_login_csrf", csrf, max_age=900)
        self._send(status, _login_page(csrf, configured=configured, error=error), headers={"Set-Cookie": cookie})

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/health":
            health = database_health()
            ready = health["reachable"]
            self._send_json(
                HTTPStatus.OK if ready else HTTPStatus.SERVICE_UNAVAILABLE,
                {"status": "ok" if ready else "degraded", "database": "available" if ready else "unavailable"},
            )
            return
        if path == "/api/sports/today":
            query = parse_qs(urlsplit(self.path).query)
            date_ymd = (query.get("date") or [today_utc()])[0]
            try:
                requested_date = date.fromisoformat(date_ymd)
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_date"})
                return
            current_date = datetime.now(timezone.utc).date()
            if requested_date.isoformat() != date_ymd or not current_date <= requested_date <= current_date + timedelta(days=30):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_date"})
                return
            now = time.monotonic()
            with _fixture_cache_lock:
                cached = _fixture_cache.get(date_ymd)
            if cached and now - cached[0] < FIXTURE_CACHE_TTL:
                self._send_json(HTTPStatus.OK, cached[1])
                return
            try:
                result = fixtures_for_date(date_ymd)
            except IntegrationError:
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "sports_feed_unavailable"})
                return
            with _fixture_cache_lock:
                _fixture_cache[date_ymd] = (time.monotonic(), result)
            self._send_json(HTTPStatus.OK, result)
            return
        if path == "/api/partners":
            try:
                links = get_partner_links()
            except PartnerStoreUnavailable:
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "partner_links_unavailable"})
                return
            self._send_json(HTTPStatus.OK, {"partners": links})
            return
        if path == "/api/predictions/daily":
            day = today_utc()
            now = time.monotonic()
            with _daily_prediction_lock:
                cached = _daily_prediction_cache.get(day)
                if cached and now - cached[0] < DAILY_PREDICTION_CACHE_TTL:
                    self._send_json(HTTPStatus.OK, daily_prediction_payload(cached[1], self._prediction_access_valid()))
                    return
                try:
                    result = generate_daily_predictions()
                except IntegrationError:
                    self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "daily_analysis_unavailable"})
                    return
                _daily_prediction_cache.clear()
                _daily_prediction_cache[day] = (time.monotonic(), result)
            self._send_json(HTTPStatus.OK, daily_prediction_payload(result, self._prediction_access_valid()))
            return
        if path == "/api/sports/leagues":
            try:
                source_rows = thesportsdb_leagues()
            except IntegrationError:
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "sports_enrichment_unavailable"})
                return
            leagues = [
                {"id": str(row.get("idLeague", "")), "name": str(row.get("strLeague", "")), "sport": str(row.get("strSport", ""))}
                for row in source_rows
                if row.get("idLeague") and row.get("strLeague")
            ]
            self._send_json(HTTPStatus.OK, {"source": "thesportsdb", "leagues": leagues})
            return
        if path in ("/admin", "/admin/"):
            token, session = self._session()
            if not session:
                self._redirect("/admin/login", status=HTTPStatus.FOUND)
                return
            config = load_admin_config()
            if not config:
                if token is not None:
                    with self.state_lock:
                        self.sessions.pop(token, None)
                self._redirect("/admin/login", status=HTTPStatus.FOUND)
                return
            query = parse_qs(urlsplit(self.path).query)
            try:
                partner_links = get_partner_links()
                store_ready = True
            except PartnerStoreUnavailable:
                partner_links = {}
                store_ready = False
            notice = "Les liens ont été enregistrés." if (query.get("partners_saved") or [""])[0] == "1" else ""
            self._send(HTTPStatus.OK, _dashboard_page(config["email"], session["csrf"], partner_links, store_ready=store_ready, notice=notice))
            return
        if path == "/admin/login":
            self._login_page_response()
            return
        if path == "/admin/api/status":
            _, session = self._session()
            if not session:
                self._send(HTTPStatus.UNAUTHORIZED, b'{"error":"authentication_required"}', "application/json; charset=utf-8")
                return
            payload = {
                "admin_auth": "active",
                "providers": provider_config_status(),
                "database": database_health(),
                "note": "configured reports secret presence only; network health is checked separately",
            }
            self._send_json(HTTPStatus.OK, payload)
            return
        if path.startswith("/admin") or path.startswith("/prototype-original") or path.startswith("/database") or path.startswith("/docs"):
            self._send(HTTPStatus.NOT_FOUND, b"Not found\n", "text/plain; charset=utf-8")
            return
        relative = _STATIC_FILES.get(path)
        if relative is None:
            self._send(HTTPStatus.NOT_FOUND, b"Not found\n", "text/plain; charset=utf-8")
            return
        file_path = (ROOT / relative).resolve()
        if ROOT not in file_path.parents or not file_path.is_file():
            self._send(HTTPStatus.NOT_FOUND, b"Not found\n", "text/plain; charset=utf-8")
            return
        mime = "text/css; charset=utf-8" if file_path.suffix == ".css" else "application/javascript; charset=utf-8" if file_path.suffix == ".js" else "application/json; charset=utf-8" if file_path.suffix == ".json" else "image/webp" if file_path.suffix == ".webp" else "application/gzip" if file_path.suffix == ".gz" else "text/plain; charset=utf-8" if file_path.suffix == ".txt" else "text/html; charset=utf-8"
        static_headers = {"Cache-Control": "public, max-age=31536000, immutable"} if relative.startswith("assets/vendor/tesseract/v6.0.1/") else None
        self._send(HTTPStatus.OK, file_path.read_bytes(), mime, static_headers)

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/predictions/unlock":
            if self._api_rate_limited("prediction-unlock", 10):
                self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "rate_limited"})
                return
            data = self._read_json()
            if data is None or set(data) != {"brand", "promo_code"}:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_request"})
                return
            if data.get("brand") not in {"1xbet", "melbet"} or data.get("promo_code") != "LTAR1":
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "verification_failed"})
                return
            token = secrets.token_urlsafe(32)
            day = today_utc()
            now = time.time()
            with _prediction_access_lock:
                expired = [key for key, (_, expires_at) in _prediction_access_grants.items() if expires_at <= now]
                for key in expired:
                    _prediction_access_grants.pop(key, None)
                _prediction_access_grants[token] = (day, now + PREDICTION_ACCESS_TTL)
            secure = self._secure_transport()
            same_site = "None" if secure else "Lax"
            cookie = f"mega_prediction_access={token}; Path=/api/predictions; Max-Age={PREDICTION_ACCESS_TTL}; HttpOnly; SameSite={same_site}"
            if secure:
                cookie += "; Secure"
            self._send_json(HTTPStatus.OK, {"unlocked": True, "date": day}, {"Set-Cookie": cookie})
            return
        if path == "/api/bot/chat":
            if self._api_rate_limited("bot-chat", 12):
                self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "rate_limited"})
                return
            data = self._read_json()
            if data is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_request"})
                return
            text = data.get("message")
            if not isinstance(text, str) or not text.strip() or len(text.strip()) > 1500:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_text"})
                return
            try:
                self._send_json(HTTPStatus.OK, ai_chat(text.strip()))
            except IntegrationError as error:
                code = "assistant_not_configured" if error.code == "not_configured" else "assistant_unavailable"
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": code})
            return
        if path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return
        form = self._read_form()
        if form is None:
            self._send(HTTPStatus.BAD_REQUEST, "Requête invalide.\n".encode("utf-8"), "text/plain; charset=utf-8")
            return
        if path == "/admin/login":
            if self._is_limited():
                self._login_page_response(HTTPStatus.TOO_MANY_REQUESTS, "Trop de tentatives. Réessayez dans 15 minutes.")
                return
            config = load_admin_config()
            if not config:
                self._login_page_response(HTTPStatus.SERVICE_UNAVAILABLE, "Accès verrouillé : aucun compte administrateur n’est configuré.")
                return
            if not self._csrf_valid(form):
                self._send(HTTPStatus.FORBIDDEN, "Jeton de sécurité invalide. Rechargez le formulaire.\n".encode("utf-8"), "text/plain; charset=utf-8")
                return
            email = (form.get("email") or [""])[0].strip().lower()
            password = (form.get("password") or [""])[0]
            password_ok = verify_password(password, config["password_hash"])
            email_ok = hmac.compare_digest(email.encode("utf-8"), config["email"].encode("utf-8"))
            if not (password_ok and email_ok):
                self._failed()
                self._login_page_response(HTTPStatus.UNAUTHORIZED, "Adresse e-mail ou mot de passe incorrect.")
                return
            token = secrets.token_urlsafe(32)
            session = {"email": config["email"], "csrf": secrets.token_urlsafe(32), "expires": time.time() + SESSION_TTL}
            with self.state_lock:
                self.sessions[token] = session
                self.failed_logins.pop(self._limiter_key(), None)
            secure = self._secure_transport()
            same_site = "None" if secure else "Lax"
            cookie = f"mega_admin_session={token}; Path=/admin; Max-Age={SESSION_TTL}; HttpOnly; SameSite={same_site}"
            if secure:
                cookie += "; Secure"
            self._redirect("/admin", cookie=cookie)
            return
        if path == "/admin/partners":
            token, session = self._session()
            config = load_admin_config()
            if not session or not config:
                self._redirect("/admin/login")
                return
            if not self._csrf_valid(form, session):
                self._send(HTTPStatus.FORBIDDEN, "Jeton de sécurité invalide.\n".encode("utf-8"), "text/plain; charset=utf-8")
                return
            if self._api_rate_limited("admin-partners", 10):
                self._send(HTTPStatus.TOO_MANY_REQUESTS, "Trop de modifications. Réessayez plus tard.\n".encode("utf-8"), "text/plain; charset=utf-8")
                return
            values: dict[str, str | None] = {
                "1xbet": (form.get("partner_1xbet") or [""])[0],
                "melbet": (form.get("partner_melbet") or [""])[0],
            }
            try:
                save_partner_links(values)
            except PartnerValidationError as error:
                self._send(HTTPStatus.BAD_REQUEST, _dashboard_page(config["email"], session["csrf"], values, error=str(error)))
                return
            except PartnerStoreUnavailable:
                self._send(HTTPStatus.SERVICE_UNAVAILABLE, _dashboard_page(config["email"], session["csrf"], values, store_ready=False, error="Impossible d’enregistrer les liens : le stockage MySQL n’est pas disponible."))
                return
            self._redirect("/admin?partners_saved=1")
            return
        if path == "/admin/logout":
            token, session = self._session()
            if not session:
                self._redirect("/admin/login")
                return
            if not self._csrf_valid(form, session):
                self._send(HTTPStatus.FORBIDDEN, "Jeton de sécurité invalide.\n".encode("utf-8"), "text/plain; charset=utf-8")
                return
            if token is not None:
                with self.state_lock:
                    self.sessions.pop(token, None)
            secure = self._secure_transport()
            same_site = "None" if secure else "Lax"
            expired = f"mega_admin_session=; Path=/admin; Max-Age=0; HttpOnly; SameSite={same_site}"
            if secure:
                expired += "; Secure"
            self._redirect("/admin/login", cookie=expired)
            return
        self._send(HTTPStatus.NOT_FOUND, b"Not found\n", "text/plain; charset=utf-8")


def configure_first_admin() -> None:
    target = admin_config_path()
    if target.exists():
        raise SystemExit(f"Un compte admin existe déjà dans {target}. Supprimez/renommez ce fichier manuellement pour le remplacer.")
    email = input("Adresse e-mail Gmail de l’administrateur : ").strip()
    try:
        email = _normalize_admin_email(email)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    password = getpass.getpass("Mot de passe propre à MEGA PARIS (14 caractères minimum) : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")
    if len(password) < 14:
        raise SystemExit("Le mot de passe doit contenir au moins 14 caractères.")
    if not hmac.compare_digest(password, confirmation):
        raise SystemExit("Les deux saisies ne correspondent pas.")
    saved = save_admin_config(email, password, target)
    print(f"Compte administrateur enregistré hors du dossier public : {saved}")
    print("Le mot de passe n’est pas réaffiché. Redémarrez le serveur après cette configuration.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prévisualisation locale sécurisée de MEGA PARIS")
    parser.add_argument("--host", default=os.environ.get("MEGA_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", os.environ.get("MEGA_PORT", "3000"))))
    parser.add_argument("--set-admin", action="store_true", help="Configurer le premier compte admin sans identifiants par défaut")
    args = parser.parse_args()
    if args.set_admin:
        configure_first_admin()
        return
    server = ThreadingHTTPServer((args.host, args.port), MegaHandler)
    server.daemon_threads = True
    print(f"MEGA PARIS local preview listening on {args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
