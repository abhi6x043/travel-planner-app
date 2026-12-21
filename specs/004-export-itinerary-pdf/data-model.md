# Data Model: Export Prepared Itinerary as PDF

**Feature**: `004-export-itinerary-pdf` | **Date**: 2026-12-20

This feature adds no persisted data and does not change the planning models. The entities
below describe the prepared plan that is exported, the rendered document metadata, the
client-side export state, and the bundled font asset.

## 1. Prepared Plan (existing `PlanResponse`, unchanged)

| Field | Type / constraints | Export use |
| --- | --- | --- |
| `trip.destination.name` | string | Document title and filename base. |
| `trip.destination.coordinates` | `{lat, lon}` | Not rendered directly; retained in the payload. |
| `trip.source_label` | string | Route section origin label. |
| `trip.route.distance_km` | number ≥ 0 | Route section, "Distance". |
| `trip.route.duration_hours` | number ≥ 0 | Route section, "Driving time". |
| `trip.attractions[]` | list of `{name, category, typical_hours, description}` | Attractions table. Empty -> explicit "No attractions returned" row. |
| `trip.suggested_days` | integer ≥ 1 | Trip-at-a-glance facts. |
| `trip.start_time`, `arrival_time`, `return_time` | strings | Timing section. |
| `trip.people` | integer ≥ 1 | Timing/budget facts. |
| `trip.costs` | `CostBreakdown` | Budget summary and cost breakdown table. |
| `trip.budget` | number \| null | Budget section; null -> "No budget set". |
| `trip.within_budget` | boolean \| null | Budget status text; null -> neutral. |
| `trip.least_possible_budget` | number | Budget section. |
| `itinerary` | string | Full day-by-day itinerary; parsed as the safe Markdown subset. Empty -> placeholder line. |
| `generation.provider`, `model_used`, `fallback` | literals/string/boolean | Document meta line. |
| `warnings[]` | list of strings | Notes and warnings section. Empty -> section omitted or explicit "No warnings" line. |
| `generated_at` | ISO datetime | Document meta line. |

Validation and defaulting remain owned by the existing Pydantic models. The export endpoint
accepts the same `PlanResponse` shape; it does not re-run planning and does not mutate the
plan.

## 2. Export Request

The HTTP request body for `POST /api/v1/plans/pdf` is the `PlanResponse` JSON above. No
wrapper object is required. The request is validated by the existing `PlanResponse` model;
invalid payloads produce the existing `422 validation_error` response.

## 3. Exported Document

| Field | Type / rule | Notes |
| --- | --- | --- |
| `filename` | string | `Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf`; destination sanitized; ASCII-safe header value; no CR/LF/quotes/path separators. |
| `export_date` | `date` | Defaults to the server's current UTC date; injectable for deterministic tests. |
| `page_size` | constant | A4 portrait, 18 mm margins. |
| `font` | constant | Liberation Sans regular/bold/italic/bold-italic, bundled under `travel_planner/api/fonts/`. |
| `sections` | ordered list | Header/meta, Trip at a glance, Route and timing, Budget, Attractions, Cost breakdown, Notes and warnings (when present), Your itinerary. |
| `page_count` | integer ≥ 1 | Determined by pagination; page numbers rendered in the footer. |
| `media_type` | constant | `application/pdf`. |

### Section content rules

| Section | Source | Missing/empty behaviour |
| --- | --- | --- |
| Header/meta | `trip.destination.name`, `generation`, `generated_at`, `export_date` | Destination falls back to "Your trip"; missing generation fields use neutral labels. |
| Trip at a glance | `trip` summary fields | Rows with null values use a dash or "Not set". |
| Route and timing | `trip.route`, `source_label`, times, people, days | Zero/empty values render as `0`/dash, never omitted silently. |
| Budget | `trip.costs.total_estimate`, `trip.budget`, `within_budget`, `least_possible_budget` | Null budget -> "No budget set". |
| Attractions | `trip.attractions` | Empty list -> "No attractions returned for this trip." |
| Cost breakdown | `trip.costs` | Always present; one-day trips omit hotel rows as in the UI. |
| Notes and warnings | `warnings` | Empty -> omit the section or show "No warnings"; implementation must be consistent and documented. |
| Your itinerary | `itinerary` Markdown | Empty/whitespace -> "No itinerary text was returned for this trip." |

