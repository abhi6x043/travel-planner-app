# Phase 1 Data Model: Travel Planner HTTP API

**Feature**: `001-planner-api` | **Date**: 2026-12-13

This feature adds HTTP-facing models around the existing planner dataclasses (`Location`,
`RouteInfo`, `Attraction`, `CostBreakdown`, `PlanContext`). The dataclasses remain the source
of truth for planning; the API models validate input and serialize results. No database or
persisted state is introduced.

## Entity Overview

```text
PlanRequest ──validated──> AppConfig overrides
     │
     └──> PlanningService
              ├── LocationService ──> RouteInfo ──┐
              ├── DestinationEnricher ──> Attraction[] │
              ├── FinanceCalculator ──> CostBreakdown  │
              ├── utils ──> timing strings             │
              └── PlanContext <────────────────────────┘
                       │
                       ├──> TripSummary  (structured response)
                       └──> AIPlanner ──> itinerary text
                                  │
                                  └──> PlanResponse (TripSummary + itinerary + generation)
```

## 1. PlanRequest

Caller input for both planning endpoints. Only `destination` is required; omitted optional
fields fall back to `AppConfig` defaults, mirroring CLI flags.

| Field | Type | Required | Validation | CLI equivalent |
| --- | --- | --- | --- | --- |
| `destination` | string | Yes | Trimmed; 1–200 characters; cannot be blank | positional `destination` |
| `days` | integer | No | ≥ 1 | `--days` |
| `start` | string | No | `HH:MM` in 24-hour time | `--start` |
| `date` | string | No | `YYYY-MM-DD`; today, past, or malformed resolves to tomorrow with a warning | `--date` |
| `people` | integer | No | ≥ 1 | `--people` |
| `budget` | number | No | ≥ 0 | `--budget` |
| `source` | string | No | Trimmed; 1–200 characters; place name or `lat,lon` | `--set-source` |
| `location_provider` | enum | No | `osm` or `mock` | `--location-provider` |
| `enrichment_provider` | enum | No | `wikipedia` or `mock` | `--enrichment-provider` |
| `ai_provider` | enum | No | `ollama`, `llamacpp`, or `mock` | `--ai-provider` |
| `model` | string | No | Trimmed; 1–200 characters | `--model` |

**Rules**

- Optional fields set to `null` are treated as omitted (default applies).
- Request values override `AppConfig` per request; they never mutate process-wide config.
- Enum values are case-sensitive and match the documented provider names.
- `ai_provider = mock` intentionally uses the template itinerary and is not a fallback.

## 2. TripSummary

The structured trip facts. Serialization matches `main.context_as_dict()` so the API and CLI
`--json` output agree.

| Field | Type | Description |
| --- | --- | --- |
| `destination` | DestinationRef | Resolved destination name and coordinates |
| `source_label` | string | Origin label after source resolution |
| `route` | Route | One-way distance and duration |
| `attractions` | Attraction[] | Places considered for the trip |
| `suggested_days` | integer | Days of stay used for costing and timing |
| `start_time` | string | Formatted departure datetime |
| `arrival_time` | string | Formatted arrival with day offset |
| `return_time` | string | Formatted expected return with day offset |
| `people` | integer | Travellers used for costing |
| `costs` | CostBreakdown | Full auditable cost figures |
| `budget` | number \| null | Requested budget, if any |
| `within_budget` | boolean \| null | `null` when no budget; otherwise estimate ≤ budget |
| `least_possible_budget` | number | Total estimate (the least possible cost) |

### DestinationRef

| Field | Type | Description |
| --- | --- | --- |
| `name` | string | Destination label |
| `coordinates.lat` | number | Latitude (−90 to 90) |
| `coordinates.lon` | number | Longitude (−180 to 180) |

### Route

| Field | Type | Description |
| --- | --- | --- |
| `distance_km` | number | One-way distance in kilometres |
| `duration_hours` | number | Estimated one-way driving hours |

### Attraction

| Field | Type | Description |
| --- | --- | --- |
| `name` | string | Attraction name |
| `category` | string | Category label |
| `typical_hours` | number | Suggested visit hours |
| `description` | string | Short description; may be empty |

### CostBreakdown

