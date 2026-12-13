from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from travel_planner.ai_planner import AIPlanner, build_prompt
from travel_planner.config import AppConfig, load_config
from travel_planner.destination_enricher import DestinationEnricher
from travel_planner.finance_calculator import FinanceCalculator, suggested_days
from travel_planner.location_service import LocationService
from travel_planner.models import PlanContext
from travel_planner.utils import (
    add_hours,
    approx_rupees,
    day_offset_label,
    format_datetime,
    parse_time,
    resolve_start_date,
    rupees,
)

logger = logging.getLogger("travel_planner.cli")


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.ERROR if quiet else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected an integer, got '{value}'") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return parsed


def _non_negative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected a number, got '{value}'") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return parsed


def _time_value(value: str) -> str:
    try:
        datetime.strptime(value.strip(), "%H:%M")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a time as HH:MM (24h)") from exc
    return value


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI road-trip itinerary planner")
    parser.add_argument("destination", nargs="?", help="Destination city or place name")
    parser.add_argument(
        "--days", type=_positive_int, help="Suggested days of stay (auto if omitted)"
    )
    parser.add_argument(
        "--start", type=_time_value, help="Departure time in HH:MM (24h)"
    )
    parser.add_argument(
        "--date",
        metavar="YYYY-MM-DD",
        help="Start date (default tomorrow; past dates fall back to tomorrow)",
    )
    parser.add_argument("--people", type=_positive_int, help="Number of travellers")
    parser.add_argument(
        "--budget", type=_non_negative_float, help="Maximum budget in Rs."
    )
    parser.add_argument(
        "--set-source", help="Source place name or 'lat,lon' (default from config)"
    )
    parser.add_argument(
        "--location-provider", choices=["mock", "osm"], help="Distance/time data source"
    )
    parser.add_argument(
        "--enrichment-provider", choices=["mock", "wikipedia"], help="Attractions data source"
    )
    parser.add_argument(
        "--ai-provider", choices=["mock", "ollama", "llamacpp"], help="Itinerary generator"
    )
    parser.add_argument("--model", help="Model name for the ollama provider")
    parser.add_argument("--show-prompt", action="store_true", help="Print the LLM prompt")
    parser.add_argument("--json", action="store_true", help="Print structured context as JSON")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show debug logging"
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true", help="Only show errors"
    )
    return parser.parse_args(argv)


def apply_overrides(config: AppConfig, args: argparse.Namespace) -> AppConfig:
    if args.people:
        config.people = args.people
    if args.start:
        config.default_start_time = args.start
    if args.location_provider:
        config.location_provider = args.location_provider
    if args.enrichment_provider:
        config.enrichment_provider = args.enrichment_provider
    if args.ai_provider:
        config.ai_provider = args.ai_provider
    if args.model:
        config.ollama_model = args.model
    return config


def resolve_start_date_arg(value: str | None) -> date:
    if not value:
        return resolve_start_date(None)
    try:
        requested = datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        requested = None
    if requested is None or requested <= date.today():
        resolved = resolve_start_date(None)
        logger.warning(
            "'%s' is not a future date; using %s", value, resolved.isoformat()
        )
        return resolved
    return requested


def build_context(
    config: AppConfig,
    destination: str,
    days: int | None,
    budget: float | None = None,
    source: str | None = None,
    start_date: date | None = None,
) -> PlanContext:
    location_service = LocationService(config, source)
    route = location_service.route_to(destination)

    enricher = DestinationEnricher(config)
    attractions = enricher.get_attractions(destination)

    total_hours = sum(a.typical_hours for a in attractions)
    if days is None:
        days = suggested_days(total_hours, config.sightseeing_hours_per_day)
    days = max(1, days)

    finance = FinanceCalculator(config)
    costs = finance.estimate(route.distance_km, days, config.people, round_trip=True)

    start_dt = parse_time(
        config.default_start_time, start_date or resolve_start_date(None)
    )
    arrival_dt = add_hours(start_dt, route.duration_hours)
    return_dt = add_hours(arrival_dt + timedelta(days=days), route.duration_hours)

    return PlanContext(
        destination=route.destination,
        source_label=route.source.name,
        route=route,
        attractions=attractions,
        suggested_days=days,
        start_time=format_datetime(start_dt),
        arrival_time=f"{format_datetime(arrival_dt)} ({day_offset_label(start_dt, arrival_dt)})",
        return_time=f"{format_datetime(return_dt)} ({day_offset_label(start_dt, return_dt)})",
        people=config.people,
        costs=costs,
        budget=budget,
    )


