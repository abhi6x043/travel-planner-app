# Quickstart: Travel Planner HTTP API

**Feature**: `001-planner-api` | **Date**: 2026-12-13

Validation guide for exercising the new backend end to end. See [contracts/openapi.yaml](./contracts/openapi.yaml)
for the request/response contract and [data-model.md](./data-model.md) for field details.

## Prerequisites

- Python 3.10+ and a virtual environment with project dependencies installed.
- Optional: a local Ollama or llama.cpp server for live itinerary generation.
- Optional: network access for live OSM and Wikipedia data. Without it, the planner uses
  mock data; the API still returns a plan and reports the fallback in `warnings`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the service

```bash
python3 serve.py
# or
uvicorn travel_planner.api.app:app --host 127.0.0.1 --port 8000
```

The service listens on `http://127.0.0.1:8000`.

## Interactive documentation

Open these in a browser:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

From Swagger UI, expand `POST /api/v1/plans`, click **Try it out**, and submit the minimal
example to receive a plan.

## Validation scenarios

### 1. Health check

```bash
curl -s http://127.0.0.1:8000/health
```

Expected: `200` with `{"status": "ok", "version": "0.1.0"}`, without contacting providers.

### 2. Complete plan

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Coorg"}'
```

Expected: `200` with `trip` (destination, route, attractions, timing, costs, budget fields),
`itinerary` text, `generation.provider`, `generation.model_used`, `generation.fallback`, and
`warnings`.

### 3. Complete plan with preferences and a budget

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{
    "destination": "Goa",
    "days": 3,
    "start": "06:30",
    "date": "2026-12-20",
    "people": 3,
    "budget": 25000,
    "source": "Kochi",
    "location_provider": "mock",
    "enrichment_provider": "mock",
    "ai_provider": "mock"
  }'
```

Expected: the returned `trip` reflects the supplied days, travellers, origin, and budget;
`trip.within_budget` is set; `generation.fallback` is `false` because `mock` was requested.

### 4. Structured trip facts without an itinerary

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/trip-summary \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Ooty", "days": 2, "budget": 12000}'
```

Expected: `200` with `trip`, `warnings`, and `generated_at`; no `itinerary` and no LLM call.

### 5. Budget shortfall is reported, not an error

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Hampi", "days": 2, "budget": 1}'
```

Expected: `200` with `trip.within_budget = false`, `trip.least_possible_budget` set to the
total estimate, and an itinerary that explains the shortfall.

### 6. Graceful fallback

Run with live providers configured but unavailable (for example, stop Ollama):

```bash
TP_AI_PROVIDER=ollama python3 serve.py
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Munnar"}'
```

Expected: `200` with `generation.fallback = true`, `generation.model_used = "template"`, and a
`warnings` entry explaining why the live provider was not used.

### 7. Validation errors

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "   "}'

curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Goa", "days": 0, "start": "25:00", "budget": -1}'

curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Goa", "unexpected_field": true}'
```

Expected: `422` with `error.code = "validation_error"`, a human-readable message, and
`error.details` naming each offending field.

### 8. Offline end-to-end run

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock TP_AI_PROVIDER=mock python3 serve.py
```

Then repeat scenarios 2–4. Expected: deterministic mock routing/attractions, a template
itinerary, and no network calls.

## Automated tests

The API tests are hermetic and force mock providers:

```bash
python3 -m unittest discover -s tests -v
ruff check .
```

Expected: the full suite (existing core tests plus new API tests) passes with no network or
LLM access, and `ruff` reports no issues.

## Notes

- The API is stateless and does not write to `itinerary/`; only the CLI writes itinerary files.
- A full plan may take up to the configured `TP_AI_TIMEOUT` (default 300 s) when a local model
  is used. The summary endpoint is fast because it never invokes the LLM.
- Optional CORS for a separately hosted frontend: set `TP_API_CORS_ORIGINS` to a
  comma-separated list of allowed origins before starting the service.
