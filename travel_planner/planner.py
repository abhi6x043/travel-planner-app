from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from travel_planner.config import AppConfig
from travel_planner.destination_enricher import DestinationEnricher
from travel_planner.finance_calculator import FinanceCalculator, suggested_days
from travel_planner.location_service import LocationService
from travel_planner.models import PlanContext
from travel_planner.utils import (
    add_hours,
    day_offset_label,
    format_datetime,
    parse_time,
    resolve_start_date,
)

logger = logging.getLogger("travel_planner.planner")


def apply_overrides(config: AppConfig, args: object) -> AppConfig:
    if getattr(args, "people", None):
        config.people = args.people
    if getattr(args, "start", None):
        config.default_start_time = args.start
    if getattr(args, "location_provider", None):
        config.location_provider = args.location_provider
    if getattr(args, "enrichment_provider", None):
        config.enrichment_provider = args.enrichment_provider
    if getattr(args, "ai_provider", None):
        config.ai_provider = args.ai_provider
    if getattr(args, "model", None):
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
