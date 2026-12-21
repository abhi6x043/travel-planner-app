# Implementation Plan: Export Prepared Itinerary as PDF

**Branch**: `004-export-itinerary-pdf` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Note**: This plan records the design decisions and artifacts produced by `/speckit.plan`.

## Summary

Add an **Export PDF** action to the prepared plan view. The frontend posts the currently
displayed plan to a new same-origin endpoint, `POST /api/v1/plans/pdf`, which renders a
multi-page A4 PDF with ReportLab and returns it as an attachment. The document mirrors the
plan view: title and generation metadata, route and timing, budget, attractions, cost
breakdown, warnings/notes, and the full day-by-day itinerary, preserving headings, lists,
tables, and inline formatting. The filename includes the destination and export date. The
button appears only in the success state, shows a busy state, suppresses duplicate exports,
and preserves the plan on failure. If the plan contains scripts the bundled PDF font cannot
shape correctly (Indic, CJK, RTL, emoji) or the endpoint fails, the UI falls back to the
browser's native print-to-PDF flow with a print stylesheet. No frontend library, build step,
or telemetry is added; the core planner and its offline path are unchanged.

## Technical Context

**Language/Version**: Python 3.10+ backend; evergreen-browser HTML5, CSS3, and ES2020
JavaScript frontend (existing `type="module"` script); no transpiler or bundler.

**Primary Dependencies**: Existing FastAPI/Starlette/Uvicorn. New `reportlab` (BSD-style
open-source license) for PDF generation. Bundled Liberation Sans TTFs (SIL Open Font
License 1.1) for deterministic Latin, Greek, and Cyrillic text. No frontend PDF library, no
npm/package-manager step, no framework runtime.

**Storage**: None. The prepared plan already lives in browser memory; the export endpoint
renders the posted plan and returns bytes. No server-side plan storage or session state.

**Testing**: `unittest` with `fastapi.testclient.TestClient` for the endpoint and PDF
bytes; unit tests for the itinerary Markdown parser, inline markup, filename sanitization,
and Indian cost formatting; static contract assertions in `tests/test_web_ui.py` for the
button, fetch/download wiring, busy/error states, reset behaviour, print fallback, and print
CSS. Manual browser validation via quickstart. No network, LLM, or browser-automation
dependency in the suite.

**Target Platform**: Linux, macOS, or Windows developer/single-user machine; modern Chrome,
Edge, Firefox, and Safari; viewports 320-1440 px; offline after the local service is
running.

**Project Type**: Single project, web application (existing Python backend plus static
frontend).

**Performance Goals**: A typical one-to-five-day plan generates and returns a PDF in under
2 seconds on a typical developer machine; the download begins within 5 seconds of
activation (spec SC-002); the export control is visible within 1 second of the plan view
(SC-001); long itineraries paginate without truncation; the print fallback opens within 1
second.

**Constraints**: Same-origin only; CSP stays `default-src 'self'` with `connect-src 'self'`
and no `unsafe-inline`; no telemetry and no plan content in logs; all plan text escaped
before PDF markup; no server-side plan storage; no new frontend dependency; preserve the
existing `POST /api/v1/plans` contract, plan rendering, error handling, and reset flow;
direct PDF for Latin/Greek/Cyrillic text, print fallback for complex scripts; README and
tests updated in the same change.

