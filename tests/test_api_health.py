from __future__ import annotations

import unittest

from tests.api_helpers import build_client
from travel_planner import __version__


class HealthApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = build_client()

    def test_health_reports_ready(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["version"], __version__)

    def test_openapi_lists_all_operations(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200, response.text)
        paths = response.json()["paths"]
        self.assertIn("/api/v1/plans", paths)
        self.assertIn("/api/v1/trip-summary", paths)
        self.assertIn("/health", paths)

    def test_interactive_docs_available(self) -> None:
        response = self.client.get("/docs")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])


if __name__ == "__main__":
    unittest.main()
