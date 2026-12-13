from __future__ import annotations

import unittest
from unittest.mock import patch

from tests.api_helpers import build_client, mock_config


class PlanApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = build_client()

    def test_minimal_plan(self) -> None:
        response = self.client.post(
            "/api/v1/plans", json={"destination": "Coorg"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["trip"]["destination"]["name"], "Coorg")
        self.assertTrue(data["itinerary"])
        self.assertEqual(data["generation"]["provider"], "mock")
        self.assertEqual(data["generation"]["model_used"], "template")
        self.assertFalse(data["generation"]["fallback"])
        self.assertEqual(data["warnings"], [])
        self.assertIn("generated_at", data)
        for key in ("route", "attractions", "costs", "people", "suggested_days"):
            self.assertIn(key, data["trip"])

    def test_plan_reflects_preferences_and_budget_shortfall(self) -> None:
        payload = {
            "destination": "Goa",
            "days": 2,
            "start": "06:30",
            "people": 3,
            "budget": 1,
            "source": "13.0,77.0",
            "location_provider": "mock",
            "enrichment_provider": "mock",
            "ai_provider": "mock",
        }
        response = self.client.post("/api/v1/plans", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        trip = response.json()["trip"]
        self.assertEqual(trip["people"], 3)
        self.assertEqual(trip["costs"]["trip_days"], 2)
        self.assertEqual(trip["source_label"], "13.0,77.0")
        self.assertEqual(trip["budget"], 1)
        self.assertFalse(trip["within_budget"])
        self.assertGreater(trip["least_possible_budget"], 1)

    def test_plan_within_budget(self) -> None:
        response = self.client.post(
            "/api/v1/plans",
            json={"destination": "Ooty", "budget": 999999},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["trip"]["within_budget"])

    def test_plan_reports_fallback(self) -> None:
        client = build_client(mock_config(ai_provider="ollama"))
        with patch(
            "travel_planner.ai_planner.OllamaItineraryGenerator.generate",
            side_effect=RuntimeError("down"),
        ):
            response = client.post(
                "/api/v1/plans", json={"destination": "Munnar"}
            )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertTrue(data["generation"]["fallback"])
        self.assertEqual(data["generation"]["model_used"], "template")
        self.assertTrue(
            any("provider failed" in warning for warning in data["warnings"])
        )

    def test_validation_errors(self) -> None:
        cases = [
            ({"destination": "   "}, "destination"),
            ({"destination": "Goa", "days": 0}, "days"),
            ({"destination": "Goa", "people": 0}, "people"),
            ({"destination": "Goa", "start": "25:00"}, "start"),
            ({"destination": "Goa", "budget": -1}, "budget"),
            ({"destination": "Goa", "source": "200,0"}, "source"),
            ({"destination": "Goa", "unexpected_field": True}, "unexpected_field"),
        ]
        for payload, field in cases:
            with self.subTest(field=field):
                response = self.client.post("/api/v1/plans", json=payload)
                self.assertEqual(response.status_code, 422, response.text)
                error = response.json()["error"]
                self.assertEqual(error["code"], "validation_error")
                self.assertTrue(error["message"])
                fields = [detail["field"] for detail in error["details"]]
                self.assertTrue(any(field in name for name in fields), fields)

    def test_unknown_path_uses_error_envelope(self) -> None:
        response = self.client.get("/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "not_found")

    def test_malformed_json_uses_error_envelope(self) -> None:
        response = self.client.post(
            "/api/v1/plans",
            content=b"{bad",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 422)
        error = response.json()["error"]
        self.assertEqual(error["code"], "validation_error")
        self.assertEqual(error["details"][0]["field"], "body")


if __name__ == "__main__":
    unittest.main()
