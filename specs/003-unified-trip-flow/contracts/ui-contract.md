# UI Contract: Unified Trip Flow & Sequential Loading

**Feature**: `003-unified-trip-flow` | **Date**: 2026-12-20

This contract defines the shipped browser interface and static asset behaviour. It is
verified by `tests/test_web_ui.py` (serving + static contracts) and by the manual scenarios
in `quickstart.md`. The existing planning API contract (`POST /api/v1/plans`) is unchanged.

## 1. Serving contract

| Method | Path | Response | Requirements |
| --- | --- | --- | --- |
| `GET` | `/` | `index.html` (`text/html`) | `data-state="idle"` on `<body>`; `#trip-form`; unified trip section; single loading stage mount; top loading zone before skeleton; relative asset references. |
| `GET` | `/assets/styles.css` | CSS (`text/css`) | Contains `--color-primary`; unified section and top/lower loading layout rules; reduced-motion rules; no bespoke travel-illustration keyframes/selectors required. |
| `GET` | `/assets/app.js` | JS (`text/javascript`) | Contains `STAGES`, `PHRASE_INTERVAL_MS = 4000`, stage renderer, phrase sync, cleanup, reduced-motion and fallback paths; no `innerHTML`, `insertAdjacentHTML`, or `document.write`. |
| `GET` | `/assets/loading-stages.js` | JS (`text/javascript`) | Local ES module exporting stage icon geometry and phrase pairs; no network calls. |
| `GET` | `/assets/vendor/vivus.module.js` | JS (`text/javascript`) | Vendored Vivus MIT build/wrapper exposing the line-drawing constructor; no remote fetches. |
| `GET` | `/assets/vendor/licenses/Lucide-LICENSE.txt` | text (§) | Contains Lucide ISC copyright/permission notice and Feather MIT notice. |
| `GET` | `/assets/vendor/licenses/Vivus-LICENSE.txt` | text (§) | Contains Vivus MIT copyright/permission notice. |
| `GET` | `/assets/vendor/licenses/ATTRIBUTION.md` | text (§) | Names Lucide and Vivus, versions/licenses, and asset usage. |

All UI routes (`GET /` and `/assets/*`) continue to receive the existing security headers:
`Content-Security-Policy` with `default-src 'self'`, `script-src 'self'`, `style-src 'self'`,
no `unsafe-inline`; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer`;
`Cache-Control: no-cache`. API responses remain free of UI headers.

§ Content type is whatever Starlette `StaticFiles` serves for the file extension; tests
assert status 200 and content served, not a specific text subtype for license files.

## 2. Unified trip-builder DOM contract

- The form `#trip-form` contains exactly one unified trip-builder section (e.g.
  `#trip-builder`) that owns all of the following controls:
  `destination`, `days`, `start`, `date`, `people`, `budget`, `source`, plus
  `#submit-plan`.
- There is no separate `#preferences` section, no separate "Shape the trip" heading, and no
  `01 / 02` step indicator.
- All existing labels (`for="<id>"`), input `id`/`name` pairs, error slots
  (`#<id>-error`), `aria-describedby` references, quick-pick chips, steppers, budget
  shortcuts, `#form-error-summary` (`role="alert"`, `tabindex="-1"`, initially hidden), and
  `#submit-plan` remain present and functional.
- The optional controls are semantically grouped inside the same section; they MUST NOT be
  placed in a separate card/section.
- Submission produces the exact same `POST /api/v1/plans` JSON payload as before for the
  same inputs.

## 3. Preparation view DOM contract

Required structure and order inside `#preparation-view`:

1. **Top loading zone** containing:
   - preparation heading (`#preparation-title`, focus target on entry) and copy;
   - exactly one single stage mount (`#loading-stage`) marked `aria-hidden="true"`;
   - `#status-phrase` with `role="status"`, `aria-live="polite"`, `aria-atomic="true"`;
   - working-locally note and hidden `#long-wait` reassurance.
