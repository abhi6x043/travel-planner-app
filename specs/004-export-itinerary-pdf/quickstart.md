# Quickstart: Export Prepared Itinerary as PDF

**Feature**: `004-export-itinerary-pdf` | **Date**: 2026-12-20

Runnable validation scenarios for the PDF export. Implementation details and exact
markup/behaviour belong to [data-model.md](./data-model.md) and
[contracts/export-contract.md](./contracts/export-contract.md).

## Prerequisites

- Repository root: `/home/abhi/Documents/Projects/travel-planner` (or your checkout).
- Python 3.10+ with project dependencies installed, including the new `reportlab` entry:
  `pip install -r requirements.txt`.
- The bundled Liberation Sans TTFs and `OFL.txt` exist under `travel_planner/api/fonts/`.
- No network, LLM, or browser automation is required for the automated checks.

## 1. Automated checks (hermetic)

Run the new export tests first, then the full suite and linter:

```bash
python3 -m unittest tests.test_api_export tests.test_pdf_itinerary -v
python3 -m unittest tests.test_web_ui -v
python3 -m unittest discover -s tests -v
ruff check .
```

Expected outcomes:
- `tests.test_api_export` covers `POST /api/v1/plans/pdf` status, `application/pdf`,
  `%PDF-`/`%%EOF` magic bytes, filename header, 422 validation, missing optional sections,
  long-itinerary pagination, and `export_failed` on renderer failure.
- `tests.test_pdf_itinerary` covers Markdown headings/lists/tables/quotes/code, inline
  formatting, XML escaping, Indian digit grouping, filename sanitization, and the empty
  itinerary placeholder.
- `tests.test_web_ui` covers `#export-plan` inside `#plan-view`, `.plan-actions`,
  `#export-status`/`#export-error`, the export endpoint/fetch/blob download wiring,
  `AbortController`/reset, `printPlan`/`planNeedsPrintFallback`, print CSS, and the
  absence of unsafe HTML/external URLs.
- Full suite and `ruff` pass.

## 2. Run the UI locally with offline-safe providers

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock TP_AI_PROVIDER=mock python3 serve.py
```

Open <http://127.0.0.1:8000/>.

## 3. Manual validation scenarios

### A. Export control lifecycle
1. Load `/`. Confirm there is **no** "Export PDF" button on the form or loading view.
2. Submit a valid trip (e.g., destination `Goa`) and wait for the plan view.
3. Confirm **Export PDF** appears in the plan header next to "Plan another trip", with a
   visible focus style when tabbed to.
4. Activate "Plan another trip" / start over. Confirm the export button is gone until a new
   plan is prepared.

### B. Direct PDF download
1. With a prepared plan, open devtools Network and activate **Export PDF**.
2. Confirm the button shows a busy state ("Preparing PDF...", disabled, `aria-busy`) and
   the page does not navigate or reload.
3. Confirm a `POST /api/v1/plans/pdf` request returns `200`, `application/pdf`, and a
   `Content-Disposition` attachment filename such as `Travel-Plan-Goa-2026-12-20.pdf`.
4. Confirm the file downloads and the button returns to "Export PDF" with a polite
   "PDF downloaded." announcement.
5. Open the PDF and verify it contains: destination/title, generation/export meta, trip at
   a glance, route and timing, budget, attractions, cost breakdown, warnings/notes (when
   present), and the full day-by-day itinerary. Confirm the content matches the page.

### C. Long itinerary and pagination
1. Use a trip that produces a multi-page itinerary (or temporarily post a long itinerary
   payload to `/api/v1/plans/pdf`).
2. Export and inspect every page.
3. Confirm headings and paragraphs flow across pages, table headers repeat, rows are not
   cut in half where avoidable, page numbers appear, and no text is clipped or truncated.

### D. Special characters, non-Latin text, and print fallback
1. Export a plan whose destination/itinerary uses accented Latin, Greek, or Cyrillic text
   (e.g., via a direct API call or mock fixture). Confirm the characters render correctly
   in the direct PDF.
2. Export a plan containing Indic/CJK/RTL/emoji text. Confirm the UI chooses the print
   path: the browser print dialog opens with the plan view only, the suggested file name
   matches the export filename, and choosing "Save as PDF" produces a document with the
   text rendered correctly.
3. Confirm the print preview hides the site header, form, loading view, footer, and plan
   action buttons, and shows white background/dark text.

### E. Busy state, duplicate suppression, and failure recovery
1. Activate **Export PDF** twice rapidly. Confirm only one request is made and the second
   activation is ignored while busy.
2. Simulate a failure (e.g., stop the local server after the plan is rendered, or use
   devtools to block `/api/v1/plans/pdf`).
3. Confirm the plan stays on screen, `#export-error` appears with a plain-language message,
   and "Try again" and "Print instead" are keyboard reachable.
4. Restart the server and activate "Try again"; confirm the download succeeds. Activate
   "Print instead"; confirm the print dialog opens.

### F. Reset, new trip, and stale responses
1. Start an export against a delayed response, then activate "Plan another trip" (or start
   over) before it finishes.
2. Confirm the in-flight request is aborted, no stale download occurs, the error/status is
   cleared, and the button is restored for the next plan.
3. Prepare a different trip and export it; confirm the filename and content reflect the new
   destination, not the previous trip.

### G. Accessibility, keyboard, and responsive
1. Navigate the plan view with keyboard only: reach **Export PDF**, activate it, and
   confirm visible focus and no focus theft during busy/success/failure updates.
2. With a screen reader, confirm busy, success, and failure messages are announced politely
   and the error actions are reachable.
3. Test at 375 px and 1440 px widths; confirm the plan actions wrap and no primary content
   scrolls horizontally.
4. Enable reduced motion; confirm the export button/status transitions remain usable and
   no essential information depends on motion.

### H. Privacy, offline, and safety
1. Review devtools Network during export: only the same-origin `POST /api/v1/plans/pdf`
   request should appear; no third-party or telemetry requests.
2. Confirm server logs contain route/status/duration/failure reason only — no destination,
   itinerary, or warnings.
3. Prepare a plan, then disconnect external network access (keeping the local service
   reachable) and export; confirm the direct PDF still downloads (or the print fallback
   still works).
4. Export a plan whose itinerary contains `<script>alert(1)</script>`, `&`, quotes, and
   table pipes; confirm the PDF generates and the characters appear literally without
   markup injection or errors.
