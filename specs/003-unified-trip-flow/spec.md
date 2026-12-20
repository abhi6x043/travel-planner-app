# Feature Specification: Unified Trip Flow & Sequential Loading

**Feature Branch**: `003-unified-trip-flow` (informational; no branch hook configured)

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "refine the webui a bit. plan a route card and shape your trip card is kept separate. both should be in the single section. also the animtions in second page are hardcoded. find some open source or free to use web components or elements available online and use them intead of it. actually I was thinking of it as a single animation at a time. not to show in separate cards. a top section with the animation and phrases. below section showing itenerary skeleton and loading. the animation can be line diagrams appears one after other. also the phrases appear in sync with the animation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enter and Shape a Trip in One Place (Priority: P1)

A traveller opens the planner and sees a single unified trip section instead of two separate cards. The destination and every optional trip-shaping control (days, travellers, budget, origin, start date, departure time) live together in that one section. The traveller fills in what they want and submits once.

**Why this priority**: The current split between "Plan a new route" and "Shape the trip" forces the traveller to scan two separate areas and implies a two-step flow that does not exist. Merging them is the smallest change that makes the form feel like one coherent task.

**Independent Test**: Load the page and confirm all trip inputs and the single submit action appear inside one visually unified section, with no separate "Plan a new route" card and no separate "Shape the trip" card.

**Acceptance Scenarios**:

1. **Given** the traveller opens the planner, **When** the page renders, **Then** the destination field and the optional shaping controls are presented within one unified section and one submit action is available.
2. **Given** the traveller enters a destination and optional values, **When** they submit, **Then** the same request is sent as before and the returned plan reflects the chosen values.
3. **Given** the traveller leaves optional controls empty, **When** they submit, **Then** the service defaults are used and the plan still succeeds.
4. **Given** an invalid field inside the unified section, **When** the traveller submits, **Then** the offending field is identified in plain language, focus moves appropriately, and planning does not start.

---

### User Story 2 - Watch One Continuous Loading Sequence (Priority: P1)

After submitting, the traveller sees a loading view with two clear layers. At the top, a single animation plays one line-diagram stage at a time, each stage paired with a matching status phrase that appears in sync. Below it, an itinerary-shaped skeleton and loading indication show the plan that is being prepared. The animation never appears as a grid of separate illustration cards.

**Why this priority**: This is the visual refinement the traveller explicitly asked for: one animation at a time, phrases synced to it, and the skeleton in its own lower area. It replaces the current four-card illustration strip with a calmer, more legible progress story.

**Independent Test**: Submit a trip and observe that only one animation stage is visible at any moment, the matching phrase changes with each stage, and the skeleton sits below the animation/phrase area rather than beside the animation cards.

**Acceptance Scenarios**:

1. **Given** the traveller submits a valid trip, **When** the loading view appears, **Then** a top area shows a single line-diagram animation stage and its paired phrase, and a lower area shows itinerary skeleton placeholders and a loading indication.
2. **Given** the loading view is running, **When** the current stage completes, **Then** the next line-diagram stage appears and its matching phrase becomes visible at the same time, with the previous stage no longer shown.
3. **Given** the loading view has cycled through all stages, **When** the plan has still not arrived, **Then** the sequence continues in a calm loop without showing multiple stages at once.
4. **Given** the plan response arrives, **When** the view updates, **Then** the loading view is replaced in place by the completed plan without a full page reload.
5. **Given** the traveller cancels while loading, **When** the loading view closes, **Then** the animation stops and no stale stage or phrase remains visible.

---

### User Story 3 - Use Free, Open-Source Loading Artwork (Priority: P2)

The traveller sees polished line-diagram loading artwork that is built from freely available, open-source or free-to-use web components or elements rather than bespoke hard-coded drawings, and the page still works when the device is offline.

**Why this priority**: The traveller asked to replace hard-coded animation with available free/open-source components. Doing so improves maintainability and visual quality, but the loading experience already delivers value if the artwork is simple.

**Independent Test**: Confirm the loading artwork is supplied by a free/open-source-licensed source, its license/attribution obligations are met, and the loading view still communicates progress with the network disabled.

**Acceptance Scenarios**:

