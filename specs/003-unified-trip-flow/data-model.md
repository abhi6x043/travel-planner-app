# Data Model: Unified Trip Flow & Sequential Loading

**Feature**: `003-unified-trip-flow` | **Date**: 2026-12-20

This feature is frontend-only; it does not add or change persisted data or backend models.
The entities below describe the client-side form, loading sequence, vendor assets, and UI
state that the static page manages in memory.

## 1. Trip Request (existing, unchanged shape)

| Field | Required | Type / constraints | Notes |
| --- | --- | --- | --- |
| `destination` | Yes | string, 1..200 chars, trimmed | Quick-pick chips fill this value; inline error slot `#destination-error`. |
| `days` | No | integer ≥ 1 | Stepper control; blank means service default. Error `#days-error`. |
| `people` | No | integer ≥ 1 | Stepper control; blank means service default. Error `#people-error`. |
| `budget` | No | number ≥ 0 | Money input with `Rs.` prefix and shortcut chips; blank means no limit. Error `#budget-error`. |
| `source` | No | string ≤ 200 chars, or coordinate pair within valid ranges | Origin field. Error `#source-error`. |
| `date` | No | `YYYY-MM-DD` valid calendar date | Start date input. Error `#date-error`. |
| `start` | No | 24-hour `HH:MM` | Leave-at time input. Error `#start-error`. |

Validation, defaults, and payload conversion (`toPayload`, `validate`, `mapServerField`)
remain unchanged; only the visual containment changes: all controls and the single
`#submit-plan` button live inside one unified section (`#trip-builder`).

### Unified section composition

| Sub-region | Controls | Constraint |
| --- | --- | --- |
| Identity / required | `destination`, quick-pick chips, helper text, error slot | Always visible first inside the unified surface. |
| Optional details | `date`, `start`, `days`, `people`, `budget`, `source`, steppers, budget chips | Grouped semantically inside the same surface (e.g. `fieldset`/`legend`), visually part of one section, not a separate card. |
| Action | `#submit-plan` (one submit), footnote | Only one submit action for the form. |

## 2. Loading Stage

An ordered entry in the sequential preparation animation.

| Field | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | string | unique, stable | Used as a DOM/data identifier and stage token guard. |
| `icon` | string | key present in vendored Lucide icon map | Normalized to stroke-only `<path>` geometry. |
| `phrase` | string | non-empty, truthful, no emoji, distinct | Rendered into `#status-phrase` in the same tick the stage becomes visible. |

### Default stage table (8 stages)

| Index | `id` | Lucide icon | Phrase |
| --- | --- | --- | --- |
| 0 | `destination` | `map-pin` | Gathering destination details |
| 1 | `routes` | `route` | Finding the best routes |
| 2 | `itinerary` | `list-checks` | Curating your itinerary |
| 3 | `scouting` | `compass` | Scouting hidden gems |
| 4 | `budget` | `wallet` | Balancing the budget |
| 5 | `drive` | `car-front` | Mapping the scenic drive |
| 6 | `packing` | `luggage` | Packing the plan |
| 7 | `checks` | `clipboard-check` | Checking the details |

Validation rules for the stage table (enforced by static tests):
- length ≥ 6 (default 8, preserving the existing eight-phrase pool);
- every `phrase` is non-empty, distinct, free of emoji, and truthful about planning work
  (no weather/booking claims);
- every `icon` resolves to a vendored line icon;
- stage index is always `0..length-1`.

## 3. Loading Sequence State

In-memory controller state owned by `app.js`.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `index` | integer | `0` | Current stage index. |
| `stageToken` | integer | `0` | Monotonic token incremented per render/cleanup to reject stale Vivus callbacks. |
| `intervalTimer` | timer id \| null | `null` | Single 4000 ms timer advancing stages and phrases together. |
| `longWaitTimer` | timer id \| null | `null` | Existing long-wait reassurance timer. |
| `vivus` | Vivus instance \| null | `null` | Active stroke-draw instance for the current stage. |
| `motionReduced` | boolean | from `prefers-reduced-motion` | Disables drawing/transition motion. |
| `animationAvailable` | boolean | derived | False when Vivus import/init fails; static SVG fallback is used. |

### State transitions

