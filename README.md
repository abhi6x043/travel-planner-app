# AI Travel Planner

A local road-trip planning app for the browser, HTTP clients, and the command
line. Give it a destination and it estimates distance, driving time and budget,
gathers places to visit, and generates a day-by-day itinerary using a local LLM
(Ollama or llama.cpp).

One planner powers three interfaces:

- **Web UI** — a responsive, offline-safe trip builder with animated
  preparation, an accessible plan view, and direct A4 PDF export.
- **HTTP API** — synchronous JSON endpoints with interactive Swagger UI and
  ReDoc documentation.
- **CLI** — scriptable planning, prompt inspection, and JSON output.

The source location is a predefined user location (lat/long). By default the
app uses live OpenStreetMap, Wikipedia and Ollama providers, and falls back to
deterministic mocks (with a logged message) when a service is unavailable.

![Travel Planner web interface](docs/screenshots/web-ui.png)

## Features

- Three interfaces from one planner: web UI, HTTP API, and CLI
- Deterministic mock routing (distance, driving time, destination coordinates)
- Real routing via OpenStreetMap (Nominatim geocoding + OSRM directions)
- Budget estimate: fuel (round trip), food for the configured travellers, and hotel per night
- Attraction discovery via mock data or the Wikipedia API
- Itinerary generation via Ollama, llama.cpp, or an offline template fallback
- A responsive, offline-safe web UI with animated preparation, skeleton loading, and an accessible plan view
- Safe Markdown rendering for generated itineraries (headings, lists, emphasis, tables, code blocks)
- Export the prepared plan as a fixed-format A4 PDF directly from the app
- Structured JSON output for integration with other tools

## System Requirements

### Minimum

