---

description: "Task list for the Travel Planner HTTP API feature"
---

# Tasks: Travel Planner HTTP API

**Input**: Design documents from `specs/001-planner-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: Included because the project constitution mandates test-first development.
Tests are hermetic (`unittest`), force mock providers, and require no network or LLM.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested
independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project at the repository root: `travel_planner/`, `tests/`, `serve.py`
- HTTP code lives in `travel_planner/api/`
- Shared planning orchestration lives in `travel_planner/planner.py`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the requested framework dependencies and create the API package.

- [X] T001 Add `fastapi`, `uvicorn[standard]`, and test-client `httpx` to `requirements.txt`
- [X] T002 [P] Create the API package marker `travel_planner/api/__init__.py`

**Checkpoint**: Dependencies and package location are ready for foundational work.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared orchestration, schemas, service, and app infrastructure required by every
user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 [P] Extract `build_context`, `context_as_dict`, `apply_overrides`, and `resolve_start_date_arg` into `travel_planner/planner.py`; update `main.py` to import/re-export them without changing CLI behavior
- [X] T004 [P] Add a `used_fallback` boolean to `AIPlanner` in `travel_planner/ai_planner.py` (false initially, true when the generator raises and the template is used)
- [X] T005 [P] Add optional `TP_API_CORS_ORIGINS` parsing and an `api_cors_origins` field to `AppConfig` in `travel_planner/config.py` (empty list default, comma-separated values)
- [X] T006 [P] Write failing service tests in `tests/test_api_service.py` covering `PlanningService.build_summary`, request overrides, and warning capture, using mock providers
- [X] T007 [P] Implement `PlanRequest` and response schemas in `travel_planner/api/schemas.py` with `extra="forbid"` and validators honoring `data-model.md` `PlanRequest.destination` (required/trimmed/1–200), `PlanRequest.days` (≥1), `PlanRequest.start` (`HH:MM`), `PlanRequest.date` (fallback semantics), `PlanRequest.people` (≥1), `PlanRequest.budget` (finite ≥0), `PlanRequest.source` (1–200), `PlanRequest.location_provider`/`PlanRequest.enrichment_provider`/`PlanRequest.ai_provider` enums, and `PlanRequest.model` (1–200); add `TripSummary`, `DestinationRef` (`Coordinates.lat`/`Coordinates.lon` bounds), `Route`, `Attraction`, `CostBreakdown` (including `CostBreakdown.nights` ≥0), `GenerationInfo`, `PlanResponse`, `TripSummaryResponse`, `HealthResponse`, `ErrorResponse`, `ErrorDetail`, and `ValidationDetail` per `data-model.md`
- [X] T008 Implement warning capture and `PlanningService.build_summary` in `travel_planner/api/service.py`, mapping `PlanRequest` overrides onto `AppConfig` and returning `data-model.md` `TripSummary` plus captured warnings; serialize via `context_as_dict` so `data-model.md` `TripSummary.costs` and `CostBreakdown` fields (including `CostBreakdown.nights`) match the CLI, and reuse `parse_coordinates` for `data-model.md` `Coordinates.lat`/`Coordinates.lon`
- [X] T009 Implement `create_app()` in `travel_planner/api/app.py` with normalized exception handlers for `data-model.md` `ErrorResponse`, `ErrorDetail.code` (`validation_error`, `planning_failed`, `not_found`), and `ValidationDetail.field`/`ValidationDetail.message`; add optional CORS from `AppConfig.api_cors_origins`, request-outcome logging, and FastAPI title/version/description metadata
- [X] T010 Create `tests/api_helpers.py` with a helper that patches `TP_LOCATION_PROVIDER=mock`, `TP_ENRICHMENT_PROVIDER=mock`, and `TP_AI_PROVIDER=mock` and returns a `TestClient` for a fresh app

**Checkpoint**: Foundation ready — all user stories can now be implemented and tested.

---

## Phase 3: User Story 1 - Submit a Trip and Receive a Complete Plan (Priority: P1) 🎯 MVP

**Goal**: A caller posts trip preferences and receives a complete generated plan with itinerary
and structured trip summary.

**Independent Test**: `POST /api/v1/plans` with `{"destination": "Coorg"}` returns `200` with
`trip`, `itinerary`, `generation`, and `warnings`; invalid input returns `422` with the error
envelope; a failing live generator returns a template itinerary with `generation.fallback=true`.

### Tests for User Story 1 (write first, confirm they fail) ⚠️

- [X] T011 [P] [US1] Write failing API tests in `tests/test_api_plans.py` for minimal plan, full preferences, budget shortfall, generator fallback metadata, blank/invalid fields, and unknown fields

### Implementation for User Story 1

- [X] T012 [US1] Implement `PlanningService.build_plan` in `travel_planner/api/service.py` to generate the itinerary, apply provider/model overrides, and populate `data-model.md` `GenerationInfo.provider`, `GenerationInfo.model_used`, `GenerationInfo.fallback`, and `PlanResponse.itinerary`/`PlanResponse.warnings`/`PlanResponse.generated_at`
- [X] T013 [US1] Add `POST /api/v1/plans` route in `travel_planner/api/app.py` returning `data-model.md` `PlanResponse` from `PlanningService.build_plan`

**Checkpoint**: User Story 1 is fully functional and testable via curl, Swagger UI, or tests.

---

## Phase 4: User Story 2 - Retrieve Structured Trip Data Without Generating an Itinerary (Priority: P2)

**Goal**: A caller retrieves the structured trip facts quickly and without invoking an LLM.

**Independent Test**: `POST /api/v1/trip-summary` returns `200` with `trip`, `warnings`, and
`generated_at`, no `itinerary`, and the itinerary generator is never called.

### Tests for User Story 2 (write first, confirm they fail) ⚠️

- [X] T014 [P] [US2] Write failing API tests in `tests/test_api_summary.py` for summary-only output, no itinerary field, no LLM invocation, budget evaluation, and a one-day trip with no hotel cost

### Implementation for User Story 2

- [X] T015 [US2] Add `POST /api/v1/trip-summary` route in `travel_planner/api/app.py` returning `data-model.md` `TripSummaryResponse` from `PlanningService.build_summary` without constructing `AIPlanner`

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Discover, Monitor, and Exercise the Service (Priority: P3)

**Goal**: Developers can check readiness, discover operations in interactive docs, and run the
service locally.

**Independent Test**: `GET /health` returns `{"status": "ok", "version": "..."}` without
provider calls; `/openapi.json` lists the planning operations; `/docs` loads; `python3 serve.py`
starts the service.

### Tests for User Story 3 (write first, confirm they fail) ⚠️

- [X] T016 [P] [US3] Write failing API tests in `tests/test_api_health.py` for health readiness, OpenAPI operation discovery, and the docs endpoint

### Implementation for User Story 3

- [X] T017 [US3] Add `GET /health` route and OpenAPI tags/metadata in `travel_planner/api/app.py`, returning `data-model.md` `HealthResponse.status` (`ok`) and `HealthResponse.version`
- [X] T018 [US3] Create `serve.py` at the repository root to run `travel_planner.api.app:app` with Uvicorn on `127.0.0.1:8000`

**Checkpoint**: All three user stories work independently and are discoverable.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, configuration coverage, and end-to-end validation.

- [X] T019 [P] Update `README.md` with API run instructions, endpoints, curl/Swagger examples, optional `TP_API_CORS_ORIGINS`, and the no-persistence note
- [X] T020 [P] Add a config test for valid and invalid `TP_API_CORS_ORIGINS` values in `tests/test_core.py`
- [X] T021 Run `python3 -m unittest discover -s tests -v` and `ruff check .`; fix all failures
- [X] T022 Validate the `quickstart.md` scenarios against a running service (health, plan, summary, budget shortfall, validation, offline mock mode) and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts immediately; T001 adds dependencies needed by schema and app work.
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories.
  - T006 depends on T003 and T004.
  - T008 depends on T003, T004, T006, and T007.
  - T009 depends on T005, T007, and T008.
  - T010 depends on T009.
- **User Stories (Phases 3–5)**: Start after Phase 2.
  - US1 route work (T012, T013) is strictly ordered.
  - US2 and US3 test tasks can be written in parallel with US1 tests because they use different test files, but route tasks share `travel_planner/api/app.py` and should be sequenced to avoid conflicts.
- **Polish (Phase 6)**: Depends on all desired user stories; T021 and T022 require complete code.

### User Story Dependencies

- **US1 (P1)**: No dependency on other stories; requires Phase 2 only.
- **US2 (P2)**: No dependency on US1; uses the shared summary service from Phase 2. Route edits to `app.py` should follow T013.
- **US3 (P3)**: No dependency on US1/US2; route edits to `app.py` should follow T013/T015.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Service logic precedes route wiring.
- Route task completes the story for independent testing.

### Parallel Opportunities

- **Setup**: T001 and T002 can run in parallel.
- **Foundational**: T003, T004, T005, T006, and T007 touch different files and can run in parallel after their prerequisites. T008 then T009 then T010 are sequential.
- **Tests**: T011, T014, and T016 use separate files and can be written in parallel after T010.
- **Polish**: T019 (`README.md`) and T020 (`tests/test_core.py`) can run in parallel after user stories complete.

---

## Parallel Example: Foundational Phase

```bash
# After T001, launch independent foundational work in parallel:
Task: "Extract shared orchestration into travel_planner/planner.py and update main.py"
Task: "Add used_fallback to AIPlanner in travel_planner/ai_planner.py"
Task: "Add TP_API_CORS_ORIGINS support in travel_planner/config.py"
Task: "Write failing service tests in tests/test_api_service.py"
Task: "Implement Pydantic schemas in travel_planner/api/schemas.py"
```

## Parallel Example: User Story Tests

```bash
# After T010, launch the story test suites in parallel (separate files):
Task: "Write failing API tests in tests/test_api_plans.py"
Task: "Write failing API tests in tests/test_api_summary.py"
Task: "Write failing API tests in tests/test_api_health.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1 (T011 → T012 → T013).
4. **STOP and VALIDATE**: Run `tests/test_api_plans.py` and exercise `POST /api/v1/plans` via
   curl or Swagger UI. This is the MVP: a complete plan over HTTP.

### Incremental Delivery

1. Setup + Foundational → service skeleton and shared summary logic.
2. US1 → complete plan endpoint (MVP).
3. US2 → fast summary endpoint without LLM.
4. US3 → health, docs, and one-command local startup.
5. Polish → README, config coverage, full suite, quickstart validation.

### Parallel Team Strategy

With multiple developers after Phase 2:

- Developer A: US1 (build_plan + `/api/v1/plans`).
- Developer B: US2 tests, then `/api/v1/trip-summary` (coordinate `app.py` edits with Developer A).
- Developer C: US3 tests, health/docs metadata, and `serve.py`.
- Tests can be authored in parallel because each story has its own test file.

---

## Notes

- `[P]` means different files and no dependency on incomplete tasks.
- The API is stateless; no task writes itineraries to `itinerary/`.
- Tests must force mock providers and must not hit the network or an LLM.
- Keep response figures identical to `context_as_dict()`; do not recompute costs in the API.
- Do not leak tracebacks; all errors use the `ErrorResponse` envelope.
- Update `README.md` in the same change as the API behavior.
