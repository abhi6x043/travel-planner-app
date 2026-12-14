# Quickstart Validation: Travel Planner Web UI

**Feature**: `002-planner-web-ui` | **Date**: 2026-12-13

Runnable checks that prove the feature works end-to-end. Contracts live in
[`contracts/ui-contract.md`](./contracts/ui-contract.md) and state/field details in
[`data-model.md`](./data-model.md). Implementation belongs in `tasks.md`; this guide is only
for setup, verification, and expected outcomes.

## Prerequisites

- Python 3.10+ with project dependencies installed (`pip install -r requirements.txt`)
- A modern browser (Chrome, Edge, Firefox, or Safari)
- No Node.js, network access, or live LLM is required for the mock scenarios
- Optional: a local Ollama/llama.cpp instance for the live fallback scenario

## Setup

```bash
pip install -r requirements.txt
```

Generate or verify the `ui-ux-pro-max` design system used for the UI:

```bash
python3 .opencode/skills/ui-ux-pro-max/scripts/search.py \
  "travel planning tool modern light friendly consumer" \
  --design-system --persist -p "Travel Planner UI" --output-dir .
```

Expected: `design-system/travel-planner-ui/MASTER.md` exists, and the plan page override is
present or regenerated with `--page "plan"`. Styling should match the master's palette,
typography, spacing, effects, and anti-patterns; the full workflow is recorded in
[`plan.md`](./plan.md#design-intelligence-with-ui-ux-pro-max-required-workflow).

Run the tests and linter:

```bash
python3 -m unittest discover -s tests -v
ruff check .
```

## Run the UI (offline-safe)

Start the service with mock providers so every run is deterministic:

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock TP_AI_PROVIDER=mock python3 serve.py
```

Open <http://127.0.0.1:8000/>.

### HTTP smoke checks

```bash
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:8000/
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:8000/assets/styles.css
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:8000/assets/app.js
curl -s http://127.0.0.1:8000/health
```

Expected: `200 text/html`, `200 text/css`, `200 text/javascript`, and a health JSON body with
`"status":"ok"`. Existing `/docs`, `/redoc`, and `/api/v1/plans` must still work.

Run the focused UI test module after implementation:

```bash
python3 -m unittest tests.test_web_ui -v
```

Expected: serving and static-contract tests pass without network or a browser.

## Scenario 1 — Immediate, lively preparation state

1. Enter `Munnar` in the destination field.
2. Select **Build my trip**.

Expected, within 500 ms:

- The form is replaced by the preparation view (no blank or frozen screen).
- At least four travel-themed illustrations are visible and moving (plane/route, map pin/compass, car/road, suitcase).
- The first phrase is visible immediately and changes about every four seconds among at least eight phrases such as "Gathering destination details", "Finding the best routes", and "Curating your itinerary".
- Skeleton placeholders for route, budget, itinerary, attractions, and costs are visible.
- The submit control is no longer actionable; a cancel/start-over control is available.
- No horizontal scrolling at 375 px width.

## Scenario 2 — Plan replaces skeleton in place

Wait for the response.

Expected:

- The skeleton is replaced by the real plan without a full page reload.
- Focus moves to the plan heading; the change is announced politely.
- Destination, origin, distance, driving duration, departure/arrival/return times, suggested days, travellers, attractions, cost breakdown, generation source, and generated time are present.
- All displayed money figures match the API response; no values are recalculated.
- No visible layout jump when content appears.

Confirm the same values directly from the API if desired:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination":"Munnar"}' | python3 -m json.tool
```

## Scenario 3 — Optional trip-shaping controls and budget

1. In **Shape the trip**, enter or select: 2 days, departure `06:30`, 3 travellers, budget `1`, and source `13.0,77.0`. Provider and model controls are intentionally absent.
2. Submit.

Expected:

- The returned plan reflects those values.
- The budget banner states the budget is not achievable, shows the least possible cost and shortfall, and remains readable.
- A one-day trip omits the hotel row and shows zero nights rather than a misleading charge.
- With a very large budget, the banner reports "within budget" and the spare amount.

## Scenario 4 — Fallback is a success, not an error

Stop the mock server and restart it with an intentionally unavailable local LLM:

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock \
TP_AI_PROVIDER=ollama TP_OLLAMA_URL=http://127.0.0.1:9 \
TP_AI_TIMEOUT=2 TP_REQUEST_TIMEOUT=2 python3 serve.py
```

Submit a destination.

Expected:

- A plan still appears using the template itinerary.
- A calm informational notice explains the fallback and shows which generation source was used.
- The notice is not styled as a failure and a retry is not required.

## Scenario 5 — Validation, failure, and retry

Validation:

1. Submit an empty destination.
2. Enter invalid values (days `0`, people `0`, departure `25:00`, budget `-1`, source `200,0`).

Expected: no request is started; an error summary receives focus and identifies each field;
inline messages appear; correcting the input clears the error.

Failure and retry:

1. Use valid input and submit.
2. Stop the server before the response arrives, or simulate a network failure in the browser devtools.
3. Observe the error view.

Expected: a plain-language error appears, the form values are preserved, and **Retry** starts
one new request without retyping. **Start over** returns to the form with values intact.

## Scenario 6 — Accessibility and responsive behaviour

- **Keyboard only**: Tab to every control, submit with Enter/Space, cancel while preparing, and reach the plan. Focus must always be visible.
- **Screen reader**: confirm the rotating phrase and completion message are announced politely, not assertively, and that decorative illustrations are silent.
- **Reduced motion**: enable the OS/browser reduced-motion preference and submit. Illustrations and shimmer stop, but the current phrase, skeleton structure, and all information remain available and no essential meaning is lost.
- **Viewports**: check 320, 375, 768, 1024, and 1440 px. No primary content requires horizontal scrolling.
- **Contrast**: primary/secondary text meets 4.5:1 and focus/control boundaries meet 3:1 in the light theme.
- **XSS safety**: submit a destination such as `<img src=x onerror=alert(1)>` and confirm the payload is shown as text, never executed.

## Scenario 7 — Stale responses and cancellation

1. Submit a trip, then cancel and submit a different destination while the first request is still running.
2. Optionally throttle the network so the first response arrives late.

Expected: only the newest destination's plan is shown; the cancelled request produces no
error and never overwrites the newer result; timers stop and no repeated messages continue.

## Exit criteria

- UI smoke checks return the expected statuses and content types.
- All quickstart scenarios pass in a modern browser at the listed widths.
- `python3 -m unittest discover -s tests -v` and `ruff check .` pass.
- Existing API and CLI behaviour is unchanged.