| From | Trigger | Action | To |
| --- | --- | --- | --- |
| idle / success / error | Submit valid trip | Reset `index=0`, clear errors, show preparation view, render stage 0 + phrase 0 together, start draw (unless reduced motion), start 4000 ms timer and long-wait timer. | preparing |
| preparing (stage `i`) | 4000 ms tick | Increment/wrap `index`, destroy previous Vivus instance, render next stage SVG + matching phrase in the same tick, restart draw (unless reduced motion), keep timer. | preparing (stage `i+1 mod n`) |
| preparing | Plan response arrives | Cleanup timers/Vivus/stage token, render plan, show plan view, focus plan title, announce. | success |
| preparing | Request error | Cleanup timers/Vivus/stage token, show error view with retry. | error |
| preparing | Cancel / start over / new trip | Abort/invalidate request, cleanup timers/Vivus/stage token, return to form with inputs preserved or reset as before. | idle |
| preparing | `prefers-reduced-motion` | On each tick swap fully drawn static SVG + phrase together with no draw/transition motion; no Vivus instance. | preparing |
| preparing | Vivus unavailable | Render static fully drawn stage SVG; continue stage + phrase timer. | preparing |
| any | pagehide | Abort active request/timers as existing behaviour. | (session ends) |

Invariants:
- At most one stage SVG exists in `#loading-stage` at any time.
- The stage mount and `#status-phrase` are updated in one function call per tick; there is
  no second phrase-only timer.
- No animation callback may mutate DOM after cleanup (guarded by `stageToken` and
  request id).
- Skeleton placeholders are independent of stage state and remain visible for the entire
  preparing state.

## 4. Preparation View Regions

| Region | Element contract | Visibility | Accessibility |
| --- | --- | --- | --- |
| Top loading zone | `#loading-stage-section` (or equivalent) containing heading/copy, `#loading-stage`, `#status-phrase`, status note, `#long-wait` | Visible only in `preparing` (long-wait reveals after 20 s) | Heading focused on entry; phrase is `role="status" aria-live="polite" aria-atomic="true"`; stage is `aria-hidden="true"`. |
| Lower plan zone | `#skeleton-section` containing visible loading label and `#skeleton` | Visible only in `preparing` | Skeleton is `aria-hidden="true"`; loading label visible text; no duplicate live region. |
| Skeleton regions | `data-region="route"`, `"budget"`, `"itinerary"`, `"attractions"`, `"costs"` | Inside lower zone, DOM order preserved | Decorative. |
| Actions | `#cancel-request` in `.preparation-actions` below the lower zone | Visible in `preparing` | Existing keyboard/focus behaviour. |

## 5. Vendor Asset

| Field | Value / constraint |
| --- | --- |
| Artwork provider | Lucide line icon geometry (selected icons). |
| Animation library | Vivus 0.4.6 (line-drawing engine, local ES module wrapper). |
| Local asset paths | `travel_planner/web/assets/loading-stages.js` (icon geometry + stage pairs), `assets/vendor/vivus.module.js` (MIT build wrapper). |
| License files | `assets/vendor/licenses/Lucide-LICENSE.txt` (ISC + Feather MIT notice), `Vivus-LICENSE.txt` (MIT), `ATTRIBUTION.md`. |
| Attribution requirement | Copyright + permission notices preserved in the license files; visible attribution/links in the page footer (relative links only). |
| Network/telemetry | None; no remote URLs, no telemetry, no trip data. |
| Load fallback | If Vivus module missing/fails, static SVG stage still renders and sequence timer continues. If icon key missing, generic line placeholder SVG renders. |

## 6. UI State

Existing states remain: `idle`, `preparing`, `success`, `error` on `document.body.dataset.state`.

| State | Unified form | Preparation view | Plan view | Error view |
| --- | --- | --- | --- | --- |
| `idle` | Visible | Hidden | Hidden | Hidden |
| `preparing` | Hidden | Visible (top stage + lower skeleton) | Hidden | Hidden |
| `success` | Hidden | Hidden | Visible | Hidden |
| `error` | Hidden | Hidden | Hidden | Visible |

No new states are introduced; the existing `setState`, cancellation, retry, and stale
response isolation logic stays authoritative.
