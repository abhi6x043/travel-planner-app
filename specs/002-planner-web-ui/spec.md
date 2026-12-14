# Feature Specification: Travel Planner Web UI

**Feature Branch**: `002-planner-web-ui` (informational; no branch hook configured)

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "create a modern ui for the app with a light theme using ui-ux-pro-max-skill. don't show a still screen while itenerary is prepared. sow some animated svgs related to travel on the page and show random messages like gathering destination details, finding best routes, curating your itenerary - make it catchy phrases. load skeleton components of the plan while loading."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Watch the Planner Prepare a Trip (Priority: P1)

A traveller opens the web interface, enters a destination, and submits the request. Instead of a frozen screen or an unhelpful spinner, the page comes alive: travel-themed animated illustrations keep the page moving, playful status phrases rotate to show what is being worked on, and skeleton placeholders outline the plan that is about to appear. When the plan is ready, the skeleton is replaced in place by the finished itinerary.

**Why this priority**: This is the core promise of the feature — turning the wait for a synchronous plan into an engaging, informative experience. Without it the UI is just a form and a long pause.

**Independent Test**: Enter a destination, submit, and observe that within a moment the page shows moving travel artwork, at least one rotating status phrase, and skeleton plan components; when the response arrives, a complete plan replaces the skeleton without a full page reload.

**Acceptance Scenarios**:

1. **Given** the traveller submits a valid destination, **When** the request is in flight, **Then** the page displays animated travel-themed illustrations, a rotating catchy status message, and skeleton plan components rather than a still or blank screen.
2. **Given** the request is in flight, **When** several seconds pass, **Then** the status message changes to a different phrase at a readable interval while the illustrations continue to animate.
3. **Given** the plan response arrives, **When** the page updates, **Then** the skeleton placeholders are replaced by the itinerary, route, timing, attractions, and cost information without a full page reload.
4. **Given** the plan response includes fallback warnings, **When** the plan is displayed, **Then** a clear, non-alarming notice explains that some live data was unavailable and the plan used a fallback.

---

### User Story 2 - Review a Complete, Trustworthy Plan (Priority: P2)

After the plan is prepared, the traveller reads the day-by-day itinerary and checks the practical details at a glance: origin and destination, route distance and driving time, departure/arrival/return times, suggested attractions, number of travellers, and a transparent cost breakdown. When a budget was supplied, the page says plainly whether the estimate fits and, if not, the least possible cost and shortfall.

**Why this priority**: The loading experience is only valuable if the result it reveals is complete, legible, and auditable. Travellers must trust the numbers before acting on them.

**Independent Test**: Submit a trip and confirm the displayed result contains the itinerary plus every structured trip fact and cost figure returned by the planning service, and that budget status is stated when a budget is provided.

**Acceptance Scenarios**:

1. **Given** a completed plan, **When** the traveller views it, **Then** the itinerary text, route, timing, attractions, travellers, and full cost breakdown are all present and readable.
2. **Given** a completed plan with a budget, **When** the estimate is within budget, **Then** the page reports it is within budget and shows the spare amount.
3. **Given** a completed plan with a budget, **When** the estimate exceeds the budget, **Then** the page clearly states the budget is not achievable, the least possible cost, and the shortfall.
4. **Given** a one-day trip, **When** the cost breakdown is shown, **Then** hotel cost and nights are presented as absent rather than a misleading value.

---

### User Story 3 - Tailor the Trip and Recover from Problems (Priority: P3)

A traveller optionally adjusts trip length, departure time, start date, travellers, budget, and origin before submitting. If the request is rejected or the service fails, the traveller sees a clear explanation and can retry with their inputs still filled in.

**Why this priority**: Personalisation and graceful recovery make the UI practical, but the core loading-and-result flow delivers value without them.

**Independent Test**: Submit an invalid or failing request, confirm a clear error is shown and the entered values are preserved, then correct the input and successfully retrieve a plan.

**Acceptance Scenarios**:

1. **Given** the traveller uses the optional trip-shaping controls, **When** they enter values, **Then** those values are submitted and reflected in the returned plan.
2. **Given** the traveller leaves optional values empty, **When** they submit, **Then** the plan is generated using the service defaults.
3. **Given** an invalid field, **When** the traveller submits, **Then** the page identifies the offending field, explains the problem, and does not start planning.
4. **Given** a planning request fails, **When** the error is shown, **Then** the traveller can retry in one action without retyping their trip details.

