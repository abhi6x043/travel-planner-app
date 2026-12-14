# Implementation Plan: Travel Planner Web UI

**Branch**: `002-planner-web-ui` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Note**: This plan records the design decisions and artifacts produced by `/speckit.plan`.

## Summary

Add a modern, light-theme web interface to the existing travel planner, served by the
same FastAPI process. The interface is a build-free single page built with semantic HTML,
CSS custom properties, inline animated SVG travel illustrations, and a small ES module.
Submitting the form immediately enters an indeterminate preparation state: travel-themed
vector animations run, a truthful status phrase rotates every four seconds, and plan-shaped
skeleton placeholders occupy the exact regions the result will use. When the existing
`POST /api/v1/plans` response arrives, the skeleton is replaced in place with the itinerary,
route, timing, attractions, cost breakdown, budget evaluation, generation source, and
fallback notices. The design uses a friendly adventure-orange and map-teal palette on a warm
light background, respects reduced-motion and keyboard/screen-reader users, and introduces
no new runtime dependencies or network assets.

## Technical Context

**Language/Version**: Python 3.10+ backend (existing); modern evergreen-browser HTML5, CSS3, and ES2020 JavaScript frontend; no transpiler or bundler.

**Primary Dependencies**: Existing FastAPI/Starlette (routing, `StaticFiles`, `FileResponse`) and Uvicorn; no new runtime dependencies and no third-party JavaScript libraries. Inline SVG and CSS animations only.

**Storage**: None. UI state is in-memory for the current page session; trips are not persisted and a refresh starts over.

**Testing**: `unittest` with `fastapi.testclient.TestClient` for serving and asset contracts; deterministic static assertions over the shipped HTML/CSS/JS (routes, required form fields, message pool size, reduced-motion rules, absence of external URLs); manual browser validation via quickstart. No network, LLM, or browser-automation dependency in the suite.

**Target Platform**: Linux, macOS, or Windows developer/single-user machine; modern Chrome, Edge, Firefox, and Safari; viewports 320-1440 px.

**Project Type**: Single project, web application (existing Python backend plus served static frontend).

**Performance Goals**: Visible preparation cues within 500 ms of submit; skeleton within 300 ms; status phrase rotation every 4 s; 60 fps for CSS/SVG animation on typical hardware; initial page payload kept under roughly 150 KB uncompressed excluding fonts; no noticeable layout shift when results replace skeletons.

**Constraints**: Fully offline-capable with no CDN or remote asset requests; no build step, package manager, or JavaScript framework; same-origin only (no CORS required); no authentication, persistence, telemetry, dark mode, or internationalisation in this version; itinerary and trip values rendered without executing untrusted HTML; honour `prefers-reduced-motion`.

**Scale/Scope**: One interactive page with three primary states (form, preparation, plan) plus error handling; single-user local usage and low concurrency; reuses the existing API and does not add endpoints for data.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Constraint | Assessment |
| --- | --- |
| I. Graceful Degradation (NON-NEGOTIABLE) | PASS. The UI treats mock data and template itineraries as successful plans and displays the service's fallback warnings. Provider failure is shown as a calm notice, not an error, so the offline path remains usable end-to-end. |
| II. Modular Provider Architecture | PASS. The UI calls only the existing planning endpoint and never contacts providers directly. Provider/model selection stays in service configuration and is intentionally not exposed as page controls; no provider logic is duplicated. |
| III. Spec-Driven Development | PASS. This feature lives under `specs/002-planner-web-ui/` with spec, plan, data model, contract, and quickstart; implementation will follow `tasks.md`, and README run instructions will be updated in the same change. |
| IV. Test-First Quality Gates (NON-NEGOTIABLE) | PASS. Failing `unittest` serving/asset tests precede implementation. The suite remains hermetic and runs without network, LLM, or a browser. Full suite plus `ruff` remain merge gates. |
| V. Deterministic, Transparent Cost Estimation | PASS. The UI performs no money calculations; it formats and displays `CostBreakdown` and budget values exactly as returned by the service. |
| Stack: Python 3.10+, minimal dependencies | PASS. No new runtime dependencies: static serving uses Starlette components already bundled with FastAPI. Frontend uses platform APIs only. |
| Configuration: `TP_*` env vars with safe fallbacks | PASS. No new required configuration. The page is same-origin, so the optional CORS setting remains unused; API defaults and overrides are unchanged. |
| I/O discipline: stdout/stderr separation | PASS. Serving remains HTTP; diagnostics use existing logging. The UI does not print to the server's stdout. |
| Data privacy: no telemetry | PASS. No analytics, remote fonts, or third-party requests; trip data goes only to the configured same-origin planning service. |
| Accessibility and quality expectations from the spec | PASS. Design tokens target WCAG AA contrast, visible focus, semantic landmarks, labelled fields, polite status announcements, and a reduced-motion path. |

