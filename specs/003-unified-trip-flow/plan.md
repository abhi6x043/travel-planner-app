# Implementation Plan: Unified Trip Flow & Sequential Loading

**Branch**: `003-unified-trip-flow` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Note**: This plan records the design decisions and artifacts produced by `/speckit.plan`.

## Summary

Refine the existing served web UI in two related ways. First, merge the separate
"Plan a new route" composer and "Shape the trip" preferences card into a single unified
trip-builder section with one submit action, preserving every existing input, validation
rule, and request payload. Second, replace the hard-coded four-card SVG illustration
strip in the preparation view with a single sequential loading stage: a top area shows
one open-source line icon at a time, drawn stroke-by-stroke with the open-source Vivus
library, and a matching status phrase appears in sync with each stage; a lower area shows
the visible loading label and the plan-shaped skeleton. The artwork comes from vendored
Lucide line icons (ISC/MIT) and Vivus (MIT), bundled locally so the page remains
offline-safe, same-origin, CSP-compliant (`default-src 'self'`, no inline script/style),
and free of telemetry. All existing plan rendering, API contracts, and accessibility
behaviour are preserved.

## Technical Context

**Language/Version**: Python 3.10+ backend (existing); evergreen-browser HTML5, CSS3, and ES2020 JavaScript frontend (existing `type="module"` script); no transpiler or bundler.

**Primary Dependencies**: Existing FastAPI/Starlette (routing, `StaticFiles`, `FileResponse`) and Uvicorn. New vendored frontend assets only: Lucide icon SVG geometry (ISC license; some icons MIT via Feather) and Vivus 0.4.6 line-drawing library (MIT license). No new Python dependencies, no npm/package-manager step, no framework runtime.

**Storage**: None. All UI state is in-memory for the page session; trips are not persisted; a refresh starts over.

**Testing**: `unittest` with `fastapi.testclient.TestClient` for serving and security headers, plus deterministic static-contract assertions over the shipped HTML/CSS/JS and vendored license files. Manual browser validation via quickstart. No network, LLM, or browser-automation dependency in the suite.

**Target Platform**: Linux, macOS, or Windows developer/single-user machine; modern Chrome, Edge, Firefox, and Safari; viewports 320-1440 px; `prefers-reduced-motion` supported.

**Project Type**: Single project, web application (existing Python backend plus static frontend).

**Performance Goals**: Unified section renders immediately; loading view (top stage area plus lower skeleton) visible within 500 ms of submission; skeleton within 300 ms; one stage at a time with a 4000 ms stage/phrase interval (inside the 3-8 s spec range); each icon draws in roughly 1.2-2.2 s and holds for the remainder of the interval; 60 fps on typical hardware; no layout shift when the plan replaces the loading view; vendored animation payload kept well under 50 KB uncompressed.

**Constraints**: Offline-first and same-origin only; CSP stays `default-src 'self'` with no `unsafe-inline`; no CDN or remote asset/script/font requests; no build step; no telemetry or third-party data transmission; preserve the existing `/api/v1/plans` contract and plan rendering; honour `prefers-reduced-motion`; no bespoke hand-drawn illustration strip remains in the preparation view.

**Scale/Scope**: One interactive page with states idle, preparing, plan, and error; single-user local usage; the change is confined to static UI files, tests, and README; no backend behaviour or new endpoints/data changes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Constraint | Assessment |
| --- | --- |
| I. Graceful Degradation (NON-NEGOTIABLE) | PASS. The loading sequence uses vendored local assets; if Vivus or an icon asset fails to initialize, the UI renders a static line icon and keeps advancing phrases and the skeleton. Plan success, fallback warnings, and offline usage are unchanged. |
| II. Modular Provider Architecture | PASS. No provider code or API is touched; the UI continues to call only the same-origin planning endpoint. |
| III. Spec-Driven Development | PASS. Work is specified under `specs/003-unified-trip-flow/` with spec, plan, research, data model, contract, and quickstart; implementation follows `tasks.md`, and README Web UI documentation is updated in the same change. |
| IV. Test-First Quality Gates (NON-NEGOTIABLE) | PASS. Existing `tests/test_web_ui.py` contracts are updated first to encode the unified section, single-stage sequence, vendor assets, attribution, and sync rules; tests stay hermetic. Full suite plus `ruff` remain merge gates. |
| V. Deterministic, Transparent Cost Estimation | PASS. No money logic or display calculation is changed. |
| Stack: Python 3.10+, minimal dependencies | PASS. No new Python runtime dependencies; frontend adds only small vendored static assets and no build toolchain. |
| Configuration: `TP_*` env vars with safe fallbacks | PASS. No configuration change. |
| I/O discipline | PASS. Serving remains HTTP; no stdout changes to the planner. |
| Data privacy: no telemetry | PASS. All assets are vendored locally; Vivus and Lucide make no network or telemetry requests; trip data continues to go only to the configured planning service. |
| Accessibility and quality expectations | PASS. The single stage remains `aria-hidden` decoration, phrase changes stay in a polite live region, reduced motion disables stroke-drawing and transitions while keeping a static stage/phrase/skeleton, focus and keyboard behaviour are preserved. |

