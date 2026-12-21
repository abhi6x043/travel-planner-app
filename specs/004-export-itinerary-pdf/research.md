# Research: Export Prepared Itinerary as PDF

**Feature**: `004-export-itinerary-pdf` | **Date**: 2026-12-20

## 1. Export mechanism

**Decision**: Generate the PDF on the existing Python backend with **ReportLab** (Platypus)
and expose it as `POST /api/v1/plans/pdf`. The frontend posts the prepared plan JSON and
downloads the returned bytes. If the plan contains scripts the bundled font cannot shape or
the endpoint fails, fall back to the browser's native print-to-PDF flow with a print
stylesheet.

**Rationale**:
- A direct download is the most faithful implementation of the user's request and the spec
  (FR-004, SC-002): the traveller clicks **Export PDF** and a file downloads without
  navigating away.
- The project already has a Python/FastAPI backend and a Python `unittest` suite. A
  server-side renderer is testable hermetically (PDF bytes, headers, parser, pagination)
  without adding a browser or Node test runner.
- ReportLab's Platypus handles tables, long-text wrapping, page breaks, repeating table
  headers, and page numbering — the exact layout needs of the plan view.
- The endpoint is same-origin and local, so the feature works offline and does not send
  trip data to any third party. No plan content is logged.
- The print fallback covers complex scripts (Indic, CJK, RTL, emoji) using the operating
  system's text engine, so FR-008 is met without bundling a shaping engine and multiple
  script fonts.

**Alternatives considered**:
- **Browser print-only (`window.print()` + print CSS)**: Zero dependencies and perfect
  Unicode/pagination, but it opens a print dialog and requires the traveller to choose
  "Save as PDF"; it does not directly download a file. Kept as the fallback, not the
  primary path.
- **Client-side jsPDF / pdf-lib + font**: Direct download with no backend change, but adds
  a large vendored JS library and font, manual pagination/layout code, and is hard to
  verify with the existing Python test suite. Complex script shaping is still limited.
  Rejected for the primary path.
- **WeasyPrint / HTML-to-PDF**: Good CSS support, but requires system libraries (Pango,
  Cairo, etc.) and is heavier to install across Linux/macOS/Windows. Rejected.
- **Re-run planning on export**: Simpler request (original `PlanRequest`), but slow,
  non-deterministic, and could produce a different plan than the one displayed, violating
  FR-006. Rejected.
- **Server-side plan cache / plan id**: Adds state, concurrency, and cleanup concerns for a
  single-user local app. Rejected.
- **Hand-rolled PDF with the standard library**: Avoids a dependency but cannot reliably
  handle tables, wrapping, pagination, and Unicode fonts. Rejected.

**Dependency note**: ReportLab is available under a BSD-style open-source license and is
cross-platform. The core planner's offline path (`planner.py`, `ai_planner.py`,
`location_service.py`) still requires only Python + `requests`; ReportLab is confined to
the web API layer.

## 2. PDF layout, fonts, and Unicode

**Decision**: Use ReportLab Platypus with A4 portrait pages, 18 mm margins, and bundled
**Liberation Sans** regular/bold/italic/bold-italic TTFs (SIL OFL 1.1) under
`travel_planner/api/fonts/`. Format money as `Rs.` with Indian digit grouping. Use the
browser print fallback for scripts outside the font's coverage or requiring complex
shaping (Devanagari, Tamil, other Indic scripts, CJK, Arabic/Hebrew, emoji).

**Rationale**:
- Liberation Sans is metric-compatible with Arial, permissively licensed (SIL OFL), and
  covers Latin, Greek, Cyrillic, and common typography (dashes, curly quotes, bullets).
  Bundling it makes output deterministic across machines and offline.
- ReportLab's built-in Helvetica is limited to WinAnsi and cannot render Greek/Cyrillic or
  all typographic characters. The rupee sign is not in WinAnsi, so the PDF uses `Rs.` to
  match the existing UI (`formatCurrency` in `app.js`).
