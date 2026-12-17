from __future__ import annotations

import os
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

import integrations.sports as sports


class FootballDataQueryTests(unittest.TestCase):
    def setUp(self):
        sports._COMPETITION_CACHE.clear()
        self.env = patch.dict(os.environ, {"FOOTBALL_DATA_API_TOKEN": "test-token"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def tearDown(self):
        sports._COMPETITION_CACHE.clear()

    def test_thirty_calendar_dates_are_split_into_windows_of_at_most_ten_days(self):
        with patch.object(sports, "request_json", return_value={"matches": []}) as request:
            result = sports.football_data_fixtures_range("2026-12-16", "2027-01-14")

        self.assertEqual(result, [])
        self.assertEqual(request.call_count, 3)
        ranges = []
        for call in request.call_args_list:
            query = parse_qs(urlsplit(call.args[1]).query)
            start, end = query["dateFrom"][0], query["dateTo"][0]
            ranges.append((start, end))
            self.assertLessEqual(
                (sports.date.fromisoformat(end) - sports.date.fromisoformat(start)).days,
                9,
            )
        self.assertEqual(ranges, [
            ("2026-12-16", "2026-12-25"),
            ("2026-12-26", "2027-01-04"),
            ("2027-01-05", "2027-01-14"),
        ])

    def test_history_uses_finished_status_and_season_without_date_window_or_limit(self):
        with patch.object(sports, "request_json", return_value={"matches": []}) as request:
            result = sports.football_data_competition_matches("PL", 2026)

        self.assertEqual(result, [])
        request.assert_called_once()
        query = parse_qs(urlsplit(request.call_args.args[1]).query)
        self.assertEqual(query, {"season": ["2026"], "status": ["FINISHED"]})
        self.assertIn("/competitions/PL/matches", request.call_args.args[1])

    def test_calendar_rejects_more_than_thirty_dates(self):
        with patch.object(sports, "request_json") as request:
            with self.assertRaises(sports.IntegrationError):
                sports.football_data_fixtures_range("2026-12-16", "2027-01-15")
        request.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
