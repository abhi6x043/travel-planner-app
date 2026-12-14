---

description: "Task list for the Travel Planner Web UI"
---

# Tasks: Travel Planner Web UI

**Input**: Design documents from `/specs/002-planner-web-ui/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/ui-contract.md`, `quickstart.md`

**Tests**: Required. The project constitution mandates test-first quality gates; each user story starts with failing `unittest` contract tests, then implementation.

**Organization**: Tasks are grouped by user story so the MVP (US1) can ship independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story the task belongs to (US1-US4)
- Include exact file paths in descriptions

## Path Conventions

Single project at repository root: `travel_planner/web/`, `travel_planner/api/`, `tests/`, `design-system/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Produce the `ui-ux-pro-max` design system artifact that every visual task depends on.

- [x] T001 Generate and persist the `ui-ux-pro-max` master design system for the travel planner, producing `design-system/travel-planner-ui/MASTER.md`:
  ```bash
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py \
    "travel planning tool modern light friendly consumer" \
    --design-system --persist -p "Travel Planner UI" --output-dir .
  ```
- [x] T002 Generate the plan-page design-system override, producing `design-system/travel-planner-ui/pages/plan.md`:
  ```bash
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py \
    "travel planning tool modern light friendly consumer" \
    --design-system --persist -p "Travel Planner UI" --page "plan" --output-dir .
  ```
- [x] T003 Run focused `ui-ux-pro-max` domain searches for loading skeletons, validation summaries, reduced motion, light travel palette, font pairing, and travel icons; adopt only results that fit this product:
  ```bash
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "loading skeleton animation" --domain ux
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "form validation error summary" --domain ux
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "reduced motion animation" --domain ux
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "travel adventure light" --domain color
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "friendly modern travel" --domain typography
  python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "map compass airplane suitcase" --domain icons
  ```
- [x] T004 [P] Create `travel_planner/web/` and `travel_planner/web/assets/` directories.
- [x] T005 Record the adopted palette, typography fallback, motion, icon, and pre-delivery guidance in the Design Intelligence section of `specs/002-planner-web-ui/plan.md`, noting that `design-system/travel-planner-ui/MASTER.md` and `pages/plan.md` are the sources of truth.

**Checkpoint**: Design system persisted and reviewed; no visual implementation may start before this checkpoint.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Serving layer and shared page shell that all user stories depend on. Tests are written before implementation.

- [x] T006 [P] Write failing serving and static-contract tests in `tests/test_web_ui.py` covering: `GET /` returns HTML; `/assets/styles.css` and `/assets/app.js` return correct content types; CSP/nosniff/referrer headers; no external URLs in HTML/CSS/JS; required form controls; required state containers; phrase pool ≥8 with a 4000 ms interval; reduced-motion media query; no emoji used as icons.
- [x] T007 Add the UI serving layer in `travel_planner/api/app.py`: `GET /` via `FileResponse`, `/assets` via `StaticFiles`, and CSP/nosniff/referrer headers for UI routes only, without changing existing API routes.
- [x] T008 [P] Create `travel_planner/web/index.html` with semantic landmarks, the destination composer plus optional trip-shaping controls (no provider/model controls), and containers for preparation, plan, and error states with the IDs and ARIA attributes from `contracts/ui-contract.md`.
- [x] T009 [P] Create `travel_planner/web/assets/styles.css` using design tokens read from `design-system/travel-planner-ui/MASTER.md`: colour roles, type ramp with offline system stack, spacing, radius, elevation, focus ring, and base/reset rules. Do not hardcode ad-hoc colours.
- [x] T010 [P] Create `travel_planner/web/assets/app.js` module with DOM references, the eight truthful status phrases, the 4000 ms rotation constant, state helpers, request-id/abort scaffolding, and display-only formatters derived from the design tokens guidance.
- [x] T011 Run `python3 -m unittest tests.test_web_ui -v` and `ruff check .`; resolve failures in T007-T010 until foundational tests pass.

**Checkpoint**: Routes, shell, tokens, and module scaffold are in place; user stories can begin.

---

## Phase 3: User Story 1 - Watch the Planner Prepare a Trip (Priority: P1) 🎯 MVP

**Goal**: Submitting a destination immediately shows animated travel illustrations, rotating catchy phrases, and plan-shaped skeletons, then swaps in the plan in place.

**Independent Test**: Submit a destination and verify motion, phrase rotation, skeletons, and an in-place plan replacement with no blank frame and no full reload.

### Tests for User Story 1

- [x] T012 [P] [US1] Add failing static tests in `tests/test_web_ui.py` for ≥4 inline travel SVGs, skeleton regions in the order route/budget/itinerary/attractions/costs, `role="status"`/`aria-live="polite"` on `#status-phrase`, and exactly one visible primary state at a time.

### Implementation for User Story 1

