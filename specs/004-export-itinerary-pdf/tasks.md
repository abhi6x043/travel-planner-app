---
description: "Task list for Export Prepared Itinerary as PDF"
---

# Tasks: Export Prepared Itinerary as PDF

**Input**: Design documents from `/specs/004-export-itinerary-pdf/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/export-contract.md, quickstart.md

**Tests**: Included because the project constitution requires test-first coverage for every behavior change. Write the test tasks first and confirm they fail before starting the implementation tasks in that phase.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `travel_planner/` and `tests/` at repository root
- Web UI assets: `travel_planner/web/` and `travel_planner/web/assets/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the PDF dependency, fonts, error code, and shared test fixture.

- [X] T001 Add `reportlab` to `requirements.txt` and install project dependencies (`pip install -r requirements.txt`)
- [X] T002 [P] Add Liberation Sans Regular/Bold/Italic/BoldItalic TTFs and `OFL.txt` under `travel_planner/api/fonts/`
- [X] T003 [P] Add `export_failed` to the `ErrorDetail.code` literal in `travel_planner/api/schemas.py`
- [X] T004 [P] Create a deterministic export test fixture builder in `tests/export_helpers.py` that returns a complete `PlanResponse` payload for reuse by endpoint and UI tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement the shared Markdown-to-PDF parser and PDF helpers required by every export story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 [P] Write failing unit tests in `tests/test_pdf_itinerary.py` for the safe Markdown subset parser, inline markup escaping, and `build_export_filename` (headings, lists, tables, blockquotes, code fences, inline bold/italic/strike/code/links, `<`/`>`/`&` escaping, filename sanitization)
- [X] T006 [P] Implement the safe Markdown subset parser and `inline_markup` escaping in `travel_planner/api/pdf_itinerary.py` so T005 passes
- [X] T007 [P] Implement Liberation Sans font registration, shared PDF styles/colors, and `build_export_filename` in `travel_planner/api/pdf.py` so T005 passes; cite `data-model.md` `Exported Document.filename`, `Exported Document.export_date`, `Formatting rules`, `Font Asset.files`, `Font Asset.location`, and `Font Asset.license`

**Checkpoint**: Parser, filename builder, and fonts are ready; user story implementation can begin.

---

## Phase 3: User Story 1 - Download Prepared Itinerary as PDF (Priority: P1) 🎯 MVP

**Goal**: A traveller with a prepared plan sees **Export PDF**, activates it, and receives a downloadable PDF containing every section shown on the plan view.

**Independent Test**: Submit a valid trip, wait for the plan view, activate **Export PDF**, and confirm a PDF downloads without navigating away and contains destination, summary, route/timing, budget, attractions, costs, warnings, and the full itinerary.

### Tests for User Story 1 ⚠️

- [X] T008 [P] [US1] Write failing endpoint tests in `tests/test_api_export.py` for `POST /api/v1/plans/pdf`: 200 `application/pdf`, `%PDF-`/`%%EOF` bytes, `Content-Disposition` filename with destination/date, 422 invalid body, 500 `export_failed` when the renderer raises, and no plan content in logs; cite `data-model.md` `Export Request`, `Exported Document.media_type`, `Exported Document.filename`, `Exported Document.export_date`, and the `Prepared Plan` fields
- [X] T009 [P] [US1] Write failing UI contract tests in `tests/test_web_ui.py` for `#export-plan` inside `#plan-view`, `.plan-actions`, `#export-status`, the `/api/v1/plans/pdf` fetch, blob download wiring, `state.currentPlan`, and absence of `innerHTML`/`insertAdjacentHTML`/`document.write`

### Implementation for User Story 1