Post-design re-check: PASS. The design adds only static assets served by the existing app; no
provider, persistence, telemetry, or dependency changes were introduced.

## Project Structure

### Documentation (this feature)

```text
specs/002-planner-web-ui/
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
main.py                          Existing CLI entry point (unchanged)
serve.py                         Existing Uvicorn launcher (unchanged)
travel_planner/
  api/
    app.py                       Add index route and static assets mount
    schemas.py                   Existing Pydantic models (unchanged)
    service.py                   Existing planning service (unchanged)
  web/
    index.html                   Page shell, form, preparation view, plan view, inline SVG illustrations
    assets/
      styles.css                 Light-theme design tokens, layout, skeleton shimmer, animation keyframes
      app.js                     Form handling, request lifecycle, message rotation, rendering
  planner.py                     Existing orchestration (unchanged)
  config.py                      Existing configuration (unchanged)
  ...                            Existing provider modules (unchanged)
tests/
  test_web_ui.py                 New serving and static-contract tests (mock providers)
  ...                            Existing API and core tests (unchanged)
```

**Structure Decision**: Keep the existing single-project layout. A new
`travel_planner/web/` directory holds static UI assets, colocated with the API that serves
them. `create_app()` mounts `/assets` with Starlette `StaticFiles` and returns
`index.html` for `GET /`; the existing `/docs`, `/redoc`, `/openapi.json`, `/health`, and
`/api/v1/*` routes are unchanged. Assets are addressed by relative URLs so the app works
behind a reverse proxy prefix, and no separate frontend server or build pipeline is added.

## Design Overview

### States and flow

| State | Visible regions | Behaviour |
| --- | --- | --- |
| Idle | Header, hero composer, optional trip-shaping controls | Destination focused; submit enabled; helper copy explains only destination is required; provider/model controls are absent. |
| Validating | Form with inline errors and an error summary | Invalid submit focuses the summary, then the first offending field; no request is made. |
| Preparing | Animated travel illustrations, rotating status phrase, skeleton plan, cancel action | Submit disabled, duplicates suppressed, elapsed reassurance after a long wait. |
| Plan | Full plan plus "plan another trip" | Skeleton removed in place, focus moves to the plan heading, completion announced politely. |
| Error | Plain-language error panel with retry and preserved form values | One-action retry; retry reuses the current inputs; original request state is discarded. |

### Preparation experience

- Four inline SVG illustrations (plane and dashed route, map pin and compass, rolling car on a road, suitcase with stamps) animate with CSS transforms and stroke offsets; decorative graphics are marked `aria-hidden="true"` and hidden or frozen under reduced motion.
- At least eight catchy but truthful phrases rotate every 4 s, for example "Gathering destination details", "Finding the best routes", "Curating your itinerary", "Scouting hidden gems", "Balancing the budget", "Mapping the scenic drive", "Packing the plan", and "Checking the details". A visible rotating phrase is mirrored in a `role="status"` `aria-live="polite"` region so assistive technology hears changes without focus theft.
- Skeleton blocks mirror the final layout: route/timing summary, budget banner, itinerary day blocks, attraction chips, and cost rows. A subtle shimmer runs by default and becomes a static tint under reduced motion.
- The timer and request are cancelled cleanly on completion, error, or "Start over"; a monotonically increasing request id and `AbortController` guarantee stale responses never replace a newer trip.

### Plan presentation

- Route and timing cards, a budget banner (within budget, not achievable with shortfall, or no budget), attraction cards, cost table, and the rendered itinerary.
- Itinerary text from the model is parsed as a safe Markdown subset: headings, lists, emphasis, inline/fenced code, blockquotes, tables, and horizontal rules. All output uses `document.createElement` and text nodes; no API string is ever assigned to `innerHTML`.
- Fallback warnings appear as an informational notice with the generation source (provider and model) shown in a metadata line; warnings are never styled as errors.
- One-day trips omit the hotel row and show nights as zero without implying a stay.