1. **Given** the loading view is shown, **When** the animation artwork is inspected, **Then** it originates from a free or open-source licensed web component/element source and is not a bespoke hand-drawn illustration strip.
2. **Given** the chosen source requires attribution or a license notice, **When** the page is inspected, **Then** the required notice is present and accurate.
3. **Given** the device has no network connection, **When** the traveller submits a trip, **Then** the animation still displays or degrades to a static line diagram and the phrase and skeleton continue to communicate progress.

---

### User Story 4 - Use the Refined Loading Experience on Any Device or Ability (Priority: P3)

A traveller on a small phone, with a keyboard, with a screen reader, or with reduced motion enabled can use the unified section and follow the sequential loading sequence without confusion.

**Why this priority**: Accessibility and responsiveness keep the refinement usable for everyone, but they do not block the primary desktop flow.

**Independent Test**: Complete the full journey at a 375px viewport with reduced motion enabled and using only the keyboard, and confirm the unified section and the synced stage/phrase sequence remain usable and understandable.

**Acceptance Scenarios**:

1. **Given** a 375px-wide viewport, **When** the traveller uses the unified section and loading view, **Then** all content remains readable with no horizontal scrolling for primary content.
2. **Given** a keyboard-only traveller, **When** they navigate, **Then** focus is always visible and every interactive control is reachable and operable.
3. **Given** reduced motion is enabled, **When** the planner is preparing a trip, **Then** the animation does not auto-advance through drawing motion, a static line diagram and the current phrase remain visible, and progress is still conveyed.
4. **Given** a screen reader, **When** the stage and phrase change or the plan replaces the skeleton, **Then** the change is announced politely without hijacking focus.

---

### Edge Cases

- **Very slow generation**: The sequence keeps cycling one stage at a time and phrases stay in sync; the view never appears frozen and never shows more than one stage at once.
- **Animation asset unavailable**: If a remote component or asset cannot load, a static line diagram and the current phrase remain so progress is still clear.
- **Reduced motion or low-power device**: Motion is minimised, one static stage remains, and text plus skeleton still convey progress.
- **Cancellation mid-stage**: Cancelling stops the sequence immediately and clears the stage and phrase.
- **Switching trips while loading**: Starting a new trip resets the sequence to its first stage and does not mix stages from the previous trip.
- **Rapid repeat submissions**: Repeated activation does not create overlapping sequences or duplicate loading views.
- **Request fails after loading begins**: The loading view is replaced by a clear error with a one-action retry and the traveller's inputs preserved.
- **Offline or local-only environment**: The unified section and loading sequence remain functional without network access.
- **Malformed or missing destination**: Inline validation inside the unified section prevents submission and focuses the offending field.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The interface MUST present the destination field and all optional trip-shaping controls (trip length, travellers, budget, origin, start date, departure time) within a single unified section.
- **FR-002**: The interface MUST NOT present the destination and trip-shaping controls as two separately labelled cards or a two-step "plan" then "shape" flow.
- **FR-003**: The unified section MUST provide one clear submit action that sends the same trip request as before.
- **FR-004**: The unified section MUST preserve existing validation, defaults, and input behaviour, including inline field errors and a focusable error summary.
- **FR-005**: During preparation, the interface MUST display exactly one animation stage at a time and MUST NOT display a grid or row of multiple animation cards.
- **FR-006**: The preparation view MUST place the animation stage and its status phrase in a top section, and the itinerary skeleton and loading indication in a separate lower section.
- **FR-007**: Animation stages MUST be line diagrams that appear one after another in a defined sequence.
- **FR-008**: Each animation stage MUST be paired with a matching status phrase, and the phrase MUST become visible in sync with its stage.
- **FR-009**: The sequence MUST loop calmly while the plan is being prepared and MUST stop when the plan arrives or the traveller cancels.
- **FR-010**: The preparation view MUST display skeleton placeholders shaped like the eventual plan, covering at least route/timing, attractions, cost summary, and itinerary areas.
- **FR-011**: The animation artwork MUST be supplied by freely available, open-source or free-to-use web components or elements rather than bespoke hard-coded illustration artwork.
- **FR-012**: The chosen artwork source MUST be used in compliance with its license, including attribution or notice requirements where applicable.
- **FR-013**: The interface MUST remain usable when the device is offline; the loading sequence MUST either work without network access or degrade to a static line diagram while phrases and skeleton continue to convey progress.
- **FR-014**: The interface MUST NOT allow third-party animation components to collect telemetry or send trip data anywhere other than the configured planning service.
- **FR-015**: Status phrases MUST be truthful about the planning work, MUST NOT promise outcomes the plan does not provide, and the phrase pool MUST contain at least six distinct messages.
- **FR-016**: Status phrases MUST change at a readable interval and MUST stay synchronized with the visible animation stage.
- **FR-017**: When the plan arrives, the interface MUST replace the loading view with the real content in place, without a full page reload or loss of context.
- **FR-018**: The interface MUST honour the user's reduced-motion preference by suppressing auto-advancing drawing motion while keeping a static stage, the current phrase, and the skeleton visible.
- **FR-019**: The interface MUST expose the current stage/phrase changes to assistive technology politely and MUST keep all interactive controls keyboard reachable with visible focus.
- **FR-020**: The unified section and preparation view MUST remain responsive and readable from small phone widths through desktop widths.
- **FR-021**: The interface MUST keep repeated or interrupted submissions isolated so stale stages, phrases, or results never replace the current trip.

