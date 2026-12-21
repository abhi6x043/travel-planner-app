# Feature Specification: Export Prepared Itinerary as PDF

**Feature Branch**: `004-export-itinerary-pdf` (informational; no branch hook configured)

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "add an export button to the page once the itinerary is prepared. possibly as a downloadable pdf."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Download the Prepared Itinerary as a PDF (Priority: P1)

A traveller finishes planning a trip and sees the completed itinerary. An export control is now available on the plan view. The traveller activates it and receives a downloadable PDF containing the same trip information shown on the page, so they can keep, print, or share the plan outside the app.

**Why this priority**: The export is the whole feature. Without a working downloadable document there is no value, and the trip is already complete before export is offered.

**Independent Test**: Submit a valid trip, wait for the plan to render, activate the export control, and confirm a PDF file downloads and opens with the trip content inside.

**Acceptance Scenarios**:

1. **Given** a trip has been prepared successfully, **When** the plan view is shown, **Then** an export control is visible and clearly labelled as exporting or downloading the itinerary.
2. **Given** the plan view is visible, **When** the traveller activates the export control, **Then** a PDF file downloads to their device without navigating away, reloading the page, or losing the displayed plan.
3. **Given** the downloaded PDF is opened, **Then** it contains the destination, trip summary, route and timing, budget, attractions, cost breakdown, warnings/notes, and the full day-by-day itinerary that were shown for that trip.
4. **Given** the traveller has not yet prepared a trip, or preparation is still in progress, **When** they look at the page, **Then** the export control is not offered.

---

### User Story 2 - Get a Readable, Self-Contained Document (Priority: P1)

The traveller opens the downloaded PDF and can read it comfortably on screen or on paper. Headings, day-by-day sections, cost figures, and tables are laid out clearly, pages break sensibly, and nothing is clipped, overlapping, or cut off.

**Why this priority**: A file that downloads but is unreadable or incomplete fails the user's real goal of carrying the itinerary with them.

**Independent Test**: Export a trip with several days, attractions, a cost table, and notes, then inspect the PDF at normal zoom and when printed to confirm all content is present, legible, and paginated without truncation.

**Acceptance Scenarios**:

1. **Given** a prepared plan, **When** it is exported, **Then** the PDF presents the trip title and key facts first, followed by clearly separated sections for route/timing, budget, attractions, costs, notes, and itinerary.
2. **Given** an itinerary that is longer than one page, **When** it is exported, **Then** the content flows across multiple pages with repeated or clear section context and no text is cut off at page edges.
3. **Given** destinations, notes, or itinerary text containing special characters or non-Latin scripts, **When** they are exported, **Then** the characters render correctly and are not replaced by placeholders.
4. **Given** a cost breakdown, **When** it is exported, **Then** the amounts and labels remain associated and readable, including on a narrow page.
5. **Given** the plan includes warnings or fallback-data notes, **When** it is exported, **Then** those notes appear in the document so the traveller is not misled about data quality.

---

### User Story 3 - Export Reliably on Any Device or Ability (Priority: P2)

A traveller on a phone, using a keyboard, or using a screen reader can find and activate export, understand that a file is being prepared, and recover if the download fails.

**Why this priority**: Export is a secondary action, but it must not be a dead end for users who rely on assistive technology or small screens.

**Independent Test**: Complete the journey at a 375px viewport using only the keyboard, then with a screen reader, and confirm export is reachable, announces its state, and produces a file or a clear recoverable error.

**Acceptance Scenarios**:

1. **Given** a keyboard-only traveller, **When** they navigate the plan view, **Then** the export control is reachable with visible focus and can be activated without a pointer.
2. **Given** a screen reader, **When** export starts and completes or fails, **Then** the state change is announced politely without moving focus unexpectedly.
3. **Given** a small phone viewport, **When** the plan view is shown, **Then** the export control remains visible and usable with no horizontal scrolling for primary content.
4. **Given** the traveller activates export repeatedly, **When** the first export is still being prepared, **Then** duplicate downloads are not started and the control communicates that work is in progress.
5. **Given** the document cannot be produced, **When** export fails, **Then** a plain-language message explains what happened, the plan stays on screen unchanged, and the traveller can try again in one action.

---

### User Story 4 - Export Without Leaking Trip Data (Priority: P2)

The traveller's trip details stay between their device and the planning service. Exporting does not send the itinerary to an unrelated third party or enable telemetry.

**Why this priority**: The itinerary contains personal travel plans, so privacy is a baseline expectation even though it does not affect the primary export flow.

**Independent Test**: Export a trip while observing network activity and confirm no trip content is sent to any destination other than what is already required by the existing planner.

**Acceptance Scenarios**:

1. **Given** a prepared plan, **When** the traveller exports it, **Then** no trip content is transmitted to any third party beyond the already-configured planning service.
2. **Given** the export completes, **When** network activity is reviewed, **Then** no analytics or telemetry event carrying trip data is emitted.

---

### Edge Cases

