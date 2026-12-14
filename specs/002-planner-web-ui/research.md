# Phase 0 Research: Travel Planner Web UI

**Feature**: `002-planner-web-ui` | **Date**: 2026-12-13

No `NEEDS CLARIFICATION` markers remain in the plan's Technical Context. The decisions below
resolve the open technical choices for the loading experience, rendering, serving, and tests.

## 1. Frontend delivery approach

- **Decision**: Build a build-free single page using semantic HTML, CSS, and a small native ES module, served from the existing FastAPI application.
- **Rationale**: The project is a minimal-dependency Python app with an offline requirement and an existing synchronous API. Static assets with platform APIs introduce zero runtime dependencies, no Node toolchain, no bundling, and no supply-chain surface. It also keeps `serve.py` as the single run command.
- **Alternatives considered**:
  - React + Vite: strong component model, but adds Node, a build pipeline, and a large dependency tree that contradicts the constitution's minimal-dependency constraint.
  - HTMX or Alpine.js: smaller than React but still a third-party runtime and CDN/local vendoring burden for behaviour achievable in roughly a hundred lines of platform JavaScript.
  - Jinja2 server-rendered templates: would add a dependency and server round-trips for a client-side loading experience; the page is a single screen, so server templating adds little.

## 2. Same-origin serving and routing

- **Decision**: Add `GET /` returning `travel_planner/web/index.html` and mount `/assets` with Starlette `StaticFiles` inside `create_app()`. Use relative asset URLs.
- **Rationale**: Same-origin removes CORS and deployment complexity, reuses the existing server, and allows the page to call `/api/v1/plans` without configuration. Starlette is already installed with FastAPI, so this adds no dependency.
- **Alternatives considered**:
  - Separate static host or dev server: requires CORS configuration and a second process, and complicates the documented quickstart.
  - Embedding HTML in Python strings: hurts maintainability, syntax highlighting, and cacheability.
  - Root static mount at `/`: would shadow `/docs`, `/health`, and API routes; a dedicated `/assets` mount plus explicit `/` route is safer.

## 3. Illustration and motion technology

- **Decision**: Use inline SVG illustrations animated with CSS keyframes/transitions (stroke dash offsets, gentle transforms, rotating compass) and a CSS skeleton shimmer. No animation library.
- **Rationale**: Inline SVG is scalable, themeable with CSS variables, crisp on all densities, and fully offline. CSS animation runs on the compositor for transforms and is easy to disable with `prefers-reduced-motion`. It also satisfies the spec's vector-only, no-emoji requirement.
- **Alternatives considered**:
  - Lottie or Rive: richer motion but adds runtime files, authoring tooling, and a loading dependency for low-value decoration.
  - GSAP: excellent choreography, but an unnecessary third-party runtime for a handful of looping illustrations.
  - Animated GIF/WebP or PNG sprites: raster, heavier, and poor contrast/theming control.

## 4. Loading message rotation

- **Decision**: Keep a pool of at least eight phrases in the ES module and rotate every 4 seconds with `setInterval`, starting the first phrase immediately on submit. Render the phrase in visible copy and mirror it into a `role="status"` `aria-live="polite"` element.
- **Rationale**: Four seconds sits inside the spec's 3-8 second window and is long enough to read. Eight phrases exceed the six-phrase minimum so the sequence does not visibly repeat during typical waits. Starting immediately satisfies the 500 ms cue target. Polite announcements inform screen-reader users without interrupting typing or focus.
- **Alternatives considered**:
  - Fixed single message: feels static and fails the spec's no-still-screen intent.
  - Random message on a timer: can repeat or jump confusingly; a shuffled or sequential rotation is more predictable.
  - Very fast rotation (1-2 s): unreadable and visually noisy.
  - Faux percentage progress: dishonest because the backend is synchronous and exposes no progress events.

## 5. Skeleton design and layout stability