**Scale/Scope**: One interactive page and one new endpoint; single-user local usage; one
new backend renderer plus a Markdown-to-PDF helper; one new test module plus updates to the
existing UI contract tests; no changes to planning, providers, cost logic, or configuration.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Constraint | Assessment |
| --- | --- |
| I. Graceful Degradation (NON-NEGOTIABLE) | PASS. Export is local and does not touch planning. If PDF rendering fails or the plan uses complex scripts, the UI falls back to browser print-to-PDF; the plan stays on screen with a retry path. The core planner's offline path (Python + `requests`) is unchanged. |
| II. Modular Provider Architecture | PASS. PDF rendering is a pure API-layer module; no provider, planner, or orchestration interface changes. |
| III. Spec-Driven Development | PASS. Work is specified under `specs/004-export-itinerary-pdf/` with spec, plan, research, data model, contract, and quickstart; implementation follows `tasks.md`, and README is updated in the same change. |
| IV. Test-First Quality Gates (NON-NEGOTIABLE) | PASS. New endpoint, parser, and UI contract tests are written first; tests are hermetic (no network/LLM/browser); full suite plus `ruff` remain merge gates. |
| V. Deterministic, Transparent Cost Estimation | PASS. No cost logic or values change; the PDF reads `CostBreakdown` exactly as the plan view does. |
| Stack: Python 3.10+, minimal dependencies | PASS with justified deviation. `reportlab` is added for direct PDF generation; the core planner still needs only Python + `requests`, and no frontend library or build step is added. Justification in Complexity Tracking. |
| Configuration: `TP_*` env vars with safe fallbacks | PASS. No new configuration; the endpoint uses existing logging only. |
| I/O discipline | PASS. The PDF is returned over HTTP; diagnostics use `logging` to stderr; no stdout changes. |
| Data privacy: no telemetry | PASS. The plan is posted only to the same-origin service; no third-party requests; plan content is not logged. |
| Accessibility and responsiveness | PASS. Export is a labelled, keyboard-reachable button with visible focus; busy/success/failure states are announced politely; the action row wraps at small widths; the print fallback is keyboard reachable. |

Post-design re-check: PASS. The design adds one backend renderer, one same-origin endpoint,
one font bundle with its license, one frontend action, print CSS, and tests/docs. No
provider, persistence, telemetry, cost, configuration, or planning-contract changes are
introduced.

## Project Structure

### Documentation (this feature)

```text
specs/004-export-itinerary-pdf/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/
│   └── export-contract.md   # Phase 1 output (/speckit.plan command)
├── checklists/
│   └── requirements.md  # Spec quality checklist (already created)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created here)
```

### Source Code (repository root)

```text
travel_planner/
  api/
    app.py                 Add POST /api/v1/plans/pdf; call the renderer; map export errors
    schemas.py             Add `export_failed` to ErrorDetail.code (if used)
    pdf.py                 New: PDF document builder, styles, layout, filename, font registration
    pdf_itinerary.py       New: minimal Markdown -> ReportLab flowables (headings, lists, tables, quotes, code, inline)
    fonts/
      LiberationSans-Regular.ttf
      LiberationSans-Bold.ttf
      LiberationSans-Italic.ttf
      LiberationSans-BoldItalic.ttf
      OFL.txt              SIL Open Font License 1.1 notice
  web/
    index.html             Add export button and status/error region inside #plan-view
    assets/
      app.js               Add current-plan state, export handler, fetch/download, print fallback, reset
      styles.css           Add plan action layout, export status/error styles, @media print rules
tests/
  test_api_export.py       New: endpoint contract, PDF bytes, filename, errors, long itinerary
  test_pdf_itinerary.py    New: Markdown parser, inline markup, cost formatting, escaping
  test_web_ui.py           Update: export DOM/JS contract, print CSS, reset, no unsafe HTML/external URLs
requirements.txt           Add reportlab
README.md                  Document export, endpoint, filename, fallback, font license
```

**Structure Decision**: Keep the existing single-project layout. PDF generation lives in
the API package as a pure renderer (`pdf.py` + `pdf_itinerary.py`) called by a new route in
`app.py`. Fonts are bundled under `travel_planner/api/fonts/` so output is deterministic
and offline. The frontend remains build-free static assets; the export action is wired in
`app.js` and styled in `styles.css`.

## Design Overview

### API: render a prepared plan

- Add `POST /api/v1/plans/pdf` in `app.py`.
- Request body: the prepared `PlanResponse` JSON already displayed by the UI (`trip`,
  `itinerary`, `generation`, `warnings`, `generated_at`). Do **not** re-run planning; the
  document must match the displayed plan (FR-006).
- Response: `200 application/pdf` with
  `Content-Disposition: attachment; filename="Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf"`
  and `Content-Length`. On invalid input, FastAPI returns the existing `422
  validation_error`; on rendering failure, return `500` with `ErrorResponse` code
  `export_failed` and a plain-language message.
- Add `export_failed` to the `ErrorDetail.code` literal and use a route-local `try/except`
  so PDF failures do not reuse `planning_failed`.
