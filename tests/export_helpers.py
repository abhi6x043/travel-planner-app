from __future__ import annotations

from copy import deepcopy
from typing import Any

from travel_planner.api.schemas import PlanResponse

DEFAULT_COSTS: dict[str, Any] = {
    "distance_km": 560.0,
    "fuel_litres": 80.0,
    "fuel_cost": 9200.0,
    "food_cost": 1800.0,
    "hotel_cost": 4000.0,
    "total_cost": 15000.0,
    "fuel_cost_rounded": 9200.0,
    "food_cost_rounded": 1800.0,
    "hotel_cost_rounded": 4000.0,
    "buffer_cost": 1500.0,
    "total_estimate": 16500.0,
    "buffer_percent": 0.1,
    "people": 2,
    "trip_days": 3,
    "nights": 2,
    "details": {
        "meals": 3.0,
        "fuel_distance_km": 1120.0,
        "round_trip": 1.0,
        "fuel_price_per_litre": 115.0,
        "fuel_kmpl": 14.0,
        "food_per_person_per_meal": 150.0,
        "hotel_per_day": 2000.0,
    },
}

DEFAULT_ATTRACTIONS: list[dict[str, Any]] = [
    {
        "name": "Baga Beach",
        "category": "Beach",
        "typical_hours": 3.0,
        "description": "Sandy beach known for water sports and shacks.",
    },
    {
        "name": "Basilica of Bom Jesus",
        "category": "Heritage",
        "typical_hours": 1.5,
        "description": "Historic church and UNESCO World Heritage Site.",
    },
]

DEFAULT_ITINERARY = """# Goa Road Trip

A relaxed **three-day** break with *beaches* and heritage stops.

## Day 1: Arrival and Baga Beach

- Check in near Baga Beach.
- Walk along the shore at sunset.
- Try the local `fish curry` for dinner.

> Carry sunscreen and keep a light jacket for the evening.

## Day 2: Heritage and markets

1. Visit the Basilica of Bom Jesus.
2. Explore the Latin Quarter.
3. Shop at the [Anjuna flea market](https://example.com/anjuna).

| Stop | Hours | Notes |
| --- | --- | --- |
| Basilica | 1.5 | Go early |
| Latin Quarter | 2 | Walkable |

```
Route hint: take the coastal road.
```

---

## Day 3: Return

Drive back with a stop at **Panaji** and ~~no rush~~ a relaxed pace.
"""


def build_export_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "trip": {
            "destination": {
                "name": "Goa",
                "coordinates": {"lat": 15.2993, "lon": 74.124},
            },
            "source_label": "Home",
            "route": {"distance_km": 560.0, "duration_hours": 10.5},
            "attractions": deepcopy(DEFAULT_ATTRACTIONS),
            "suggested_days": 3,
            "start_time": "08:00",
            "arrival_time": "18:30",
            "return_time": "20:00",
            "people": 2,
            "costs": deepcopy(DEFAULT_COSTS),
            "budget": 20000.0,
            "within_budget": True,
            "least_possible_budget": 15000.0,
        },
        "itinerary": DEFAULT_ITINERARY,
        "generation": {
            "provider": "mock",
            "model_used": "template",
            "fallback": False,
        },
        "warnings": ["Live enrichment was unavailable; using mock attractions."],
        "generated_at": "2026-12-20T10:00:00Z",
    }
    payload.update(overrides)
    return payload


def build_export_plan(**overrides: Any) -> PlanResponse:
    return PlanResponse.model_validate(build_export_payload(**overrides))


def build_long_itinerary(days: int = 12) -> str:
    sections: list[str] = ["# Long Trip Itinerary"]
    for day in range(1, days + 1):
        sections.append(f"## Day {day}: Exploration")
        sections.append(
            f"Start the morning with a walk around stop {day}, then visit the "
            "local market and try a regional dish for lunch."
        )
        sections.append(f"- Morning: scenic viewpoint {day}")
        sections.append(f"- Afternoon: heritage walk {day}")
        sections.append(f"- Evening: riverside dinner {day}")
        sections.append(
            f"| Stop {day} | 2 | Notes for day {day} |\n"
            f"| --- | --- | --- |\n"
            f"| Viewpoint {day} | 1.5 | Bring water |"
        )
    return "\n\n".join(sections)
