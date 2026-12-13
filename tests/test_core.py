from __future__ import annotations

import contextlib
import io
import os
import unittest
from datetime import date, datetime
from unittest.mock import patch

from main import build_context, parse_args
from travel_planner.ai_planner import MockItineraryGenerator, build_prompt
from travel_planner.config import AppConfig, load_config
from travel_planner.finance_calculator import FinanceCalculator, suggested_days
from travel_planner.location_service import (
    LocationService,
    MockLocationProvider,
    haversine_km,
    parse_coordinates,
)
from travel_planner.models import Coordinates, Location
from travel_planner.utils import parse_time, resolve_start_date


class HaversineTests(unittest.TestCase):
    def test_zero_distance(self) -> None:
        point = Coordinates(12.9716, 77.5946)
        self.assertAlmostEqual(haversine_km(point, point), 0.0, places=6)

    def test_known_distance(self) -> None:
        bangalore = Coordinates(12.9716, 77.5946)
        chennai = Coordinates(13.0827, 80.2707)
        self.assertAlmostEqual(haversine_km(bangalore, chennai), 290.0, delta=15.0)


class MockLocationTests(unittest.TestCase):
    def test_deterministic(self) -> None:
        provider = MockLocationProvider()
        source = Location("Home", Coordinates(12.9716, 77.5946))
        first = provider.route(source, "Coorg")
        second = provider.route(source, "Coorg")
        self.assertEqual(first.distance_km, second.distance_km)
        self.assertEqual(first.destination.coordinates, second.destination.coordinates)

    def test_different_destinations_differ(self) -> None:
        provider = MockLocationProvider()
        source = Location("Home", Coordinates(12.9716, 77.5946))
        self.assertNotEqual(
            provider.route(source, "Coorg").distance_km,
            provider.route(source, "Goa").distance_km,
        )

    def test_duration_positive(self) -> None:
        provider = MockLocationProvider()
        source = Location("Home", Coordinates(12.9716, 77.5946))
        route = provider.route(source, "Ooty")
        self.assertGreater(route.distance_km, 0)
        self.assertGreater(route.duration_hours, 0)


class CliValidationTests(unittest.TestCase):
    def _expect_parse_error(self, argv: list[str]) -> None:
        with (
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit),
        ):
            parse_args(argv)

    def test_rejects_zero_days(self) -> None:
        self._expect_parse_error(["Goa", "--days", "0"])

    def test_rejects_negative_budget(self) -> None:
        self._expect_parse_error(["Goa", "--budget", "-1"])

    def test_rejects_invalid_time(self) -> None:
        self._expect_parse_error(["Goa", "--start", "25:00"])

    def test_accepts_valid_values(self) -> None:
        args = parse_args(
            ["Goa", "--days", "2", "--people", "3", "--budget", "5000", "-v"]
        )
        self.assertEqual(args.days, 2)
        self.assertEqual(args.people, 3)
        self.assertEqual(args.budget, 5000.0)
        self.assertTrue(args.verbose)


class StartDateTests(unittest.TestCase):
    def test_default_is_tomorrow(self) -> None:
        today = date(2026, 12, 12)
        self.assertEqual(resolve_start_date(None, today), date(2026, 12, 13))

    def test_future_date_is_kept(self) -> None:
        today = date(2026, 12, 12)
        self.assertEqual(resolve_start_date("2026-12-20", today), date(2026, 12, 20))

    def test_past_date_falls_back_to_tomorrow(self) -> None:
        today = date(2026, 12, 12)
        self.assertEqual(resolve_start_date("2026-12-01", today), date(2026, 12, 13))

    def test_today_falls_back_to_tomorrow(self) -> None:
        today = date(2026, 12, 12)
        self.assertEqual(resolve_start_date("2026-12-12", today), date(2026, 12, 13))

    def test_invalid_date_falls_back_to_tomorrow(self) -> None:
        today = date(2026, 12, 12)
        self.assertEqual(resolve_start_date("not-a-date", today), date(2026, 12, 13))

    def test_parse_time_uses_given_date(self) -> None:
        self.assertEqual(parse_time("08:00", date(2030, 1, 2)), datetime(2030, 1, 2, 8, 0))


