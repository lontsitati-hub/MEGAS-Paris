from __future__ import annotations

import os
import ssl
from urllib.parse import parse_qs, unquote, urlsplit

import pymysql


class DatabaseUnavailable(Exception):
    pass


def connect_db():
    dsn = os.environ.get("DATABASE_URL", "").strip()
    if not dsn:
        raise DatabaseUnavailable("database_not_configured")
    parsed = urlsplit(dsn)
    if parsed.scheme not in {"mysql", "mysql+pymysql"} or not parsed.hostname or not parsed.path.strip("/"):
        raise DatabaseUnavailable("database_dsn_invalid")
    host = parsed.hostname
    query = parse_qs(parsed.query)
    ssl_value = (query.get("ssl") or [""])[0].strip().lower()
    loopback = host in {"localhost", "127.0.0.1", "::1"}
    if not loopback and ssl_value in {"false", "0", "off", "disable", "disabled"}:
        raise DatabaseUnavailable("database_tls_required")
    tls_requested = ssl_value in {"true", "1", "on", "require", "required"}
    tls_context = ssl.create_default_context() if (not loopback or tls_requested) else None
    options = {
        "host": host,
        "port": parsed.port or 3306,
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "database": unquote(parsed.path.lstrip("/")),
        "charset": "utf8mb4",
        "connect_timeout": 6,
        "read_timeout": 8,
        "write_timeout": 8,
        "autocommit": False,
        "cursorclass": pymysql.cursors.DictCursor,
    }
    if tls_context is not None:
        options["ssl"] = tls_context
    try:
        return pymysql.connect(**options)
    except Exception:
        # Ne jamais inclure l’exception du pilote : certains drivers y recopient le DSN.
        raise DatabaseUnavailable("database_connection_failed") from None


def database_health() -> dict:
    if not os.environ.get("DATABASE_URL", "").strip():
        return {"configured": False, "reachable": False}
    connection = None
    try:
        connection = connect_db()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 AS ready")
            row = cursor.fetchone()
        return {"configured": True, "reachable": bool(row and row.get("ready") == 1)}
    except Exception:
        return {"configured": True, "reachable": False}
    finally:
        if connection is not None:
            connection.close()
