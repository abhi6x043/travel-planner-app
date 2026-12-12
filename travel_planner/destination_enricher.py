from __future__ import annotations

import hashlib
import logging
import random
from typing import List

from .config import AppConfig
from .models import Attraction

logger = logging.getLogger(__name__)

_CATEGORIES = [
    ("Viewpoint", 1.5),
    ("Museum", 2.0),
    ("Heritage Site", 2.5),
    ("Nature Park", 3.0),
    ("Local Market", 1.5),
    ("Temple", 1.0),
    ("Adventure Activity", 3.0),
    ("Lake / Waterfront", 2.0),
]

_TEMPLATES = {
    "Viewpoint": "{dest} Scenic Viewpoint",
    "Museum": "{dest} Regional Museum",
    "Heritage Site": "{dest} Heritage Quarter",
    "Nature Park": "{dest} Nature Park",
    "Local Market": "{dest} Local Bazaar",
    "Temple": "{dest} Old Temple",
    "Adventure Activity": "{dest} Adventure Zone",
    "Lake / Waterfront": "{dest} Lakeside Promenade",
}


class MockEnricher:
    def get_attractions(self, destination: str) -> List[Attraction]:
        seed = int(hashlib.sha256(destination.strip().lower().encode()).hexdigest(), 16)
        rng = random.Random(seed)
        count = rng.randint(3, 6)
        picks = rng.sample(_CATEGORIES, count)
        attractions = []
        for category, hours in picks:
            attractions.append(
                Attraction(
                    name=_TEMPLATES[category].format(dest=destination.strip().title()),
                    category=category,
                    typical_hours=hours,
                    description=f"A popular {category.lower()} worth visiting in {destination.strip().title()}.",
                )
            )
        return attractions


class WikipediaEnricher:
    def __init__(self, timeout: float = 20.0) -> None:
        self.timeout = timeout

    def get_attractions(self, destination: str) -> List[Attraction]:
        import requests

        search = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": f"tourist attractions {destination}",
                "format": "json",
                "srlimit": 5,
            },
            headers={"User-Agent": "travel-planner/0.1 (educational project)"},
            timeout=self.timeout,
        )
        search.raise_for_status()
        results = search.json().get("query", {}).get("search", [])
        if not results:
            raise LookupError(f"No attractions found for {destination}")

        titles = [item["title"] for item in results]
        extracts = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "titles": "|".join(titles),
                "format": "json",
            },
            headers={"User-Agent": "travel-planner/0.1 (educational project)"},
            timeout=self.timeout,
        )
        extracts.raise_for_status()
        pages = extracts.json().get("query", {}).get("pages", {})

        attractions: List[Attraction] = []
        for page in pages.values():
            title = page.get("title", "Unknown")
            summary = (page.get("extract") or "").strip()
            attractions.append(
                Attraction(
                    name=title,
                    category="Wikipedia Highlight",
                    typical_hours=2.0,
                    description=summary[:300],
                )
            )
        return attractions[:5]


class DestinationEnricher:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._mock = MockEnricher()
        if config.enrichment_provider == "wikipedia":
            self.provider = WikipediaEnricher(config.request_timeout)
        else:
            self.provider = self._mock

    def get_attractions(self, destination: str) -> List[Attraction]:
        try:
            attractions = self.provider.get_attractions(destination)
            if attractions:
                return attractions
            if self.provider is not self._mock:
                logger.warning(
                    "live provider returned no attractions for %s; using mock data",
                    destination,
                )
        except Exception as exc:
            logger.warning(
                "live provider failed (%s); using mock data", exc
            )
            logger.debug("enrichment failure details", exc_info=True)
        return self._mock.get_attractions(destination)
