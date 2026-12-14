# UI Contract: Travel Planner Web UI

**Feature**: `002-planner-web-ui` | **Date**: 2026-12-13

This contract defines the externally observable interface of the web UI: HTTP routes, DOM
hooks, state behaviour, the planning API it consumes, and the accessibility guarantees.
Implementation details may change as long as this contract and the specification remain true.

## 1. HTTP routes

| Method | Path | Response | Notes |
| --- | --- | --- | --- |
| `GET` | `/` | `200 text/html; charset=utf-8` | Serves `travel_planner/web/index.html`. Sets `Cache-Control: no-cache`. |
| `GET` | `/assets/styles.css` | `200 text/css; charset=utf-8` | Serves the stylesheet. |
| `GET` | `/assets/app.js` | `200 text/javascript; charset=utf-8` | Serves the ES module. |
| `GET` | `/health` | Existing JSON contract | Unchanged; may be used for an optional readiness indicator. |
| `POST` | `/api/v1/plans` | Existing `PlanResponse` | Consumed by the page; unchanged. |
| `GET` | `/docs`, `/redoc`, `/openapi.json` | Existing | Unchanged. |

All existing API routes keep their current paths, methods, payloads, and status codes. The
UI adds no data endpoints.

### Response headers for UI routes

- `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: no-referrer`
- `Cache-Control: no-cache` (development-friendly; assets may be revalidated)

No remote origins are permitted. The page must render with `file://`-style network isolation
for external hosts without losing functionality.

## 2. DOM contract

The document root carries `data-state="idle|preparing|success|error"`. Exactly one primary
region is visible at a time: `#trip-form`, `#preparation-view`, `#plan-view`, or
`#error-view`. Sections are hidden with the `hidden` attribute, not merely visually hidden.

### Required form controls

`#trip-form` posts through client JavaScript and must contain labelled controls:

| Selector | Name | Required | Constraints |
| --- | --- | --- | --- |
| `#destination` | `destination` | Yes | `maxlength="200"`, `autocomplete="off"`, described by helper text |
| `#days` | `days` | No | `type="number"`, `min="1"`, `step="1"` |
| `#start` | `start` | No | Time input or `pattern` for `HH:MM` |
| `#date` | `date` | No | `type="date"` |
| `#people` | `people` | No | `type="number"`, `min="1"`, `step="1"` |
| `#budget` | `budget` | No | `type="number"`, `min="0"`, `step="1"` |
| `#source` | `source` | No | `maxlength="200"` |

Provider and model selection (`location_provider`, `enrichment_provider`, `ai_provider`,
`model`) are intentionally not page controls; the UI relies on service configuration and does
not send these fields.

Additional required elements:

- `#submit-plan` — submit button with an accessible name.
- `#preferences` — trip-shaping section grouping optional controls; all controls remain visible and reachable without expanding a disclosure.
- `#form-error-summary` — validation summary with `role="alert"`, `tabindex="-1"`, and links/buttons that focus each invalid field.
- Every invalid control has `aria-invalid="true"` and an associated inline error element referenced by `aria-describedby`.

### Preparation view

| Selector | Requirement |
| --- | --- |
| `#preparation-view` | Visible immediately after a valid submit; carries `aria-busy="true"`. |
| `#travel-illustrations` | Contains at least four inline `<svg>` travel illustrations; `aria-hidden="true"`. |
| `#status-phrase` | Visible current phrase; `role="status"` and `aria-live="polite"`; text updates every 4 seconds. |
| `#long-wait` | Hidden initially; revealed after a long wait (target 20 s) with reassurance and no false progress percentage. |
| `#skeleton` | Contains plan-shaped placeholders in this order: route, budget, itinerary, attractions, costs. |
| `#cancel-request` | Button labelled to cancel/start over; aborts the request and returns to the form. |

### Plan view

| Selector | Content |
| --- | --- |
| `#plan-view` | Visible on success; `aria-busy="false"`. |
| `#plan-title` | Destination name; `tabindex="-1"` and receives focus after success. |
| `#plan-meta` | Generation source/model and generated time. |
| `#budget-banner` | Within-budget, over-budget with shortfall and least possible, or no-budget state. |
| `#warnings` | Informational fallback notice; `role="status"`, never styled as an error. |
| `#route-summary` | Distance and driving duration. |
| `#timing-summary` | Departure, arrival, return, suggested days, travellers. |
| `#attractions-list` | One item per attraction. |
| `#cost-table` | All returned cost lines; hotel row omitted when `nights === 0`. |
| `#itinerary` | Safe rendered itinerary. |
| `#new-trip` | Resets to the form without reloading. |
| `#app-status` | Polite live region announcing completion, e.g. "Your itinerary is ready". |

### Error view

| Selector | Content |
| --- | --- |
| `#error-view` | Visible on request failure. |
| `#error-title` | Plain-language heading. |
| `#error-message` | What happened and what to do. |
| `#retry-plan` | One-action retry using preserved values. |
| `#start-over` | Clears the failed request and returns to the form. |

## 3. State transition contract

```text
idle --submit (valid)--> preparing --success--> success
  |                         |    \--failure--> error
  |                         \--cancel-------> idle
  |--submit (invalid)--> idle (errors, focus summary)
success --new trip--> preparing
success --new trip / reset--> idle
error --retry--> preparing
error --start over--> idle
preparing --new submit--> preparing (previous request aborted)
```

Rules:

