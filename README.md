# AI Travel Planner

A Python command-line road-trip planner. Give it a destination and it estimates
distance, driving time and budget, gathers places to visit, and generates a
day-by-day itinerary using a local LLM (Ollama or llama.cpp).

The source location is a predefined user location (lat/long). Distances and
attractions default to deterministic mocks so the app runs offline, with real
OpenStreetMap and Wikipedia providers available via flags.

## Features

- Deterministic mock routing (distance, driving time, destination coordinates)
- Real routing via OpenStreetMap (Nominatim geocoding + OSRM directions)
- Budget estimate: fuel (round trip), food and hotel for two travellers
- Attraction discovery via mock data or the Wikipedia API
- Itinerary generation via Ollama, llama.cpp, or an offline template fallback
- Structured JSON output for integration with other tools

## Requirements

- Python 3.10+
- `requests` (only needed for the live providers and LLM endpoints)

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# Basic run (live OSM + Wikipedia + Ollama; falls back to mock on failure)
python3 main.py Coorg

# Set trip length and departure
python3 main.py Goa --days 3 --start 06:30 --people 3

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

Each run (except `--json`) also saves the itinerary to
`itinerary/<Destination>-<Model>-<YYYYMMDD-HHMMSS>.md`, e.g.
`itinerary/Coorg-ollama-20261212-181628.md`. The saved file is the generated
itinerary (the prompt already includes the trip details and budget, so the model
writes the summary itself). The model name is the one actually used (`template`
for the mock/fallback itinerary).

## CLI Options

| Flag | Description |
| --- | --- |
| `destination` | Destination city or place name |
| `--days N` | Days of stay (auto-computed from attractions if omitted) |
| `--start HH:MM` | Departure time (24h) |
| `--people N` | Number of travellers |
| `--location-provider` | `mock` (default) or `osm` |
| `--enrichment-provider` | `mock` (default) or `wikipedia` |
| `--ai-provider` | `mock` (default), `ollama`, or `llamacpp` |
| `--model` | Ollama model name |
| `--show-prompt` | Print the generated LLM prompt |
| `--json` | Print the structured plan as JSON |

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
| `TP_FUEL_PRICE` | `107.0` | Fuel price per litre (Rs.) |
| `TP_FOOD_PER_MEAL` | `150.0` | Food cost per person per meal (Rs.) |
| `TP_MEALS_PER_DAY` | `3` | Meals per day |
| `TP_HOTEL_PER_DAY` | `2000.0` | Hotel cost per day, 2 beds (Rs.) |
| `TP_HOTEL_BEDS` | `2` | Beds per room |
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
| `TP_AI_TIMEOUT` | `300.0` | Read timeout per streamed LLM chunk (seconds) |
| `TP_AI_MAX_TOKENS` | `2048` | Maximum tokens the LLM may generate |

The fuel estimate covers the round trip (`distance * 2`); food and hotel scale
with trip days. The console and prompt show approximate costs rounded up to the
next Rs. 100, plus a contingency buffer (`TP_BUDGET_BUFFER`, default 10%) on the
subtotal, and a final total estimate including that buffer.

## Project Structure

```
main.py                          CLI entry point and orchestration
travel_planner/
  config.py                      Constants and env-based configuration
  models.py                      Dataclasses (location, route, costs, context)
  location_service.py            Mock and OSM routing, haversine, providers
  finance_calculator.py          Fuel, food, hotel and total budget
  destination_enricher.py        Mock and Wikipedia attraction discovery
  ai_planner.py                  Prompt builder and itinerary generators
  utils.py                       Time and currency helpers
tests/test_core.py               Unit tests
spec/                            Original specification and plan
```

## How It Works

1. Build a `RouteInfo` from the predefined source to the destination
   (mock or OSM).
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
  and prints which one it picked (override with `--model`).
- Raise `TP_AI_TIMEOUT` or `TP_AI_MAX_TOKENS` for larger models or longer
  itineraries.

Reasoning models that emit a separate `thinking` stream are supported; if no
final answer tokens are produced, the thinking text is used instead.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- Real restaurant and hotel lookups instead of fixed prices
- Driving suggestions based on road conditions (e.g. avoid night driving)
- Additional map providers and richer attraction data
