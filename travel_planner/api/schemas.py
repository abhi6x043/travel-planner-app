from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PlanRequest(ApiModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    destination: str = Field(min_length=1, max_length=200)
    days: int | None = Field(default=None, ge=1)
    start: str | None = None
    date: str | None = None
    people: int | None = Field(default=None, ge=1)
    budget: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    source: str | None = Field(default=None, min_length=1, max_length=200)
    location_provider: Literal["osm", "mock"] | None = None
    enrichment_provider: Literal["wikipedia", "mock"] | None = None
    ai_provider: Literal["ollama", "llamacpp", "mock"] | None = None
    model: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("start")
    @classmethod
    def _validate_start(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            datetime.strptime(value, "%H:%M")
        except ValueError as exc:
            raise ValueError("expected a time as HH:MM (24h)") from exc
        return value

    @field_validator("source")
    @classmethod
    def _validate_source_coordinates(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parts = [part.strip() for part in value.split(",")]
        if len(parts) != 2:
            return value
        try:
            lat = float(parts[0])
            lon = float(parts[1])
        except ValueError:
            return value
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            raise ValueError(
                "coordinates must be within -90..90 latitude and -180..180 longitude"
            )
        return value


class Coordinates(ApiModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class DestinationRef(ApiModel):
    name: str
    coordinates: Coordinates


class Route(ApiModel):
    distance_km: float = Field(ge=0)
    duration_hours: float = Field(ge=0)


class Attraction(ApiModel):
    name: str
    category: str
    typical_hours: float = Field(ge=0)
    description: str = ""


class CostBreakdown(ApiModel):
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
    people: int = Field(ge=1)
    trip_days: int = Field(ge=1)
    nights: int = Field(ge=0)
    details: dict[str, float] = Field(default_factory=dict)


class TripSummary(ApiModel):
    destination: DestinationRef
    source_label: str
    route: Route
    attractions: list[Attraction]
    suggested_days: int = Field(ge=1)
    start_time: str
    arrival_time: str
    return_time: str
    people: int = Field(ge=1)
    costs: CostBreakdown
    budget: float | None = None
    within_budget: bool | None = None
    least_possible_budget: float


class GenerationInfo(ApiModel):
    provider: Literal["ollama", "llamacpp", "mock"]
    model_used: str
    fallback: bool


class PlanResponse(ApiModel):
    trip: TripSummary
    itinerary: str
    generation: GenerationInfo
    warnings: list[str] = Field(default_factory=list)
    generated_at: datetime


class TripSummaryResponse(ApiModel):
    trip: TripSummary
    warnings: list[str] = Field(default_factory=list)
    generated_at: datetime


class HealthResponse(ApiModel):
    status: Literal["ok"] = "ok"
    version: str


class ValidationDetail(ApiModel):
    field: str
    message: str


class ErrorDetail(ApiModel):
    code: Literal[
        "validation_error", "planning_failed", "not_found", "export_failed"
    ]
    message: str
    details: list[ValidationDetail] = Field(default_factory=list)


class ErrorResponse(ApiModel):
    error: ErrorDetail