### Formatting rules

- Money: `Rs.` + Indian digit grouping (e.g., `Rs. 1,50,000`); decimals only where the
  source value has a fractional part, matching the UI's `formatCurrency`.
- Numbers: up to one decimal for distances/durations; integers for days/people/nights.
- Percentages: `formatPercent`-equivalent (`10%`, `12.5%`).
- All text escaped for ReportLab XML markup before any `<b>`/`<i>` tags are added.
- Unsupported glyphs outside the bundled font's safe set are replaced with `?` by the
  endpoint; export always uses the direct PDF path, and print is only an explicit
  recovery action after a failure.

## 4. Export State (client-side, in `app.js`)

Extends the existing `state` object; no new persisted data.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `currentPlan` | object \| null | `null` | The plan last passed to `renderPlan`; cleared on reset/new trip. |
| `exportController` | `AbortController` \| null | `null` | Aborts the in-flight PDF request on reset/new trip/pagehide. |
| `exportRequestId` | integer | `0` | Monotonic token; stale responses are ignored. |
| `exportBusy` | boolean | `false` | True while a direct PDF export is in progress. |

### UI state transitions

| From | Trigger | Action | To |
| --- | --- | --- | --- |
| success (ready) | Activate `#export-plan` | Guard plan/busy; set busy, disable button, `aria-busy`, announce, start fetch. | exporting |
| exporting | Fetch succeeds | Read blob, trigger download, restore button, announce "PDF downloaded." | success (ready) |
| exporting | Fetch fails / non-OK | Restore button, show `#export-error` with Try again + Print instead, announce error. | success (error shown) |
| exporting | Reset/new trip/pagehide | Abort controller, increment request id, ignore late responses, clear busy/error. | idle / success (new plan) |
| success (error shown) | "Try again" | Clear error and restart export. | exporting |
| success (error shown) | "Print instead" | `printPlan()`; keep plan. | success (ready) |
| success (ready) | "Plan another trip" / start over | Abort any export, clear `currentPlan`, clear error, restore button. | idle |

### Invariants

- `#export-plan` is only reachable while `#plan-view` is visible (`body[data-state="success"]`).
- At most one direct export request is in flight; repeated clicks are ignored.
- A stale export response never triggers a download or changes UI after reset/new trip.
- The displayed plan and `currentPlan` are the same object/state; the export always sends
  the currently displayed plan.
- No export state survives a new plan; `renderPlan` resets the error and busy state.

## 5. Font Asset

| Field | Value / constraint |
| --- | --- |
| Family | Liberation Sans (metric-compatible with Arial). |
| Files | `LiberationSans-Regular.ttf`, `LiberationSans-Bold.ttf`, `LiberationSans-Italic.ttf`, `LiberationSans-BoldItalic.ttf`. |
| Location | `travel_planner/api/fonts/`. |
| License | SIL Open Font License 1.1; `OFL.txt` shipped alongside. |
| Registration | Registered once in `pdf.py` via ReportLab `TTFont`/`registerFontFamily`. |
| Coverage | Latin, Latin Extended, Greek, Cyrillic, common punctuation/currency. Unsupported glyphs render as `?`; print is an explicit recovery action only. |
| Network | None; files are local and bundled. |

## 6. No New Persistence

The export endpoint is stateless: it validates the posted plan, renders bytes, and returns
them. Nothing is written to disk, no database is touched, and the plan is not cached or
logged. The only filesystem access is reading the bundled font files at import/first use.
