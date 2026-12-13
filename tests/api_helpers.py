from __future__ import annotations

from fastapi.testclient import TestClient

from travel_planner.api.app import create_app
from travel_planner.config import AppConfig


def mock_config(**overrides: object) -> AppConfig:
    values: dict[str, object] = {
        "location_provider": "mock",
        "enrichment_provider": "mock",
        "ai_provider": "mock",
    }
    values.update(overrides)
    return AppConfig(**values)


def build_client(config: AppConfig | None = None) -> TestClient:
    return TestClient(create_app(config or mock_config()))
