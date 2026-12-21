# Export Contract: Prepared Itinerary PDF

**Feature**: `004-export-itinerary-pdf` | **Date**: 2026-12-20

This contract defines the new API endpoint, the shipped browser interface, and the
print-fallback behaviour. It is verified by `tests/test_api_export.py`,
`tests/test_pdf_itinerary.py`, `tests/test_web_ui.py`, and the manual scenarios in
`quickstart.md`. The existing planning API (`POST /api/v1/plans`, `POST
/api/v1/trip-summary`, `GET /health`) is unchanged.

## 1. API contract

### `POST /api/v1/plans/pdf`

Renders a previously prepared plan as a PDF attachment. The request body is the same
`PlanResponse` JSON returned by `POST /api/v1/plans`; the endpoint does not re-run
planning.

| Property | Requirement |
| --- | --- |
| Request method/path | `POST /api/v1/plans/pdf` |
| Request content type | `application/json` |
| Request body | `PlanResponse` (`trip`, `itinerary`, `generation`, `warnings`, `generated_at`). Validated by the existing model. |
| Success status | `200 OK` |
| Success content type | `application/pdf` |
| Success headers | `Content-Disposition: attachment; filename="Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf"`, `Content-Length` |
| Body | A valid PDF document beginning with `%PDF-` and ending with `%%EOF`. |
| Validation failure | `422` with the existing `ErrorResponse` shape and `code: "validation_error"` (FastAPI's existing handler). |
| Rendering failure | `500` with `ErrorResponse` `code: "export_failed"`, message `"The PDF could not be created"`, no plan content in the response or logs. |
| Logging | INFO on success with duration; WARNING/ERROR on failure with reason; never log the plan body, itinerary, warnings, or destination. |
| Privacy | Same-origin local call; no third-party requests; no telemetry. |
| CSP | No change required; `connect-src 'self'` already permits the fetch. |

**Filename rules**:
- Prefix `Travel-Plan-`; destination sanitized to ASCII letters/digits/`-` (other runs
  replaced with `-`, collapsed, trimmed, length-limited); fallback `Trip` when empty.
- Date is the export date in `YYYY-MM-DD` (server UTC by default; injectable in tests).
- Header value is ASCII-safe and contains no CR/LF, quotes, or path separators.
- Example: `Travel-Plan-Goa-2026-12-20.pdf`.

**Error response example** (500):
```json
{
  "error": {
    "code": "export_failed",
    "message": "The PDF could not be created",
    "details": []
  }
}
```

**OpenAPI**: The endpoint appears in the generated schema with tag `Planning`, a summary
such as "Render a prepared plan as a PDF", the `PlanResponse` request body, and a documented
`application/pdf` 200 response. The live OpenAPI schema is authoritative; the historical
`specs/001-planner-api/contracts/openapi.yaml` snapshot is not edited.

## 2. PDF document contract

The exported document MUST contain the same trip information as the plan view for the same
plan, in this order:

1. Header: "Travel Planner" eyebrow, destination title, generation/model/fallback meta,
   generated timestamp, and export date.
2. Trip at a glance: destination, origin, distance, duration, travellers, days/nights,
   start/arrival/return times, budget status, least possible budget.
3. Route and timing.
4. Budget summary.
5. Attractions table (name, category, typical hours, description), or an explicit
   "No attractions returned for this trip." line.
6. Cost breakdown table (distance, fuel, food, hotel when nights > 0, subtotal, rounded
   costs, buffer, total estimate, trip days, nights, travellers, and cost details), with
   the total emphasized.
7. Notes and warnings, when present.
8. Your itinerary: full day-by-day text rendered from the safe Markdown subset (headings,
   paragraphs, unordered/ordered lists, blockquotes, horizontal rules, fenced code blocks,
   tables with a divider row, and inline bold/italic/strike/code/links). Empty text shows
   "No itinerary text was returned for this trip."

**Layout requirements**:
- A4 portrait, 18 mm margins, readable body text (roughly 9.5-10 pt), clear section
  headings, page numbers and a footer on every page.
- Tables repeat their header row across pages; long cells wrap; rows do not split across
  pages where avoidable; long tables and itineraries paginate without clipping or
  truncation.
- Special characters, common typography, Greek/Cyrillic, and `Rs.` amounts render
  correctly with the bundled Liberation Sans fonts. Unsupported glyphs are replaced with
  `?` rather than crashing; export always uses the direct PDF path so its format does not
  depend on browser print settings.
- All plan text is escaped before ReportLab markup is applied; raw `<`, `>`, `&`, and
  quotes in plan text appear literally and cannot inject markup.
- Missing optional sections never cause a failure.

## 3. UI DOM contract

Inside `#plan-view` (success state only):

```html
<div class="plan-head">
  <div class="plan-head-copy">...</div>
  <div class="plan-actions">
    <button id="export-plan" class="button button-primary" type="button">
      <span>Export PDF</span>
      <svg class="button-icon" ... aria-hidden="true" focusable="false">...</svg>
    </button>
    <button id="new-trip" class="button button-ghost button-ghost--dark" type="button">
      Plan another trip
    </button>
  </div>
</div>
<p id="export-status" class="visually-hidden" role="status" aria-live="polite"></p>
<div id="export-error" class="notice export-error" role="status" aria-live="polite" hidden>
  ...
  <button id="export-retry" type="button">Try again</button>
  <button id="export-print" type="button">Print instead</button>
</div>
```

Requirements:
- `#export-plan` is inside `#plan-view`, so it is hidden in `idle`, `preparing`, and `error`
  states (FR-001/FR-002). It is not present in the form or global header.
- The button has an accessible name containing "Export PDF"; the icon is decorative
  (`aria-hidden="true"`, `focusable="false"`).
- `#export-status` is a polite live region; `#export-error` is hidden until a failure,
  contains the plain-language message plus "Try again" and "Print instead" actions, and its
  appearance is announced politely through the status region (no assertive interruption).
- `.plan-actions` wraps on narrow viewports; all controls meet the existing 44 px touch
  target and `:focus-visible` styles.
- No inline event handlers or inline styles are introduced; `app.js` wires the controls by
  id. No `innerHTML`, `insertAdjacentHTML`, or `document.write` is added.

## 4. Export behaviour contract

- **Ready**: after `renderPlan(plan)` succeeds, `state.currentPlan` holds the displayed
  plan, `#export-plan` is enabled, and any previous export error is cleared.
- **Activate**:
  - If there is no `currentPlan` or an export is already busy, do nothing.
  - Set `state.exportBusy = true`, disable the button, set
    `aria-busy="true"`, change the label to "Preparing PDF..." (with a busy indication),
    hide `#export-error`, announce "Preparing your PDF.", and POST the plan JSON to
    `/api/v1/plans/pdf` with an `AbortController`.
- **Success**: read the response blob, determine the filename (prefer
  `Content-Disposition` `filename*` then `filename`; fall back to the local
  `Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf` builder), trigger a download via a temporary
  `<a download>` + object URL (revoke after use), restore the button, set `exportBusy =
  false`, and announce "PDF downloaded." The page does not navigate, reload, or lose the
  plan.
- **Failure**: restore the button, set `exportBusy = false`, show `#export-error` with a
  plain-language message ("We could not create the PDF. Your plan is still here.") and the
  two actions, and announce politely. "Try again" clears the error and restarts; "Print
  instead" calls `printPlan()`.
- **Duplicate suppression**: while `exportBusy` is true, repeated activations are ignored
  and the button is disabled.
- **Reset/new trip/pagehide**: abort the controller, increment `exportRequestId`, ignore
  late responses, clear `currentPlan`, hide the error, restore the button/label, and reset
  busy state. A stale export can never download or update UI for a different trip.
- **Print fallback (explicit)**: **Print instead** after a failure calls `printPlan()`,
  which sets `document.title` to the export filename, calls `window.print()`, and restores
  the title on `afterprint` or a timeout. If `window.print` is unavailable or throws, show
  the same error/retry path. Export never switches to print automatically.

## 5. Print stylesheet contract

`@media print` rules MUST:
- Hide the site header, hero, `#trip-form`, `#preparation-view`, `#error-view`, footer, and
  `.plan-actions` (including `#export-plan` and `#new-trip`).
- Show `#plan-view` only, with white background and dark text; remove shadows, gradients,
  and decorative backgrounds that waste ink.
- Set `@page { margin: 16mm; }`, avoid breaking inside headings/summary cards/table rows,
  repeat table headers (`thead { display: table-header-group; }`), and allow long
  sections/tables to paginate.
- Keep the document readable when printed to paper or saved as PDF; no remote resources
  are loaded.

## 6. Security, privacy, and safety contract

- The export request goes only to the same-origin `/api/v1/plans/pdf`; no third-party
  hosts, CDNs, fonts, or telemetry.
- No plan content is logged; server logs contain only route, status, duration, and failure
  reason.
- All plan text is escaped before PDF markup; a plan containing `<script>`, `&`, quotes, or
  markup-like text renders literally and never injects ReportLab XML tags.
- The filename header is sanitized; no header injection via destination.
- No server-side persistence: the posted plan is rendered in memory and discarded.
- The bundled fonts are local OFL files with the license shipped; no remote font fetch.
- The print fallback uses only the already-rendered DOM and local CSS.

## 7. Preserved behaviour contract

- Existing plan rendering (route, timing, budget, warnings, attractions, costs, safe
  Markdown itinerary), error view, retry with preserved inputs, start over, plan another
  trip, and request isolation are unchanged.
- Existing `POST /api/v1/plans` request/response contract, validation errors, and
  fallback/warning behaviour are unchanged.
- Existing accessibility guarantees remain: labels, keyboard reachability, visible focus,
  44 px targets, polite announcements, no focus theft, 375-1440 px responsive layout.
- The export button is an additive action; it does not replace or reorder the existing
  "Plan another trip" action.
