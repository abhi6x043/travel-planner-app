from __future__ import annotations

import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone

from travel_planner.ai_planner import AIPlanner
from travel_planner.api.schemas import (
    GenerationInfo,
    PlanRequest,
    PlanResponse,
    TripSummary,
    TripSummaryResponse,
)
from travel_planner.config import AppConfig
from travel_planner.planner import (
    build_context,
    context_as_dict,
    resolve_start_date_arg,
)

_LOGGER_NAME = "travel_planner"


class _WarningCollector(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self._thread_id = threading.get_ident()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        if record.thread != self._thread_id:
            return
        try:
            message = record.getMessage()
        except (ValueError, TypeError):
            message = str(record.msg)
        self.messages.append(message)


@contextmanager
def capture_warnings() -> Iterator[list[str]]:
    logger = logging.getLogger(_LOGGER_NAME)
    collector = _WarningCollector()
    logger.addHandler(collector)
    try:
        yield collector.messages
    finally:
        logger.removeHandler(collector)


def _now() -> datetime:
    return datetime.now(timezone.utc)  # noqa: UP017


def _provider_label(value: str) -> str:
    provider = value.lower()
    if provider in ("llamacpp", "llama.cpp", "llama_cpp"):
        return "llamacpp"
    if provider == "ollama":
        return "ollama"
    return "mock"


def _config_with_overrides(base: AppConfig, request: PlanRequest) -> AppConfig:
    updates: dict[str, object] = {}
    if request.people is not None:
        updates["people"] = request.people
    if request.start is not None:
        updates["default_start_time"] = request.start
    if request.location_provider is not None:
        updates["location_provider"] = request.location_provider
    if request.enrichment_provider is not None:
        updates["enrichment_provider"] = request.enrichment_provider
    if request.ai_provider is not None:
        updates["ai_provider"] = request.ai_provider
    if request.model is not None:
        updates["ollama_model"] = request.model
    return replace(base, **updates) if updates else base


class PlanningService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        logger = logging.getLogger(_LOGGER_NAME)
        if logger.getEffectiveLevel() > logging.WARNING:
            logger.setLevel(logging.WARNING)

    def _prepare(self, request: PlanRequest):
        config = _config_with_overrides(self.config, request)
        start_date = resolve_start_date_arg(request.date)
        context = build_context(
            config,
            request.destination,
            request.days,
            request.budget,
            request.source,
            start_date,
        )
        return config, context

    def build_summary(self, request: PlanRequest) -> TripSummaryResponse:
        with capture_warnings() as warnings:
            _, context = self._prepare(request)
            trip = TripSummary.model_validate(context_as_dict(context))
            return TripSummaryResponse(
                trip=trip,
                warnings=list(warnings),
                generated_at=_now(),
            )

    def build_plan(self, request: PlanRequest) -> PlanResponse:
        with capture_warnings() as warnings:
            config, context = self._prepare(request)
            trip = TripSummary.model_validate(context_as_dict(context))
            planner = AIPlanner(config)
            itinerary = planner.plan(context)
            return PlanResponse(
                trip=trip,
                itinerary=itinerary,
                generation=GenerationInfo(
                    provider=_provider_label(config.ai_provider),
                    model_used=planner.model_used,
                    fallback=planner.used_fallback,
                ),
                warnings=list(warnings),
                generated_at=_now(),
            )