2. **Lower loading zone** containing:
   - a visible loading label (e.g. "Loading your itinerary");
   - `#skeleton` marked `aria-hidden="true"` with `data-region` placeholders for `route`,
     `budget`, `itinerary`, `attractions`, `costs`, in that DOM order.
3. **Actions** containing `#cancel-request`.

Additional requirements:
- Old four-card illustration grid is removed: no `.illustration-card` blocks and no
  bespoke `.travel-svg`/plane/car/suitcase/compass artwork in the preparation view.
- Exactly one stage mount exists; at most one stage SVG is rendered/visible at any moment.
- The top loading zone appears before the lower skeleton zone in DOM order.
- `#preparation-view` starts `hidden` and `aria-busy="true"`; other state regions start
  hidden.

## 4. Sequential animation + phrase contract

- `STAGES` is an ordered list of at least 6 entries (default 8); each entry has an `id`, an
  `icon` key resolving to a vendored Lucide line icon normalized to stroke-only `<path>`
  elements, and a distinct, non-empty, truthful `phrase` with no emoji.
- `PHRASE_INTERVAL_MS` equals `4000` (within the 3-8 s range).
- On entering `preparing`:
  - stage index resets to 0;
  - stage 0 SVG and phrase 0 are rendered in the same synchronous turn;
  - the stage draws stroke-by-stroke using vendored Vivus `oneByOne` (unless reduced
    motion or Vivus unavailable);
  - one 4000 ms interval timer and the existing long-wait timer start.
- On each tick:
  - stage index advances and wraps;
  - previous Vivus instance is destroyed/reset and previous SVG removed;
  - next stage SVG and matching phrase are updated in the same tick.
- Cleanup on success/error/cancel/start-over/new-trip/pagehide clears timers, destroys the
  Vivus instance, increments the stage token, and empties or resets `#loading-stage`.
- Stale animation callbacks are ignored using the active request id and/or stage token; they
  must not update the DOM after cleanup.
- Reduced motion (`prefers-reduced-motion: reduce`): no Vivus drawing, no CSS transitions on
  the stage; each tick swaps to the fully drawn static SVG and updates the phrase together.
- Fallback: if Vivus import/init fails, a fully drawn static SVG is rendered and the
  stage/phrase timer continues. Missing icon keys render a generic line placeholder.
- Screen reader: phrase changes are announced through the single polite live region; stage
  and skeleton are decorative (`aria-hidden="true"`); stage changes never move focus.

## 5. Vendor, license, offline, and privacy contract

- Lucide icon geometry and Vivus library are vendored locally under
  `travel_planner/web/assets/`; no CDN, remote script, remote font, or remote image is
  referenced by served HTML/CSS/JS.
- No `http(s)://` URLs and no emoji appear in served `index.html`, `styles.css`, `app.js`,
  or the local animation JS assets. License URLs, if preserved, live only in the
  license/attribution text files.
- Required copyright/permission notices for Lucide (ISC; Feather MIT where applicable) and
  Vivus (MIT) are present in `assets/vendor/licenses/`, and the page includes a visible
  attribution notice linking to those relative local files.
- Vendored animation assets make no network requests, set no cookies, and collect no
  telemetry; trip data continues to be sent only to the same-origin planning endpoint.
- An offline browser session can submit a trip, display the sequential loading view (or
  static fallback), and reach the plan view when the local service is reachable.

## 6. Preserved behaviour contract

- Plan rendering (route, timing, budget, warnings, attractions, cost table, safe Markdown
  itinerary), error view, retry with preserved inputs, start over, plan another trip, and
  request isolation are unchanged.
- Accessibility guarantees continue: `:focus-visible` styles, minimum 44 px targets,
  `@media (min-width: 900px)` responsive layout, `@media (prefers-reduced-motion: reduce)`,
  semantic headings/labels, polite live announcements, no focus theft.
- Responsive: 375 px and 1440 px viewports show the unified section and loading zones
  without horizontal scrolling for primary content.