- **Export before a plan exists**: No export control is shown while the form is being filled or while loading; it appears only with a successfully prepared plan.
- **Very long itinerary**: The document paginates and keeps all content rather than truncating or shrinking text below a readable size.
- **Special characters and currency**: Non-Latin scripts, accented names, em dashes, and the rupee symbol render correctly in the PDF.
- **Missing optional sections**: If a plan omits attractions, warnings, or itinerary text, the PDF is still generated and clearly indicates the missing part instead of breaking.
- **Fallback or degraded data**: Warnings and fallback notes are included in the PDF so the traveller knows the data quality.
- **Repeated or rapid activation**: Duplicate exports are suppressed while one is in progress; the control reflects the busy state.
- **Download blocked or generation fails**: A clear, retryable message appears, the plan is preserved, and no partial or corrupt file is presented as complete.
- **Browser or device restriction**: If the environment cannot produce or save a PDF, the traveller is told plainly and offered the best available alternative without losing the plan.
- **New trip started**: Any pending or previously generated export is cleared so a stale document cannot be downloaded for a different trip.
- **Very long destination or notes**: Long text wraps and does not overflow the page or overlap other content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The interface MUST offer an export control on the plan view only after a trip has been prepared successfully.
- **FR-002**: The interface MUST NOT show the export control before a plan exists or while a plan is still being prepared.
- **FR-003**: The export control MUST be clearly labelled so a traveller understands it downloads the prepared itinerary as a PDF.
- **FR-004**: Activating export MUST produce a downloadable PDF file and MUST NOT navigate away, reload the page, or discard the displayed plan.
- **FR-005**: The PDF MUST contain the destination/title, trip summary facts, route and timing, budget, attractions, cost breakdown, warnings/notes, and the full day-by-day itinerary that are shown for the current trip.
- **FR-006**: The exported document MUST reflect the currently displayed plan, including any fallback or warning notes, so the file and the page do not disagree.
- **FR-007**: The PDF MUST use clear section headings and readable typography, and MUST paginate long content without clipping, overlap, or truncation.
- **FR-008**: The PDF MUST render special characters, non-Latin scripts, and currency symbols correctly.
- **FR-009**: The downloaded file name MUST identify the trip destination and the export date, and MUST use filesystem-safe characters.
- **FR-010**: The export control MUST show an in-progress state and MUST prevent duplicate exports while one is being produced.
- **FR-011**: If export fails, the interface MUST show a plain-language, retryable error and MUST preserve the plan and the traveller's context.
- **FR-012**: The export control MUST be keyboard reachable with visible focus and operable without a pointer.
- **FR-013**: Export state changes and outcomes MUST be announced to assistive technology politely without unexpectedly moving focus.
- **FR-014**: The export control MUST remain visible and usable from small phone widths through desktop widths, with no horizontal scrolling for primary content.
- **FR-015**: Export MUST NOT send trip content to any third party beyond the already-configured planning service and MUST NOT emit analytics or telemetry containing trip data.
- **FR-016**: Starting a new trip or clearing the current plan MUST clear any pending export so a stale document cannot be downloaded for a different trip.
- **FR-017**: The PDF MUST remain usable when the device is offline after the plan has been prepared, or MUST provide a clear explanation and alternative if local document production is unavailable.
- **FR-018**: Missing optional plan sections MUST NOT prevent export; the document MUST indicate the missing part instead of failing or showing blank content.

### Key Entities *(include if data involved)*

- **Prepared Plan**: The currently displayed trip result — destination, summary facts, route, timing, budget, attractions, cost breakdown, warnings, generation source, and itinerary text.
- **Export Request**: The traveller's activation of the export control for the current prepared plan.
- **Exported Document**: The downloadable PDF artifact derived from the prepared plan, including its file name, page layout, and section content.
- **Export State**: Whether export is unavailable, ready, in progress, completed, or failed, together with the message shown to the traveller.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The export control is visible within 1 second of the prepared plan appearing.
- **SC-002**: A typical one-to-five-day trip exports and begins downloading within 5 seconds of activation.
- **SC-003**: 100% of sections shown on the plan view are present in the exported PDF for the same trip.
- **SC-004**: Travellers can export without leaving the page or losing the displayed plan in 100% of successful exports.
- **SC-005**: A long itinerary spanning multiple pages is exported with zero truncated or missing sections.
- **SC-006**: The exported file name includes the trip destination and export date in 100% of exports.
- **SC-007**: A keyboard-only traveller can locate and activate export without a pointer.
- **SC-008**: Export remains usable at 375 px and 1440 px widths with no horizontal scrolling for primary content.
- **SC-009**: Failed exports show a retryable message and preserve the plan in 100% of failure cases.
- **SC-010**: Zero third-party requests carrying trip content are made during export.

## Assumptions

- PDF is the only export format for this version; other formats such as calendar files, plain text, or email delivery are out of scope.
- The exported document is generated from the plan already returned by the planning service; export does not trigger a new planning run or change the plan.
- The document follows the information already shown on the plan view rather than introducing new trip data or calculations.
- The existing planning service, its validation, defaults, and response shape are unchanged by this feature.
- Export is available in the same supported browsers as the existing planner; if a browser cannot produce a PDF, a clear fallback message is acceptable.
- The app remains English-only, light-theme only, and without accounts or saved trips; exports are not stored on the server.
- Currency and cost values are presented exactly as in the prepared plan.
- "Once the itinerary is prepared" means the success state where the completed plan view is visible to the traveller.
