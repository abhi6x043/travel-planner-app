from __future__ import annotations

import json
import logging
from typing import Protocol

from .config import AppConfig
from .models import PlanContext
from .utils import approx_rupees

logger = logging.getLogger(__name__)


def build_prompt(context: PlanContext) -> str:
    attractions = "\n".join(
        f"- {a.name} ({a.category}, ~{a.typical_hours:g}h): {a.description}"
        for a in context.attractions
    )
    costs = context.costs
    if costs.nights:
        night_word = "night" if costs.nights == 1 else "nights"
        hotel_line = (
            f"- Hotel: {approx_rupees(costs.hotel_cost_rounded)} "
            f"for {costs.nights} {night_word}"
        )
    else:
        hotel_line = "- Hotel: none (day trip, no overnight stay)"

    budget_block = ""
    budget_instruction = ""
    if context.budget is not None:
        estimate = costs.total_estimate
        if estimate <= context.budget:
            budget_block = (
                f"- User budget: {approx_rupees(context.budget)} "
                f"(estimate {approx_rupees(estimate)} fits within it)\n"
            )
            budget_instruction = (
                "- Keep the plan within the user's budget and note that it fits.\n"
            )
        else:
            budget_block = (
                f"- User budget: {approx_rupees(context.budget)}\n"
                f"- WARNING: the least possible estimate for this trip is "
                f"{approx_rupees(estimate)}, so the budget is NOT sufficient\n"
            )
            budget_instruction = (
                "- State clearly that the trip cannot be done within the user's "
                "budget, report the least possible budget, and suggest what to trim.\n"
            )

    return f"""You are an expert travel planner. Create a detailed, practical road-trip itinerary.

Trip details:
- Origin: {context.source_label}
- Destination: {context.destination.name}
- One-way distance: {context.route.distance_km:g} km
- Estimated one-way driving time: {context.route.duration_hours:g} hours
- Travellers: {context.people}
- Departure time: {context.start_time}
- Estimated arrival: {context.arrival_time}
- Suggested days of stay: {context.suggested_days}
- Overnight hotel nights: {costs.nights}
{budget_block}
Budget estimate (approximate, rounded up to the next Rs. 100, including a {costs.buffer_percent:.0%} buffer):
- Fuel: {approx_rupees(costs.fuel_cost_rounded)} ({costs.fuel_litres:.2f} litres at {costs.details['fuel_price_per_litre']:g}/L, {costs.details['fuel_kmpl']:g} kmpl)
- Food: {approx_rupees(costs.food_cost_rounded)}
{hotel_line}
- Buffer ({costs.buffer_percent:.0%}): {approx_rupees(costs.buffer_cost)}
- Total estimate (with buffer): {approx_rupees(costs.total_estimate)}

Places and activities to include:
{attractions}

Instructions:
- Produce a day-by-day itinerary covering departure, travel, sightseeing, meals, rest and the return trip.
- Include start time, expected arrival, activities per day, suggested number of days, and expected return time.
- Present the budget as a table of approximate costs (prefix values with ~), rounded up, and show the total estimate including the buffer.
- Add practical tips (e.g. avoid night driving on unfamiliar roads).
{budget_instruction}- Use clear headings and bullet points. Keep it concise but complete.
"""


class ItineraryGenerator(Protocol):
    def generate(self, prompt: str, context: PlanContext) -> str: ...


class MockItineraryGenerator:
    used_model = "template"

    def generate(self, prompt: str, context: PlanContext) -> str:
        costs = context.costs
        lines = [
            f"ITINERARY: {context.source_label} -> {context.destination.name}",
            "=" * 60,
            f"Departure: {context.start_time}  |  Arrival: {context.arrival_time}",
            f"Distance: {context.route.distance_km:g} km  |  Drive: {context.route.duration_hours:g} h (one way)",
            f"Recommended stay: {context.suggested_days} day(s)  |  Expected return: {context.return_time}",
        ]
        if context.budget is not None:
            estimate = costs.total_estimate
            if estimate <= context.budget:
                lines.append(
                    f"Budget: {approx_rupees(context.budget)} - within budget "
                    f"({approx_rupees(estimate)} estimate)"
                )
            else:
                lines.append(
                    f"Budget: {approx_rupees(context.budget)} - NOT possible; "
                    f"least possible {approx_rupees(estimate)}"
                )
        lines += ["", "PLACES & ACTIVITIES"]
        for index, attraction in enumerate(context.attractions, start=1):
            lines.append(
                f"  {index}. {attraction.name} ({attraction.category}, ~{attraction.typical_hours:g}h)"
            )
            if attraction.description:
                lines.append(f"     {attraction.description}")

        lines += ["", "DAY PLAN"]
        for day in range(1, context.suggested_days + 1):
            lines.append(f"  Day {day}:")
            if day == 1:
                lines.append("    - Morning: depart and drive toward the destination.")
                lines.append(f"    - Afternoon: arrive around {context.arrival_time}, check in and rest.")
                lines.append("    - Evening: easy walk and dinner near the hotel.")
            else:
                picks = context.attractions[(day - 2) % max(len(context.attractions), 1):][:2]
                for attraction in picks:
                    lines.append(
                        f"    - Visit {attraction.name} (~{attraction.typical_hours:g}h)."
                    )
                lines.append("    - Lunch, then continue sightseeing at a relaxed pace.")

        lines += [
            "",
            "BUDGET (approximate)",
            f"  Fuel:   {approx_rupees(costs.fuel_cost_rounded)}",
            f"  Food:   {approx_rupees(costs.food_cost_rounded)}",
            (
                f"  Hotel:  {approx_rupees(costs.hotel_cost_rounded)} "
                f"({costs.nights} night{'s' if costs.nights != 1 else ''})"
                if costs.nights
                else "  Hotel:  not needed (day trip)"
            ),
            f"  Buffer ({costs.buffer_percent:.0%}): {approx_rupees(costs.buffer_cost)}",
            f"  TOTAL ESTIMATE: {approx_rupees(costs.total_estimate)}",
            "",
            "TIPS",
            "  - Prefer daylight driving on unfamiliar roads.",
            (
                "  - Book accommodation ahead during peak season."
                if costs.nights
                else "  - Start early to fit sightseeing into a single day."
            ),
            f"  - Return departure should allow ~{context.route.duration_hours:g} h of driving; plan to arrive by {context.return_time}.",
        ]
        return "\n".join(lines)


