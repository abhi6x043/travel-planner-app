from __future__ import annotations

import hashlib
import math
import random
from typing import Protocol

from .config import AppConfig
from .models import Coordinates, Location, RouteInfo

EARTH_RADIUS_KM = 6371.0088


def haversine_km(a: Coordinates, b: Coordinates) -> float:
    lat1, lon1 = math.radians(a.lat), math.radians(a.lon)
    lat2, lon2 = math.radians(b.lat), math.radians(b.lon)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def _move_coordinates(origin: Coordinates, distance_km: float, bearing_deg: float) -> Coordinates:
    angular = distance_km / EARTH_RADIUS_KM
    bearing = math.radians(bearing_deg)
    lat1, lon1 = math.radians(origin.lat), math.radians(origin.lon)

    lat2 = math.asin(
        math.sin(lat1) * math.cos(angular)
        + math.cos(lat1) * math.sin(angular) * math.cos(bearing)
    )
    lon2 = lon1 + math.atan2(
        math.sin(bearing) * math.sin(angular) * math.cos(lat1),
        math.cos(angular) - math.sin(lat1) * math.sin(lat2),
    )
    return Coordinates(math.degrees(lat2), (math.degrees(lon2) + 540) % 360 - 180)


class LocationProvider(Protocol):
    def route(self, source: Location, destination_name: str) -> RouteInfo: ...


class MockLocationProvider:
    def route(self, source: Location, destination_name: str) -> RouteInfo:
        seed = int(hashlib.sha256(destination_name.strip().lower().encode()).hexdigest(), 16)
        rng = random.Random(seed)
        distance_km = round(rng.uniform(50.0, 900.0), 1)
        average_speed = rng.uniform(45.0, 70.0)
        duration_hours = round(distance_km / average_speed, 2)
        bearing = rng.uniform(0.0, 360.0)
        destination = Location(
            name=destination_name.strip(),
            coordinates=_move_coordinates(source.coordinates, distance_km, bearing),
        )
        return RouteInfo(
            source=source,
            destination=destination,
            distance_km=distance_km,
            duration_hours=duration_hours,
        )


class OsmLocationProvider:
    def __init__(self, timeout: float = 20.0) -> None:
        self.timeout = timeout

    def _geocode(self, name: str) -> Coordinates:
        import requests

        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": name, "format": "json", "limit": 1},
            headers={"User-Agent": "travel-planner/0.1 (educational project)"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            raise LookupError(f"Could not geocode destination: {name}")
        return Coordinates(float(results[0]["lat"]), float(results[0]["lon"]))

    def _route(self, source: Coordinates, dest: Coordinates) -> tuple[float, float]:
        import requests

        coordinates = f"{source.lon},{source.lat};{dest.lon},{dest.lat}"
        response = requests.get(
            f"https://router.project-osrm.org/route/v1/driving/{coordinates}",
            params={"overview": "false"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        routes = response.json().get("routes") or []
        if not routes:
            raise LookupError("No route found between source and destination")
        return routes[0]["distance"] / 1000.0, routes[0]["duration"] / 3600.0

    def route(self, source: Location, destination_name: str) -> RouteInfo:
        dest_coords = self._geocode(destination_name)
        destination = Location(name=destination_name.strip(), coordinates=dest_coords)
        distance_km, duration_hours = self._route(source.coordinates, dest_coords)
        return RouteInfo(
            source=source,
            destination=destination,
            distance_km=round(distance_km, 1),
            duration_hours=round(duration_hours, 2),
        )


class LocationService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.source = Location(
            name=config.user_label,
            coordinates=Coordinates(config.user_lat, config.user_lon),
        )
        if config.location_provider == "osm":
            self.provider: LocationProvider = OsmLocationProvider(config.request_timeout)
        else:
            self.provider = MockLocationProvider()
        self._fallback = MockLocationProvider()

    def route_to(self, destination_name: str) -> RouteInfo:
        try:
            return self.provider.route(self.source, destination_name)
        except Exception as exc:
            if self.provider is self._fallback:
                raise
            route = self._fallback.route(self.source, destination_name)
            print(f"[location] live provider failed ({exc}); using mock estimate")
            return route
