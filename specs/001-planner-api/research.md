# Phase 0 Research: Travel Planner HTTP API

**Feature**: `001-planner-api` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

No `NEEDS CLARIFICATION` markers remain in the technical context. The decisions below record
the chosen approach, rationale, and rejected alternatives.

## 1. HTTP framework and server

- **Decision**: Use FastAPI with Pydantic v2 models, served by Uvicorn.
- **Rationale**: The feature explicitly requests FastAPI and default Swagger UI. FastAPI
  provides request validation, typed schemas, automatic OpenAPI generation, interactive docs
  at `/docs`, and a test client. It fits the existing Python 3.10+ stack.
- **Alternatives considered**:
  - Flask: mature, but validation and OpenAPI docs need extra libraries.
  - Litestar: capable, but less familiar to the project and adds an equivalent dependency.
  - stdlib `http.server`: no dependencies, but would require hand-written routing,
    validation, error envelopes, and Swagger output (large, error-prone surface).

## 2. Reusing existing planning logic

- **Decision**: Extract `build_context`, `context_as_dict`, `apply_overrides`, and
  `resolve_start_date_arg` from `main.py` into `travel_planner/planner.py`. Both the CLI and
  the API call the shared module.
- **Rationale**: Keeps one source of truth for routing, enrichment, day suggestion, finance,
  and timing. Avoids importing the CLI entry module from the API and avoids duplicated logic
  that could drift from CLI behavior. `main.py` re-imports the functions so existing
  `from main import build_context` tests keep working.
- **Alternatives considered**:
  - Import directly from `main`: quick, but couples HTTP code to the CLI module and its
    logging/setup concerns.
  - Duplicate orchestration in the API: rejected because it would violate the modular
    principle and risk divergent cost/timing behavior.

## 3. Request validation and date semantics

- **Decision**: Validate with Pydantic models. Enforce required non-blank destination, positive
  `days`/`people`, non-negative `budget`, and `HH:MM` time with field validators. Keep `date`
  as a string and pass it through `resolve_start_date_arg` so today, past, and malformed dates
  fall back to tomorrow with a warning, matching the CLI.
- **Rationale**: The spec requires clear field-level validation and the same start-date
  fallback behavior as the command line. Keeping `date` as a string preserves fallback rather
  than rejecting malformed dates at the schema layer.
- **Alternatives considered**:
  - Typed `datetime.date`: would reject malformed dates with 422 instead of the specified
    fallback.
  - argparse-based validation: not suitable for HTTP input.

## 4. Error contract

- **Decision**: Add exception handlers that normalize validation errors to
  `422 {"error": {"code": "validation_error", "message": ..., "details": [...]}}`, unexpected
  failures to `500 {"error": {"code": "planning_failed", ...}}`, and unknown paths to a
  consistent `404` envelope. Do not leak tracebacks in responses.
- **Rationale**: The spec requires a consistent machine-readable status plus a human-readable
  message for every error. Normalizing FastAPI's default `detail` shape gives clients one
  contract.
- **Alternatives considered**:
  - Return FastAPI defaults: valid but not the single envelope the spec asks for.
  - Include stack traces: leaks internal detail and is unsafe.

## 5. Warning and fallback reporting

- **Decision**: Capture `WARNING` records emitted under the `travel_planner` logger during a
  request using a thread-scoped logging handler, and return the messages in `warnings`. Add a
  `used_fallback` flag to `AIPlanner` (set when the generator raises and the template is used)
  and expose it as `generation.fallback`.
- **Rationale**: Existing providers already log fallback reasons at `WARNING`; reusing those
  messages avoids changing every provider signature. Thread scoping (filtering by
  `threading.get_ident()`) keeps concurrent requests isolated because sync routes run in
  distinct worker threads. The small `used_fallback` flag distinguishes an intentional mock
  run from a live-provider failure.
- **Alternatives considered**:
  - Change provider interfaces to return warning objects: more invasive and would ripple
    through the CLI and existing tests.
  - A process-global warning buffer: race-prone under concurrent requests.
  - Infer fallback only from `model_used == "template"`: cannot distinguish intentional
    `ai_provider=mock` from a live-provider failure.

## 6. Response composition