### Key Entities *(include if data involved)*

- **Trip Request**: The traveller's inputs — required destination plus optional origin, trip length, departure time, start date, travellers, and budget — now entered in one unified section.
- **Loading Sequence**: The ordered set of line-diagram animation stages, each paired with a status phrase, displayed one at a time during preparation.
- **Preparation State**: The in-flight experience — the top animation/phrase area and the lower itinerary skeleton and loading indication.
- **Animation Asset Source**: The free/open-source component or element source that supplies the line-diagram artwork, together with its license and attribution obligations.
- **Plan Result**: The returned plan containing itinerary text, structured trip facts, generation source, warnings, and timestamp.
- **Error State**: A plain-language explanation of a validation or planning failure together with a retry path.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A traveller can enter a destination and any optional shaping values and submit from a single unified section in one action.
- **SC-002**: At every moment during preparation, exactly one animation stage is visible; no more than one stage is ever shown simultaneously.
- **SC-003**: The visible status phrase changes within 300 ms of its paired animation stage becoming visible, so the two are perceived as synchronized.
- **SC-004**: The preparation view shows a top animation/phrase area and a lower skeleton area within 500 ms of submission.
- **SC-005**: The phrase pool contains at least six distinct phrases and changes at an interval between 3 and 8 seconds.
- **SC-006**: 100% of the animation artwork is covered by a free or open-source license, and all required attribution or notice obligations are satisfied.
- **SC-007**: With network access disabled, the page still completes the submit-to-plan journey and the loading sequence still communicates progress.
- **SC-008**: With reduced motion enabled, a static stage and the current phrase remain visible and no essential progress information is conveyed by motion alone.
- **SC-009**: The unified section and preparation view are usable at 375 px and 1440 px widths with no horizontal scrolling for primary content.
- **SC-010**: A keyboard-only traveller can complete the full submit-to-plan journey without a pointer.
- **SC-011**: When a request fails, a retry can be started in one action with 100% of previously entered inputs preserved.

## Assumptions

- The "second page" refers to the in-flight preparation/loading view that appears after a trip is submitted.
- "Plan a route" refers to the current destination/composer card and "shape your trip" to the current optional preferences card; the refinement merges their contents into one section while keeping the same fields and submission behaviour.
- The merged section may use grouping or progressive disclosure to stay readable, as long as it reads as one section rather than two separate cards or steps.
- The animation sequence is expected to loop while planning is in flight, since planning is synchronous and indeterminate.
- The specific free/open-source animation source is a technical-planning decision; the specification only requires that it be free or open-source, license-compatible, locally usable, and gracefully degradable offline.
- The existing planning service, its validation rules, defaults, and response shape are unchanged by this refinement.
- Animated line diagrams are lightweight enough to run smoothly on typical mobile and desktop devices.
- The interface remains English-only, light-theme only, and without accounts or saved trips for this version.
- The visual direction and colour/typography system from the existing web UI are retained unless a specific change is needed to accommodate the unified section or sequential animation.
