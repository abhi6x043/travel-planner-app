# Research: Unified Trip Flow & Sequential Loading

**Feature**: `003-unified-trip-flow` | **Date**: 2026-12-20

## 1. Open-source / free-to-use line animation source

**Decision**: Vendor **Lucide** line icons (ISC license; selected icons also carry the
Feather MIT notice) for the line-diagram artwork and **Vivus 0.4.6** line-drawing library
(MIT license) for the stroke-by-stroke draw animation. Both are stored locally under
`travel_planner/web/assets/vendor/` and loaded same-origin.

**Rationale**:
- Lucide is an open-source (ISC), free-for-commercial-and-personal-use icon set with a
  consistent stroke-only line style that matches "line diagrams" and the existing light
  visual system. Selected icons cover the eight loading stages cleanly (`map-pin`,
  `route`, `list-checks`, `compass`, `wallet`, `car-front`, `luggage`,
  `clipboard-check`).
- Vivus is a small (no dependencies), MIT-licensed library specifically built for SVG line
  drawing with a `oneByOne` mode, which exactly matches "line diagrams appearing one after
  another". It provides `play`, `stop`, `reset`, `destroy`, and completion callbacks needed
  for stage transitions and cleanup.
- Both licenses are permissive and compatible with the project's offline-first and
  same-origin CSP constraints once vendored. MIT/ISC require preserving copyright and
  permission notices, which will be shipped in `assets/vendor/licenses/` and a visible
  attribution notice.
- The current CSP is `default-src 'self'; script-src 'self'; style-src 'self'` with no
  `unsafe-inline` and no remote origins. A local ES-module wrapper for Vivus and local icon
  geometry satisfy CSP and work with no network.
- The existing test suite asserts no `http(s)://` URLs in served HTML/CSS/JS; vendored
  code will be sanitized/checked and license URLs kept only in license/attribution files.

**Alternatives considered**:
- **Lottie-web + LottieFiles animations**: Lottie-web is MIT, but individual LottieFiles
  assets have varying free licenses/attribution terms, runtime is much larger (~200 KB+),
  and JSON animation assets are heavier to review for license clarity. Rejected for a
  local-first, build-free UI where a tiny stroke-draw sequence suffices.
- **Rive**: Runtime is open source, but usable assets/editor workflow and license terms
  vary by file; overkill for single line icons.
- **SVGator / Lordicon / useAnimations**: Not consistently open-source/free-to-use without
  accounts or attribution restrictions; external scripts conflict with offline/CSP goals.
- **GSAP / Anime.js**: Animation engines are free/open in some uses, but GSAP's licensing
  model is not plain open-source for all uses, and both are larger than needed compared
  with Vivus's focused line-draw capability. Rejected to keep dependency/license surface
  minimal.
- **Keep bespoke inline SVGs**: Directly contrary to the user's request to replace
  hard-coded animation with available open-source/free elements.
- **Native CSS `stroke-dashoffset` only with Lucide icons**: Viable and dependency-light,
  but re-implements the draw sequencing Vivus already provides; using Vivus is the user's
  requested "use available components/elements" path. It remains the fallback if Vivus
  fails to initialize.

**Source verification**:
- Lucide license: https://lucide.dev/license/ — ISC License; icons derived from Feather are
  MIT (Cole Bemis). Free for commercial and personal use.
- Lucide repository: https://github.com/lucide-icons/lucide — 1,600+ SVG icons, ISC.
- Vivus repository: https://github.com/maxwellito/vivus — MIT License, no dependencies,
  `oneByOne`/`delayed`/`sync` animations, `play/stop/reset/destroy` methods.
- Vivus package: https://www.npmjs.com/package/vivus — version 0.4.6, MIT.

## 2. Unified trip input section structure

**Decision**: Merge the existing hero composer (`Plan a new route`) and the separate
`#preferences` (`Shape the trip`) card into one unified trip-builder surface inside the
form. The destination field, optional-details group (date, leave-at time, days,
travellers, budget, origin), quick-pick/stepper controls, and the single submit button all
live inside that one section. The optional controls are grouped semantically (e.g.
`fieldset`/`legend` or labelled sub-region) but styled as part of the same surface, not as
a second card. The hero intro copy/stats remain as page introduction. Remove the
`01 / 02` step label and the separate "Fine-tune / Shape the trip" heading.

**Rationale**:
- Matches the user's request that "plan a route card and shape your trip card ... both
  should be in the single section".
- Preserves all field IDs, labels, error slot IDs, validation, and payload construction, so
  server/API contracts and existing submission tests remain valid.
- Reduces scan cost and removes the false impression of a two-step flow when submission is
  one action.
- Keeps the existing visual system (ink hero, paper background, cards, chips, steppers) and
  responsive rules rather than inventing a new layout language.

**Alternatives considered**:
- **Tabs or accordion ("Plan" / "Shape")**: Adds interaction and hides optional fields;
  still reads as two sections and complicates keyboard/validation error focus. Rejected.
- **Two side-by-side cards inside one section**: Still visually separate cards; user asked
  for a single section. Rejected.
- **Move fields into the hero copy area without a surface**: Weakens grouping/readability
  and contrast of controls; rejected in favor of one cohesive form surface.

