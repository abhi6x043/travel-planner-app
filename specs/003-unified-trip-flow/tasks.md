---
description: "Task list for Unified Trip Flow & Sequential Loading"
---

# Tasks: Unified Trip Flow & Sequential Loading

**Input**: Design documents from `/specs/003-unified-trip-flow/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Required by Constitution Principle IV (Test-First Quality Gates, NON-NEGOTIABLE). Test tasks are placed before their corresponding implementation tasks in each user story and must fail first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: repository root contains `travel_planner/` and `tests/`; static UI under `travel_planner/web/`. Paths below are relative to repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare directories and confirm baseline state before feature changes.

- [X] T001 Create vendored asset and license directories `travel_planner/web/assets/vendor/` and `travel_planner/web/assets/vendor/licenses/` per plan.md structure.
- [X] T002 [P] Verify `.gitignore` includes essential Python/static-project patterns (`__pycache__/`, `*.pyc`, `.venv/`, `venv/`, `.DS_Store`, `*.swp`); append only missing patterns.
- [X] T003 Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` to confirm the existing UI contracts pass before changes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Vendored open-source artwork/library and license notices required by the loading-sequence and artwork stories.

**⚠️ CRITICAL**: No user story implementation should start until this phase is complete.

- [X] T004 [P] Vendor the eight selected Lucide line icons normalized to stroke-only `<path>` geometry into `travel_planner/web/assets/loading-stages.js` as a local ES module exporting an ordered `STAGES` array with `id`, `icon`, and `phrase` per `data-model.md` `Loading Stage.id`, `Loading Stage.icon`, and `Loading Stage.phrase` (default stage table, ≥ 8 distinct truthful phrases, no emoji); include a header pointing to the local Lucide license file (`Vendor Asset.Artwork provider`).
- [X] T005 [P] Vendor Vivus 0.4.6 MIT build as a local ES module wrapper at `travel_planner/web/assets/vendor/vivus.module.js` exposing the `Vivus` line-drawing constructor, with no remote URLs or network calls, per `data-model.md` `Vendor Asset.Animation library` and `Vendor Asset.Local asset paths`.
- [X] T006 [P] Add the required license and attribution files `travel_planner/web/assets/vendor/licenses/Lucide-LICENSE.txt`, `travel_planner/web/assets/vendor/licenses/Vivus-LICENSE.txt`, and `travel_planner/web/assets/vendor/licenses/ATTRIBUTION.md` containing the ISC/MIT copyright and permission notices and vendor usage summary per `data-model.md` `Vendor Asset.License files` and `Vendor Asset.Attribution requirement`.

**Checkpoint**: Foundation ready — vendored assets, stage data, and licenses are available for all stories.

---

## Phase 3: User Story 1 - Enter and Shape a Trip in One Place (Priority: P1) 🎯 MVP

**Goal**: Merge the destination/composer card and the "Shape the trip" preferences card into one unified trip-builder section with one submit action while preserving all inputs and request behaviour.

**Independent Test**: Load `/` and confirm every trip control and the single submit button live inside one unified section, with no separate "Shape the trip" section and no `01 / 02` step; submit a trip and confirm the same request payload and plan result.

### Tests for User Story 1 ⚠️

> **NOTE: Write this test task FIRST and ensure it FAILS before implementation.**

- [X] T007 [US1] Update `tests/test_web_ui.py` static tests to assert all form controls (`destination`, `days`, `start`, `date`, `people`, `budget`, `source`) and `#submit-plan` are contained inside one unified section within `#trip-form`; the separate `#preferences` section/"Shape the trip" heading/`01 / 02` step are absent; labels, error slots, `aria-describedby`, quick-pick chips, steppers, budget shortcuts, and error summary are preserved. Ensure the new assertions fail against the current HTML.

### Implementation for User Story 1

