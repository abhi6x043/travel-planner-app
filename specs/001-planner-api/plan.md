# Implementation Plan: Travel Planner HTTP API

**Branch**: `001-planner-api` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit.plan` command; its definition describes the execution workflow.

## Summary

Expose the existing travel planner as a small, synchronous HTTP service so callers can
submit a trip request and receive either a complete generated plan or just the structured
trip facts. The service reuses the existing routing, enrichment, finance, timing, and
itinerary-generation logic through a shared orchestration module. Request validation and
OpenAPI documentation are provided by FastAPI/Pydantic, and interactive docs are served at
`/docs` for curl and browser testing. Provider fallbacks keep the service available when
live routing, Wikipedia, or the local LLM are unavailable, and fallback warnings are
returned in the response. No trip state is persisted.

## Technical Context

**Language/Version**: Python 3.10+ (existing project requirement)

**Primary Dependencies**: FastAPI (HTTP routing, validation, OpenAPI), Uvicorn (ASGI server);
`requests` remains the provider HTTP client. `httpx` is added as a test-only dependency for
`fastapi.testclient`.

**Storage**: None. The API is stateless and does not write itineraries to disk.

**Testing**: `unittest` (existing convention) with `fastapi.testclient.TestClient`; all API
tests force mock providers and require no network or LLM.

**Target Platform**: Linux, macOS, or Windows; local developer machine or single small server.

**Project Type**: Web service (backend) added to an existing single-project CLI/library.

**Performance Goals**: Validation and health responses complete in under 1 second; API
overhead (excluding external providers and LLM generation) is under 100 ms; a full plan
completes within the existing `TP_AI_TIMEOUT` (default 300 s).

**Constraints**: Offline-capable via mock providers; synchronous request/response; no
background jobs, streaming, authentication, or rate limiting in this feature; no persistence;
reuse `TP_*` environment configuration; no secrets committed.

**Scale/Scope**: Local and low-concurrency use (interactive testing and a future single-user
frontend); a handful of endpoints and no multi-tenant concerns.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Constraint | Assessment |
| --- | --- |
| I. Graceful Degradation (NON-NEGOTIABLE) | PASS. The API calls the existing services that fall back to mock routing, mock attractions, and the template itinerary. Requests only fail for invalid input; provider failures still return a usable plan with the fallback reason surfaced in the response. |
| II. Modular Provider Architecture | PASS. Planning orchestration is extracted into a shared module and depends on `LocationService`, `DestinationEnricher`, `FinanceCalculator`, and `AIPlanner`, not on concrete providers. No provider logic is duplicated. |
| III. Spec-Driven Development | PASS. Spec and plan live under `specs/001-planner-api/`; tasks and implementation follow. README will be updated with the new run instructions. |
| IV. Test-First Quality Gates (NON-NEGOTIABLE) | PASS. API contract tests are written before implementation, use `unittest`, force mock providers, and run hermetically. Full suite and `ruff` remain merge gates. |
| V. Deterministic, Transparent Cost Estimation | PASS. The API serializes the existing `CostBreakdown` values exactly; it performs no independent money math. |
| Stack: Python 3.10+, minimal dependencies | PASS WITH JUSTIFICATION. FastAPI/Uvicorn are new runtime dependencies required by the requested feature; see Complexity Tracking. Existing CLI dependencies are unchanged. |
| Configuration: `TP_*` env vars, invalid values fall back with a warning | PASS. The API loads the same `AppConfig`; request fields override per call exactly like CLI flags. |
| I/O discipline: stdout/stderr separation | PASS. API responses are HTTP bodies; diagnostics use the existing `logging` module on stderr. |
| Data privacy: no telemetry | PASS. Trip data is sent only to configured providers and returned to the caller; no analytics. |

Post-design re-check: PASS. The design keeps provider fallbacks, reuses shared models, and
adds no persistence or telemetry.

## Project Structure

### Documentation (this feature)

```text
specs/001-planner-api/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   └── openapi.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
main.py                          CLI entry point (unchanged behavior)
serve.py                         Uvicorn launcher for the HTTP service
travel_planner/
  api/
    __init__.py                  API package
    app.py                       create_app(), routes, middleware, exception handlers
    schemas.py                   Pydantic request/response models
    service.py                   PlanningService: config overrides, warning capture, plan/summary
  planner.py                     Shared orchestration extracted from main.py
    - build_context()
    - context_as_dict()
    - apply_overrides()
    - resolve_start_date_arg()
  config.py                      Existing env-based configuration
  models.py                      Existing dataclasses (unchanged)
  location_service.py            Existing mock/OSM routing (unchanged)
  finance_calculator.py          Existing cost estimation (unchanged)
  destination_enricher.py        Existing mock/Wikipedia attractions (unchanged)
  ai_planner.py                  Existing generator selection/fallback (adds used_fallback flag)
  utils.py                       Existing time/currency helpers