- **Decision**: Render the preparation view with the same grid and spacing tokens as the final plan; skeleton blocks occupy the route, budget, itinerary, attraction, and cost regions. Swap content into those containers rather than replacing the whole page.
- **Rationale**: Matching geometry is what prevents the layout jump that makes skeletons feel fake. Keeping containers stable and filling them in place also makes the transition feel instantaneous.
- **Alternatives considered**:
  - Generic grey bars unrelated to the result: easy but misleading and causes reflow.
  - Full-page spinner only: fails the spec's skeleton requirement and offers no sense of what is coming.
  - Delaying the skeleton until data arrives: defeats the purpose; placeholders must show immediately.

## 6. Request lifecycle, cancellation, and stale responses

- **Decision**: Use `fetch` with `AbortController`, an incrementing request id, disabled submit during flight, and a visible "Start over"/cancel action. Abort and clear timers on completion, error, cancel, or new submission. Preserve form values on failure.
- **Rationale**: Synchronous planning can take minutes with a local LLM. Users need a way out, and late responses from an abandoned trip must never overwrite a newer one. AbortController also releases the network request on navigation or reset.
- **Alternatives considered**:
  - Ignore late responses only: leaks requests and timers.
  - Polling jobs: the backend is synchronous and has no job API.
  - Blocking navigation with a modal: hostile and unnecessary.

## 7. Safe rendering of itinerary and trip data

- **Decision**: Build result DOM with `document.createElement` and `textContent`. Parse the itinerary line-by-line into headings, list items, and paragraphs without interpreting inline HTML or links. Never use `innerHTML` with API values.
- **Rationale**: Itinerary text is model-generated and untrusted. A small safe Markdown renderer improves scanability while eliminating script injection. All numeric and textual trip fields are inserted as text nodes.
- **Alternatives considered**:
  - `innerHTML` plus a sanitizer: extra dependency and still easy to misuse.
  - Raw `<pre>` only: safe but harder to scan long itineraries.
  - A full Markdown parser: overkill and another dependency; output formatting is simple.

## 8. Fonts and visual assets under offline constraints

- **Decision**: Use a system sans-serif stack (for example `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, ...`) and local CSS/SVG only. Do not fetch Google Fonts or any remote asset.
- **Rationale**: The constitution's graceful-degradation principle and the spec's privacy/offline assumptions forbid depending on a CDN. System fonts load instantly and look native. The approved design direction can be approximated with weight, size, and spacing while remaining fully offline.
- **Alternatives considered**:
  - Remote Plus Jakarta Sans: matches the design reference but fails offline and leaks requests.
  - Vendoring a WOFF2 font binary: possible, but adds binary assets and licensing/provenance work for a single screen; deferred unless brand requirements demand it.

## 9. Form validation and error presentation

- **Decision**: Validate the visible controls client-side using the same rules as the API (required destination 1-200 characters; days and people integers ≥1; budget ≥0; `HH:MM` time; `YYYY-MM-DD` date; source place name or in-range coordinates). Provider and model fields are not exposed as controls, so they rely on service configuration. Show an error summary with links to each field, inline messages, and `aria-invalid`; focus the summary then the first invalid field. Map API `422` details back to fields and show `500` failures in the error panel.
- **Rationale**: Duplicating only the cheap, user-visible constraints prevents avoidable round-trips while the API remains the source of truth. An error summary supports keyboard and screen-reader users, and mapping server details keeps messages consistent.
- **Alternatives considered**:
  - Server-only validation: causes slow, frustrating round-trips for obvious mistakes.
  - Browser-native validation only: inconsistent styling and poor summary behaviour across browsers.
  - Reimplementing planning rules: brittle and violates the reuse principle.

## 10. Accessibility strategy

- **Decision**: Use semantic landmarks (`header`, `main`, `section`), labelled inputs, a visible focus ring token, logical DOM order, minimum 4.5:1 text contrast, non-text contrast for controls, `aria-live="polite"` for status and completion, `aria-hidden="true"` on decorative SVGs, and a reduced-motion path that freezes loops and removes shimmer while keeping text/status changes.
- **Rationale**: The spec requires keyboard-only completion, screen-reader support, and reduced motion. These practices are low-cost when designed in rather than retrofitted.
- **Alternatives considered**:
  - Motion-only progress signalling: fails users with vestibular sensitivity and screen readers.
  - Custom div-based controls: lose native semantics and keyboard behaviour.
  - `aria-live="assertive"`: interrupts and is inappropriate for routine progress.

