from __future__ import annotations

import unittest
from unittest.mock import patch

from tests.api_helpers import build_client


class SummaryApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = build_client()

    def test_summary_returns_trip_without_itinerary(self) -> None:
        response = self.client.post(
            "/api/v1/trip-summary",
            json={"destination": "Ooty", "days": 1, "budget": 12000},
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertNotIn("itinerary", data)
        self.assertNotIn("generation", data)
        self.assertEqual(data["trip"]["costs"]["nights"], 0)
        self.assertEqual(data["trip"]["costs"]["hotel_cost"], 0.0)
        self.assertTrue(data["trip"]["within_budget"])
        self.assertIn("warnings", data)
        self.assertIn("generated_at", data)

    def test_summary_does_not_call_llm(self) -> None:
        with patch("travel_planner.api.service.AIPlanner") as planner_cls:
            response = self.client.post(
                "/api/v1/trip-summary", json={"destination": "Coorg"}
            )
        self.assertEqual(response.status_code, 200, response.text)
        planner_cls.assert_not_called()

    def test_summary_validation(self) -> None:
        response = self.client.post("/api/v1/trip-summary", json={})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["error"]["code"], "validation_error"
        )


if __name__ == "__main__":
    unittest.main()