- [X] T010 [US1] Implement `render_plan_pdf` in `travel_planner/api/pdf.py` with every `Exported Document.sections` entry from `data-model.md` (`Section content rules`), mapping all `Prepared Plan` fields: `Prepared Plan.trip.destination.name`, `Prepared Plan.trip.destination.coordinates`, `Prepared Plan.trip.source_label`, `Prepared Plan.trip.route.distance_km`, `Prepared Plan.trip.route.duration_hours`, `Prepared Plan.trip.attractions[]`, `Prepared Plan.trip.suggested_days`, `Prepared Plan.trip.start_time`, `Prepared Plan.trip.arrival_time`, `Prepared Plan.trip.return_time`, `Prepared Plan.trip.people`, `Prepared Plan.trip.costs`, `Prepared Plan.trip.budget`, `Prepared Plan.trip.within_budget`, `Prepared Plan.trip.least_possible_budget`, `Prepared Plan.itinerary`, `Prepared Plan.generation.provider`, `Prepared Plan.generation.model_used`, `Prepared Plan.generation.fallback`, `Prepared Plan.warnings[]`, and `Prepared Plan.generated_at`
- [X] T011 [US1] Implement `POST /api/v1/plans/pdf` in `travel_planner/api/app.py` accepting the `Export Request` body (`PlanResponse`), returning `Exported Document.media_type` with `Content-Disposition` using `Exported Document.filename` and `Exported Document.export_date`, and mapping renderer failures to `export_failed` without logging plan content
- [X] T012 [US1] Add the `.plan-actions` wrapper, `#export-plan` button with decorative download icon, and `#export-status` polite live region inside `#plan-view` in `travel_planner/web/index.html`
- [X] T013 [US1] Implement `state.currentPlan`, `state.exportController`, `state.exportRequestId`, `state.exportBusy`, `handleExport`, fetch/blob download, `Content-Disposition` filename parsing with local fallback, and reset clearing in `travel_planner/web/assets/app.js`; cite `data-model.md` `Export State.currentPlan`, `Export State.exportController`, `Export State.exportRequestId`, and `Export State.exportBusy`
- [X] T014 [US1] Add `.plan-actions`, export button, and status styles in `travel_planner/web/assets/styles.css`
- [X] T015 [US1] Run `python3 -m unittest tests.test_api_export tests.test_web_ui -v` against `tests/test_api_export.py` and `tests/test_web_ui.py` and fix failures until US1 works end-to-end

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Get a Readable, Self-Contained Document (Priority: P1)

**Goal**: The downloaded PDF is readable, well-laid-out, paginated without clipping, renders special characters correctly, and handles missing optional sections.

**Independent Test**: Export a multi-day trip with attractions, cost tables, warnings, and a long itinerary; inspect every page and confirm headings, tables, page breaks, and special characters are correct.

### Tests for User Story 2 ⚠️

- [X] T016 [P] [US2] Write failing tests in `tests/test_api_export.py` for a long itinerary producing more than one page, empty attractions/warnings/itinerary placeholders, special characters, and cost/attraction table content; write failing tests in `tests/test_web_ui.py` for `planNeedsPrintFallback`, `printPlan`, and `@media print` rules

### Implementation for User Story 2

- [X] T017 [US2] Enhance `render_plan_pdf` layout in `travel_planner/api/pdf.py`: Liberation Sans headings/body, Indian digit grouping, `LongTable`/`repeatRows`, `KeepTogether`, `keepWithNext`, `splitLongWords`, page numbers/footer, empty-section placeholders, and A4/18 mm margins; cite `data-model.md` `Exported Document.page_size`, `Exported Document.page_count`, `Exported Document.font`, `Exported Document.sections`, `Section content rules`, and `Formatting rules`
- [X] T018 [US2] Implement `planNeedsPrintFallback` and `printPlan` in `travel_planner/web/assets/app.js` and add `@media print` rules in `travel_planner/web/assets/styles.css` for complex scripts and print-friendly layout; cite `data-model.md` `Font Asset.coverage`
- [X] T019 [US2] Run `python3 -m unittest tests.test_api_export tests.test_web_ui -v` against `tests/test_api_export.py` and `tests/test_web_ui.py`, then inspect a long exported PDF against the quickstart pagination and special-character scenarios

**Checkpoint**: User Stories 1 and 2 work independently and together.

---

## Phase 5: User Story 3 - Export Reliably on Any Device or Ability (Priority: P2)

