# Feature Specification: Travel Planner HTTP API

**Feature Branch**: `001-planner-api`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "create a fastapi backend for the program. so that we can post requests to it and get results. so that it can be later used to send requests from a frontend UI in the future. for now we can test with curl or default swagger ui."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a Trip and Receive a Complete Plan (Priority: P1)

A traveller or integrator submits a destination and optional trip preferences to the service and receives a complete plan: the generated day-by-day itinerary together with the route, timing, attractions, and cost summary. The caller can use the returned content directly or display it in a future user interface.

**Why this priority**: This is the core purpose of the feature. Without a request/response path that produces a full plan, the backend delivers no value to a future frontend or to curl-based testing.

**Independent Test**: Send a request containing only a destination to the service and confirm the response contains a generated itinerary plus route, timing, attraction, and cost details, with a success status.

**Acceptance Scenarios**:

1. **Given** a runnable planning service, **When** a caller submits a valid destination with no optional preferences, **Then** the service returns a complete plan containing the itinerary text and a summary of route, timing, attractions, people, costs, and budget status.
2. **Given** a caller supplies trip preferences, **When** the request is submitted, **Then** the returned plan reflects those preferences (trip length, departure time, start date, travellers, budget, origin, and provider choices) consistently with the existing command-line behavior.
3. **Given** a caller supplies a budget, **When** the estimated cost exceeds it, **Then** the response still contains a plan and clearly reports that the budget is not achievable, the least possible cost, and the shortfall.
4. **Given** a valid request, **When** the live itinerary generator is unavailable, **Then** the service still returns a successful plan using the deterministic fallback and indicates which generation source was used.

---

### User Story 2 - Retrieve Structured Trip Data Without Generating an Itinerary (Priority: P2)

An integrator requests the structured trip facts (destination, source, distance, driving time, attractions, suggested stay, timing, cost breakdown, and budget evaluation) without waiting for an itinerary to be generated. This supports dashboards, previews, and other tools that only need the numbers.

**Why this priority**: The existing planner already produces structured trip data as a separate output. Exposing it independently gives a fast, deterministic integration path and avoids coupling every consumer to LLM generation.

**Independent Test**: Send a request for structured trip data for a valid destination and confirm the response returns all structured fields without an itinerary and without requiring an itinerary generator.

**Acceptance Scenarios**:

1. **Given** a valid destination, **When** a caller requests structured trip data, **Then** the response contains destination, source label, route distance and duration, attractions, suggested days, departure/arrival/return timing, travellers, and the full cost breakdown.
2. **Given** a budget is supplied, **When** structured data is requested, **Then** the response reports whether the estimate is within budget, the total estimate, and the least possible budget.
3. **Given** structured data is requested, **When** the trip is a one-day trip, **Then** the cost breakdown reports no hotel cost and zero nights.

---

### User Story 3 - Discover, Monitor, and Exercise the Service (Priority: P3)

A developer or operator confirms the service is running, discovers the available operations and their inputs, and tries requests directly from built-in interactive documentation without writing code. This enables curl-based and browser-based testing before a frontend exists.

**Why this priority**: Discoverability and health visibility make the backend usable and testable during development, but they are secondary to the core planning capability.

**Independent Test**: Open the interactive documentation in a browser, confirm every operation is listed with its inputs and example responses, and use it to submit a successful request. Separately query the health check and confirm a successful response.

**Acceptance Scenarios**:

1. **Given** the service is running, **When** a developer opens the interactive documentation, **Then** all planning operations appear with their request fields, response shapes, and error responses.
2. **Given** the service is running, **When** an operator checks service health, **Then** the service reports it is ready to accept requests.
3. **Given** the interactive documentation, **When** a developer submits a valid request from it, **Then** the plan is returned and displayed without additional tooling.

---

### Edge Cases

