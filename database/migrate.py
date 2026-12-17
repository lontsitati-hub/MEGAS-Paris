from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrations.database import connect_db  # noqa: E402

MIGRATIONS = Path(__file__).resolve().parent / "migrations"
HISTORY_TABLE = "app_schema_migrations"


def _statements(sql: str):
    without_comments = "\n".join(
        line for line in sql.splitlines()
        if not line.lstrip().startswith("--")
    )
    for statement in without_comments.split(";"):
        statement = statement.strip()
        if statement:
            yield statement


def migrate() -> list[str]:
    if os.environ.get("MANUS_WEBDEV_TEST_ACTIVE") != "1" and os.environ.get("MEGA_ALLOW_DB_MIGRATIONS") != "1":
        raise RuntimeError("Migration bloquée hors manus-webdev-test; ne pas modifier la base Manus partagée pendant les tests.")
    connection = connect_db()
    applied: list[str] = []
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE IF NOT EXISTS {HISTORY_TABLE} ("
                "version VARCHAR(120) NOT NULL PRIMARY KEY, "
                "checksum CHAR(64) NOT NULL, "
                "applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP"
                ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
            )
        connection.commit()
        for path in sorted(MIGRATIONS.glob("*.sql")):
            version = path.stem
            raw = path.read_bytes()
            checksum = hashlib.sha256(raw).hexdigest()
            with connection.cursor() as cursor:
                cursor.execute(f"SELECT checksum FROM {HISTORY_TABLE} WHERE version=%s", (version,))
                prior = cursor.fetchone()
                if prior:
                    if prior["checksum"] != checksum:
                        raise RuntimeError(f"Checksum de migration modifié : {version}")
                    continue
                sql = raw.decode("utf-8")
                for statement in _statements(sql):
                    cursor.execute(statement)
                cursor.execute(
                    f"INSERT INTO {HISTORY_TABLE} (version, checksum) VALUES (%s, %s)",
                    (version, checksum),
                )
            connection.commit()
            applied.append(version)
        return applied
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main() -> int:
    try:
        applied = migrate()
    except Exception as error:
        # Les messages générés ici ne contiennent jamais le DSN ni les valeurs de secret.
        print(f"Migration échouée : {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print("Migrations appliquées : " + (", ".join(applied) if applied else "aucune; schéma déjà à jour"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
