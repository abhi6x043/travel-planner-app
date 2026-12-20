# Quickstart: Unified Trip Flow & Sequential Loading

**Feature**: `003-unified-trip-flow` | **Date**: 2026-12-20

Runnable validation scenarios for the refined web UI. Implementation details and exact
markup/behaviour belong to [data-model.md](./data-model.md) and
[contracts/ui-contract.md](./contracts/ui-contract.md).

## Prerequisites

- Repository root: `/home/abhi/Documents/Projects/travel-planner` (or your checkout).
- Python 3.10+ with project dependencies installed (`pip install -r requirements.txt`).
- No network, LLM, or browser automation is required for the automated checks.

## 1. Automated checks (hermetic)

Run the UI serving/static-contract tests first, then the full suite and linter:

```bash
python3 -m unittest tests.test_web_ui -v
python3 -m unittest discover -s tests -v
ruff check .
```

Expected outcomes:
- `tests.test_web_ui` passes and covers the unified section, single stage, sequencing/sync
  hooks, reduced-motion fallback, vendor asset serving/licenses, security headers, and
  absence of external URLs/emoji/unsafe HTML rendering.
- Full suite and `ruff` pass.

## 2. Run the UI locally with offline-safe providers

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock TP_AI_PROVIDER=mock python3 serve.py
```

Open <http://127.0.0.1:8000/>.

## 3. Manual validation scenarios

### A. Single unified trip section
1. Load `/` in a desktop viewport.
2. Confirm the destination field and all optional controls (start date, leave-at time,
   days, travellers, budget, starting-from) appear inside one visually unified section with
   a single "Build my trip" submit button.
3. Confirm there is no separate "Shape the trip" card/section and no `01 / 02` step label.
4. Enter only a destination and submit; confirm the plan arrives with defaults.
5. Reopen, enter a destination plus optional values (e.g. 3 days, 2 travellers, budget
   `30000`), submit, and confirm the returned plan reflects them.
6. Submit with an invalid field (e.g. destination blank or days `0`); confirm the error is
   shown inline and in the error summary, focus moves appropriately, and no request starts.

### B. Sequential animation + synced phrases + lower skeleton
1. Submit a valid trip against the local mock service. To observe the loading view long
   enough, optionally throttle the network in browser devtools or point the UI at a slow
   local service; the loading view itself must appear immediately.
2. Confirm the top area shows exactly **one** line diagram at a time (no grid/row of
   illustration cards).
3. Watch the diagram draw stroke-by-stroke; when it changes to the next diagram, confirm the
   status phrase changes at the same moment and matches that stage (see the stage table in
   `data-model.md`).
4. Let the sequence run long enough to wrap; confirm it loops calmly with still only one
   stage visible.
5. Confirm below the animation/phrase area there is a visible loading label and the
   itinerary-shaped skeleton (`route`, `budget`, `itinerary`, `attractions`, `costs`), not
   beside the animation.
6. When the plan arrives, confirm the loading view is replaced in place by the plan with no
   full reload.

### C. Cancel and isolation
1. Start a request, then activate "Cancel and edit" mid-stage.
2. Confirm the animation stops, the loading view closes, the form returns with inputs
   preserved, and no stage/phrase updates occur afterward.
3. Start a new request while another is in flight (where possible) and confirm stale
   stages/results never replace the current trip.

### D. Reduced motion
1. Enable reduced motion (OS setting or devtools "Emulate CSS media feature
   `prefers-reduced-motion: reduce`").
2. Submit a trip and confirm line diagrams appear fully drawn without stroke-draw or
   transition motion; the stage and phrase still update together at the readable interval,
   and the skeleton remains visible/static.

### E. Offline / asset fallback
1. Load the page once, then disconnect network access (keep the local service reachable,
   e.g. devtools offline with localhost allowed, or block the vendored Vivus request).
2. Submit a trip and confirm the app still completes to the plan view; with Vivus blocked,
   the line icon renders fully drawn and the phrase/skeleton still communicate progress.
3. Confirm devtools network shows no requests to remote origins (only same-origin
   `/api/v1/plans` and local assets).

### F. Accessibility, keyboard, and responsive
1. Navigate the whole flow with keyboard only; confirm visible focus, labelled controls,
   reachable steppers/chips/submit/cancel/retry, and no focus theft when the stage/phrase
   changes or when the plan replaces the skeleton.
2. With a screen reader, confirm phrase changes are announced politely and the plan-ready
   announcement still fires; the animation/skeleton are not announced as content.
3. Test at 375 px and 1440 px widths; confirm the unified section and the top/lower loading
   zones remain readable with no horizontal scrolling for primary content.
4. Check text/control contrast in the existing light theme remains AA.

### G. Licensing and vendored assets
1. Request `/assets/vendor/vivus.module.js`, `/assets/loading-stages.js`, and the files
   under `/assets/vendor/licenses/`; confirm each returns 200 with UI security headers.
2. Confirm `Lucide-LICENSE.txt` contains the Lucide ISC notice (and Feather MIT notice),
   `Vivus-LICENSE.txt` contains the MIT notice, and `ATTRIBUTION.md` names both with
   versions/licenses.
3. Confirm the page footer or adjacent notice visibly attributes the loading artwork with
   relative links to those local license files.
4. Confirm no remote URLs appear in the served HTML/CSS/JS and no telemetry requests are
   made.