class ConfigValidationTests(unittest.TestCase):
    def test_invalid_values_fall_back_to_defaults(self) -> None:
        env = {
            "TP_FUEL_KMPL": "0",
            "TP_USER_LAT": "200",
            "TP_PEOPLE": "0",
            "TP_MEALS_PER_DAY": "-1",
            "TP_START_TIME": "25:00",
            "TP_LOCATION_PROVIDER": "bogus",
            "TP_AI_MAX_TOKENS": "0",
            "TP_BUDGET_BUFFER": "-1",
            "TP_REQUEST_TIMEOUT": "0",
            "TP_FUEL_PRICE": "nan",
        }
        with (
            patch.dict(os.environ, env, clear=True),
            self.assertLogs("travel_planner.config", level="WARNING"),
        ):
            config = load_config()
        self.assertEqual(config.fuel_kmpl, 14.0)
        self.assertEqual(config.user_lat, 9.1750)
        self.assertEqual(config.people, 2)
        self.assertEqual(config.meals_per_day, 3)
        self.assertEqual(config.default_start_time, "08:00")
        self.assertEqual(config.location_provider, "osm")
        self.assertEqual(config.ai_max_tokens, 2048)
        self.assertEqual(config.budget_buffer_percent, 0.10)
        self.assertEqual(config.request_timeout, 20.0)
        self.assertEqual(config.fuel_price_per_litre, 107.0)

    def test_valid_values_are_kept(self) -> None:
        env = {
            "TP_FUEL_KMPL": "18.5",
            "TP_PEOPLE": "4",
            "TP_START_TIME": "05:30",
            "TP_AI_PROVIDER": "mock",
        }
        with patch.dict(os.environ, env, clear=True):
            config = load_config()
        self.assertEqual(config.fuel_kmpl, 18.5)
        self.assertEqual(config.people, 4)
        self.assertEqual(config.default_start_time, "05:30")
        self.assertEqual(config.ai_provider, "mock")

    def test_cors_origins_are_parsed(self) -> None:
        env = {
            "TP_API_CORS_ORIGINS": "http://localhost:3000, https://example.com"
        }
        with patch.dict(os.environ, env, clear=True):
            config = load_config()
        self.assertEqual(
            config.api_cors_origins,
            ["http://localhost:3000", "https://example.com"],
        )

    def test_cors_origins_default_to_empty(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            config = load_config()
        self.assertEqual(config.api_cors_origins, [])


class SourceOverrideTests(unittest.TestCase):
    def test_parse_coordinates(self) -> None:
        self.assertEqual(parse_coordinates("12.5,77.5"), Coordinates(12.5, 77.5))
        self.assertIsNone(parse_coordinates("Kochi"))
        self.assertIsNone(parse_coordinates("200,0"))

    def test_location_service_source_override(self) -> None:
        config = AppConfig(location_provider="mock")
        service = LocationService(config, "13.0,77.0")
        self.assertEqual(service.source.name, "13.0,77.0")
        self.assertEqual(service.source.coordinates, Coordinates(13.0, 77.0))
        route = service.route_to("Coorg")
        self.assertEqual(route.source.name, "13.0,77.0")

    def test_build_context_source_override(self) -> None:
        config = AppConfig(location_provider="mock", enrichment_provider="mock")
        context = build_context(config, "Coorg", 1, source="13.0,77.0")
        self.assertEqual(context.source_label, "13.0,77.0")

    def test_mock_location_provider_does_not_geocode_source(self) -> None:
        config = AppConfig(location_provider="mock")
        with (
            patch("travel_planner.location_service.geocode_place") as geocode,
            self.assertLogs("travel_planner.location_service", level="WARNING"),
        ):
            service = LocationService(config, "Some Place")
        geocode.assert_not_called()
        self.assertEqual(service.source.name, "Some Place")
        self.assertEqual(
            service.source.coordinates,
            Coordinates(config.user_lat, config.user_lon),
        )


class FinanceTests(unittest.TestCase):
    def test_fuel_round_trip(self) -> None:
        config = AppConfig(fuel_kmpl=14.0, fuel_price_per_litre=107.0)
        result = FinanceCalculator(config).estimate(140.0, trip_days=1, people=2)
        self.assertAlmostEqual(result.fuel_litres, 20.0, places=6)
        self.assertAlmostEqual(result.fuel_cost, 2140.0, places=6)

    def test_food_and_hotel(self) -> None:
        config = AppConfig(
            food_per_person_per_meal=150.0,
            meals_per_day=3,
            hotel_per_day=2000.0,
        )
        result = FinanceCalculator(config).estimate(100.0, trip_days=2, people=2)
        self.assertAlmostEqual(result.food_cost, 2 * 3 * 2 * 150.0, places=6)
        self.assertEqual(result.nights, 1)
        self.assertAlmostEqual(result.hotel_cost, 1 * 2000.0, places=6)

    def test_day_trip_has_no_hotel(self) -> None:
        result = FinanceCalculator(AppConfig()).estimate(100.0, trip_days=1)
        self.assertEqual(result.nights, 0)
        self.assertEqual(result.hotel_cost, 0.0)

    def test_nights_are_days_minus_one(self) -> None:
        result = FinanceCalculator(AppConfig()).estimate(100.0, trip_days=3)
        self.assertEqual(result.nights, 2)
        self.assertAlmostEqual(result.hotel_cost, 2 * 2000.0, places=6)

    def test_total_is_sum(self) -> None:
        result = FinanceCalculator(AppConfig()).estimate(250.0, trip_days=3)
        self.assertAlmostEqual(
            result.total_cost,
            result.fuel_cost + result.food_cost + result.hotel_cost,
            places=6,
        )

    def test_rounded_estimate_with_buffer(self) -> None:
        config = AppConfig(budget_buffer_percent=0.10)
        result = FinanceCalculator(config).estimate(140.0, trip_days=1, people=2)
        subtotal = (
            result.fuel_cost_rounded
            + result.food_cost_rounded
            + result.hotel_cost_rounded
        )
        self.assertEqual(result.fuel_cost_rounded, 2200.0)
        self.assertEqual(result.food_cost_rounded, 900.0)
        self.assertEqual(result.hotel_cost_rounded, 0.0)
        self.assertEqual(result.buffer_cost, 400.0)
        self.assertEqual(result.total_estimate, subtotal + result.buffer_cost)

    def test_suggested_days(self) -> None:
        self.assertEqual(suggested_days(0, 6), 1)
        self.assertEqual(suggested_days(5, 6), 1)
        self.assertEqual(suggested_days(7, 6), 2)
        self.assertEqual(suggested_days(13, 6), 3)


class PlannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = AppConfig(location_provider="mock", enrichment_provider="mock")
        self.context = build_context(self.config, "Coorg", None)

    def test_context_has_attractions(self) -> None:
        self.assertGreaterEqual(len(self.context.attractions), 1)
        self.assertGreaterEqual(self.context.suggested_days, 1)

    def test_mock_itinerary_mentions_budget(self) -> None:
        text = MockItineraryGenerator().generate(
            build_prompt(self.context), self.context
        )
        self.assertIn("BUDGET", text)
        self.assertIn(self.context.destination.name, text)
        self.assertIn("TOTAL", text)

    def test_prompt_contains_costs(self) -> None:
        prompt = build_prompt(self.context)
        self.assertIn("Fuel", prompt)
        self.assertIn("Hotel", prompt)
        self.assertIn("buffer", prompt.lower())
        self.assertIn(self.context.destination.name, prompt)

    def test_budget_fits_in_context_and_prompt(self) -> None:
        context = build_context(self.config, "Coorg", 2, budget=99999.0)
        self.assertEqual(context.budget, 99999.0)
        prompt = build_prompt(context)
        self.assertIn("User budget", prompt)
        self.assertIn("fits within", prompt)

    def test_budget_too_low_warns_in_prompt(self) -> None:
        context = build_context(self.config, "Coorg", 2, budget=1.0)
        prompt = build_prompt(context)
        self.assertIn("NOT sufficient", prompt)

    def test_build_context_uses_start_date(self) -> None:
        context = build_context(self.config, "Coorg", 1, start_date=date(2030, 1, 2))
        self.assertIn("2030", context.start_time)


if __name__ == "__main__":
    unittest.main()