- [X] T008 [US1] Refactor `travel_planner/web/index.html` to merge the composer and optional controls into one unified `#trip-builder` section inside `#trip-form`, grouping optional controls semantically within the same surface and retaining one `#submit-plan` action, while preserving constraints for `data-model.md` `Trip Request.destination`, `Trip Request.days`, `Trip Request.people`, `Trip Request.budget`, `Trip Request.source`, `Trip Request.date`, and `Trip Request.start` (ids, names, labels, error/aria wiring) and removing the separate `#preferences` section, `01 / 02` label, and duplicate "Fine-tune / Shape the trip" heading.
- [X] T009 [US1] Update `travel_planner/web/assets/styles.css` so the unified trip-builder renders as one cohesive surface with an internal optional-details group (no separate preferences card), responsive single-column phone layout and wider internal grid, preserving focus-visible, 44 px targets, and light-theme contrast.
- [X] T010 [US1] Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` and confirm US1 tests pass while existing form validation/recovery assertions remain green.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Watch One Continuous Loading Sequence (Priority: P1)

**Goal**: Replace the four-card hard-coded illustration strip with a top single-stage sequential line-diagram animation and synced phrase, and a lower loading label plus plan-shaped skeleton.

**Independent Test**: Submit a valid trip and confirm a top area shows exactly one line diagram with its matching phrase, a lower area shows the loading label and skeleton regions in order, stages advance and wrap without showing multiple stages, and cleanup stops the sequence on cancel/success/error.

### Tests for User Story 2 ⚠️

> **NOTE: Write this test task FIRST and ensure it FAILS before implementation.**

- [X] T011 [US2] Update `tests/test_web_ui.py` to assert the preparation view has exactly one `#loading-stage` mount and `#status-phrase` in a top zone preceding a lower zone containing the visible loading label and `#skeleton` regions in order (`route`, `budget`, `itinerary`, `attractions`, `costs`); old `.illustration-card`/bespoke travel SVG artwork is absent; `STAGES` has ≥ 8 entries each with icon + distinct truthful phrase; `PHRASE_INTERVAL_MS = 4000`; and the JS contains same-tick stage/phrase update, loop, and cleanup hooks. Ensure assertions fail against the current HTML/JS.

### Implementation for User Story 2

- [X] T012 [US2] Update `travel_planner/web/index.html` preparation view per `data-model.md` `Preparation View Regions` and `Loading Sequence State` visibility: keep heading/copy, add top zone with `#loading-stage` (`aria-hidden="true"`) and the `#status-phrase` polite live region, keep `#long-wait`, remove all four `.illustration-card` bespoke SVGs, and place a lower zone with a visible "Loading your itinerary" label plus the existing `#skeleton` region order and cancel action.
- [X] T013 [US2] Update `travel_planner/web/assets/styles.css` for the two-zone preparation layout (top animation/phrase panel, lower skeleton/loading panel), single-stage presentation, and remove bespoke illustration-card/travel-SVG selectors and keyframes while retaining responsive skeleton shimmer and existing state-panel styling.
- [X] T014 [US2] Implement the sequential stage controller in `travel_planner/web/assets/app.js`: import `STAGES` from `loading-stages.js`; render exactly one SVG stage at a time with `document.createElementNS`; update the stage and `#status-phrase` together from a single 4000 ms timer with wrap-around; drive stroke drawing with the vendored Vivus module (`oneByOne`) when available; implement `Loading Sequence State.index`, `.stageToken`, `.intervalTimer`, `.longWaitTimer`, and `.vivus` per `data-model.md`; clear timers, destroy Vivus, reset token/state in existing cleanup (`clearPreparationTimers`/`invalidateRequest`) so stale callbacks never mutate the DOM after cancel/success/error.
- [X] T015 [US2] Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` and confirm US2 tests pass without regressing US1 or existing plan/error tests.

**Checkpoint**: User Story 2 works independently: one synced stage at a time above a lower skeleton/loading area.

---

## Phase 5: User Story 3 - Use Free, Open-Source Loading Artwork (Priority: P2)

**Goal**: Ensure the animation artwork is visibly and legally supplied by the vendored open-source sources, attributed, offline-safe, and degrades gracefully when animation assets are unavailable.

**Independent Test**: Inspect served vendor assets and license/attribution files, confirm the page attributes them with relative links, confirm no remote URLs/telemetry exist, and confirm the loading sequence still communicates progress when Vivus/icon assets fail.

### Tests for User Story 3 ⚠️

> **NOTE: Write this test task FIRST and ensure it FAILS before implementation.**

- [X] T016 [US3] Update `tests/test_web_ui.py` to assert `/assets/loading-stages.js`, `/assets/vendor/vivus.module.js`, and license/attribution files under `/assets/vendor/licenses/` return 200 with UI security headers; Lucide ISC/Feather MIT and Vivus MIT notices are present; the page includes a visible attribution with relative license links; served HTML/CSS/JS contain no `http(s)://` URLs or emoji; and JS contains the Vivus-unavailable/missing-icon static fallback paths. Ensure new assertions fail before implementation.