1. A valid submit immediately sets `data-state="preparing"`, shows the preparation view, starts the phrase timer with the first phrase, and starts the skeleton — all before the network response and within 500 ms.
2. Each request receives a unique increasing `requestId`. Completion, failure, or cancellation increments the id; any response whose id is not current is ignored.
3. Only one request may be in flight. The submit control is disabled while preparing.
4. Cancel, error, and reset clear all intervals and abort the in-flight request.
5. A failed request preserves the exact form values used, including optional trip-shaping values.
6. On success, the plan replaces the preparation view without a full page reload; the phrase timer stops; focus moves to `#plan-title`; `#app-status` announces completion politely.

## 4. Status phrase contract

- The phrase pool contains at least eight distinct, travel-relevant phrases defined in `app.js`.
- Rotation interval is 4000 ms; the first phrase is shown immediately.
- Phrases are truthful and limited to work the planner actually performs. Permitted examples: "Gathering destination details", "Finding the best routes", "Curating your itinerary", "Scouting hidden gems", "Balancing the budget", "Mapping the scenic drive", "Packing the plan", "Checking the details".
- Forbidden claims include live weather, hotel availability, bookings, traffic, or prices not present in the response.
- The visible phrase and the live-region text must match.

## 5. Planning API consumption

`POST /api/v1/plans` with JSON containing `destination` plus only the optional fields the
traveller supplied (trimmed; empty strings omitted). Expected success is `PlanResponse` from
`specs/001-planner-api/contracts/openapi.yaml`. The page must tolerate extra response fields.

### Error mapping

| Condition | UI treatment |
| --- | --- |
| Client validation fails | Stay in `idle`, show summary and inline errors, focus first invalid field, no request. |
| `422 validation_error` | Map `details[].field` to controls where possible; preserve form; focus summary; `canRetry=false` until input changes. |
| `500 planning_failed` | Show error view with retry; preserve form. |
| Network failure / connection lost | Show error view explaining the interruption with retry. |
| Request aborted by cancel | Return to `idle`; show no error. |
| Service returns fallback plan (`generation.fallback` or warnings) | Treat as success and show the fallback notice. |

## 6. Rendering and safety contract

- All API-provided strings and numbers are inserted with `textContent` or safe DOM APIs. No API value is assigned to `innerHTML`.
- Itinerary rendering: parse a safe Markdown subset where `#` lines become headings, `-`/`*`/`+`/numbered lines become lists, emphasis/code/links become their DOM equivalents, blockquotes and fenced code are preserved, pipe tables become accessible tables, and horizontal rules become `<hr>`. Inline HTML is displayed as text.
- Currency is displayed with an `Rs.` prefix and thousands separators derived from the returned numeric values. The UI performs no independent cost calculation, rounding, or buffer application.
- Coordinates, durations, and counts are displayed as received with light formatting only.
- Attraction descriptions that are empty are omitted rather than rendered as blank elements.
- Long itinerary text wraps; no horizontal scrolling of primary content at 320 px.

## 7. Accessibility contract

- Landmarks: one `header`, one `main`, and section headings in logical order.
- All inputs have persistent visible labels; placeholders are not labels.
- Focus is always visible with a high-contrast focus ring; focus order follows DOM order.
- Validation summary receives focus on invalid submit, then the first invalid field.
- Status changes use `aria-live="polite"`; completion uses the same politeness. No assertive live regions.
- Decorative SVG is `aria-hidden="true"` and `focusable="false"`; no emoji is used as a structural icon.
- Contrast: body text ≥4.5:1; large text ≥3:1; essential control boundaries and focus indicators ≥3:1 against adjacent colours.
- Keyboard-only users can complete the flow; the full-page target is not required.
- Touch targets for primary actions are at least 44×44 px.
- Under `prefers-reduced-motion: reduce`, looping SVG animations and the skeleton shimmer stop; status text rotation and all information remain available. No essential information is conveyed by motion alone.

## 8. Responsive contract

- Content is usable at 320 px, 375 px, 768 px, 1024 px, and 1440 px widths.
- Primary content never requires horizontal scrolling; tables/cost rows reflow or stack.
- Layout uses a mobile-first single column, with plan summary cards becoming multi-column at ≥900 px and a maximum content width near 1100 px.
- Controls remain comfortably tappable at small widths.

## 9. Visual design contract

- Visual decisions MUST come from the persisted `ui-ux-pro-max` design system at `design-system/travel-planner-ui/MASTER.md`, with the plan-view override at `design-system/travel-planner-ui/pages/plan.md` when it exists.
- The approved direction builds on Aurora UI with adventure-orange `#EA580C`, map-teal `#0891B2`, amber `#D97706`, and lime `#D8F36A`. The page uses a high-contrast ink hero (`#0A0F1A`), warm paper background (`#F3F0E9`), and off-white surfaces (`#FFFDF9`); this is a deliberate refinement of the persisted master for the user-requested sleek look.
- Typography uses an offline system sans-serif stack with an editorial display scale; no remote font requests.
- Use vector icons and illustrations only; no emoji as structural icons.
- Verify the skill's pre-delivery checklist: AA contrast, visible focus, hover transitions, reduced motion, and responsive checks at 320/375/768/1024/1440 px.
- Styling tasks MUST NOT start until the design-system master has been generated, and the implementing change MUST note which skill guidance was applied.

## 10. Non-goals

No authentication, saved trips, server-side rendering of results, offline result caching,
dark theme, localisation, push notifications, automatic itinerary export, or provider/model
selection controls in this contract.