- [x] T013 [US1] Implement submit handling and the idle → preparing → success transition in `travel_planner/web/assets/app.js`, building the API payload from non-empty fields and calling `POST /api/v1/plans`.
- [x] T014 [US1] Implement immediate first phrase plus 4000 ms rotation, sync the visible phrase with the live region, add long-wait reassurance, and clear all timers on success/failure/cancel.
- [x] T015 [US1] Implement cancellation and stale-response protection in `app.js` with `AbortController` and a monotonically increasing request id; ensure an abandoned response can never render.
- [x] T016 [US1] Build at least four inline SVG travel illustrations (plane/route, map pin/compass, car/road, suitcase) in `index.html` with CSS animations in `styles.css`, following the Aurora UI guidance from the persisted master; hide decorative SVGs from assistive tech.
- [x] T017 [US1] Build plan-shaped skeleton markup and styles that mirror final geometry, add the shimmer, and swap page regions in place on success rather than replacing the document.
- [x] T018 [US1] Render the success state's core content in `app.js` and `index.html`: plan title, route/timing summary, and itinerary using a safe Markdown subset renderer (`createElement` + text nodes), then focus `#plan-title` and announce completion politely.
- [x] T019 [US1] Run `python3 -m unittest tests.test_web_ui -v` and `ruff check .`; validate quickstart Scenarios 1 and 2, including no blank frame and no visible layout jump.

**Checkpoint**: US1 is independently demonstrable as the MVP — lively preparation to a rendered plan.

---

## Phase 4: User Story 2 - Review a Complete, Trustworthy Plan (Priority: P2)

**Goal**: The finished plan shows every returned fact, a transparent cost breakdown, budget status, generation source, and fallback notices.

**Independent Test**: Submit with and without a budget and verify all trip facts and cost figures appear, budget status is accurate, one-day trips omit hotel cost, and fallback warnings are informational.

### Tests for User Story 2

- [x] T020 [P] [US2] Add failing static/contract tests in `tests/test_web_ui.py` for `#budget-banner`, `#warnings`, `#attractions-list`, `#cost-table`, `#plan-meta`, and a hotel-omission hook for zero-night trips.
- [x] T021 [P] [US2] Add a test asserting that a hostile itinerary/destination payload (for example `<img src=x onerror=alert(1)>`) is never inserted as HTML and that rendering helpers use text nodes.

### Implementation for User Story 2

- [x] T022 [US2] Render route distance/duration, departure/arrival/return times, suggested days, travellers, display-only generation source/model, and generated time from the API response.
- [x] T023 [US2] Render the full cost table from `trip.costs` using display-only formatting with an `Rs.` prefix; omit the hotel row when `nights === 0` and never recalculate money.
- [x] T024 [US2] Implement `#budget-banner` states: no budget, within budget with spare amount, and over budget with shortfall and least possible cost.
- [x] T025 [US2] Implement the fallback notice: show service warnings and generation fallback in a calm informational `role="status"` area, never styled as an error.
- [x] T026 [US2] Render attraction cards (name, category, typical hours, optional description) and ensure long itineraries wrap without horizontal overflow.
- [x] T027 [US2] Run `python3 -m unittest tests.test_web_ui -v` and `ruff check .`; validate quickstart Scenario 3 and the fallback path in Scenario 4.

**Checkpoint**: The plan is complete and auditable; US1 and US2 work together independently.

---

## Phase 5: User Story 3 - Tailor the Trip and Recover from Problems (Priority: P3)

**Goal**: Travellers can shape the trip with optional controls, receive clear validation, and retry failures without losing inputs.

**Independent Test**: Submit invalid and failing requests and verify accessible errors with preserved values and one-action recovery.

### Tests for User Story 3

- [x] T028 [P] [US3] Add failing static tests in `tests/test_web_ui.py` for the trip-shaping section, every optional control, `#form-error-summary`, `#retry-plan`, and `#start-over`, and for the absence of provider/model controls.

### Implementation for User Story 3

- [x] T029 [US3] Wire optional trip-shaping controls (days, start time, date, people, budget, source), omitting empty values from the payload; leave provider/model selection to service configuration.
- [x] T030 [US3] Implement client validation for destination/days/people/budget/time/date/source, an error summary with `role="alert"` and focus management, inline messages, `aria-invalid`, and `aria-describedby`.
- [x] T031 [US3] Map API `422` details back to fields, and map `500`/network failures to `#error-view` with plain-language copy; preserve all form values on every failure.
- [x] T032 [US3] Implement retry (reuse preserved values), start over (reset state/timers/abort), and cancel from the preparation view without generating an error.
- [x] T033 [US3] Verify stale/concurrent request isolation: a late response from a cancelled or superseded trip must not overwrite the current plan; add deterministic assertions where possible.
- [ ] T034 [US3] Run `python3 -m unittest tests.test_web_ui -v` and `ruff check .`; validate quickstart Scenarios 5 and 7.

**Checkpoint**: Trip-shaping controls and recovery are usable; all primary flows handle failure gracefully.

---

## Phase 6: User Story 4 - Use the Planner on Any Device or Ability (Priority: P3)

**Goal**: The full flow works on small screens, with a keyboard, with a screen reader, and with reduced motion.

