<!--
Sync Impact Report
==================
Version change: 1.0.0 → 1.1.0
Bump rationale: MINOR. Adopted the default Spec Kit workflow for all new
specifications and redefined Principle III to point at Spec Kit artifacts.
The principle is materially expanded, not removed; no backward-incompatible
removal of governance occurred.

Modified principles:
  - III. Spec-Driven Development (redefined to use default Spec Kit workflow and
    `specs/<NNN>-<feature>/` artifacts)
  - All other principles unchanged.

Added sections:
  - None (workflow guidance added to Technology & Architecture Constraints and
    Development Workflow & Quality Gates)

Removed sections:
  - None

Follow-up TODOs:
  - None. Legacy `spec/spec.md` and `spec/plan.md` were archived to
    `specs/archive/`, and `README.md` documents the default Spec Kit workflow.
-->

# AI Travel Planner Constitution

## Core Principles

### I. Graceful Degradation (NON-NEGOTIABLE)

Every live external dependency — OSM routing, Wikipedia enrichment, and
Ollama/llama.cpp generation — MUST have a deterministic offline fallback. A
missing network connection or unavailable LLM MUST NOT abort a planning run.
When a live provider fails, the system MUST log a `WARNING` stating the reason
and continue with mock data or the template itinerary. The offline path MUST
require only Python and `requests`. Rationale: the planner must always produce
a usable itinerary, even on an air-gapped or degraded machine.

### II. Modular Provider Architecture

Each external capability MUST be expressed as a provider behind a narrow
interface (typing `Protocol`) and selected by configuration or CLI flag. Business
logic MUST NOT depend on a concrete provider directly. Mock and live providers
MUST return the same shared model types (`Location`, `RouteInfo`, `Attraction`,
`PlanContext`). Adding a provider MUST NOT require changes to orchestration code.
Rationale: swappable providers keep live integrations replaceable and preserve
the offline path.

### III. Spec-Driven Development

No behavior change may ship without a written specification. New work MUST use
the default Spec Kit workflow: `/speckit.specify` creates the feature spec,
`/speckit.plan` the technical plan, and `/speckit.tasks` the task breakdown under
`specs/<NNN>-<feature-name>/` using sequential numbering. The feature `spec.md`
is the source of truth for the goal, inputs, fixed cost constants, and expected
outputs; `plan.md` records the module and task breakdown; `tasks.md` tracks the
implementation steps. Every implementation MUST trace to a spec clause, and spec
changes MUST accompany the code that realizes them. Changes MUST flow through
`/speckit.analyze` and `/speckit.implement` for consistency. Legacy `spec/`
documents are historical and MUST be archived under `specs/archive/`, not
extended. README documentation MUST stay consistent with shipped behavior.
Rationale:
traceability prevents silent drift between intended and actual behavior.

### IV. Test-First Quality Gates (NON-NEGOTIABLE)

All modules MUST have `unittest` coverage runnable via
`python3 -m unittest discover -s tests -v`. New behavior MUST begin with a
failing test that encodes the desired contract, then be implemented to pass.
Tests MUST be deterministic and MUST NOT require network access or a running
LLM. Every change MUST pass the full test suite and the `ruff` linter before it
is merged. Rationale: fast, hermetic tests make correctness verifiable and keep
the fallback paths trustworthy.

### V. Deterministic, Transparent Cost Estimation

All money calculations MUST be explicit, reproducible, and testable. Fuel is
computed for the round trip; food scales with trip days, meals per day, and
travellers; hotel is charged per night (a stay of `N` days has `N - 1` nights,
and a one-day trip has no hotel cost). Costs MUST be rounded up to the next
Rs. 100 and include the configured contingency buffer. CLI summaries, JSON
output, and LLM prompt figures MUST agree and use only values from
`CostBreakdown`. Rationale: travellers must be able to trust and audit the
budget they are shown.

## Technology & Architecture Constraints

- **Stack**: Python 3.10+. Prefer the standard library; keep the runtime
  dependency set minimal (`requests` only for live providers).
- **Configuration**: Defaults live in `travel_planner/config.py` and are
  overridable via `TP_*` environment variables and CLI flags. Invalid values
  MUST be ignored with a warning and replaced by the documented default.
- **External services**: Geocoding and routing use Nominatim/OSRM; enrichment
  uses Wikipedia; itinerary generation uses local Ollama/llama.cpp. No
  provider API keys or secrets may be committed; `.env` stays untracked.
- **I/O discipline**: The summary and itinerary go to **stdout**; diagnostics
  go to **stderr** through Python's `logging` module, keeping `--json` output
  pipe-safe.
- **Data privacy**: The app performs no telemetry and sends trip data only to
  the explicitly configured providers.

## Development Workflow & Quality Gates

- All changes land through reviewed commits with a message that states the
  intent and scope.
- Before merge, run the test suite
  (`python3 -m unittest discover -s tests -v`) and `ruff`; fix failures rather
  than suppressing them.
- Feature artifacts MUST live under `specs/<NNN>-<feature-name>/` with
  `spec.md`, `plan.md`, `tasks.md`, and optional checklists, created through the
  default Spec Kit commands (`/speckit.specify`, `/speckit.plan`,
  `/speckit.tasks`, `/speckit.analyze`, `/speckit.implement`).
- Any behavior change MUST update the active feature spec/plan and the README in
  the same change. Legacy `spec/` documents MUST be archived under
  `specs/archive/` once superseded and MUST NOT be edited as living
  specifications.
- Complexity and deferrals MUST be justified in the change description; prefer
  the simplest design that satisfies the spec (YAGNI).
- Diagnostics MUST use the `logging` module with meaningful messages; provider
  fallbacks MUST log the reason at `WARNING` and honored verbosity flags
  (`-v`, `-q`).

## Governance

This constitution supersedes all other development practices. Amendments
require a written proposal, a semantic version bump, and review of the Sync
Impact Report before adoption. Versioning follows semantic rules: MAJOR for
backward-incompatible removals or redefinitions of principles; MINOR for new
principles or materially expanded guidance; PATCH for clarifications and
non-semantic refinements. All reviews and pull requests MUST verify compliance
with these principles; any deviation MUST be documented and justified. Runtime
development guidance is maintained in `README.md` and the active
`specs/<NNN>-<feature-name>/` artifacts.

**Version**: 1.1.0 | **Ratified**: 2026-12-13 | **Last Amended**: 2026-12-13