class OllamaItineraryGenerator:
    def __init__(
        self,
        url: str,
        model: str,
        timeout: float = 300.0,
        max_tokens: int = 1024,
    ) -> None:
        self.url = url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.used_model = model

    def _resolve_model(self) -> str:
        import requests

        try:
            response = requests.get(
                f"{self.url}/api/tags", timeout=min(self.timeout, 10.0)
            )
            response.raise_for_status()
        except Exception as exc:
            raise RuntimeError(
                f"cannot reach Ollama at {self.url} (is it running?): {exc}"
            ) from exc

        models = response.json().get("models") or []
        available = [m for m in models if m.get("name")]
        names = [m["name"] for m in available]
        if self.model in names:
            return self.model

        by_base = {name.split(":")[0]: name for name in names}
        if self.model.split(":")[0] in by_base:
            return by_base[self.model.split(":")[0]]

        if available:
            chosen = min(available, key=lambda m: m.get("size", 0))["name"]
            logger.warning(
                "model '%s' not found; using '%s' (smallest installed; "
                "override with --model)",
                self.model,
                chosen,
            )
            return chosen

        raise RuntimeError(
            "no models installed in Ollama; pull one with 'ollama pull <model>'"
        )

    def generate(self, prompt: str, context: PlanContext) -> str:
        import requests

        model = self._resolve_model()
        self.used_model = model
        logger.info("generating with Ollama model '%s'...", model)
        chunks: list[str] = []
        thinking: list[str] = []
        with requests.post(
            f"{self.url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": True,
                "think": False,
                "options": {"num_predict": self.max_tokens},
            },
            timeout=(10.0, self.timeout),
            stream=True,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                data = json.loads(line)
                if data.get("error"):
                    raise RuntimeError(data["error"])
                piece = data.get("response", "")
                if piece:
                    chunks.append(piece)
                thought = data.get("thinking", "")
                if thought:
                    thinking.append(thought)
                if data.get("done"):
                    break

        text = "".join(chunks).strip()
        if not text and thinking:
            text = "".join(thinking).strip()
        if not text:
            raise RuntimeError("Ollama returned an empty response")
        return text


class LlamaCppItineraryGenerator:
    def __init__(self, url: str, timeout: float = 300.0, max_tokens: int = 1024) -> None:
        self.url = url.rstrip("/")
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.used_model = "llamacpp"

    def generate(self, prompt: str, context: PlanContext) -> str:
        import requests

        logger.info("generating with llama.cpp at %s...", self.url)
        try:
            response = requests.post(
                f"{self.url}/v1/chat/completions",
                json={
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": self.max_tokens,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except (
            requests.RequestException,
            KeyError,
            IndexError,
            TypeError,
            ValueError,
        ) as exc:
            logger.debug(
                "llama.cpp chat completions failed, trying /completion: %s", exc
            )
            response = requests.post(
                f"{self.url}/completion",
                json={"prompt": prompt, "n_predict": self.max_tokens},
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json().get("content", "").strip()


def build_generator(config: AppConfig) -> ItineraryGenerator:
    provider = config.ai_provider.lower()
    if provider == "ollama":
        return OllamaItineraryGenerator(
            config.ollama_url,
            config.ollama_model,
            config.ai_timeout,
            config.ai_max_tokens,
        )
    if provider in ("llamacpp", "llama.cpp", "llama_cpp"):
        return LlamaCppItineraryGenerator(
            config.llama_cpp_url, config.ai_timeout, config.ai_max_tokens
        )
    return MockItineraryGenerator()


class AIPlanner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.generator = build_generator(config)
        self._mock = MockItineraryGenerator()
        self.model_used = config.ai_provider
        self.used_fallback = False

    def plan(self, context: PlanContext) -> str:
        prompt = build_prompt(context)
        try:
            text = self.generator.generate(prompt, context)
            self.model_used = getattr(self.generator, "used_model", self.config.ai_provider)
            return text
        except Exception as exc:
            logger.warning(
                "provider failed (%s); falling back to template itinerary", exc
            )
            logger.debug("provider failure details", exc_info=True)
            self.model_used = self._mock.used_model
            self.used_fallback = True
            return self._mock.generate(prompt, context)