Post-design re-check: PASS. The design changes only static frontend markup/styles/scripts, vendored license-covered assets, static-contract tests, and README documentation. No provider, persistence, telemetry, cost, configuration, or new dependency changes are introduced.

## Project Structure

### Documentation (this feature)

```text
specs/003-unified-trip-flow/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/
│   └── ui-contract.md   # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
travel_planner/
  api/
    app.py                          Existing static serving and CSP (unchanged)
  web/
    index.html                      Merge form into one trip-builder section; replace loading view with top stage + lower skeleton; add vendor scripts and attribution
    assets/
      app.js                        Unified form unchanged request logic; sequential stage controller; Vivus/icon fallback; reduced-motion path
      loading-stages.js             Vendored Lucide stage icon geometry and phrase pairs (ES module)
      styles.css                    Unified section grouping; top-stage/lower-skeleton layout; remove bespoke illustration artwork styles; reduced-motion updates
      vendor/
        vivus.module.js             Vendored Vivus 0.4.6 MIT build exposed as an ES module (or equivalent local wrapper)
        licenses/
          Lucide-LICENSE.txt        Required ISC/MIT copyright and permission notices
          Vivus-LICENSE.txt         Required MIT copyright and permission notices
          ATTRIBUTION.md            Attribution summary for the vendored artwork/library
tests/
  test_web_ui.py                    Update serving/static-contract tests for unified section, single stage, vendor assets, licenses, sync, fallback, reduced motion
  ...                               Existing API/core tests unchanged
README.md                           Update Web UI section and project tree for the unified form, sequential loading, and vendored attribution
design-system/travel-planner-ui/    Existing persisted design system (retained; no new design system generated)
```

**Structure Decision**: Keep the existing single-project layout and build-free static
frontend under `travel_planner/web/`. No new backend module, endpoint, or directory
outside the existing web assets is needed. Vendored third-party assets live under
`travel_planner/web/assets/vendor/` and remain served same-origin by the existing
`StaticFiles` mount, so CSP and offline behaviour are preserved.

## Design Overview

### Unified trip-builder section

- Replace the current split between the hero composer card (`Plan a new route`, step
  `01 / 02`) and the separate `#preferences` `Shape the trip` card with one unified
  section (e.g. `#trip-builder`, inside the existing form) that owns:
  - the destination field, helper text, quick-pick destination chips, and error slot;
  - an internal optional-details group (semantic `fieldset`/`legend` or equivalent
    labelled group, visually a sub-region of the same surface rather than a separate
    card) containing start date, leave-at time, days, travellers, budget, and origin;
  - the existing stepper, budget-chip, and quick-pick controls;
  - the single `Build my trip` submit button and composer footnote.
- Keep the hero headline/copy/stats as the page intro above/around the unified surface.
  Remove the second `preferences` section, the `01 / 02` step label, and the duplicate
  "Fine-tune / Shape the trip" heading. Retain all field ids, names, labels, error ids,
  `aria-describedby` links, and existing validation/default payload behaviour exactly.
- Layout adapts from a single column at phone widths to a balanced internal grid on
  wider screens; the optional group must read as part of the same section, not as a
  second card.

### Preparation view: top animation/phrase, lower skeleton

- Restructure `#preparation-view` into two ordered zones:
  1. **Top zone** (`#loading-stage-section` / `.loading-top`): existing preparation
     heading/copy, one single stage mount (`#loading-stage`, `aria-hidden="true"`), the
     visible `#status-phrase` live region (`role="status"`, `aria-live="polite"`,
     `aria-atomic="true"`), the working-locally note, and the long-wait reassurance.
  2. **Lower zone** (`#skeleton-section` / `.loading-plan`): a visible loading label
     (e.g. "Loading your itinerary") plus the existing `#skeleton` plan-shaped
     placeholders covering route/timing, budget, itinerary, attractions, and costs in
     that DOM order. The skeleton remains `aria-hidden="true"`.
- Remove the four `.illustration-card` blocks and their bespoke SVGs, labels, and CSS
  animation rules from the preparation view. At most one stage element is ever present
  or visible.
- Keep the cancel action in a bottom actions row; cancel stops the sequence and closes
  the view.

### Sequential loading stages and phrase sync