### Implementation for User Story 3

- [X] T017 [US3] Add a visible attribution notice in `travel_planner/web/index.html` (footer or adjacent notice) linking relative local license/attribution files under `./assets/vendor/licenses/` per `data-model.md` `Vendor Asset.Attribution requirement`, with no external URLs in served markup.
- [X] T018 [US3] Harden `travel_planner/web/assets/app.js` loading-asset handling per `data-model.md` `Vendor Asset.Load fallback`, `Vendor Asset.Network/telemetry`, and `Loading Sequence State.animationAvailable`: dynamically import/initialize Vivus in a guarded `try/catch`, render a fully drawn static line SVG on failure, render a generic line placeholder for missing icon keys, keep stage/phrase timing running, and ensure no network/telemetry requests occur.
- [X] T019 [US3] Style the attribution notice and local license links in `travel_planner/web/assets/styles.css` with accessible contrast and focus-visible treatment per `data-model.md` `Vendor Asset.Attribution requirement`.
- [X] T020 [US3] Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` and verify vendored assets and licenses are served with UI security headers and US3 tests pass.

**Checkpoint**: User Story 3 passes: open-source artwork, attribution, offline/CSP compliance, and fallback are verified.

---

## Phase 6: User Story 4 - Use the Refined Loading Experience on Any Device or Ability (Priority: P3)

**Goal**: Make the unified section and sequential loading sequence usable with reduced motion, keyboard-only navigation, screen readers, and small/wide viewports.

**Independent Test**: At 375 px and 1440 px with reduced motion enabled and keyboard only, complete the submit-to-plan journey; confirm a static fully drawn stage plus synced phrase/skeleton remain visible, focus is never stolen, announcements are polite, and no horizontal scrolling occurs.

### Tests for User Story 4 ⚠️

> **NOTE: Write this test task FIRST and ensure it FAILS before implementation.**

- [X] T021 [US4] Update `tests/test_web_ui.py` to assert reduced-motion CSS rules cover the new stage/loading selectors, `#status-phrase` retains `role="status"`/polite/atomic attributes, focus-visible and 44 px target rules remain, responsive 375 px/1440 px hooks exist for the unified section and loading zones, and JS contains the reduced-motion path that swaps fully drawn static stages and phrases together without Vivus drawing. Ensure new assertions fail before implementation.

### Implementation for User Story 4

- [X] T022 [US4] Implement the reduced-motion path in `travel_planner/web/assets/app.js` per `data-model.md` `Loading Sequence State.motionReduced`, `Loading Stage.phrase`, and `Preparation View Regions`: detect `prefers-reduced-motion: reduce`, skip Vivus drawing and stage transitions, swap the fully drawn static SVG and matching phrase together on the 4000 ms tick, and keep stage/skeleton `aria-hidden` while preserving polite phrase announcements and existing focus handling.
- [X] T023 [US4] Update `travel_planner/web/assets/styles.css` reduced-motion and responsive rules for new stage/loading-zone selectors so stage drawing/transition motion is disabled, skeleton is static-tinted, and the unified section plus top/lower loading zones stack cleanly at 375 px and expand at 900 px+ with no horizontal scrolling.
- [X] T024 [US4] Run `python3 -m unittest tests.test_web_ui -v` against `tests/test_web_ui.py` and confirm US4 assertions plus existing accessibility/security/no-external-URL tests pass.

**Checkpoint**: All four user stories are independently functional and accessible.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, cleanup, full quality gates, and manual validation.