**Goal**: Export is keyboard reachable, announced, responsive, suppresses duplicate exports, recovers from failures, and clears stale work on reset.

**Independent Test**: Use the plan view at 375 px with keyboard/screen reader, click export repeatedly, simulate a failure, use Retry and Print instead, and start a new trip mid-export.

### Tests for User Story 3 ⚠️

- [X] T020 [P] [US3] Write failing tests in `tests/test_web_ui.py` for busy/disabled/`aria-busy` state, duplicate suppression, `#export-error` with Try again and Print instead, abort/stale response handling on reset/new trip, polite announcements, focus behavior, and responsive action styles

### Implementation for User Story 3

- [X] T021 [US3] Implement busy state, duplicate suppression, abort/stale-response handling, `planNeedsPrintFallback`/`printPlan` routing, error/retry/print-instead flow, polite announcements, focus behavior, and reset cleanup in `travel_planner/web/assets/app.js`; cite `data-model.md` `Export State.exportBusy`, `Export State.exportController`, `Export State.exportRequestId`, `Export State.currentPlan`, `UI state transitions`, and the `Invariants`
- [X] T022 [US3] Add the `#export-error` panel with Try again and Print instead actions and responsive/accessible action styles in `travel_planner/web/index.html` and `travel_planner/web/assets/styles.css`
- [X] T023 [US3] Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` and manually verify keyboard-only, screen-reader, 375 px, failure recovery, and mid-export reset behavior

**Checkpoint**: User Stories 1, 2, and 3 are functional and independently testable.

---

## Phase 6: User Story 4 - Export Without Leaking Trip Data (Priority: P2)

**Goal**: Export stays same-origin, sends no trip data to third parties, logs no plan content, escapes plan text safely, and works offline after the plan is prepared.

**Independent Test**: Review network requests and logs during export, attempt markup injection in the itinerary, and export with external network disabled.

### Tests for User Story 4 ⚠️

- [X] T024 [P] [US4] Write failing privacy/security tests in `tests/test_api_export.py` and `tests/test_web_ui.py` for no plan content in logs, generic `export_failed` response, XML escaping of `<script>`/`&`/quotes, same-origin endpoint only, no third-party URLs/telemetry, and unchanged CSP; cite `data-model.md` `Font Asset.network` and `No New Persistence`

### Implementation for User Story 4

- [X] T025 [US4] Harden `travel_planner/api/pdf.py` and `travel_planner/api/app.py`: escape all plan text, sanitize `Exported Document.filename`, log only route/status/duration/failure reason, return generic `Exported Document.media_type` errors, and keep the renderer stateless; cite `data-model.md` `Exported Document.filename`, `Exported Document.media_type`, `Font Asset.network`, and `No New Persistence`
- [X] T026 [US4] Verify served `index.html`, `styles.css`, `app.js`, and `pdf.py` add no external URLs, remote fonts, or telemetry and that `_UI_CSP` remains `default-src 'self'`; cite `data-model.md` `Font Asset.network`
- [X] T027 [US4] Run `python3 -m unittest tests.test_api_export tests.test_web_ui -v` against `tests/test_api_export.py` and `tests/test_web_ui.py`, then manually verify offline export, log contents, and markup-injection behavior

**Checkpoint**: All four user stories are functional, safe, and independently testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, edge-case coverage, cleanup, and final validation.

- [X] T028 [P] Update `README.md` with the Export PDF behavior, `POST /api/v1/plans/pdf` endpoint, filename rules, print fallback, Liberation Sans OFL notice, and project tree
- [X] T029 [P] Add edge-case tests for one-day trip hotel omission, warnings present/absent, empty itinerary, long destination filename, and no attractions in `tests/test_api_export.py` and `tests/test_pdf_itinerary.py`
- [X] T030 Run `python3 -m unittest discover -s tests -v` against `tests/` and `ruff check .` against `travel_planner/` and `tests/`; fix any failures
- [X] T031 Run the manual scenarios in `specs/004-export-itinerary-pdf/quickstart.md` (A-H) and confirm PDF content, pagination, print fallback, accessibility, privacy, and offline behavior
- [X] T032 [P] Refactor shared formatting/escaping/filename helpers in `travel_planner/api/pdf.py` and `travel_planner/api/pdf_itinerary.py` to remove duplication and keep ruff clean

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (reportlab, fonts, schema code); blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational; delivers the MVP.
- **User Story 2 (Phase 4)**: Depends on US1 (renderer and plan view exist).
- **User Story 3 (Phase 5)**: Depends on US1 (export flow exists) and US2 (print fallback exists).
- **User Story 4 (Phase 6)**: Depends on US1 (endpoint and frontend exist); audits US2/US3 as well.
- **Polish (Phase 7)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: No dependencies on other stories after Foundational. This is the MVP.
- **US2 (P1)**: Builds on US1's `render_plan_pdf` and plan view; must not break US1.
- **US3 (P2)**: Builds on US1's export handler and US2's `printPlan`; must not break US1/US2.
- **US4 (P2)**: Audits and hardens US1-US3; must not change user-visible behavior.

### Within Each User Story

- Write the test tasks first and confirm they fail before implementation.
- Backend renderer/endpoint before frontend wiring.
- Core behavior before error/reliability hardening.
- Story complete and tested before moving to the next priority.

### Parallel Opportunities

- **Setup**: T002, T003, T004 can run in parallel after T001.
- **Foundational**: T006 (parser) and T007 (PDF helpers) can run in parallel after T005 tests.
- **US1**: T008 and T009 test files can be written in parallel; T012 (HTML) and T014 (CSS) can be worked in parallel after T011.
- **US2**: T017 (backend layout) and T018 (frontend print fallback) touch different files and can run in parallel after T016.
- **US3**: T021 (`app.js`) and T022 (`index.html`/`styles.css`) can be worked in parallel after T020.
- **US4**: T025 (backend hardening) and T026 (frontend static verification) can run in parallel after T024.
- **Polish**: T028, T029, and T032 can run in parallel after T031.

---

## Parallel Example: User Story 1

```bash
# Write both test suites in parallel:
Task: "Write failing endpoint tests in tests/test_api_export.py"
Task: "Write failing UI contract tests in tests/test_web_ui.py"