---

### User Story 4 - Use the Planner on Any Device or Ability (Priority: P3)

A traveller on a small phone, with a keyboard, with a screen reader, or with reduced-motion enabled can complete the whole flow and read the plan comfortably.

**Why this priority**: Accessibility and responsiveness broaden who can use the feature, but they do not block the primary desktop flow.

**Independent Test**: Complete the full journey using only the keyboard at a 375px viewport with reduced motion enabled and confirm all content and status changes remain usable and understandable.

**Acceptance Scenarios**:

1. **Given** a 375px-wide viewport, **When** the traveller uses the page, **Then** the form, loading state, and plan remain readable with no horizontal scrolling for primary content.
2. **Given** a keyboard-only traveller, **When** they navigate, **Then** focus is always visible and every interactive control is reachable and operable.
3. **Given** reduced motion is enabled, **When** the planner is preparing a trip, **Then** motion is minimised but status messages and skeleton structure still convey progress.
4. **Given** a screen reader, **When** the status message changes or the plan replaces the skeleton, **Then** the change is announced politely without hijacking focus.

---

### Edge Cases

- **Very slow generation**: After an extended wait, the page keeps rotating phrases and offers reassurance plus a way to cancel or retry; it never appears frozen.
- **Request fails after the loading state begins**: The skeleton is replaced by a clear error with a single retry action, and the traveller's inputs are preserved.
- **Connection lost mid-request**: The page reports the interruption in plain language and lets the traveller retry.
- **Provider fallback**: Mock data or a template itinerary is presented as a successful plan with a visible, calm notice — not as an error.
- **Budget below the least possible cost**: The plan still displays, with the budget outcome and least possible cost prominent.
- **One-day trip**: No hotel line or zero nights is presented misleadingly.
- **Very long itinerary**: The itinerary remains readable and scrollable without breaking layout or hiding the cost summary.
- **Malformed or missing destination**: Inline validation prevents submission and focuses the offending field.
- **Rapid repeat submissions**: Repeated activation does not create overlapping in-flight states or duplicate renders.
- **Switching trips while loading**: Starting a new trip cleanly resets the loading state and results.
- **Reduced motion or low-power device**: Animation is reduced without losing the signal that work is in progress.
- **Status phrases must stay honest**: Catchy messages must not claim capabilities the plan does not include (for example weather or bookings), so users are not misled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The interface MUST let a traveller submit a trip request with a destination as the only required field.
- **FR-002**: The interface MUST optionally accept trip length, departure time, start date, number of travellers, budget, and origin, matching the planning service's supported inputs. Provider and model selection are service configuration and MUST NOT be exposed as page controls.
- **FR-003**: The interface MUST validate inputs before submission, identify each offending field in plain language, move focus appropriately, and not begin planning when validation fails.
- **FR-004**: During the preparation phase the interface MUST NOT show a blank, frozen, or purely static screen; it MUST present continuously visible progress cues from the moment of submission.
- **FR-005**: The preparation phase MUST display animated, travel-themed vector illustrations that do not rely on photography or emoji as structural graphics.
- **FR-006**: The preparation phase MUST display a rotating set of at least six catchy, travel-relevant status phrases (for example "Gathering destination details", "Finding the best routes", "Curating your itinerary") that change at a readable interval.
- **FR-007**: Status phrases MUST be truthful about the planning work and MUST NOT promise outcomes the plan does not provide.
- **FR-008**: The preparation phase MUST display skeleton placeholders shaped like the eventual plan, covering at least the itinerary, route/timing, attractions, and cost summary areas.
- **FR-009**: When the plan arrives, the interface MUST replace the skeleton with the real content in place, without a full page reload or loss of context.
- **FR-010**: The completed plan view MUST show the itinerary text, origin and destination, route distance and driving time, departure/arrival/return timing, attractions, travellers, the full cost breakdown, and the generation source.
- **FR-011**: When a budget is supplied, the interface MUST state whether the estimate is within budget, the total estimate, the least possible cost, and the shortfall when exceeded, consistent with the planning service.
- **FR-012**: The interface MUST surface fallback warnings as a calm, visible notice that distinguishes reduced data quality from outright failure.
- **FR-013**: The interface MUST present failures and validation errors with a clear message and a one-action retry that preserves the traveller's inputs.
- **FR-014**: The interface MUST be a modern, sleek, light-first experience with a high-contrast hero, a coherent visual system (colour, typography, spacing, shape), and optional trip controls that do not read as a generic form grid; the system is applied consistently across the form, loading state, and plan.
- **FR-015**: The interface MUST be responsive and usable from small phone widths through desktop widths, with all primary content and actions reachable.
- **FR-016**: The interface MUST meet accessible contrast for text and essential controls, provide visible keyboard focus, use semantic structure and labels, and expose status changes to assistive technology.
- **FR-017**: The interface MUST honour the user's reduced-motion preference by reducing or replacing animation while preserving progress feedback.
- **FR-018**: The interface MUST keep repeated or interrupted submissions isolated so stale results never replace the current trip.
- **FR-019**: The interface MUST NOT persist trip data beyond the session or send it anywhere other than the configured planning service.
- **FR-020**: The interface MUST communicate the preparation state immediately after submission without waiting for the plan response.

