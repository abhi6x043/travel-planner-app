from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class AppConfig:
    user_label: str = "Home"
    user_lat: float = 9.1750
    user_lon: float = 76.5022

    people: int = 2
    fuel_kmpl: float = 14.0
    fuel_price_per_litre: float = 115.0
    food_per_person_per_meal: float = 150.0
    meals_per_day: int = 3
    hotel_per_day: float = 2000.0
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

    api_cors_origins: list[str] = field(default_factory=list)


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def _warn_invalid(name: str, raw: str, default: object, reason: str) -> None:
    logger.warning("invalid %s=%r (%s); using %s", name, raw, reason, default)


def _env_float(
    name: str,
    default: float,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
    exclusive_minimum: float | None = None,
) -> float:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        value = float(raw)
    except ValueError:
        _warn_invalid(name, raw, default, "expected a number")
        return default
    if not math.isfinite(value):
        _warn_invalid(name, raw, default, "expected a finite number")
        return default
    if exclusive_minimum is not None and value <= exclusive_minimum:
        _warn_invalid(name, raw, default, f"must be greater than {exclusive_minimum}")
        return default
    if minimum is not None and value < minimum:
        _warn_invalid(name, raw, default, f"must be at least {minimum}")
        return default
    if maximum is not None and value > maximum:
        _warn_invalid(name, raw, default, f"must be at most {maximum}")
        return default
    return value


def _env_int(name: str, default: int, *, minimum: int | None = None) -> int:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    try:
        value = int(raw)
    except ValueError:
        _warn_invalid(name, raw, default, "expected an integer")
        return default
    if minimum is not None and value < minimum:
        _warn_invalid(name, raw, default, f"must be at least {minimum}")
        return default
    return value


def _env_time(name: str, default: str) -> str:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    value = raw.strip()
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError:
        _warn_invalid(name, raw, default, "expected HH:MM (24h)")
        return default
    return value


def _env_choice(name: str, default: str, choices: tuple[str, ...]) -> str:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    value = raw.strip().lower()
    if value not in choices:
        _warn_invalid(name, raw, default, "expected one of " + ", ".join(choices))
        return default
    return value


def _env_list(name: str) -> list[str]:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def load_config() -> AppConfig:
    return AppConfig(
        user_label=_env("TP_USER_LABEL", "Home"),
        user_lat=_env_float("TP_USER_LAT", 9.1750, minimum=-90.0, maximum=90.0),
        user_lon=_env_float("TP_USER_LON", 76.5022, minimum=-180.0, maximum=180.0),
        people=_env_int("TP_PEOPLE", 2, minimum=1),
        fuel_kmpl=_env_float("TP_FUEL_KMPL", 14.0, exclusive_minimum=0.0),
        fuel_price_per_litre=_env_float("TP_FUEL_PRICE", 115.0, minimum=0.0),
        food_per_person_per_meal=_env_float("TP_FOOD_PER_MEAL", 150.0, minimum=0.0),
        meals_per_day=_env_int("TP_MEALS_PER_DAY", 3, minimum=1),
        hotel_per_day=_env_float("TP_HOTEL_PER_DAY", 2000.0, minimum=0.0),
        budget_buffer_percent=_env_float("TP_BUDGET_BUFFER", 0.10, minimum=0.0),
        sightseeing_hours_per_day=_env_float(
            "TP_SIGHTSEEING_HOURS", 6.0, exclusive_minimum=0.0
        ),
        default_start_time=_env_time("TP_START_TIME", "08:00"),
        location_provider=_env_choice(
            "TP_LOCATION_PROVIDER", "osm", ("osm", "mock")
        ),
        enrichment_provider=_env_choice(
            "TP_ENRICHMENT_PROVIDER", "wikipedia", ("wikipedia", "mock")
        ),
        ai_provider=_env_choice(
            "TP_AI_PROVIDER",
            "ollama",
            ("ollama", "llamacpp", "llama.cpp", "llama_cpp", "mock"),
        ),
        ollama_url=_env("TP_OLLAMA_URL", "http://localhost:11434"),
        ollama_model=_env("TP_OLLAMA_MODEL", "gemma4:e2b"),
        llama_cpp_url=_env("TP_LLAMA_CPP_URL", "http://localhost:8080"),
        request_timeout=_env_float("TP_REQUEST_TIMEOUT", 20.0, exclusive_minimum=0.0),
        ai_timeout=_env_float("TP_AI_TIMEOUT", 300.0, exclusive_minimum=0.0),
        ai_max_tokens=_env_int("TP_AI_MAX_TOKENS", 2048, minimum=1),
        api_cors_origins=_env_list("TP_API_CORS_ORIGINS"),
    )