# After the endpoint exists, work on markup and styles in parallel:
Task: "Add export button and status markup in travel_planner/web/index.html"
Task: "Add plan action and export status styles in travel_planner/web/assets/styles.css"
```

---

## Parallel Example: User Story 2

```bash
# After T016 tests are written:
Task: "Enhance PDF layout, tables, pagination, and placeholders in travel_planner/api/pdf.py"
Task: "Add planNeedsPrintFallback, printPlan, and print CSS in app.js/styles.css"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (parser, fonts, filename helper).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Submit a trip, click **Export PDF**, and confirm a complete PDF downloads without leaving the page.
5. Deploy/demo if ready.

### Incremental Delivery

1. Setup + Foundational -> shared PDF infrastructure ready.
2. US1 -> direct PDF download works (MVP).
3. US2 -> readable, paginated document with tables and print fallback.
4. US3 -> reliable, accessible, responsive export with error recovery and reset isolation.
5. US4 -> privacy/security hardening and offline verification.
6. Polish -> README, edge cases, cleanup, full suite and quickstart.

### Parallel Team Strategy

1. One developer completes Setup + Foundational.
2. After Foundational:
   - Developer A: US1 backend renderer/endpoint.
   - Developer B: US1 frontend markup/styles/tests.
3. After US1:
   - Developer A: US2 backend layout.
   - Developer B: US2 frontend print fallback.
4. After US2:
   - Developer A: US3 reliability/accessibility.
   - Developer B: US4 privacy/security tests.
5. Finish with shared Polish tasks.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to the user stories in `specs/004-export-itinerary-pdf/spec.md`.
- Tests MUST be written and fail before implementation (project constitution).
- Keep all tests hermetic: no network, LLM, or browser automation.
- Do not log plan content; do not add third-party URLs or telemetry.
- Commit after each task or logical group.
- Stop at each checkpoint to validate the story independently.
