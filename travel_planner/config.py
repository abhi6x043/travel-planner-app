from __future__ import annotations

import logging
import os
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AppConfig:
    user_label: str = "Home"
    user_lat: float = 9.1750
    user_lon: float = 76.5022

    people: int = 2
    fuel_kmpl: float = 14.0
    fuel_price_per_litre: float = 107.0
    food_per_person_per_meal: float = 150.0
    meals_per_day: int = 3
    hotel_per_day: float = 2000.0
    hotel_beds: int = 2
    budget_buffer_percent: float = 0.10

    sightseeing_hours_per_day: float = 6.0
    default_start_time: str = "08:00"

    location_provider: str = "osm"
    enrichment_provider: str = "wikipedia"
    ai_provider: str = "ollama"

    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "gemma4:e2b"
    llama_cpp_url: str = "http://localhost:8080"
    request_timeout: float = 20.0
    ai_timeout: float = 300.0
    ai_max_tokens: int = 2048


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        return float(raw)
    except ValueError:
        logger.warning("invalid %s=%r; using %s", name, raw, default)
        return default


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("invalid %s=%r; using %s", name, raw, default)
        return default


def load_config() -> AppConfig:
    return AppConfig(
        user_label=_env("TP_USER_LABEL", "Home"),
        user_lat=_env_float("TP_USER_LAT", 9.1750),
        user_lon=_env_float("TP_USER_LON", 76.5022),
        people=_env_int("TP_PEOPLE", 2),
        fuel_kmpl=_env_float("TP_FUEL_KMPL", 14.0),
        fuel_price_per_litre=_env_float("TP_FUEL_PRICE", 107.0),
        food_per_person_per_meal=_env_float("TP_FOOD_PER_MEAL", 150.0),
        meals_per_day=_env_int("TP_MEALS_PER_DAY", 3),
        hotel_per_day=_env_float("TP_HOTEL_PER_DAY", 2000.0),
        hotel_beds=_env_int("TP_HOTEL_BEDS", 2),
        budget_buffer_percent=_env_float("TP_BUDGET_BUFFER", 0.10),
        sightseeing_hours_per_day=_env_float("TP_SIGHTSEEING_HOURS", 6.0),
        default_start_time=_env("TP_START_TIME", "08:00"),
        location_provider=_env("TP_LOCATION_PROVIDER", "osm"),
        enrichment_provider=_env("TP_ENRICHMENT_PROVIDER", "wikipedia"),
        ai_provider=_env("TP_AI_PROVIDER", "ollama"),
        ollama_url=_env("TP_OLLAMA_URL", "http://localhost:11434"),
        ollama_model=_env("TP_OLLAMA_MODEL", "gemma4:e2b"),
        llama_cpp_url=_env("TP_LLAMA_CPP_URL", "http://localhost:8080"),
        request_timeout=_env_float("TP_REQUEST_TIMEOUT", 20.0),
        ai_timeout=_env_float("TP_AI_TIMEOUT", 300.0),
        ai_max_tokens=_env_int("TP_AI_MAX_TOKENS", 2048),
    )
