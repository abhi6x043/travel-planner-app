from __future__ import annotations

import re
import unittest
from datetime import date
from unittest.mock import patch

from tests.api_helpers import build_client
from tests.export_helpers import build_export_payload, build_long_itinerary
from travel_planner.api.pdf import render_plan_pdf
from travel_planner.api.schemas import PlanResponse


def capture_story(payload: dict) -> list:
    with patch("travel_planner.api.pdf.SimpleDocTemplate") as document_class:
        render_plan_pdf(
            PlanResponse.model_validate(payload),
            export_date=date(2026, 12, 20),
        )
    document = document_class.return_value
    return document.build.call_args.args[0]


def story_text(story: list) -> str:
    parts: list[str] = []
    for item in story:
        if hasattr(item, "getPlainText"):
            parts.append(item.getPlainText())
        cells = getattr(item, "_cellvalues", None)
        if cells:
            for row in cells:
                for cell in row:
                    if hasattr(cell, "getPlainText"):
                        parts.append(cell.getPlainText())
                    elif isinstance(cell, str):
                        parts.append(cell)
        content = getattr(item, "_content", None)
        if content:
            parts.append(story_text(list(content)))
    return re.sub(r"\s+", " ", "\n".join(parts))


def count_pages(pdf_bytes: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf_bytes))


class ExportApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = build_client()

    def test_export_returns_pdf_attachment(self) -> None:
        payload = build_export_payload()
        with patch(
            "travel_planner.api.app.today_utc",
            return_value=date(2026, 12, 20),
        ):
            response = self.client.post("/api/v1/plans/pdf", json=payload)

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertTrue(response.content.rstrip().endswith(b"%%EOF"))
        self.assertIn("attachment", response.headers["content-disposition"])
        self.assertIn(
            'filename="Travel-Plan-Goa-2026-12-20.pdf"',
            response.headers["content-disposition"],
        )
        self.assertIn("content-length", response.headers)
        self.assertEqual(
            int(response.headers["content-length"]), len(response.content)
        )

    def test_export_uses_posted_plan_without_replanning(self) -> None:
        payload = build_export_payload()
        payload["itinerary"] = "# Unique marker itinerary\n\nJust this text."
        response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertGreater(len(response.content), 500)

    def test_export_rejects_invalid_body(self) -> None:
        for payload in (
            {},
            {"destination": "Goa"},
            build_export_payload(trip={"destination": "Goa"}),
        ):
            with self.subTest(payload=str(payload)[:40]):
                response = self.client.post("/api/v1/plans/pdf", json=payload)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(
                    response.json()["error"]["code"], "validation_error"
                )

    def test_export_renderer_failure_returns_export_failed(self) -> None:
        payload = build_export_payload()
        with patch(
            "travel_planner.api.app.render_plan_pdf",
            side_effect=RuntimeError("renderer failed on Goa"),
        ):
            response = self.client.post("/api/v1/plans/pdf", json=payload)

        self.assertEqual(response.status_code, 500, response.text)
        error = response.json()["error"]
        self.assertEqual(error["code"], "export_failed")
        self.assertEqual(error["message"], "The PDF could not be created")
        self.assertEqual(error["details"], [])
        self.assertNotIn("Goa", response.text)
        self.assertNotIn("Baga", response.text)
        self.assertNotIn("renderer failed", response.text)

    def test_export_logs_do_not_contain_plan_content(self) -> None:
        payload = build_export_payload()
        with self.assertLogs("travel_planner.api", level="INFO") as captured:
            response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        logs = "\n".join(captured.output)
        self.assertIn("/api/v1/plans/pdf", logs)
        self.assertNotIn("Goa", logs)
        self.assertNotIn("Baga", logs)
        self.assertNotIn("Live enrichment", logs)
        self.assertNotIn("Basilica", logs)

    def test_export_failure_logs_do_not_contain_plan_content(self) -> None:
        payload = build_export_payload()
        with patch(
            "travel_planner.api.app.render_plan_pdf",
            side_effect=RuntimeError("Goa itinerary exploded"),
        ), self.assertLogs("travel_planner.api", level="INFO") as captured:
            response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 500)
        logs = "\n".join(captured.output)
        self.assertNotIn("Goa", logs)
        self.assertNotIn("itinerary exploded", logs)

    def test_long_itinerary_produces_multiple_pages(self) -> None:
        payload = build_export_payload(itinerary=build_long_itinerary(12))
        response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertGreater(count_pages(response.content), 1)
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertTrue(response.content.rstrip().endswith(b"%%EOF"))

    def test_empty_optional_sections_still_render(self) -> None:
        payload = build_export_payload()
        payload["trip"]["attractions"] = []
        payload["warnings"] = []
        payload["itinerary"] = "   "
        response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        text = story_text(capture_story(payload))
        self.assertIn("No attractions returned for this trip.", text)
        self.assertIn("No warnings.", text)
        self.assertIn(
            "No itinerary text was returned for this trip.", text
        )

    def test_special_characters_and_unsupported_glyphs_render(self) -> None:
        payload = build_export_payload()
        payload["trip"]["destination"]["name"] = "Café Ω Ж"
        payload["itinerary"] = (
            "# Café Ω Ж\n\n"
            "Greek: Αθήνα, Cyrillic: Москва, emoji: 😀, Indic: अ.\n\n"
            "Literal markup: <script>alert(1)</script> & \"quotes\"."
        )
        response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        text = story_text(capture_story(payload))
        self.assertIn("Café", text)
        self.assertIn("Ω", text)
        self.assertIn("Ж", text)
        self.assertIn("?", text)
        self.assertIn("<script>alert(1)</script>", text)
        self.assertIn('& "quotes"', text)

    def test_renderer_maps_all_sections_and_fields(self) -> None:
        payload = build_export_payload()
        text = story_text(capture_story(payload))
        for expected in (
            "Travel Planner",
            "Goa",
            "Generated with mock (template)",
            "Exported 2026-12-20",
            "Trip at a glance",
            "Route and timing",
            "Budget",
            "Attractions",
            "Cost breakdown",
            "Notes and warnings",
            "Your itinerary",
            "Baga Beach",
            "Basilica of Bom Jesus",
            "Total estimate",
            "Rs. 16,500",
            "Rs. 20,000",
            "Within budget",
            "Rs. 15,000",
            "Live enrichment was unavailable",
            "Day 1: Arrival and Baga Beach",
            "Goa Road Trip",
            "Fuel cost (rounded)",
            "Buffer (10%)",
            "Detail: Fuel economy (km per litre)",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_one_day_trip_omits_hotel_rows(self) -> None:
        payload = build_export_payload()
        costs = payload["trip"]["costs"]
        costs["nights"] = 0
        costs["hotel_cost"] = 0.0
        costs["hotel_cost_rounded"] = 0.0
        costs["trip_days"] = 1
        payload["trip"]["suggested_days"] = 1
        text = story_text(capture_story(payload))
        self.assertNotIn("Hotel cost", text)
        self.assertNotIn("Hotel cost (rounded)", text)
        self.assertIn("Cost breakdown", text)

    def test_no_budget_renders_no_budget_set(self) -> None:
        payload = build_export_payload()
        payload["trip"]["budget"] = None
        payload["trip"]["within_budget"] = None
        text = story_text(capture_story(payload))
        self.assertIn("No budget set", text)

    def test_export_with_warnings_absent_and_fallback_generation(self) -> None:
        payload = build_export_payload()
        payload["warnings"] = []
        payload["generation"]["fallback"] = True
        text = story_text(capture_story(payload))
        self.assertIn("fallback data where shown", text)
        self.assertIn("fallback data used", text)

    def test_export_with_no_warnings_and_no_fallback(self) -> None:
        payload = build_export_payload()
        payload["warnings"] = []
        payload["generation"]["fallback"] = False
        text = story_text(capture_story(payload))
        self.assertIn("No warnings.", text)

    def test_export_escapes_markup_in_all_plan_text(self) -> None:
        payload = build_export_payload()
        payload["trip"]["destination"]["name"] = (
            "Goa <b>&amp;</b> \"quoted\""
        )
        payload["trip"]["source_label"] = "Home <script>alert(1)</script> & more"
        payload["trip"]["attractions"][0]["name"] = (
            "</para><para>Injected & <b>bold</b>"
        )
        payload["trip"]["attractions"][0]["description"] = (
            "Literal <font color='red'>tag</font> & \"quotes\""
        )
        payload["warnings"] = [
            "Warning <script>alert(2)</script> & <para>text</para>"
        ]
        payload["itinerary"] = (
            "# Day 1\n\n"
            "Text with <script>alert(3)</script>, & ampersand, \"double\", "
            "and 'single' quotes.\n\n"
            "Inline **bold** and <b>literal tags</b> stay literal."
        )
        response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        text = story_text(capture_story(payload))
        for expected in (
            "Goa <b>&amp;</b> \"quoted\"",
            "Home <script>alert(1)</script> & more",
            "</para><para>Injected & <b>bold</b>",
            "Literal <font color='red'>tag</font> & \"quotes\"",
            "Warning <script>alert(2)</script> & <para>text</para>",
            "Text with <script>alert(3)</script>, & ampersand, \"double\", and 'single' quotes.",
            "Inline bold and <b>literal tags</b> stay literal.",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_export_sanitizes_filename_header(self) -> None:
        payload = build_export_payload()
        payload["trip"]["destination"]["name"] = (
            "Goa / \"Bad\"\r\nX-Injected: yes"
        )
        with patch(
            "travel_planner.api.app.today_utc",
            return_value=date(2026, 12, 20),
        ):
            response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        disposition = response.headers["content-disposition"]
        self.assertIn("attachment", disposition)
        self.assertIn('filename="Travel-Plan-Goa-Bad-X-Injected-yes-2026-12-20.pdf"', disposition)
        self.assertNotIn("\r", disposition)
        self.assertNotIn("\n", disposition)
        self.assertNotIn("X-Injected:", response.headers.get("x-injected", ""))

    def test_export_long_destination_filename_is_bounded(self) -> None:
        payload = build_export_payload()
        payload["trip"]["destination"]["name"] = "A" * 300
        with patch(
            "travel_planner.api.app.today_utc",
            return_value=date(2026, 12, 20),
        ):
            response = self.client.post("/api/v1/plans/pdf", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        disposition = response.headers["content-disposition"]
        filename = re.search(r'filename="([^"]+)"', disposition)
        self.assertIsNotNone(filename)
        assert filename is not None
        name = filename.group(1)
        self.assertTrue(name.startswith("Travel-Plan-"))
        self.assertTrue(name.endswith("-2026-12-20.pdf"))
        self.assertLessEqual(len(name), len("Travel-Plan--2026-12-20.pdf") + 60)

    def test_export_endpoint_is_in_openapi_schema(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200, response.text)
        schema = response.json()
        path = schema["paths"].get("/api/v1/plans/pdf")
        self.assertIsNotNone(path)
        operation = path["post"]
        self.assertIn("Planning", operation.get("tags", []))
        self.assertIn("application/pdf", operation["responses"]["200"]["content"])
        request_body = operation["requestBody"]["content"]["application/json"]
        self.assertIn("PlanResponse", str(request_body))

    def test_pdf_module_has_no_remote_resources(self) -> None:
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        pdf_source = (root / "travel_planner" / "api" / "pdf.py").read_text(
            encoding="utf-8"
        )
        for token in ("http://", "https://", "urllib", "requests", "socket"):
            with self.subTest(token=token):
                self.assertNotIn(token, pdf_source)


if __name__ == "__main__":
    unittest.main()
