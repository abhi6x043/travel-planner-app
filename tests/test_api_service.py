from __future__ import annotations

import unittest
from unittest.mock import patch

from travel_planner.api.schemas import PlanRequest
from travel_planner.api.service import PlanningService
from travel_planner.config import AppConfig


def mock_config(**overrides: object) -> AppConfig:
    values: dict[str, object] = {
        "location_provider": "mock",
        "enrichment_provider": "mock",
        "ai_provider": "mock",
    }
    values.update(overrides)
    return AppConfig(**values)


class SummaryServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = PlanningService(mock_config())

    def test_build_summary_returns_trip_without_itinerary(self) -> None:
        result = self.service.build_summary(PlanRequest(destination="Coorg"))
        self.assertEqual(result.trip.destination.name, "Coorg")
        self.assertGreaterEqual(len(result.trip.attractions), 1)
        self.assertIsNone(result.trip.budget)
        self.assertIsNone(result.trip.within_budget)
        self.assertFalse(hasattr(result, "itinerary"))
        self.assertEqual(result.warnings, [])

    def test_build_summary_applies_request_overrides(self) -> None:
        request = PlanRequest(
            destination="Coorg",
            days=2,
            people=4,
            budget=1.0,
            source="13.0,77.0",
        )
        result = self.service.build_summary(request)
        self.assertEqual(result.trip.people, 4)
        self.assertEqual(result.trip.costs.trip_days, 2)
        self.assertEqual(result.trip.source_label, "13.0,77.0")
        self.assertEqual(result.trip.budget, 1.0)
        self.assertFalse(result.trip.within_budget)

    def test_build_summary_captures_date_fallback_warning(self) -> None:
        result = self.service.build_summary(
            PlanRequest(destination="Coorg", date="2020-01-01")
        )
        self.assertTrue(
            any("not a future date" in warning for warning in result.warnings)
        )

    def test_build_summary_does_not_construct_ai_planner(self) -> None:
        with patch("travel_planner.api.service.AIPlanner") as planner_cls:
            self.service.build_summary(PlanRequest(destination="Coorg"))
        planner_cls.assert_not_called()


class PlanServiceTests(unittest.TestCase):
    def test_build_plan_uses_template_for_mock_provider(self) -> None:
        result = PlanningService(mock_config()).build_plan(
            PlanRequest(destination="Coorg")
        )
        self.assertTrue(result.itinerary)
        self.assertEqual(result.generation.provider, "mock")
        self.assertEqual(result.generation.model_used, "template")
        self.assertFalse(result.generation.fallback)

    def test_build_plan_reports_fallback_when_generator_fails(self) -> None:
        service = PlanningService(mock_config(ai_provider="ollama"))
        with patch(
            "travel_planner.ai_planner.OllamaItineraryGenerator.generate",
            side_effect=RuntimeError("down"),
        ):
            result = service.build_plan(PlanRequest(destination="Coorg"))
        self.assertEqual(result.generation.provider, "ollama")
        self.assertEqual(result.generation.model_used, "template")
        self.assertTrue(result.generation.fallback)
        self.assertTrue(
            any("provider failed" in warning for warning in result.warnings)
        )

    def test_build_plan_applies_model_override(self) -> None:
        service = PlanningService(mock_config(ai_provider="mock"))
        with patch("travel_planner.api.service.AIPlanner") as planner_cls:
            planner_instance = planner_cls.return_value
            planner_instance.model_used = "custom"
            planner_instance.used_fallback = False
            planner_instance.plan.return_value = "itinerary"
            service.build_plan(PlanRequest(destination="Coorg", model="custom"))
        applied_config = planner_cls.call_args.args[0]
        self.assertEqual(applied_config.ollama_model, "custom")


if __name__ == "__main__":
    unittest.main()