- Define an ordered `STAGES` contract with one entry per stage containing a stable id,
  a vendored Lucide icon key, and a truthful status phrase. Use eight stages so the
  existing eight-phrase pool is preserved and the spec minimum of six is exceeded:
  1. `map-pin` — "Gathering destination details"
  2. `route` — "Finding the best routes"
  3. `list-checks` — "Curating your itinerary"
  4. `compass` — "Scouting hidden gems"
  5. `wallet` — "Balancing the budget"
  6. `car-front` — "Mapping the scenic drive"
  7. `luggage` — "Packing the plan"
  8. `clipboard-check` — "Checking the details"
  Icon names are verified against the vendored Lucide set during implementation; path
  geometry is flattened to stroke-only `<path>` elements so Vivus `oneByOne` can draw
  every element without runtime shape conversion.
- Store icon geometry in `assets/loading-stages.js` as a local ES module (safe data,
  rendered via `document.createElementNS`; never via `innerHTML`).
- On entering the preparing state: reset to stage 0, render the single SVG stage, start
  its draw animation, set the matching phrase in the same synchronous step, and arm one
  interval timer (`PHRASE_INTERVAL_MS = 4000`, inside the 3-8 s window). At each tick:
  destroy/reset the previous Vivus instance or SVG, render the next stage, update the
  phrase in the same tick, and restart drawing. After the last stage, wrap to stage 0
  and continue looping calmly.
- Drawing uses vendored Vivus (`type: "oneByOne"`, manual start, duration tuned to
  finish within the stage interval). The stage animation must not run independently of
  the phrase timer or let a stale callback update the DOM after cancel/success/error.
- Cleanup: `clearPreparationTimers()` and `invalidateRequest()` also destroy the active
  Vivus instance, stop timers, and clear the stage mount. The existing request-id and
  `AbortController` isolation remains the guard against stale results.
- Reduced motion: listen to/match `(prefers-reduced-motion: reduce)`. Skip Vivus stroke
  drawing and CSS transitions; at each 4000 ms tick, swap the stage to the fully drawn
  static SVG and update the phrase together (instant, no motion). The skeleton remains
  static tinted. Progress is never conveyed by motion alone.
- Fallback: if the vendored Vivus module cannot load or throws, render the stage SVG
  fully drawn (static line icon) and still advance stage/phrase on the same timer.
- Graceful asset absence: if an icon key is missing, show a simple generic line SVG
  placeholder rather than breaking the sequence.

### Vendored artwork, licensing, and offline/CSP compliance

- Vendor selected Lucide SVG icon geometry under the Lucide ISC license (with Feather-
  derived MIT notices where applicable) and the Vivus MIT source/build under
  `assets/vendor/`. Keep full license texts in `assets/vendor/licenses/` and add a short
  visible attribution in the page footer or an adjacent notice linking to the local
  license files. Do not add remote URLs to served HTML/CSS/JS.
- Because `app.js` is an ES module and CSP is `script-src 'self'`, expose the vendored
  Vivus build as a local ES module wrapper (or importable local asset) and dynamically
  `import()` it inside preparation start with a `try/catch` fallback. No inline script,
  no inline style, and no remote origin is introduced.
- Sanitize the vendored files so the shipped HTML/CSS/JS remain free of `http(s)://`
  strings (keep license URLs only in the non-script license/attribution files, or update
  the static test deliberately if a license URL must be preserved).
- Keep the existing plan/result rendering, error handling, and `/api/v1/plans` request
  untouched; the backend and CSP header remain unchanged.

### Accessibility and responsiveness

- Keep the phrase as the single polite live region; mark the stage and skeleton
  decorative (`aria-hidden="true"`). Stage swaps must not steal focus; the existing
  preparation heading focus on entry remains.
- Ensure the unified surface keeps every control labelled, keyboard reachable, with
  visible `:focus-visible` styles and the existing error-summary links/focus flow.
- Responsive rules: one-column unified section and stacked loading zones at 375 px;
  wider two-zone/internal-grid layout at 900 px+; no horizontal scrolling.

### Testing and documentation updates

- Update `tests/test_web_ui.py` to encode the new contract before implementation:
  - all form controls and one submit live inside one unified section; the separate
    `#preferences` section/heading no longer exists;
  - exactly one loading stage mount exists, the top loading zone precedes the skeleton
    zone in DOM order, and the four old illustration cards are gone;
  - `STAGES` has at least eight truthful phrase entries paired with vendored icon keys,
    with `PHRASE_INTERVAL_MS = 4000`;
  - stage/phrase advance together in the same tick, cleanup destroys the animation, and
    reduced motion + fallback paths are present;
  - vendored Vivus and icon assets are served with the correct content types and
    security headers; license/attribution files exist and contain the required notices;
  - `innerHTML`/`insertAdjacentHTML`/`document.write` remain absent; no external URLs
    or emoji are added to served HTML/CSS/JS.
- Update `README.md` Web UI section and project tree to describe the single unified
  trip-builder section, the top animation/phrase + lower skeleton loading layout, and
  the vendored Lucide/Vivus attribution; note offline/CSP behavior.

## Complexity Tracking

No constitution violations. No new runtime dependencies, build tools, persistence,
provider changes, or backend changes are introduced; the only additions are small
vendored static assets with license notices and their tests.
