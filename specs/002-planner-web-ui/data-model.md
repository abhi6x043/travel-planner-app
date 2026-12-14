# Phase 1 Data Model: Travel Planner Web UI

**Feature**: `002-planner-web-ui` | **Date**: 2026-12-13

The UI owns only ephemeral, client-side state. The API response remains the source of truth
for trip facts; the UI adds presentation state (form values, validation, preparation, and
error/notice handling) and never recalculates costs.

## Client-side entities

### Trip Form

The editable input model bound to the form controls.

| Field | Type | Required | Validation | Notes |
| --- | --- | --- | --- | --- |
| `destination` | string | Yes | Trimmed, 1-200 characters | Only required input. |
| `days` | integer or empty | No | Integer ≥ 1 | Sent only when provided. |
| `start` | string or empty | No | `HH:MM` 24-hour time | Departure time. |
| `date` | string or empty | No | `YYYY-MM-DD`; today/past/invalid resolves to tomorrow server-side | Client warns about past dates but does not block; server is source of truth. |
| `people` | integer or empty | No | Integer ≥ 1 | Travellers. |
| `budget` | number or empty | No | Finite number ≥ 0 | Used for budget evaluation. |
| `source` | string or empty | No | 1-200 characters; either a place name or `lat,lon` with latitude −90..90 and longitude −180..180 | Origin. |

Empty optional fields are omitted from the request payload so the service applies its
configured defaults. Provider and model selection stay service-configured and are not part of
the page's form model.

### Validation Error

| Field | Type | Description |
| --- | --- | --- |
| `field` | string | Form field name, or `body` for non-field errors. |
| `message` | string | Plain-language explanation safe to show to the traveller. |
| `source` | enum | `client` or `server`. |

The UI keeps an ordered list of validation errors so the error summary can link to each
affected field. Server `422` details are mapped by field name; unmapped details appear in
the summary as general messages.

### Request State

| Name | Meaning | Allowed transitions |
| --- | --- | --- |
| `idle` | Form visible, no request in flight | → `validating` on submit |
| `validating` | Client validation running | → `preparing` if valid; stays `validating` with errors if invalid |
| `preparing` | Request in flight and preparation view visible | → `success`; → `error`; → `idle` on cancel |
| `success` | Plan view visible | → `preparing` on new trip; → `idle` on reset |
| `error` | Error panel visible with preserved inputs | → `preparing` on retry; → `idle` on reset |

A monotonically increasing `requestId` plus an abort handle identifies the active request.
Any state transition that abandons the current request increments `requestId`, aborts the
handle, and clears all preparation timers.

### Preparation State

| Field | Type | Description |
| --- | --- | --- |
| `startedAt` | timestamp | When the request was submitted; used for elapsed reassurance. |
| `phraseIndex` | integer | Index of the visible phrase in the phrase pool. |
| `phraseTimer` | handle or null | Interval that advances the phrase every 4 s. |
| `elapsedTimer` | handle or null | Optional timer that reveals long-wait reassurance. |
| `requestId` | integer | Identifies the request this state belongs to. |
| `abortController` | object or null | Cancels the in-flight request. |

Phrase pool (minimum eight, truthful):

1. Gathering destination details
2. Finding the best routes
3. Curating your itinerary
4. Scouting hidden gems
5. Balancing the budget
6. Mapping the scenic drive
7. Packing the plan
8. Checking the details

The visible phrase is mirrored to a polite live region. Phrases must not promise weather,
bookings, real-time traffic, or other data the planner does not produce.

### Plan View Model

Derived directly from the `POST /api/v1/plans` response; no values are recomputed.