### Key Entities *(include if data involved)*

- **Trip Request**: The traveller's inputs — required destination plus optional origin, trip length, departure time, start date, travellers, and budget.
- **Preparation State**: The in-flight experience — animated travel illustrations, rotating status phrase, elapsed reassurance, and plan-shaped skeleton placeholders.
- **Plan Result**: The returned plan containing itinerary text, structured trip facts, generation source, warnings, and timestamp.
- **Trip Summary**: Route, timing, attractions, travellers, and budget context.
- **Cost Breakdown**: Auditable money figures including fuel, food, hotel, buffer, total estimate, nights, and trip days.
- **Budget Evaluation**: Within-budget status, total estimate, least possible cost, and shortfall.
- **Fallback Notice**: A non-blocking message describing which live data was unavailable and what was used instead.
- **Error State**: A plain-language explanation of a validation or planning failure together with a retry path.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of travellers who enter only a destination and submit reach a complete plan on their first attempt.
- **SC-002**: Visible progress cues (motion and/or a status phrase and skeleton) appear within 500 ms of submission, so the page is never perceived as still.
- **SC-003**: The status phrase changes at an interval between 3 and 8 seconds, and the phrase pool contains at least six distinct messages.
- **SC-004**: Skeleton placeholders appear within 300 ms and approximate the final plan layout so that the completed plan causes no noticeable jump or reflow of already-visible content.
- **SC-005**: The interface is usable at 375 px and 1440 px widths with no horizontal scrolling for primary content, and all primary actions remain reachable.
- **SC-006**: 100% of primary text meets a 4.5:1 contrast ratio and essential controls meet non-text contrast guidance in the light theme.
- **SC-007**: A keyboard-only traveller can complete the full submit-to-plan journey without a pointer.
- **SC-008**: With reduced motion enabled, the preparation state still communicates progress through text and static structure, and no essential information is conveyed by motion alone.
- **SC-009**: When a request fails, a retry can be started in one action with 100% of previously entered inputs preserved.
- **SC-010**: Fallback warnings are visible whenever present, in 100% of returned plans that include them.
- **SC-011**: The plan view displays every structured fact and cost figure returned by the service, with no missing or contradictory values.

## Assumptions

- The web interface is delivered alongside the existing planning service and uses its current planning and trip-summary operations; no new backend capability is required by this feature.
- Planning is synchronous, so the preparation experience is indeterminate rather than a percentage-complete progress bar.
- The interface is English-only for this version; internationalisation is out of scope.
- There is no user account, saved trip history, or server-side persistence; a page refresh starts a new session.
- Light theme is the only theme in this version; dark mode is deferred.
- The visual direction is a modern, sleek, light-first travel aesthetic with a dark ink hero, warm paper surfaces, and adventure-orange / map-teal accents informed by the `ui-ux-pro-max` guidance; exact styling belongs to the technical plan.
- Animated illustrations are lightweight vector artwork that can run smoothly on typical mobile and desktop devices.
- Existing service validation rules and defaults (positive trip length and travellers, non-negative budget, departure time format, and future start date handling) are the source of truth. Provider and model selection stay configured on the service.
- A traveller may cancel or start a new trip while one is loading; the previous trip's result must not overwrite the new one.
- Budget figures are presented as returned by the service. The interface does not compute, round, or re-estimate costs; it may derive display-only differences between the supplied budget and the returned estimate (for example the spare amount or shortfall).
