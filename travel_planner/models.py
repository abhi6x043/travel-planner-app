from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Coordinates:
    lat: float
    lon: float

    def as_tuple(self) -> tuple[float, float]:
        return (self.lat, self.lon)


@dataclass(frozen=True)
class Location:
    name: str
    coordinates: Coordinates


@dataclass(frozen=True)
class RouteInfo:
    source: Location
    destination: Location
    distance_km: float
    duration_hours: float

    @property
    def duration_minutes(self) -> float:
        return self.duration_hours * 60.0


@dataclass(frozen=True)
class Attraction:
    name: str
    category: str
    typical_hours: float
    description: str = ""


@dataclass(frozen=True)
class CostBreakdown:
    distance_km: float
    fuel_litres: float
    fuel_cost: float
    food_cost: float
    hotel_cost: float
    total_cost: float
    fuel_cost_rounded: float
    food_cost_rounded: float
    hotel_cost_rounded: float
    buffer_cost: float
    total_estimate: float
    buffer_percent: float
    people: int
    trip_days: int
    nights: int
    details: Dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, object]:
        return {
            "distance_km": round(self.distance_km, 2),
            "fuel_litres": round(self.fuel_litres, 2),
            "fuel_cost": round(self.fuel_cost, 2),
            "food_cost": round(self.food_cost, 2),
            "hotel_cost": round(self.hotel_cost, 2),
            "total_cost": round(self.total_cost, 2),
            "fuel_cost_rounded": self.fuel_cost_rounded,
            "food_cost_rounded": self.food_cost_rounded,
            "hotel_cost_rounded": self.hotel_cost_rounded,
            "buffer_cost": self.buffer_cost,
            "total_estimate": self.total_estimate,
            "buffer_percent": self.buffer_percent,
            "people": self.people,
            "trip_days": self.trip_days,
            "nights": self.nights,
            "details": {k: round(v, 2) for k, v in self.details.items()},
        }


@dataclass(frozen=True)
class PlanContext:
    destination: Location
    source_label: str
    route: RouteInfo
    attractions: List[Attraction]
    suggested_days: int
    start_time: str
    arrival_time: str
    return_time: str
    people: int
    costs: CostBreakdown
    budget: float | None = None