| Field | Type | Description |
| --- | --- | --- |
| `distance_km` | number | One-way distance |
| `fuel_litres` | number | Litres for the round trip |
| `fuel_cost` | number | Raw fuel cost |
| `food_cost` | number | Raw food cost |
| `hotel_cost` | number | Raw hotel cost |
| `total_cost` | number | Raw subtotal before rounding/buffer |
| `fuel_cost_rounded` | number | Fuel rounded up to the next Rs. 100 |
| `food_cost_rounded` | number | Food rounded up to the next Rs. 100 |
| `hotel_cost_rounded` | number | Hotel rounded up to the next Rs. 100 |
| `buffer_cost` | number | Contingency buffer on the rounded subtotal |
| `total_estimate` | number | Rounded subtotal plus buffer |
| `buffer_percent` | number | Buffer fraction applied |
| `people` | integer | Travellers used |
| `trip_days` | integer | Days used |
| `nights` | integer | Hotel nights (`trip_days - 1`, minimum 0) |
| `details` | object | Extra figures (meals, nights, fuel distance, unit prices, round-trip flag) |

## 3. PlanResponse

Returned by `POST /api/v1/plans`.

| Field | Type | Description |
| --- | --- | --- |
| `trip` | TripSummary | Structured trip facts |
| `itinerary` | string | Generated itinerary text (markdown-friendly) |
| `generation` | GenerationInfo | Which generator produced the itinerary |
| `warnings` | string[] | Fallback and resolution warnings captured during the request |
| `generated_at` | string (ISO 8601) | Time the response was produced |

### GenerationInfo

| Field | Type | Description |
| --- | --- | --- |
| `provider` | string | Requested itinerary provider (`ollama`, `llamacpp`, `mock`) |
| `model_used` | string | Model actually used, or `template` for the offline itinerary |
| `fallback` | boolean | `true` when a live provider failed and the template was used |

## 4. TripSummaryResponse

Returned by `POST /api/v1/trip-summary`. Same `trip`, `warnings`, and `generated_at` as
`PlanResponse`, with no `itinerary` or `generation`; no LLM call is made.

## 5. HealthResponse

| Field | Type | Description |
| --- | --- | --- |
| `status` | string | Always `ok` when the process can answer |
| `version` | string | Application version (`travel_planner.__version__`) |

## 6. ErrorResponse

Returned for every non-2xx response.

| Field | Type | Description |
| --- | --- | --- |
| `error.code` | string | Machine-readable code: `validation_error`, `planning_failed`, `not_found` |
| `error.message` | string | Human-readable summary |
| `error.details` | object[] | Field-level details for validation errors; omitted or empty otherwise |

### Validation detail

| Field | Type | Description |
| --- | --- | --- |
| `field` | string | Dotted path of the offending request field |
| `message` | string | Why the value was rejected |

## Relationships

- One `PlanRequest` produces one `TripSummary`; a full plan also produces one `itinerary`
  string and one `GenerationInfo`.
- `TripSummary.costs` is the existing `CostBreakdown`; `within_budget` and
  `least_possible_budget` are derived from `budget` and `costs.total_estimate`.
- `warnings` are per request and never shared across requests.
- `GeneratedInfo` describes the itinerary only; route/enrichment source details appear in
  `warnings` when a live provider falls back.

## Request Lifecycle / State Transitions

```text
received
  -> validated            (invalid: 422 validation_error, stop)
  -> config resolved      (TP_* defaults + request overrides)
  -> start date resolved  (past/today/malformed -> tomorrow + warning)
  -> route resolved       (live failure -> mock + warning)
  -> attractions loaded   (live failure -> mock + warning)
  -> days + costs + timing computed
  -> [summary only]       -> 200 TripSummaryResponse
  -> itinerary generated  (generator failure -> template + fallback=true + warning)
  -> 200 PlanResponse
```

Unexpected exceptions transition to `500 planning_failed`; the process remains available for
later requests. No state persists between requests.

## Validation Rules Summary

- `destination`: required, trimmed, non-blank, at most 200 characters.
- `days`, `people`: integer ≥ 1 when supplied.
- `budget`: finite number ≥ 0 when supplied.
- `start`: must parse as `%H:%M`.
- `date`: if not a future `YYYY-MM-DD`, resolve to tomorrow (warning, not an error).
- `source`, `model`: trimmed, 1–200 characters when supplied.
- Provider enums must match supported values.
- Coordinates supplied in `source` as `lat,lon` must be within ±90/±180; out-of-range
  coordinate pairs are rejected with a validation error. Unresolvable place names still
  fall back to the configured origin with a warning.