def print_summary(context: PlanContext) -> None:
    costs = context.costs
    print("=" * 60)
    print(f"Trip: {context.source_label} -> {context.destination.name}")
    print("=" * 60)
    print(f"One-way distance : {context.route.distance_km:g} km")
    print(f"Driving time     : {context.route.duration_hours:g} h each way")
    print(f"Travellers       : {context.people}")
    print(f"Suggested stay   : {context.suggested_days} day(s)")
    print(f"Depart           : {context.start_time}")
    print(f"Arrive           : {context.arrival_time}")
    print(f"Expected return  : {context.return_time}")
    print("-" * 60)
    print(f"Fuel  (round trip): {approx_rupees(costs.fuel_cost_rounded)}")
    print(f"Food              : {approx_rupees(costs.food_cost_rounded)}")
    if costs.nights:
        night_word = "night" if costs.nights == 1 else "nights"
        hotel_label = f"Hotel ({costs.nights} {night_word})"
        print(f"{hotel_label:<18}: {approx_rupees(costs.hotel_cost_rounded)}")
    else:
        print(f"{'Hotel':<18}: not needed (day trip)")
    buffer_label = f"Buffer ({costs.buffer_percent:.0%})"
    print(f"{buffer_label:<18}: {approx_rupees(costs.buffer_cost)}")
    print(f"TOTAL ESTIMATE    : {approx_rupees(costs.total_estimate)}")
    print("=" * 60)
    print()


def print_budget_status(context: PlanContext) -> None:
    if context.budget is None:
        return
    estimate = context.costs.total_estimate
    print(f"Budget target     : {rupees(context.budget)}")
    if estimate <= context.budget:
        print(
            f"Budget check      : within budget "
            f"({approx_rupees(estimate)} estimate, "
            f"{approx_rupees(context.budget - estimate)} spare)"
        )
    else:
        print("Budget check      : NOT possible within budget")
        print(
            f"Least possible    : {approx_rupees(estimate)} "
            f"(short by {approx_rupees(estimate - context.budget)})"
        )
    print()


def _safe_slug(value: str) -> str:
    cleaned = "".join(
        c if c.isalnum() or c in (" ", "-", "_") else "_" for c in value
    ).strip()
    return cleaned.replace(" ", "_") or "trip"


def write_itinerary(
    context: PlanContext,
    itinerary: str,
    model_name: str,
    trip_date: date | None = None,
) -> Path:
    directory = Path("itinerary")
    directory.mkdir(parents=True, exist_ok=True)
    generated_on = datetime.now()
    trip_day = (trip_date or generated_on.date()).isoformat()
    filename = f"{_safe_slug(context.destination.name)}-{trip_day}.md"
    path = directory / filename
    footer = f"*LLM used: {model_name} | Date generated: {generated_on:%Y-%m-%d}*"
    path.write_text(itinerary.rstrip() + "\n\n" + footer + "\n", encoding="utf-8")
    return path


def context_as_dict(context: PlanContext) -> dict:
    return {
        "destination": {
            "name": context.destination.name,
            "coordinates": {
                "lat": context.destination.coordinates.lat,
                "lon": context.destination.coordinates.lon,
            },
        },
        "source_label": context.source_label,
        "route": {
            "distance_km": context.route.distance_km,
            "duration_hours": context.route.duration_hours,
        },
        "attractions": [
            {
                "name": a.name,
                "category": a.category,
                "typical_hours": a.typical_hours,
                "description": a.description,
            }
            for a in context.attractions
        ],
        "suggested_days": context.suggested_days,
        "start_time": context.start_time,
        "arrival_time": context.arrival_time,
        "return_time": context.return_time,
        "people": context.people,
        "costs": context.costs.as_dict(),
        "budget": context.budget,
        "within_budget": (
            None
            if context.budget is None
            else context.costs.total_estimate <= context.budget
        ),
        "least_possible_budget": context.costs.total_estimate,
    }


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except AttributeError:
        pass

    args = parse_args(argv)
    setup_logging(args.verbose, args.quiet)

    try:
        destination = args.destination
        if not destination:
            try:
                destination = input("Destination: ").strip()
            except EOFError:
                destination = ""
        if not destination:
            logger.error("a destination is required")
            return 2

        config = apply_overrides(load_config(), args)
        logger.debug(
            "providers: location=%s enrichment=%s ai=%s model=%s",
            config.location_provider,
            config.enrichment_provider,
            config.ai_provider,
            config.ollama_model,
        )
        start_date = resolve_start_date_arg(args.date)
        context = build_context(
            config, destination, args.days, args.budget, args.set_source, start_date
        )

        if args.json:
            print(json.dumps(context_as_dict(context), indent=2))
            return 0

        print_summary(context)
        print_budget_status(context)

        if args.show_prompt:
            print("--- PROMPT ---")
            print(build_prompt(context))
            print("--- END PROMPT ---\n")

        planner = AIPlanner(config)
        itinerary = planner.plan(context)
        print(itinerary)
        try:
            path = write_itinerary(
                context, itinerary, planner.model_used, start_date
            )
        except OSError as exc:
            logger.error("could not save itinerary to disk: %s", exc)
            return 1
        logger.info("itinerary saved to %s", path)
        return 0
    except KeyboardInterrupt:
        logger.warning("interrupted by user")
        return 130
    except Exception as exc:
        logger.error("could not build plan: %s", exc)
        logger.debug("failure details", exc_info=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