## 11. Responsive layout

- **Decision**: Mobile-first single column with fluid spacing and a card grid that becomes two columns for the plan summary at 900 px and a comfortable max width of roughly 1100 px. Avoid fixed widths and horizontal overflow; make long itinerary text wrap.
- **Rationale**: Covers 320-1440 px per the spec with minimal CSS, keeps primary actions thumb-reachable, and prevents long LLM output from breaking the page.
- **Alternatives considered**:
  - Desktop-first fixed layout: poor on phones and requires more overrides.
  - Separate mobile page: duplicates markup and tests for no benefit.

## 12. Testing strategy

- **Decision**: Add `tests/test_web_ui.py` using `unittest` and `TestClient` to assert that `/` returns the page, `/assets/styles.css` and `/assets/app.js` are served with correct content types, required form controls and state containers exist, the message pool meets the minimum, reduced-motion rules are present, and no external URLs are referenced. Keep all API tests using mock providers. Validate interaction manually through the quickstart.
- **Rationale**: This is hermetic, fast, and matches project conventions. It guards the integration seam and the static contract without adding Playwright/Node. Browser-only behaviour is verified manually and documented in the quickstart.
- **Alternatives considered**:
  - Playwright/Selenium: real end-to-end coverage but adds a browser runtime, flakiness, and infrastructure far beyond this feature.
  - Node-based unit tests for JS: requires Node in CI, which the project does not use; platform JS is small and exercised manually.
  - Snapshot tests of full HTML: brittle and discourage copy edits.

## 13. UI design intelligence source (`ui-ux-pro-max`)

- **Decision**: Treat the `ui-ux-pro-max` skill as the required source of visual decisions. Before styling, run its `--design-system --persist` search for the travel planner, generate a `plan` page override, and consult focused `ux`, `color`, `typography`, and `icons` domain searches for loading skeletons, validation summaries, reduced motion, palette, type, and iconography. Persist outputs under `design-system/travel-planner-ui/` and read `MASTER.md` (plus `pages/plan.md` when it exists) before implementing each region.
- **Rationale**: The feature was requested specifically with this skill, and persisting the design system gives the implementation a verifiable, reusable reference instead of re-deriving styles ad hoc. Focused searches directly cover the riskiest UI concerns: loading perception, validation clarity, reduced motion, and contrast. The skill's pre-delivery checklist becomes a concrete review gate.
- **Adopted output (initial run)**: Aurora UI; adventure-orange primary `#EA580C`, map-teal secondary `#0891B2`, amber accent `#D97706`, warm background `#FFF7ED`, white cards, slate foreground `#0F172A`, muted `#475569`, border `#FCEAE1`; Plus Jakarta Sans (rendered via system stack offline); soft gradients and 8-12 s ambient motion. Anti-patterns to avoid: inconsistent styling and poor contrast.
- **Implementation refinement (user-requested sleek pass)**: keep the Aurora accent family, move the hero to ink `#0A0F1A`, warm the page to paper `#F3F0E9`, use off-white surfaces `#FFFDF9`, add lime `#D8F36A` micro-accents, and replace provider/model controls with chip and stepper interactions. This is a deliberate extension of the persisted master, recorded in the plan and UI contract.
- **Alternatives considered**:
  - Styling from scratch without the skill: faster initially but ignores the explicit requirement and loses the verified palette/UX guidance.
  - Persisting only the chat output: not durable across sessions and easy to drift from; the skill explicitly supports a master file plus page overrides.
  - Using the skill only for a one-off color pick: misses its UX guidance for skeletons, validation, reduced motion, and accessibility that this feature depends on.