**Independent Test**: Complete the journey keyboard-only at 375 px with reduced motion enabled and confirm readability, focus, announcements, and progress cues.

### Tests for User Story 4

- [x] T035 [P] [US4] Add failing static tests in `tests/test_web_ui.py` for `prefers-reduced-motion` rules, visible focus styles, labelled controls, polite live regions, touch-target sizing, responsive breakpoints, and absence of emoji structural icons.

### Implementation for User Story 4

- [x] T036 [US4] Implement mobile-first responsive layout and cost-table reflow for 320-1440 px with no horizontal scrolling of primary content and ≥44 px primary touch targets.
- [x] T037 [US4] Complete the accessibility pass: landmarks/headings, persistent labels, logical focus order, high-contrast focus ring, decorative SVG `aria-hidden`/`focusable="false"`, and polite status announcements.
- [x] T038 [US4] Implement reduced-motion behavior: stop looping SVG animations and shimmer, keep phrase rotation and all information available, and never rely on motion alone.
- [x] T039 [US4] Audit contrast of every token pair against the persisted master and adjust colour tokens in `styles.css` until body text ≥4.5:1 and controls/focus ≥3:1.
- [ ] T040 [US4] Run `python3 -m unittest tests.test_web_ui -v` and `ruff check .`; manually validate quickstart Scenario 6 at 320/375/768/1024/1440 px, keyboard-only, screen reader, and reduced motion.

**Checkpoint**: All user stories are independently functional and accessible.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final documentation, design adherence, performance, security, and full validation.

- [x] T041 [P] Update `README.md` with the UI route, run command, `ui-ux-pro-max` design-system reference, accessibility notes, and the same-origin serving model.
- [x] T042 [P] Verify `design-system/travel-planner-ui/MASTER.md` and `pages/plan.md` exist and that the implemented palette, typography, spacing, motion, and icons match them; record the approved ink-hero/paper-sleek refinement, then run the skill's pre-delivery checklist.
- [x] T043 [P] Validate performance: progress cues within 500 ms, skeletons within 300 ms, no noticeable layout jump, smooth SVG/CSS animation, and no external network requests.
- [x] T044 [P] Validate security: strict CSP with no inline script/style, no remote requests, no secrets, and hostile itinerary/destination payloads rendered inert.
- [x] T045 Run the full suite and linter: `python3 -m unittest discover -s tests -v` and `ruff check .`; confirm existing API and CLI tests are unchanged.
- [ ] T046 Walk through `quickstart.md` end-to-end and check traceability from FR-001-FR-020 and SC-001-SC-011 to the implemented behavior; update docs for any drift.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 → T002 → T003 → T005, with T004 parallel. **Blocks all visual work.**
- **Foundational (Phase 2)**: Depends on Setup; T006 tests first, then T007-T010, then T011.
- **User Stories (Phases 3-6)**: Depend on Foundational. US1 is the MVP; US2 builds on US1's plan region; US3 and US4 can proceed after US1, with shared-file conflicts resolved sequentially.
- **Polish (Phase 7)**: Depends on all targeted stories.

### User Story Dependencies

- **US1 (P1)**: No story dependencies; delivers the MVP.
- **US2 (P2)**: Uses US1's plan containers but must remain independently testable.
- **US3 (P3)**: Uses the form and error host from Foundational/US1.
- **US4 (P3)**: Applies across US1-US3; verify each story at small widths and reduced motion.

### Within Each Story

- Contract tests are written and failing before implementation.
- Markup/structure before styling, styling before interaction polish.
- Shared files (`index.html`, `styles.css`, `app.js`) are sequential within a story to avoid conflicts.
- Run the focused test module and `ruff` at each checkpoint.

### Parallel Opportunities

- T004 can run alongside T001-T003.
- T008, T009, T010 are different files and can run in parallel after T006/T007.
- Test tasks T012, T020, T021, T028, T035 can run in parallel once their prerequisites are stable.
- Documentation and final audits T041-T044 can run in parallel.

---

## Implementation Strategy

### MVP First (US1)

1. Complete Setup and Foundational phases.
2. Implement US1 and validate loading + result swap.
3. Run quickstart Scenarios 1-2 and the focused test module.
4. Demo the lively preparation experience before expanding content.

### Incremental Delivery

1. US1 → lively preparation + core plan (MVP).
2. US2 → complete, auditable plan details.
3. US3 → preferences, validation, recovery.
4. US4 → responsive/accessibility hardening.
5. Polish → docs, design adherence, performance, security, full validation.

### Design Gate

No CSS or visual markup task starts until T001-T005 are complete, and every visual task cites guidance from `design-system/travel-planner-ui/MASTER.md` (or `pages/plan.md`). The final review MUST run the `ui-ux-pro-max` pre-delivery checklist.

## Notes

- `[P]` means different files and no dependency on an unfinished task.
- Do not introduce JavaScript frameworks, build tools, remote fonts, or third-party runtimes.
- Do not perform cost calculations; format returned values only.
- Keep all API/CLI behavior unchanged.
- Commit after each task or logical group; do not commit secrets or generated caches.
