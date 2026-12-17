from __future__ import annotations

import unittest
from unittest.mock import patch

from integrations.partners import (
    PartnerStoreUnavailable,
    PartnerValidationError,
    get_partner_links,
    save_partner_links,
    validate_partner_url,
)


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params):
        self.executed.append((query, params))

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows=None):
        self.fake_cursor = FakeCursor(rows)
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


class PartnerSettingsTests(unittest.TestCase):
    def test_https_public_urls_are_accepted_and_unsafe_urls_rejected(self):
        valid = "https://go.example.org/register?promo=LTAR1&campaign=main"
        self.assertEqual(validate_partner_url(valid), valid)
        self.assertIsNone(validate_partner_url(""))
        for unsafe in (
            "http://go.example.org/register",
            "javascript:alert(1)",
            "https://user:password@go.example.org/register",
            "https://localhost/register",
            "https://service.local/register",
            "https://127.0.0.1/register",
            "https://go.example.org:8443/register",
            "https://example/register",
            "https://go.example.org/" + "x" * 2050,
        ):
            with self.subTest(url=unsafe[:50]):
                with self.assertRaises(PartnerValidationError):
                    validate_partner_url(unsafe)

    def test_get_links_returns_only_active_valid_destinations_and_closes_connection(self):
        connection = FakeConnection([
            {"partner_key": "1xbet", "affiliate_url": "https://go.example.org/x", "is_active": 1},
            {"partner_key": "melbet", "affiliate_url": "http://unsafe.example.org/", "is_active": 1},
        ])
        with patch("integrations.partners.connect_db", return_value=connection):
            links = get_partner_links()
        self.assertEqual(links, {"1xbet": "https://go.example.org/x", "melbet": None})
        self.assertTrue(connection.closed)
        self.assertIn("WHERE partner_key IN (%s, %s)", connection.fake_cursor.executed[0][0])
        self.assertEqual(connection.fake_cursor.executed[0][1], ("1xbet", "melbet"))

    def test_save_uses_prepared_upserts_and_commits_both_partner_urls(self):
        connection = FakeConnection()
        values: dict[str, str | None] = {"1xbet": "https://go.example.org/x?ref=LTAR1", "melbet": ""}
        with patch("integrations.partners.connect_db", return_value=connection):
            saved = save_partner_links(values)
        self.assertEqual(saved, {"1xbet": values["1xbet"], "melbet": None})
        self.assertEqual(len(connection.fake_cursor.executed), 2)
        self.assertTrue(all("ON DUPLICATE KEY UPDATE" in query for query, _ in connection.fake_cursor.executed))
        self.assertEqual(connection.fake_cursor.executed[0][1], ("1xbet", "1XBET", values["1xbet"], "LTAR1", 10, True))
        self.assertEqual(connection.fake_cursor.executed[1][1], ("melbet", "MELBET", None, "LTAR1", 20, False))
        self.assertTrue(connection.committed)
        self.assertTrue(connection.closed)

    def test_store_errors_do_not_reveal_database_details(self):
        with patch("integrations.partners.connect_db", side_effect=RuntimeError("secret database password")):
            with self.assertRaises(PartnerStoreUnavailable) as raised:
                get_partner_links()
        self.assertEqual(str(raised.exception), "partner_store_unavailable")
        self.assertNotIn("password", str(raised.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