- Platypus `Paragraph`/`LongTable` provide wrapping, `repeatRows`, `KeepTogether`, and
  page-break control; heading styles use `keepWithNext=True`; `splitLongWords=1` prevents
  overflow from long words/URLs.
- Indian grouping (`1,50,000`) matches the frontend's `Intl.NumberFormat("en-IN")`; a small
  Python helper avoids adding a locale/formatting dependency.

**Alternatives considered**:
- **Built-in Helvetica only**: No font assets, but limited coverage and forced print
  fallback for common non-Latin European text. Rejected.
- **DejaVu Sans / Noto Sans**: Broader coverage, but larger files and still no complex
  script shaping. Liberation Sans is smaller and sufficient for the safe set.
- **Rasterize the plan view with html2canvas + jsPDF**: Perfect visual fidelity and Unicode
  via the browser, but output is image-based (not selectable, larger files, pagination can
  cut lines) and adds a large frontend dependency. Rejected.
- **Bundle shaping fonts + HarfBuzz/uharfbuzz**: Correct complex-script shaping, but adds
  compiled dependencies and significant font weight for an English-first app. Rejected;
  the print fallback already uses the OS text engine.

**Safe-set detection**: The frontend's `planNeedsPrintFallback(plan)` stringifies the plan
and checks a conservative Unicode pattern (Latin, Latin Extended, Greek, Cyrillic, general
punctuation, currency, arrows, math, whitespace). Anything outside it — Indic, CJK, RTL,
emoji — uses `printPlan()`. The API endpoint additionally sanitizes unsupported characters
so direct API callers cannot crash the renderer, and documents the limitation.

## 3. API contract

**Decision**: `POST /api/v1/plans/pdf` accepts the prepared `PlanResponse` JSON (the same
shape returned by `POST /api/v1/plans`) and returns `application/pdf` with
`Content-Disposition: attachment; filename="Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf"`.
Add `export_failed` to `ErrorDetail.code`; validation errors continue to use the existing
`422 validation_error` handler.

**Rationale**:
- Posting the displayed plan guarantees the document matches what the traveller saw
  (FR-006), including warnings and fallback notes.
- No new persistence, session, or idempotency state; the endpoint is a pure function of the
  request body.
- Reusing `PlanResponse` avoids duplicating the trip/itinerary/cost schema and keeps the
  existing API models authoritative.
- A route-local `try/except` maps renderer failures to a clear `export_failed` JSON error
  instead of the generic `planning_failed` code.

**Alternatives considered**:
- **GET with query parameters**: Cannot carry the full plan safely; would require re-plan
  or server state. Rejected.
- **Accept original `PlanRequest`**: Re-runs the planner (slow, non-deterministic).
  Rejected.
- **Return the PDF from `POST /api/v1/plans` when an `Accept: application/pdf` header is
  sent**: Mixes concerns and complicates the existing contract/tests. Rejected.
- **Streaming response**: The PDF is small and generated in memory; `Response` with bytes is
  simpler and sets `Content-Length` directly.

**Filename rules**: Destination trimmed and sanitized (non-alphanumeric runs -> `-`,
collapsed, length-limited, fallback `Trip`), date in `YYYY-MM-DD` from the export date,
prefix `Travel-Plan-`. No CR/LF, quotes, or path separators. The header uses an ASCII-safe
`filename`; the frontend also has a local fallback builder.

## 4. Frontend download, CSP, and reset

**Decision**: Use `fetch` + `response.blob()` + a temporary `<a download>` with an object
URL. Prefer the server's `Content-Disposition` filename (`filename*` then `filename`),
falling back to the local filename builder. Guard the flow with an `AbortController` and a
monotonic `exportRequestId`. No CSP change is planned.

**Rationale**:
- Same-origin `fetch` is already allowed by `connect-src 'self'`.
- A temporary anchor with `download` triggers a file save without navigating away or
  reloading the page (FR-004).
- `AbortController` + request id ensures a new trip/reset cannot be overwritten by a stale
  export response (FR-016).