- Do not log the plan body; log only success/failure and duration at INFO/WARNING.
- The endpoint is same-origin and needs no CSP change; `connect-src 'self'` already allows
  the fetch.

### PDF renderer

- `render_plan_pdf(plan: PlanResponse, *, export_date: date | None = None) -> bytes`:
  - A4 portrait, 18 mm margins, document title/author/subject metadata, page numbers in the
    footer.
  - Register Liberation Sans regular/bold/italic/bold-italic from
    `travel_planner/api/fonts/` once; use it for all text so Latin, Greek, Cyrillic,
    punctuation, and currency text render consistently.
  - Format money as `Rs.` with Indian digit grouping (e.g., `Rs. 1,50,000`), matching the
    UI; do not depend on the rupee glyph.
  - Sections: document header (eyebrow, destination, generation/meta, export date), "Trip at
    a glance" facts, "Route and timing", "Budget", "Attractions" table, "Cost breakdown"
    table, "Notes and warnings" (when present), and "Your itinerary".
  - Use `Paragraph`/`LongTable` with `repeatRows=1`, `KeepTogether` for small blocks, and
    heading styles with `keepWithNext=True`; long tables and paragraphs paginate without
    clipping. Set `splitLongWords=1` for long words/URLs.
  - Missing optional sections render a clear "No attractions returned" / "No warnings" /
    "No itinerary text was returned" line rather than failing (FR-018).
  - Escape all plan text before adding ReportLab markup; never interpolate raw text into
    `Paragraph` markup. `pdf_itinerary.inline_markup` escapes first, then converts the safe
    Markdown subset.
  - Sanitize the filename: trim, replace unsafe characters with `-`, collapse repeats,
    limit length, fall back to `Trip`; include the destination and export date; never allow
    CR/LF or quotes in the header.

### Itinerary Markdown subset

- Mirror the frontend's safe Markdown rendering in `pdf_itinerary.py`:
  - headings (`#`..`######`, plus `Day N:` and ALL-CAPS section lines), paragraphs,
    unordered/ordered lists, blockquotes, horizontal rules, fenced code blocks, tables with
    a divider row, and inline `**bold**`, `*italic*`, `~~strike~~`, `` `code` ``, and
    `[text](url)`.
  - Unknown syntax falls back to a paragraph; no content is dropped.
  - Inline links render as their text (optionally followed by the URL) and are never
    fetched.
  - Tables become `LongTable` with `Paragraph` cells, `repeatRows=1`, and even column
    widths; wide tables wrap rather than overflow.
- Keep the parser deterministic and free of network access.

### Frontend: export button and download

- Add a `.plan-actions` wrapper in `.plan-head` with `#export-plan` (primary) and
  `#new-trip` (ghost). The export button contains a decorative download icon and the text
  "Export PDF".
- The button lives inside `#plan-view`, so it is hidden in `idle`, `preparing`, and `error`
  states (FR-001/FR-002).
- Store the last rendered plan in `state.currentPlan` inside `renderPlan`; clear it in
  `returnToForm`/reset.