- [X] T025 [P] Update `README.md` Web UI section and project tree to describe the single unified trip-builder section, the top sequential animation/synced-phrase + lower skeleton loading layout, and the vendored Lucide/Vivus attribution and offline/CSP behavior.
- [X] T026 Clean up unused bespoke illustration CSS selectors/keyframes and any leftover old markup references in `travel_planner/web/assets/styles.css` and `travel_planner/web/index.html`, and confirm served `travel_planner/web/` HTML/CSS/JS contain no `innerHTML`/`insertAdjacentHTML`/`document.write`, external URLs, emoji, or `.illustration-card` remnants.
- [X] T027 Run the full quality gates: `python3 -m unittest discover -s tests -v` and `ruff check .`; fix any failures and re-run until green.
- [X] T028 [P] Walk through the manual scenarios in `specs/003-unified-trip-flow/quickstart.md` (unified form, sequential stage/phrase sync, cancel/isolation, reduced motion, offline/fallback, keyboard, 375/1440 layouts, license/attribution routes) and note any follow-up issues in `specs/003-unified-trip-flow/quickstart.md`.
- [X] T029 [P] Verify traceability against `specs/003-unified-trip-flow/spec.md` FR-001..FR-021 and SC-001..SC-011, confirming `travel_planner/web/` and `tests/test_web_ui.py` cover each requirement before completion.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (directories T001) — BLOCKS all user stories.
- **User Stories (Phases 3-6)**: Each depends on Foundational completion. US1 has no dependency on other stories. US2 uses the foundational stage data/Vivus; US3 verifies and hardens those assets; US4 refines US2's loading sequence. Same files (`index.html`, `styles.css`, `app.js`, `tests/test_web_ui.py`) are touched by multiple stories, so execute stories in priority order P1 → P1 → P2 → P3 unless carefully coordinating file ownership.
- **Polish (Phase 7)**: Depends on all user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational (Phase 2) — no dependencies on other stories. MVP.
- **US2 (P1)**: Can start after Foundational (Phase 2) — uses `loading-stages.js` and `vendor/vivus.module.js` from Phase 2; independent of US1's markup change except shared files.
- **US3 (P2)**: Can start after Foundational (Phase 2) — verifies/hardens vendored assets and attribution; touches `index.html`/`app.js`/`styles.css`/tests after US2 ideally.
- **US4 (P3)**: Can start after US2 — refines the loading sequence's reduced-motion/responsive path; touched files overlap US2/US3.

### Within Each User Story

- Test task MUST be written and FAIL before its implementation tasks.
- Markup/CSS/JS implementation tasks complete before the story's verification task.
- Story complete and verified before moving to the next priority (shared-file conflicts otherwise).

### Parallel Opportunities

- Setup: T002 `[P]` (`.gitignore`) can run alongside T001/T003 once directories are established.
- Foundational: T004 (`loading-stages.js`), T005 (`vendor/vivus.module.js`), and T006 (license/attribution files) are `[P]` — different files.
- Within story phases, markup/CSS/JS touch different files and can be split across contributors only after the story's test task is written; sequential execution is safer for shared-file stories. Explicit `[P]` markers are placed only on tasks that do not touch the same files as incomplete tasks.
- Polish: T025 (`README.md`), T028 (`specs/003-unified-trip-flow/quickstart.md`), and T029 (verification) are `[P]` — different files.

---

## Parallel Example: Foundational Phase

```bash
# These touch different files and can run together after T001:
Task: "Vendor Lucide stage icons into travel_planner/web/assets/loading-stages.js"
Task: "Vendor Vivus as travel_planner/web/assets/vendor/vivus.module.js"
Task: "Add license/attribution files under travel_planner/web/assets/vendor/licenses/"
```

## Parallel Example: Polish Phase

```bash
# Different files, can run together after implementation:
Task: "Update README.md Web UI section and project tree"
Task: "Walk through specs/003-unified-trip-flow/quickstart.md scenarios"
Task: "Verify FR/SC traceability across travel_planner/web and tests/test_web_ui.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (vendored assets + licenses).
3. Complete Phase 3: User Story 1 — single unified trip section.
4. **STOP and VALIDATE**: Run `python3 -m unittest tests.test_web_ui -v`; verify the unified section and existing submission/validation.
5. Demo/deploy if ready.

### Incremental Delivery

1. Setup + Foundational → vendored assets and stage data ready.
2. Add US1 → test independently → unified trip section (MVP).
3. Add US2 → test independently → sequential top animation/phrase + lower skeleton.
4. Add US3 → test independently → attribution, licensing, offline/fallback verification.
5. Add US4 → test independently → reduced motion, keyboard/screen-reader, responsive polish.
6. Polish → README, cleanup, full suite + `ruff`, quickstart, traceability.

### Notes

- `[P]` tasks = different files, no dependencies; do not mark tasks touching the same file as parallel.
- `[Story]` labels map tasks to spec user stories for traceability.
- Tests are mandatory (Constitution IV): write the story test task first and verify it fails before implementing.
- Verify no `http(s)://` URLs are introduced into served `travel_planner/web/` HTML/CSS/JS; license URLs stay in license/attribution files only.
- Do not commit changes unless the user explicitly requests it.