- OS: Linux, macOS, or Windows
- Python 3.10+
- 2 CPU cores and 4 GiB RAM (offline/mock mode; 8 GiB+ for local LLM inference)
- Internet access for the live OSM and Wikipedia providers
- [Ollama](https://ollama.com) with `gemma4:e2b` pulled (~5 GiB disk), optional
  but required for AI-generated itineraries

The app still runs with no network or LLM: it falls back to mock data and a
template itinerary (this offline path needs only Python and `requests`).

### Recommended

- 4+ CPU cores and 8-12 GiB RAM (LLM inference is the bottleneck)
- SSD with ~10 GiB free for models
- A stable internet connection

### Tested On

- **Operating System:** Fedora Linux
- **Processors:** 4 × Intel® Core™ i3-7020U CPU @ 2.30 GHz
- **Memory:** 12 GiB RAM
- **Local model:** `gemma4:e2b` via Ollama

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Quick Start

```bash
# Start the web app and HTTP API, then open http://127.0.0.1:8000/
python3 serve.py

# Or plan from the terminal
python3 main.py Coorg

# Or call the API directly
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Coorg"}'
```

## Development Approach (Spec-Driven Development)

This project uses the default [Spec Kit](https://github.com/github/spec-kit)
workflow for all new work. Each feature gets its own directory under `specs/`
with sequential numbering, and changes flow through the Spec Kit commands:

```bash
/speckit.specify   # Write the feature spec (specs/<NNN>-<feature>/spec.md)
/speckit.plan      # Turn the spec into a technical plan (plan.md)
/speckit.tasks     # Break the plan into actionable tasks (tasks.md)
/speckit.analyze   # Check cross-artifact consistency
/speckit.implement # Execute the tasks
```

The feature `spec.md` is the source of truth for goals, inputs, fixed cost
constants (fuel economy, prices, travellers) and expected outputs. `plan.md`
records the module and task breakdown and `tasks.md` tracks progress.

The earlier handwritten specification and plan are preserved under
`specs/archive/` for historical reference and are no longer edited.


## CLI Usage

```bash
# Basic run (live OSM + Wikipedia + Ollama; falls back to mock on failure)
python3 main.py Coorg

# Set trip length and departure
python3 main.py Goa --days 3 --start 06:30 --people 3

# Pick a future start date (default is tomorrow)
python3 main.py Goa --date 2026-12-20 --start 06:30

# Plan within a budget (warns if not possible)
python3 main.py Coorg --budget 12000

# Start from a different origin (geocoded name or explicit lat,lon)
python3 main.py Coorg --set-source "Kochi"
python3 main.py Coorg --set-source "9.9312,76.2673"

# With the mock location provider, place names are not geocoded; the configured
# origin coordinates are used instead (explicit lat,lon still works).
python3 main.py Coorg --location-provider mock --set-source "Kochi"

# Force offline mock data and template itinerary
python3 main.py Ooty --location-provider mock --enrichment-provider mock --ai-provider mock

# Generate with a local Ollama model
python3 main.py Munnar --ai-provider ollama --model gemma4:e2b

# Generate with a llama.cpp server
python3 main.py Munnar --ai-provider llamacpp

# Dump structured data instead of an itinerary
python3 main.py Goa --json

# Inspect the prompt sent to the LLM
python3 main.py Hampi --show-prompt
```

If no destination is given, the app prompts for one.

Departure defaults to tomorrow at 08:00 (`TP_START_TIME`). Use `--date` to pick
a future start date; if the date is today, in the past, or malformed, the
planner falls back to tomorrow and logs a notice.

Each run (except `--json`) also saves the itinerary to
`itinerary/<Destination>-<YYYY-MM-DD>.md`, e.g. `itinerary/Coorg-2026-12-20.md`.
The date is the trip start date. The saved file is the generated itinerary (the
prompt already includes the trip details and budget, so the model writes the
summary itself). A small footer records the LLM actually used (`template` for the
mock/fallback itinerary) and the date the itinerary was generated. Because the
filename has no timestamp, planning the same destination for the same date
overwrites the previous file.

Pass `--budget N` to plan within a target. The app compares `N` with the total
estimate (rounded, including buffer) and prints either "within budget" with the
spare amount, or "NOT possible" with the least possible budget and shortfall.
The prompt tells the LLM to respect the budget or explain why it cannot and
suggest trims.

## Web UI

Start the service and open <http://127.0.0.1:8000/>:

```bash
python3 serve.py
```

The web interface is served same-origin at `/`, with its assets under
`/assets/`. Destination, timing, and optional trip details live in one unified
trip-builder section with a single submit action. Only `destination` is
required; optional controls shape the trip: days, departure time, start date,
travellers, budget, and origin. Location, enrichment, and itinerary providers
plus the model name are service configuration and are intentionally not shown
as page controls.

While a plan is being built, the preparation view shows one sequential Lucide
line-diagram stage at a time synced with its status phrase above a plan-shaped
skeleton. The loading icons and line-drawing animation (Vivus) are vendored
locally under `assets/vendor/`, with license notices linked from the footer;
reduced-motion and unavailable-animation paths fall back to static line icons.

For deterministic UI checks with mock providers:

```bash
TP_LOCATION_PROVIDER=mock TP_ENRICHMENT_PROVIDER=mock TP_AI_PROVIDER=mock python3 serve.py
```

The page uses a strict Content Security Policy, no remote fonts, no external
requests, and no build step. Keyboard focus, reduced motion, mobile reflow, and
the full state flow are covered in `tests/test_web_ui.py` and
`specs/002-planner-web-ui/quickstart.md`, with the unified flow and loading
sequence documented in `specs/003-unified-trip-flow/`. The persisted
`ui-ux-pro-max` design system lives under `design-system/travel-planner-ui/`.

### Export PDF

The plan view includes **Export PDF** next to **Plan another trip**. Activating it
posts the displayed plan to the same-origin `POST /api/v1/plans/pdf` endpoint and
downloads a formatted A4 PDF without leaving the page. The PDF contains the same
sections as the plan view: header metadata, trip at a glance, route and timing,
budget summary, attractions table, cost breakdown, notes and warnings, and the
full itinerary rendered from the safe Markdown subset.

- The download filename is `Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf`, where
  the destination is sanitized to ASCII letters, digits, and hyphens (falling
  back to `Trip`) and the date is the server's UTC export date.
- A failed export shows a polite inline error with **Try again** and **Print
  instead**; the plan remains on the page.
- Export always generates the PDF directly from the server-rendered ReportLab
  document, so the downloaded file is A4 with fixed margins and typography and
  does not depend on browser print settings. Glyphs outside the bundled font's
  coverage are replaced with `?` rather than falling back to the browser print
  dialog.
- **Print instead** remains available as an explicit recovery action after an
  export failure. Its print-only styling hides site chrome, repeats table
  headers, avoids breaks inside headings and rows, and fixes the page to A4.
- The PDF is generated locally with ReportLab and bundled Liberation Sans fonts
  under `travel_planner/api/fonts/` (SIL Open Font License 1.1, shipped as
  `travel_planner/api/fonts/OFL.txt`). No remote fonts or third-party requests
  are used, and plan content is never logged.

## HTTP API

The planner is also exposed as a synchronous HTTP API with interactive
documentation. Start the server:

```bash
python3 serve.py
# or: uvicorn travel_planner.api.app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/docs> for Swagger UI (or `/redoc` for ReDoc).

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Web interface |
| `POST` | `/api/v1/plans` | Complete plan: itinerary plus structured trip summary |
| `POST` | `/api/v1/plans/pdf` | Render a prepared plan as a downloadable PDF |
| `POST` | `/api/v1/trip-summary` | Structured trip facts only; no LLM call |
| `GET` | `/health` | Readiness check; does not contact providers |

Request fields mirror the CLI options; `destination` is the only required field:

```json
{
  "destination": "Goa",
  "days": 3,
  "start": "06:30",
  "date": "2026-12-20",
  "people": 3,
  "budget": 25000,
  "source": "Kochi",
  "location_provider": "osm",
  "enrichment_provider": "wikipedia",
  "ai_provider": "ollama",
  "model": "gemma4:e2b"
}
```

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Coorg"}'

curl -s -X POST http://127.0.0.1:8000/api/v1/trip-summary \
  -H 'Content-Type: application/json' \
  -d '{"destination": "Ooty", "days": 2, "budget": 12000}'

# Render a previously prepared plan (the JSON returned by /api/v1/plans) as PDF
curl -s -X POST http://127.0.0.1:8000/api/v1/plans/pdf \
  -H 'Content-Type: application/json' \
  -d @plan.json \
  -o Travel-Plan-Goa.pdf
```

`POST /api/v1/plans/pdf` does not re-run planning; it validates the posted
`PlanResponse` and returns `200` with `Content-Type: application/pdf` and
`Content-Disposition: attachment; filename="Travel-Plan-<Destination>-<YYYY-MM-DD>.pdf"`.
Invalid bodies return `422` using the standard error envelope, and rendering
failures return `500` with `code: "export_failed"` and a generic message. The
endpoint is stateless and logs no plan content.

The plan response contains the same `trip` object as
`python3 main.py <dest> --json`, plus `itinerary`, `generation` (provider, model
used, fallback flag), `warnings` (provider fallbacks and date adjustments), and
`generated_at`. Errors use one envelope:
`{"error": {"code": "...", "message": "...", "details": [...]}}`.

The API is stateless: it never writes to `itinerary/` and does not retain trip
data. Validation errors return `422`; provider failures still return `200` with
fallback data and a warning. To allow a separately hosted frontend, set
`TP_API_CORS_ORIGINS` to a comma-separated list of allowed origins (empty by
default, which disables CORS).

## CLI Options

| Flag | Description |
| --- | --- |
| `destination` | Destination city or place name |
| `--days N` | Days of stay (auto-computed from attractions if omitted) |
| `--start HH:MM` | Departure time (24h) |
| `--date YYYY-MM-DD` | Start date (default tomorrow; today/past/invalid dates fall back to tomorrow) |
| `--people N` | Number of travellers |
| `--budget N` | Maximum budget in Rs. (warns and reports the least possible if exceeded) |
| `--set-source PLACE\|LAT,LON` | Override the origin (geocoded name or coordinates) |
| `--location-provider` | `osm` (default) or `mock` |
| `--enrichment-provider` | `wikipedia` (default) or `mock` |
| `--ai-provider` | `ollama` (default), `llamacpp`, or `mock` |
| `--model` | Ollama model name |
| `--show-prompt` | Print the generated LLM prompt |
| `--json` | Print the structured trip context as JSON |
| `-v, --verbose` | Show debug logging |
| `-q, --quiet` | Only show errors |

## Configuration

Defaults live in `travel_planner/config.py` and can be overridden with
environment variables:

| Variable | Default | Meaning |
| --- | --- | --- |
| `TP_USER_LABEL` | `Home` | Source location label |
| `TP_USER_LAT` | `9.1750` | Source latitude |
| `TP_USER_LON` | `76.5022` | Source longitude |
| `TP_PEOPLE` | `2` | Travellers |
| `TP_FUEL_KMPL` | `14.0` | Fuel economy (km/l) |
| `TP_FUEL_PRICE` | `115.0` | Fuel price per litre (Rs.) |
| `TP_FOOD_PER_MEAL` | `150.0` | Food cost per person per meal (Rs.) |
| `TP_MEALS_PER_DAY` | `3` | Meals per day |
| `TP_HOTEL_PER_DAY` | `2000.0` | Hotel cost per night (Rs.) |
| `TP_BUDGET_BUFFER` | `0.10` | Contingency buffer added to the total (fraction) |
| `TP_SIGHTSEEING_HOURS` | `6.0` | Sightseeing hours per day |
| `TP_START_TIME` | `08:00` | Default departure time |
| `TP_LOCATION_PROVIDER` | `osm` | `osm` or `mock` |
| `TP_ENRICHMENT_PROVIDER` | `wikipedia` | `wikipedia` or `mock` |
| `TP_AI_PROVIDER` | `ollama` | `ollama`, `llamacpp`, `mock` |
| `TP_OLLAMA_URL` | `http://localhost:11434` | Ollama endpoint |
| `TP_OLLAMA_MODEL` | `gemma4:e2b` | Ollama model |
| `TP_LLAMA_CPP_URL` | `http://localhost:8080` | llama.cpp server endpoint |
| `TP_REQUEST_TIMEOUT` | `20.0` | HTTP timeout (seconds) |
| `TP_AI_TIMEOUT` | `300.0` | HTTP/read timeout for LLM requests (seconds) |
| `TP_AI_MAX_TOKENS` | `2048` | Maximum tokens the LLM may generate |
| `TP_API_CORS_ORIGINS` | _(empty)_ | Comma-separated allowed CORS origins for the HTTP API |

`TP_USER_LABEL`/`TP_USER_LAT`/`TP_USER_LON` set the default origin; override it
per run with `--set-source`.

Invalid configuration values (non-numeric, out of range, malformed `HH:MM`, or an
unknown provider) are ignored with a warning and the built-in default is used.
Coordinates must be within ±90° latitude and ±180° longitude, and fuel economy,
timeouts, sightseeing hours, travellers, meals and token limits must be positive.

The fuel estimate covers the round trip (`distance * 2`). Food scales with trip
days, meals per day and travellers. Hotel is charged per **night** (check-in at
noon, check-out noon next day), so a stay of `N` days has `N - 1` nights and a
one-day trip has no hotel cost.
The console and prompt show approximate costs rounded up to the next Rs. 100,
plus a contingency buffer (`TP_BUDGET_BUFFER`, default 10%) on the subtotal, and
a final total estimate including that buffer.

## Project Structure

```
main.py                          CLI entry point and orchestration
serve.py                         Uvicorn launcher for the HTTP API
travel_planner/
  api/
    app.py                       FastAPI app, routes, error handling, CORS
    pdf.py                       PDF renderer, fonts, formatting, filename rules
    pdf_itinerary.py             Safe Markdown subset parser for PDF flowables
    fonts/                       Bundled Liberation Sans TTFs and OFL.txt
    schemas.py                   Request and response models
    service.py                   HTTP planning service and warning capture
  planner.py                     Shared orchestration used by the CLI and API
  config.py                      Constants and env-based configuration
  models.py                      Dataclasses (location, route, costs, context)
  location_service.py            Mock and OSM routing, haversine, providers
  finance_calculator.py          Fuel, food, hotel and total budget
  destination_enricher.py        Mock and Wikipedia attraction discovery
  ai_planner.py                  Prompt builder and itinerary generators
  utils.py                       Time and currency helpers
  web/
    index.html                   Same-origin web interface shell
    assets/styles.css            Responsive visual system and motion
    assets/app.js                State flow, validation, and safe rendering
    assets/loading-stages.js     Vendored Lucide loading icons + stage phrases
    assets/vendor/vivus.module.js Local Vivus line-drawing ES module
    assets/vendor/licenses/      Lucide, Feather and Vivus license notices
tests/test_core.py               Core unit tests
tests/test_api_*.py              HTTP API contract and integration tests
tests/test_pdf_itinerary.py      Markdown parser, escaping, and formatting tests
tests/test_web_ui.py             Web UI serving and static-contract tests
design-system/travel-planner-ui/ Persisted ui-ux-pro-max design system
docs/screenshots/                README screenshots
specs/<NNN>-<feature>/           Active Spec Kit specs, plans and tasks
specs/archive/                   Archived original specification and plan
.specify/                        Spec Kit configuration and scripts
```

## How It Works

1. Build a `RouteInfo` from the configured source (or `--set-source`) to the
   destination (mock or OSM).
2. Fetch attractions (mock or Wikipedia) and suggest days of stay.
3. Estimate the budget with `FinanceCalculator`.
4. Assemble a `PlanContext` with timing and costs.
5. Send a structured prompt to the configured generator, falling back to a
   template itinerary if the LLM is unavailable.

Every live provider degrades gracefully to its mock counterpart, so a missing
network connection or LLM server never stops the app.

### Ollama notes

The Ollama provider streams tokens, so long generations do not hit a single
read timeout. Before generating it checks `GET /api/tags`:

- If Ollama is unreachable, the app fails fast with a clear message and falls
  back to the template itinerary.
- If the configured model is not installed, it uses the smallest installed model
  and logs which one it picked (override with `--model`).
- Raise `TP_AI_TIMEOUT` or `TP_AI_MAX_TOKENS` for larger models or longer
  itineraries.

Reasoning models that emit a separate `thinking` stream are supported; if no
final answer tokens are produced, the thinking text is used instead.

## Logging and Errors

Diagnostics go to **stderr** via Python's `logging` module; the summary and
itinerary stay on **stdout**, so `--json` output is pipe-safe. Provider fallbacks
(OSM, Wikipedia, Ollama) log a `WARNING` with the reason before switching to mock
data or the template itinerary. Use `-v` to include debug details (and
tracebacks) or `-q` to show only errors.

Invalid CLI values (days < 1, negative budget, malformed `HH:MM` time) are
rejected by argparse with a clear message. Unexpected failures are caught, logged
once, and return a non-zero exit code; `Ctrl+C` exits with code 130.

## Testing

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest tests.test_web_ui -v
ruff check .
```

API tests force mock providers, so the full suite runs without network access or
a running LLM. The web UI tests are hermetic serving and static-contract checks;
the browser walkthrough is documented in the feature quickstart.

Cross-check the JavaScript syntax after editing the UI:

```bash
node --check travel_planner/web/assets/app.js
```

## Roadmap

- Saved itinerary history and shareable trip links
- Real restaurant and hotel lookups instead of fixed prices
- Driving suggestions based on road conditions (e.g. avoid night driving)
- Additional map providers and richer attraction data