- `handleExport()`:
  - Guard: return if there is no `currentPlan` or `state.exportBusy`.
  - If `planNeedsPrintFallback(currentPlan)` (complex scripts, RTL, emoji outside the PDF
    font's safe set), call `printPlan()` and announce the print guidance; do not call the
    API.
  - Otherwise set busy: disable the button, `aria-busy="true"`, label "Preparing PDF...",
    clear the previous error, announce "Preparing your PDF."
  - `fetch("/api/v1/plans/pdf", { method: "POST", headers: { "Content-Type":
    "application/json" }, body: JSON.stringify(currentPlan), signal: exportController.signal })`.
  - On `!response.ok`, read the JSON error when available and throw; on success, read the
    blob, create an object URL, create a temporary `<a download=filename>`, click it,
    remove it, and revoke the URL after a short delay.
  - Prefer the server's `Content-Disposition` filename (`filename*` then `filename`),
    falling back to `Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf`.
  - Restore the button, announce "PDF downloaded.", and keep the plan on screen.
  - On error/abort, restore the button, show `#export-error` with a plain-language message
    and two actions: "Try again" and "Print instead"; announce politely.
  - Use a monotonic `exportRequestId` plus `AbortController` so stale responses cannot
    update the UI after a new trip/reset.
- `printPlan()`: set `document.title` to the export filename, call `window.print()`,
  restore the title on `afterprint`/timeout. The plan view is already rendered; print CSS
  does the rest. If `window.print` is unavailable, show the same retry/print error.
- Reset: `returnToForm`, new trip, start over, and `pagehide` abort any in-flight export,
  clear `currentPlan`, hide `#export-error`, restore the button, and increment
  `exportRequestId`.

### Print fallback and print CSS

- Add `@media print` rules:
  - Hide the site header, hero, form, preparation view, error view, footer, and plan
    actions (export/new trip).
  - Show `#plan-view` only; force white background/black text; remove shadows, gradients,
    and rounded decorations.
  - `@page { margin: 16mm; }`; `h2,h3,h4 { break-after: avoid; }`; `thead { display:
    table-header-group; }`; `tr, .summary-card { break-inside: avoid; }`; allow long
    sections and tables to break.
  - Do not load remote resources; the print view contains text and local styles only.
- The print path is a fallback, not a second primary UI; the button remains "Export PDF"
  and the status message explains "Choose Save as PDF" only when the print path is used.

### Accessibility and responsiveness

- Button: native `<button type="button">`, visible focus, minimum 44 px target, accessible
  name "Export PDF"; icon decorative.
- Status: `#export-status` is `role="status" aria-live="polite"`; the visible
  `#export-error` panel is also announced politely through the status region, and focus
  stays on the button or moves to the error message without stealing it on success.
- Busy state uses `aria-busy` and `disabled`; repeated activations are ignored.
- `.plan-actions` wraps below the title on narrow screens; no horizontal scrolling at 375
  px.
- The print fallback is keyboard reachable and does not trap focus.

### Testing and documentation

- `tests/test_api_export.py`: valid plan -> 200, `application/pdf`, body starts `%PDF-`,
  ends `%%EOF`, filename header includes destination/date; invalid body -> 422; missing
  optional sections -> 200; long itinerary -> more than one page (count `/Type /Page`
  page objects in the uncompressed PDF structure, excluding `/Type /Pages`); renderer
  failure -> `export_failed` (patch the renderer); no plan content logged.
- `tests/test_pdf_itinerary.py`: heading/list/table/quote/code parsing; inline
  bold/italic/code/link; escaping of `<`, `>`, `&`, quotes; Indian digit grouping; filename
  sanitization; empty itinerary placeholder.
- `tests/test_web_ui.py`: `#export-plan` inside `#plan-view`; `.plan-actions`;
  `#export-status`/`#export-error`; `app.js` contains the export endpoint, `fetch`, blob
  download, `Content-Disposition`, `AbortController`, `currentPlan`, `printPlan`,
  `planNeedsPrintFallback`, reset; `styles.css` contains `@media print` and hides the
  form/loading/error/footer; no `innerHTML`/`insertAdjacentHTML`/`document.write`; no new
  external URLs or emoji in served HTML/CSS/JS.
- `README.md`: add an "Export" subsection under Web UI (button, PDF contents, filename,
  print fallback), the new endpoint, and the Liberation Sans OFL notice; update the project
  tree and dependency list.
- Run `python3 -m unittest discover -s tests -v` and `ruff check .` before merge.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
| --- | --- | --- |
| Add `reportlab` runtime dependency | Direct downloadable PDF with tables, pagination, and Unicode-capable fonts is not practical with the standard library; ReportLab is BSD-licensed, cross-platform, and testable from Python. | Browser print-only avoids the dependency but does not provide a direct download; client-side PDF libraries add larger vendored JS assets and are hard to cover with the existing Python test suite; a hand-rolled PDF lacks reliable layout and font support. |
| Bundle Liberation Sans TTFs | ReportLab's built-in Helvetica cannot render Greek/Cyrillic or all typographic characters; a bundled OFL font keeps the PDF deterministic and offline. | Using only built-in fonts forces the print fallback for common punctuation and non-Latin European text; fetching a system font is non-portable and non-deterministic. |