| Field | Type | Source | Display rule |
| --- | --- | --- | --- |
| `destination` | object | `trip.destination` | `name` shown as the plan title; coordinates shown in metadata when useful. |
| `sourceLabel` | string | `trip.source_label` | Shown as origin; may be a place name or coordinates. |
| `route` | object | `trip.route` | Distance in km and duration in hours, one decimal at most. |
| `attractions` | array | `trip.attractions` | Cards with name, category, typical hours, description; omit description when empty. |
| `suggestedDays` | integer | `trip.suggested_days` | Shown in trip facts. |
| `startTime` | string | `trip.start_time` | Departure. |
| `arrivalTime` | string | `trip.arrival_time` | Arrival. |
| `returnTime` | string | `trip.return_time` | Return. |
| `people` | integer | `trip.people` | Travellers. |
| `costs` | object | `trip.costs` | Rendered in the cost table; see below. |
| `budget` | number or null | `trip.budget` | Supplied budget, if any. |
| `withinBudget` | boolean or null | `trip.within_budget` | Drives the budget banner. |
| `leastPossibleBudget` | number | `trip.least_possible_budget` | Shown when the estimate exceeds the budget. |
| `itinerary` | string | `itinerary` | Rendered as a safe Markdown subset. |
| `generation` | object | `generation` | Display-only source, model used, and fallback flag. |
| `warnings` | array of strings | `warnings` | Shown in a calm notice. |
| `generatedAt` | timestamp | `generated_at` | Formatted for display. |

#### Cost Breakdown fields

`distance_km`, `fuel_litres`, `fuel_cost`, `food_cost`, `hotel_cost`, `total_cost`,
`fuel_cost_rounded`, `food_cost_rounded`, `hotel_cost_rounded`, `buffer_cost`,
`total_estimate`, `buffer_percent`, `people`, `trip_days`, `nights`, `details`.
All values are displayed as received. The UI may format numbers and prefix `Rs.` but MUST NOT
sum, round, or otherwise alter them.

### Budget Evaluation (view)

| Condition | Banner |
| --- | --- |
| `budget` is null | No budget banner; show total estimate as the headline cost. |
| `withinBudget` is true | "Within budget" with the difference between budget and `total_estimate` formatted for display. |
| `withinBudget` is false | "Over budget" with the shortfall and `leastPossibleBudget`. |

The difference and shortfall are formatting-only presentations of service values; no new
money calculation beyond subtracting two returned figures for display.

### Fallback Notice

| Field | Type | Description |
| --- | --- | --- |
| `visible` | boolean | True when `warnings` is non-empty or `generation.fallback` is true. |
| `tone` | enum | `info` (never `error`). |
| `messages` | array of strings | Warning text from the service plus a plain-language sentence that mock data or the template itinerary was used. |
| `generationLabel` | string | Provider and model used, or "template" when the fallback generator was used. |

### Error State

| Field | Type | Description |
| --- | --- | --- |
| `title` | string | Short, plain-language summary. |
| `message` | string | What happened and what the traveller can do. |
| `details` | array | Field details for validation errors. |
| `canRetry` | boolean | True for network, server, and timeout errors; false when input must change first. |
| `preservedForm` | Trip Form | The exact values used for the failed attempt. |

## Relationships

```text
Trip Form --validated--> Request State --drives--> Preparation State --resolves--> Plan View Model
     |                                              |                              |
     |                                              +--> Error State (failure)      +--> Fallback Notice
     +--edited after failure-------------------------> Trip Form (preserved)       +--> Budget Evaluation
```

## Validation rules summary

| Rule | Client | Server (authoritative) |
| --- | --- | --- |
| Destination present and ≤200 characters | Yes | Yes |
| Days integer ≥1 | Yes | Yes |
| People integer ≥1 | Yes | Yes |
| Budget finite and ≥0 | Yes | Yes |
| Departure time `HH:MM` | Yes | Yes |
| Date `YYYY-MM-DD`; today/past → tomorrow | Warning only | Yes (falls back with warning) |
| Source length and coordinate ranges | Yes | Yes |
| Provider/model values | Not exposed in the UI | Yes |
| Unknown request fields | Prevented by form design | Rejected with 422 |

## Persistence

None. All state is held in the page's memory and discarded on refresh or navigation. No
cookies, local storage, or server-side session is used for trip data.