**Layout notes**: Use a mobile-first single column; at wider widths use a balanced grid for
the optional fields inside the same surface. Keep labels, helper text, error text, and
44 px minimum touch targets. Ensure `:focus-visible` and error-summary links still point to
the same control IDs.

## 3. Sequential stage orchestration and phrase synchronization

**Decision**: Replace the independent phrase interval and the four-card illustration grid
with one stage controller driven by a single ordered `STAGES` list. Each stage has `{ id,
icon, phrase }`. A single `PHRASE_INTERVAL_MS = 4000` timer advances the stage index and
updates the stage SVG and the phrase in the same synchronous tick; after the last stage the
index wraps. On entry, render stage 0 and set phrase 0 immediately, start its Vivus
`oneByOne` draw, then advance on each tick. Cancel/success/error destroy the Vivus instance,
clear timers, and clear/reset stage state.

**Rationale**:
- Guarantees SC-002/SC-003 (one stage visible; phrase changes with the stage in the same
  tick) by construction: there is one timer and one update function, not two independent
  timers.
- Satisfies the 3-8 s phrase interval requirement; 4000 ms matches the existing contract.
- Draw duration is configured shorter than the interval so each line diagram finishes
  drawing and holds briefly before the next stage.
- Reuses the existing `requestId`/`AbortController` isolation and `clearPreparationTimers()`
  cleanup path, preventing stale callbacks.
- Reduced motion and asset-failure fallbacks are straightforward: skip Vivus/draw and show
  the fully drawn static SVG while still swapping stage + phrase on the same timer.

**Alternatives considered**:
- **Let Vivus callbacks drive phrase changes**: Couples timing to animation frames and
  would desynchronize under reduced motion or slow devices. Rejected.
- **Separate phrase interval plus stage animation timeline**: Can drift and show a phrase
  that does not match the visible diagram. Rejected.
- **Play all stages as one long SVG timeline**: Harder to pair phrases and to loop/cleanup;
  does not match "single animation at a time". Rejected.

**Vivus integration notes**:
- `app.js` is an ES module; CSP allows `script-src 'self'`. Vendor Vivus as a local ES
  module wrapper (e.g. `vendor/vivus.module.js`) and load it with dynamic `import()` on
  preparation start inside `try/catch`; if import/instantiation fails, render static SVG
  and continue with the timer.
- Normalize selected Lucide icons to stroke-only `<path>` elements at vendoring time so
  `oneByOne` handles every shape without runtime shape conversion (`pathformer`).
- Render SVG with `document.createElementNS` and text with `textContent`; keep
  `innerHTML`/`insertAdjacentHTML`/`document.write` forbidden.
- Vivus instances are destroyed on stage change and cleanup; guard callbacks with the active
  request id and a stage token so late frames cannot mutate the DOM after cancel.

## 4. Loading view layout: top animation/phrases, lower skeleton

**Decision**: Split `#preparation-view` into two ordered, visually distinct zones:
- **Top**: heading/copy, one single stage mount, the status phrase live region, status note,
  and long-wait reassurance.
- **Lower**: visible "Loading your itinerary" label plus the existing skeleton
  (`route`, `budget`, `itinerary`, `attractions`, `costs` placeholders in DOM order). Keep
  skeleton `aria-hidden` and static under reduced motion.

**Rationale**: Directly implements the user's described layout ("a top section with the
animation and phrases. below section showing itinerary skeleton and loading") and removes
the four-card grid. Keeps the existing skeleton contract and plan-shaped regions. DOM order
ensures screen readers encounter the polite phrase before decorative skeleton; cancel
remains at the bottom.

**Alternatives considered**:
- **Side-by-side animation and skeleton**: Contradicts "top section ... below section".
  Rejected.
- **Skeleton inside the animation card**: Blurs the two zones and can reintroduce multiple
  card visuals. Rejected.

## 5. Testing and docs strategy

**Decision**: Update `tests/test_web_ui.py` as the authoritative static/serving contract
for the new markup and behaviour, and update `README.md` in the same change. Keep all tests
hermetic (no browser/network). Add checks for:
- unified section containment of all controls and one submit; absence of separate
  `#preferences` section/"Shape the trip" block;
- exactly one `#loading-stage` mount; top zone preceding `#skeleton`; absence of old
  `.illustration-card`/bespoke travel SVG classes;
- `STAGES` size ≥ 8, each entry with icon + non-empty truthful phrase, interval 4000 ms;
- stage/phrase same-tick advance, loop, cleanup, reduced-motion and Vivus-failure fallback
  code hooks;
- serving/content-type/security-header coverage for `assets/vendor/*` and license files;
- license/attribution notices present; no external URLs/emoji in served HTML/CSS/JS;
- no `innerHTML` etc.

**Rationale**: Keeps the existing test-first quality gate and prevents regressions of the
old four-card/hardcoded artwork or split form. Manual quickstart covers visual sync,
offline, reduced motion, keyboard, and responsive checks that static tests cannot.

**Alternatives considered**: Browser automation (Playwright) for timing checks; rejected
because the constitution requires hermetic tests without new runtime/browser dependencies.