tests/
  test_core.py                   Existing unit tests (unchanged, imports still resolve)
  test_api.py                    New API contract/integration tests (mock providers)
```

**Structure Decision**: Single project. A new `travel_planner/api/` package isolates HTTP
concerns (schemas, routes, error handling) from planning logic. The CLI keeps working by
importing the extracted functions from `travel_planner/planner.py`; existing `main.build_context`
imports continue to resolve. No frontend directory is added in this feature.

## API Design

### Endpoints

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| `GET` | `/health` | Readiness check; no external calls | `200` `HealthResponse` |
| `POST` | `/api/v1/plans` | Build a complete plan including itinerary | `200` `PlanResponse` |
| `POST` | `/api/v1/trip-summary` | Build structured trip facts without itinerary generation | `200` `TripSummaryResponse` |
| `GET` | `/docs`, `/redoc`, `/openapi.json` | Framework-provided interactive and machine-readable docs | `200` |

### Request fields

All fields except `destination` are optional and mirror CLI options. Omitted fields use
`AppConfig` defaults.

| Field | Type | Validation | Maps to |
| --- | --- | --- | --- |
| `destination` | string | required, trimmed, 1–200 chars | positional destination |
| `days` | integer | ≥ 1 | `--days` |
| `start` | string | `HH:MM` 24h | `--start` |
| `date` | string | `YYYY-MM-DD`; today/past/invalid falls back to tomorrow with a warning | `--date` |
| `people` | integer | ≥ 1 | `--people` |
| `budget` | number | ≥ 0 | `--budget` |
| `source` | string | 1–200 chars; place name or `lat,lon` | `--set-source` |
| `location_provider` | enum | `osm`, `mock` | `--location-provider` |
| `enrichment_provider` | enum | `wikipedia`, `mock` | `--enrichment-provider` |
| `ai_provider` | enum | `ollama`, `llamacpp`, `mock` | `--ai-provider` |
| `model` | string | 1–200 chars | `--model` |

### Response shape

`PlanResponse` embeds the existing CLI structured output as `trip`, then adds generation
metadata and warnings:

```json
{
  "trip": { "...same fields as `python3 main.py <dest> --json`..." },
  "itinerary": "...markdown text...",
  "generation": {"provider": "ollama", "model_used": "gemma4:e2b", "fallback": false},
  "warnings": ["live provider failed (...); using mock estimate"],
  "generated_at": "2026-12-13T10:15:00+00:00"
}
```

`TripSummaryResponse` returns `trip`, `warnings`, and `generated_at` only.

### Error contract

All errors use one envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [{"field": "days", "message": "must be at least 1"}]
  }
}
```

| Status | Code | When |
| --- | --- | --- |
| `422` | `validation_error` | Missing/blank destination or invalid optional fields |
| `500` | `planning_failed` | Unexpected planning failure; no traceback leaked |
| `404` | `not_found` | Unknown path |

### Warning capture

The service attaches a thread-scoped `logging.Handler` to the `travel_planner` logger while a
request is planned. Warnings emitted on the request's worker thread (provider geocoding,
routing, enrichment, or LLM fallback, plus date fallback) are collected and returned in
`warnings`; the handler is always removed in a `finally` block so concurrent requests stay
isolated.

### Concurrency and long requests

Routes are synchronous `def` handlers, so FastAPI runs them in its worker threadpool without
blocking the event loop. Each request builds its own context and attaches its own warning
handler, so no trip state is shared. LLM and provider calls remain bounded by the existing
`TP_AI_TIMEOUT` and `TP_REQUEST_TIMEOUT` settings.

### Configuration

No new required settings. Existing `TP_*` variables and defaults are reused. An optional
`TP_API_CORS_ORIGINS` (comma-separated; default empty = disabled) enables cross-origin access
for a future separately served frontend; the planned same-origin UI needs no CORS.

### Logging

Structured request logs record request outcome, duration, requested providers, model used,
and fallback count. Raw request bodies and full trip details are not logged.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified.

| Violation | Why Needed | Simpler Alternative Rejected Because |
| --- | --- | --- |
| Added FastAPI and Uvicorn runtime dependencies | The requested feature is an HTTP backend with request validation and interactive docs; these are the requested framework's minimal runtime pieces. | A stdlib `http.server` handler would avoid dependencies but requires hand-written routing, validation, error envelopes, and OpenAPI/Swagger generation that FastAPI provides and the spec requires. |
| Synchronous long-running planning request | The existing planner and LLM client are blocking; a synchronous route is the smallest change that satisfies the request/response requirement. | An async job queue or streaming design would add state, polling, and lifecycle concerns that the spec defers. |
