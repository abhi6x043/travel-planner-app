from __future__ import annotations

import math

from .config import AppConfig
from .models import CostBreakdown


def suggested_days(total_attraction_hours: float, sightseeing_hours_per_day: float) -> int:
    if total_attraction_hours <= 0:
        return 1
    return max(1, math.ceil(total_attraction_hours / max(sightseeing_hours_per_day, 1.0)))


ROUNDING_STEP = 100.0


def round_up(amount: float, step: float = ROUNDING_STEP) -> float:
    if step <= 0:
        return amount
    return math.ceil(amount / step) * step


class FinanceCalculator:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def estimate(
        self,
        distance_km: float,
        trip_days: int,
        people: int | None = None,
        round_trip: bool = True,
    ) -> CostBreakdown:
        cfg = self.config
        people = people or cfg.people
        trip_days = max(1, trip_days)

        fuel_distance_km = distance_km * 2 if round_trip else distance_km
        fuel_litres = fuel_distance_km / cfg.fuel_kmpl
        fuel_cost = fuel_litres * cfg.fuel_price_per_litre

        meals = trip_days * cfg.meals_per_day * people
        food_cost = meals * cfg.food_per_person_per_meal

        nights = max(0, trip_days - 1)
        hotel_cost = nights * cfg.hotel_per_day

        total = fuel_cost + food_cost + hotel_cost

        fuel_cost_rounded = round_up(fuel_cost)
        food_cost_rounded = round_up(food_cost)
        hotel_cost_rounded = round_up(hotel_cost)
        subtotal = fuel_cost_rounded + food_cost_rounded + hotel_cost_rounded
        buffer_cost = round_up(subtotal * cfg.budget_buffer_percent)

        return CostBreakdown(
            distance_km=distance_km,
            fuel_litres=fuel_litres,
            fuel_cost=fuel_cost,
            food_cost=food_cost,
            hotel_cost=hotel_cost,
            total_cost=total,
            fuel_cost_rounded=fuel_cost_rounded,
            food_cost_rounded=food_cost_rounded,
            hotel_cost_rounded=hotel_cost_rounded,
            buffer_cost=buffer_cost,
            total_estimate=subtotal + buffer_cost,
            buffer_percent=cfg.budget_buffer_percent,
            people=people,
            trip_days=trip_days,
            nights=nights,
            details={
                "meals": meals,
                "nights": float(nights),
                "fuel_distance_km": fuel_distance_km,
                "round_trip": 1.0 if round_trip else 0.0,
                "fuel_price_per_litre": cfg.fuel_price_per_litre,
                "fuel_kmpl": cfg.fuel_kmpl,
                "food_per_person_per_meal": cfg.food_per_person_per_meal,
                "hotel_per_day": cfg.hotel_per_day,
            },
        )