### Visual system

Light-first design with warm paper background (`#F3F0E9`), a high-contrast ink hero
(`#0A0F1A`), off-white cards (`#FFFDF9`), adventure-orange primary, map-teal secondary, amber
accents, and lime micro-accents; all pairs chosen for AA contrast. Typography uses a system
sans stack with an editorial display scale to avoid remote font requests. The optional controls
use destination chips, budget chips, and stepper controls rather than a generic form grid.
Rounded cards, glassy composer surfaces, soft elevation, and restrained gradient washes extend
the approved `ui-ux-pro-max` "Aurora UI" direction for the requested sleek look. Layout is
mobile-first and expands to a two-column hero on wider screens.

### Design intelligence with ui-ux-pro-max (required workflow)

The UI design MUST be driven by the `ui-ux-pro-max` skill, not ad-hoc styling. Before any
CSS or visual markup is written, the implementer MUST run the skill's design-system search and
persist its output, then read the persisted master before building each region.

1. Generate and persist the master design system:

   ```bash
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py \
     "travel planning tool modern light friendly consumer" \
     --design-system --persist -p "Travel Planner UI" --output-dir .
   ```

   Output: `design-system/travel-planner-ui/MASTER.md` (source of truth for palette,
   typography, spacing, effects, and anti-patterns).

2. Generate the page-specific override for the plan/result view:

   ```bash
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py \
     "travel planning tool modern light friendly consumer" \
     --design-system --persist -p "Travel Planner UI" --page "plan" --output-dir .
   ```

   Output: `design-system/travel-planner-ui/pages/plan.md`; it overrides the master only
   where it differs.

3. Run focused domain searches and apply their guidance to the named concerns:

   ```bash
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "loading skeleton animation" --domain ux
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "form validation error summary" --domain ux
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "reduced motion animation" --domain ux
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "travel adventure light" --domain color
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "friendly modern travel" --domain typography
   python3 .opencode/skills/ui-ux-pro-max/scripts/search.py "map compass airplane suitcase" --domain icons
   ```

4. Apply the skill's pre-delivery checklist before marking UI work complete: vector icons
   only (no emoji), verified AA contrast, visible focus states, reduced motion respected,
   responsive checks at 320/375/768/1024/1440 px, and no unverified skill output persisted.

**Adopted direction from the initial design-system run**: Aurora UI style; primary `#EA580C`,
secondary `#0891B2`, accent `#D97706`, background `#FFF7ED`, card `#FFFFFF`, foreground
`#0F172A`, muted foreground `#475569`, border `#FCEAE1`; Plus Jakarta Sans (substituted with a
system sans stack to stay offline); large flowing gradients and subtle 8-12 s ambient motion.
The CSS token layer MUST quote these values (or their persisted MASTER equivalents) and the
reduced-motion path MUST disable the ambient motion. If the persisted MASTER differs, the
persisted file wins and this summary is updated.

**Sleek-pass refinement**: the user requested a more modern, less form-like page. The
implemented direction keeps the Aurora accent family but moves the hero to ink `#0A0F1A`, the
page to paper `#F3F0E9`, cards to off-white `#FFFDF9`, adds lime `#D8F36A`, and replaces
provider/model controls with chips and steppers. This is a deliberate, documented deviation
from the initial warm-background summary.

### Serving and security

- `GET /` returns `travel_planner/web/index.html` via `FileResponse`.
- `GET /assets/*` serves CSS/JS from `travel_planner/web/assets` via `StaticFiles`.
- Responses add a restrictive `Content-Security-Policy` (`default-src 'self'`; `style-src 'self'`; no inline style or script; no remote origins), `X-Content-Type-Options: nosniff`, and a referrer policy, applied only to the UI routes so API clients are unaffected.
- No secrets, tokens, or trip data are stored; the page makes requests only to same-origin `/api/v1/plans` and `/health` (optional readiness check).

## Complexity Tracking

No constitution violations. No new runtime dependencies, build tools, persistence, or
provider changes are introduced; static serving uses Starlette components already present.