- The existing `state` object and `returnToForm` reset path can be extended without a new
  state machine.

**Alternatives considered**:
- **Hidden form POST with `target="_blank"`**: Avoids blob handling but opens a new tab and
  requires stuffing JSON into a form field. Rejected.
- **Data URL**: Size limits and memory overhead for large plans. Rejected.
- **Client-side generation**: See research §1. Rejected.
- **CSP change**: Expected to be unnecessary; if a browser blocks blob downloads under
  `default-src 'self'`, the implementation will verify and either use the print fallback or
  add `blob:` narrowly to the relevant directive with a test. No change is planned up
  front.

## 5. Print fallback and print CSS

**Decision**: Add `@media print` rules that show only `#plan-view`, hide the site chrome,
form, preparation view, error view, footer, and plan actions, and use white background/black
text with sensible page-break rules. `printPlan()` sets `document.title` to the export
filename before calling `window.print()` and restores it after `afterprint`/timeout.

**Rationale**:
- Covers complex scripts and endpoint failures without a second primary UI.
- The browser's text engine handles shaping, font fallback, and pagination correctly.
- The filename is carried into the print dialog through `document.title`.
- Print CSS is static and testable; no new dependency.

**Alternatives considered**:
- **No fallback**: Fails FR-011/FR-017 and the non-Latin edge case. Rejected.
- **Separate print preview page**: Extra route/state and more code; the plan view is already
  print-shaped. Rejected.
- **Hide the print fallback from the UI and only use it internally**: The traveller needs a
  retry path on failure; exposing "Print instead" is clearer. Rejected.

## 6. UX, accessibility, and state

**Decision**: Place `#export-plan` in a `.plan-actions` wrapper next to `#new-trip` inside
`.plan-head`. The button is only rendered inside `#plan-view` (success state). While
exporting, disable it, set `aria-busy="true"`, change the label to "Preparing PDF...", and
announce progress via a polite live region. On failure, show `#export-error` with "Try
again" and "Print instead". Clear the error and abort in-flight work on new trip/reset.

**Rationale**:
- Matches the existing plan header action pattern and the design system's button styles.
- Meets FR-001/FR-002 (visibility), FR-010 (busy/duplicate suppression), FR-011 (retry),
  FR-012/FR-013 (keyboard/announcements), and FR-014 (responsive).
- Reuses the existing `announce()` helper and focus-visible styles.

**Alternatives considered**:
- **Place the button in the global header**: Visible before a plan exists; violates
  FR-001/FR-002. Rejected.
- **Use a toast only**: Less discoverable and harder to associate with the plan; inline
  status/error is clearer. Rejected.
- **Disable the button permanently after one export**: Unnecessarily restrictive; repeated
  exports of the same plan are allowed when not busy.

## 7. Testing and documentation strategy

**Decision**: Add `tests/test_api_export.py` and `tests/test_pdf_itinerary.py`, update
`tests/test_web_ui.py` with static UI contracts, and update `README.md`. Keep all tests
hermetic (no network/LLM/browser).

**Rationale**:
- Endpoint tests verify status, headers, PDF magic bytes, filename, validation errors, and
  pagination for a long itinerary.
- Parser/formatting unit tests verify content mapping and escaping without needing a PDF
  text extractor.
- Static UI tests match the existing pattern from feature 003 (no browser automation) and
  cover the button, fetch/download wiring, print fallback, reset, and safety constraints.
- Manual quickstart covers visual PDF quality, download UX, print dialog, keyboard, screen
  reader, and responsive behaviour.

**Alternatives considered**:
- **Playwright/Selenium**: Real browser coverage but adds a heavy, non-hermetic dependency;
  rejected by the constitution's hermetic test requirement.
- **pypdf/pdfminer for text extraction**: Extra test dependency; parser tests plus manual
  inspection cover content mapping. Rejected.
- **Node-based JS tests**: Adds a Node test runner outside the `unittest` workflow.
  Rejected.