- **Missing or blank destination**: The service rejects the request with a clear validation message and does not start planning.
- **Invalid optional values**: Non-positive days or travellers, negative budget, malformed departure time, malformed start date, or an unknown provider are rejected with a message naming the offending field.
- **Start date today, in the past, or malformed**: The service falls back to tomorrow and reports the applied date, matching existing command-line behavior.
- **Budget too low for any feasible trip**: The service returns a plan rather than an error and explains the shortfall and the least possible cost.
- **Live providers or itinerary generator unavailable**: The service degrades to mock data or the template itinerary, still succeeds, and reports the fallback and its reason.
- **Ambiguous or overly broad place names** (for example a region or country rather than a city): The service attempts normal resolution; if the live destination provider cannot resolve it, the service falls back to mock data and reports the fallback reason in `warnings` so the plan is never silently misleading.
- **Malformed request body or unknown fields**: The service returns a structured validation error and does not crash.
- **Long-running itinerary generation**: The service honours the configured generation timeout and returns a clear error if generation cannot finish, without leaving the process unhealthy.
- **Multiple simultaneous requests**: Each request is handled independently; one request's data must never appear in another response.
- **Existing saved itineraries**: Requests do not overwrite or delete itineraries previously saved by the command-line tool.
- **Invalid origin input**: Out-of-range `lat,lon` coordinates are rejected with a clear message; an unresolvable source place name falls back to the configured origin with a warning.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST accept a planning request containing at least a destination.
- **FR-002**: The planning request MUST optionally accept trip length, departure time, start date, number of travellers, budget, origin, location provider, enrichment provider, itinerary provider, and model name.
- **FR-003**: The service MUST validate all request fields and return a structured validation error naming each invalid field before any planning work begins.
- **FR-004**: The service MUST produce a complete plan by reusing the existing planning behavior rather than duplicating route, attraction, cost, or timing logic.
- **FR-005**: The complete plan response MUST include the generated itinerary text, the destination and source, route distance and driving time, attractions, suggested days, departure/arrival/return timing, travellers, the cost breakdown, and the budget evaluation.
- **FR-006**: The service MUST expose a structured trip-data operation that returns the same trip facts and cost breakdown without generating an itinerary and without requiring an itinerary provider.
- **FR-007**: Every successful planning response MUST identify the itinerary source actually used and include any fallback warnings produced during planning.
- **FR-008**: The service MUST preserve graceful degradation: if a live provider or itinerary generator fails, the request MUST still succeed with mock data or the template itinerary and MUST report the reason.
- **FR-009**: The budget evaluation MUST state whether the estimate is within budget, the total estimate, the least possible cost, and the shortfall when the budget is exceeded.
- **FR-010**: The service MUST provide a health-check operation that reports readiness without invoking external providers or itinerary generation.
- **FR-011**: The service MUST provide built-in interactive documentation describing every operation, its input fields, and its success and error responses.
- **FR-012**: The service MUST return a consistent error response containing a machine-readable status and a human-readable message for invalid input, unresolvable places, and planning failures.
- **FR-013**: The service MUST reuse the existing environment-based configuration defaults and honour the same provider and timeout settings.
- **FR-014**: The service MUST NOT persist request data or overwrite existing saved itineraries as part of satisfying this feature; results are returned in the response.
- **FR-015**: The service MUST be stateless with respect to trip data: concurrent requests MUST be isolated and MUST NOT share in-progress trip state.
- **FR-016**: Diagnostic logging MUST record request outcomes and provider fallbacks without logging secrets or full request bodies that may contain personal trip details.

### Key Entities *(include if feature involves data)*

- **Plan Request**: The caller's trip inputs — destination, optional origin, trip length, departure time, start date, travellers, budget, and provider selections.
- **Plan Result**: The complete response for a planning request, containing the itinerary text, an itinerary source label, fallback warnings, and the structured trip summary.
- **Trip Summary**: The structured facts for a trip — destination, source, route distance and duration, attractions, suggested days, departure/arrival/return timing, travellers, and cost breakdown.
- **Cost Breakdown**: The auditable money figures — distance, fuel, food, hotel, subtotal, rounded components, contingency buffer, total estimate, nights, trip days, and per-person details.
- **Budget Evaluation**: The comparison of the total estimate with the requested budget, including within-budget status, least possible cost, and shortfall.
- **Provider Configuration**: The selected location, enrichment, and itinerary sources plus model name, with the effective values and any fallback warnings.
- **Service Health**: The readiness signal that the service can accept requests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A caller can obtain a complete plan for a valid destination with a single request, and the response contains itinerary text plus every structured trip fact listed in FR-005.
- **SC-002**: 100% of requests with invalid fields are rejected with a message that identifies the offending field, and no invalid request starts planning work.
- **SC-003**: Structured trip data is returned without invoking itinerary generation, and the returned figures agree exactly with the command-line structured output for the same inputs.
- **SC-004**: When a live provider or itinerary generator is unavailable, 100% of otherwise valid planning requests still return a usable plan with the fallback source and reason reported.
- **SC-005**: A caller can discover and submit a successful request using only the built-in interactive documentation, with no additional client tooling.
- **SC-006**: The health check reports readiness without contacting external providers and completes in under 1 second.
- **SC-007**: Concurrent requests for different destinations return only their own trip data, with no cross-request contamination.
- **SC-008**: A budget above the estimate is reported as within budget with the spare amount, and a budget below the estimate is reported as not achievable with the shortfall, in 100% of cases.
- **SC-009**: The service remains available after any single failed or invalid request; failures do not require a restart.

## Assumptions

- The service is a new HTTP entry point layered over the existing command-line planner; the command-line behavior, configuration defaults, outputs, and tests remain unchanged.
- The requested interactive documentation and direct request testing (curl or browser) are the primary interfaces for this feature; no frontend is built as part of it.
- Synchronous request/response is sufficient for this feature. Background jobs, progress streaming, and result listing are deferred to future work.
- Trip data is not retained between requests; itinerary persistence stays a command-line concern, and a future frontend will rely on response data.
- The service reuses the existing environment variable configuration (`TP_*`) and documented defaults; no new required configuration is introduced.
- The live providers and local itinerary generator may be slow or unavailable; the existing timeout settings and fallback behavior are the source of truth for availability.
- Validation limits mirror the command-line rules: positive trip length and travellers, non-negative budget, `HH:MM` departure time, and a start date that resolves to tomorrow when not in the future.
- Provider selections are limited to the values already supported by the planner (mock or live location and enrichment sources; mock, Ollama, or llama.cpp itinerary sources).
- The backend framework and serving mechanism are implementation decisions recorded in the technical plan; this specification defines only the externally observable behavior.