- **Decision**: Reuse `context_as_dict()` output as the `trip` object so the API and CLI `--json`
  output share a single shape. Add `itinerary`, `generation`, `warnings`, and `generated_at`
  only to the full-plan response. The trip-summary response returns `trip`, `warnings`, and
  `generated_at` with no itinerary or generator call.
- **Rationale**: Satisfies the spec's structured-output parity and avoids a second,
  hand-maintained projection of trip facts. Keeping summary free of generator calls makes it
  fast and usable without an LLM.
- **Alternatives considered**:
  - Return only the raw CLI dictionary for both: cannot carry itinerary metadata or warnings.
  - Separate bespoke schemas for every nested field: more maintenance and drift risk.
  - Add itinerary generation to the summary endpoint: defeats the purpose of a fast preview.

## 7. Concurrency model

- **Decision**: Use synchronous `def` route handlers executed in FastAPI's threadpool. Build a
  fresh `AppConfig`, context, and warning handler per request. No module-level mutable trip
  state.
- **Rationale**: The planner and its HTTP clients are blocking; synchronous handlers are the
  smallest correct change. FastAPI offloads them so the event loop is not blocked, and
  per-request state prevents cross-request contamination.
- **Alternatives considered**:
  - `async def` handlers calling blocking code: would block the event loop.
  - Async HTTP clients plus async LLM calls: a larger refactor of providers not needed for
    this feature.
  - Background job queue: adds storage, polling, and lifecycle complexity the spec defers.

## 8. Health check

- **Decision**: `GET /health` returns `{"status": "ok", "version": "0.1.0"}` without touching
  providers or the LLM.
- **Rationale**: The spec requires a fast readiness signal that is independent of external
  services. It should stay healthy even when live providers are down, because the planner
  degrades gracefully.
- **Alternatives considered**:
  - Deep health check contacting Ollama/OSM: slow and would report unhealthy when the fallback
    path is working, contradicting the graceful-degradation principle.

## 9. Persistence and filesystem behavior

- **Decision**: Do not write itinerary files or retain trip data in the API. Return everything
  in the response.
- **Rationale**: The spec scopes persistence out and requires that requests not overwrite
  existing CLI-saved itineraries. Statelessness also keeps concurrency simple.
- **Alternatives considered**:
  - Reuse `write_itinerary`: couples API requests to a shared `itinerary/` directory and risks
    overwrites.
  - Database or cache: out of scope for this feature.

## 10. Configuration and CORS

- **Decision**: Reuse `load_config()` and all `TP_*` variables. Add an optional
  `TP_API_CORS_ORIGINS` (comma-separated, empty by default) that enables CORS only when set.
- **Rationale**: The spec says no new required configuration. A future separately hosted
  frontend may need CORS, but the planned same-origin UI does not; default-deny keeps the
  local service safe.
- **Alternatives considered**:
  - Wide-open `*` CORS by default: unnecessary exposure.
  - No CORS support at all: would force a code change when a separate frontend origin is
    introduced.

## 11. Testing strategy and dependencies

- **Decision**: Add `tests/test_api.py` using `fastapi.testclient.TestClient` with
  `TP_LOCATION_PROVIDER=mock`, `TP_ENRICHMENT_PROVIDER=mock`, and `TP_AI_PROVIDER=mock`.
  Cover health, full plan, summary-only, validation failures, budget shortfall, provider
  fallback metadata, and request isolation. Add `httpx` as the test client dependency.
- **Rationale**: Keeps tests deterministic and network-free, matching the constitution's
  test-first gate and the existing `unittest` convention. Mock providers exercise real
  orchestration, finance, and response serialization.
- **Alternatives considered**:
  - `pytest`: existing project uses `unittest`; no need to add a runner.
  - Live provider tests: non-deterministic and violate the hermetic test rule.

## 12. Versioning and documentation

- **Decision**: Version the API under `/api/v1/`, keep `/health` unversioned, and rely on
  FastAPI's `/docs`, `/redoc`, and `/openapi.json`. Add a root `serve.py` launcher and README
  instructions.
- **Rationale**: Versioning gives a future frontend a stable base while allowing evolution;
  built-in docs satisfy the curl/Swagger testing requirement. The launcher makes local startup
  a single command.
- **Alternatives considered**:
  - Unversioned paths: harder to evolve without breaking clients.
  - Hand-maintained docs only: FastAPI already generates accurate OpenAPI from the schemas.
