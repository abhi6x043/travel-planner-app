from __future__ import annotations

import unittest
from datetime import date

from travel_planner.api.pdf import (
    build_export_filename,
    build_styles,
    format_currency,
    format_number,
    format_percent,
    sanitize_text,
)
from travel_planner.api.pdf_itinerary import (
    EMPTY_ITINERARY_TEXT,
    escape_markup,
    inline_markup,
    parse_markdown,
    render_itinerary,
)


class MarkdownParserTests(unittest.TestCase):
    def test_parses_headings_lists_tables_quotes_and_code(self) -> None:
        blocks = parse_markdown(
            "# Trip\n\n"
            "## Day 1: Arrival\n\n"
            "- One\n"
            "- Two\n\n"
            "1. First\n"
            "2. Second\n\n"
            "> A note\n\n"
            "| Stop | Hours |\n"
            "| --- | --- |\n"
            "| Beach | 3 |\n\n"
            "```\nroute hint\n```\n\n"
            "---\n\n"
            "A plain paragraph."
        )

        types = [block["type"] for block in blocks]
        self.assertEqual(types.count("heading"), 2)
        self.assertEqual(types.count("list"), 2)
        self.assertEqual(types.count("quote"), 1)
        self.assertEqual(types.count("table"), 1)
        self.assertEqual(types.count("code"), 1)
        self.assertEqual(types.count("hr"), 1)
        self.assertEqual(types[-1], "paragraph")

        headings = [block for block in blocks if block["type"] == "heading"]
        self.assertEqual(headings[0]["level"], 1)
        self.assertEqual(headings[0]["text"], "Trip")
        self.assertEqual(headings[1]["level"], 2)

        unordered = next(
            block for block in blocks if block["type"] == "list" and not block["ordered"]
        )
        self.assertEqual(unordered["items"], ["One", "Two"])
        ordered = next(
            block for block in blocks if block["type"] == "list" and block["ordered"]
        )
        self.assertEqual(ordered["items"], ["First", "Second"])

        table = next(block for block in blocks if block["type"] == "table")
        self.assertEqual(table["header"], ["Stop", "Hours"])
        self.assertEqual(table["rows"], [["Beach", "3"]])

        code = next(block for block in blocks if block["type"] == "code")
        self.assertEqual(code["text"], "route hint")

    def test_day_lines_and_caps_lines_become_headings(self) -> None:
        blocks = parse_markdown("Day 2:\n\nTRIP NOTES\n\njust text")
        self.assertEqual(blocks[0]["type"], "heading")
        self.assertEqual(blocks[0]["text"], "Day 2:")
        self.assertEqual(blocks[1]["type"], "heading")
        self.assertEqual(blocks[1]["text"], "TRIP NOTES")
        self.assertEqual(blocks[2]["type"], "paragraph")

    def test_unknown_syntax_falls_back_to_paragraph(self) -> None:
        blocks = parse_markdown("Some **bold** text with <tag> & more")
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["type"], "paragraph")
        self.assertIn("Some", blocks[0]["text"])

    def test_empty_text_returns_no_blocks(self) -> None:
        self.assertEqual(parse_markdown(""), [])
        self.assertEqual(parse_markdown("   \n\t\n"), [])


class InlineMarkupTests(unittest.TestCase):
    def test_escape_markup_escapes_xml_special_characters(self) -> None:
        escaped = escape_markup('<script>alert("x")</script> & \'y\'')
        self.assertNotIn("<", escaped)
        self.assertNotIn(">", escaped)
        self.assertIn("&lt;script&gt;", escaped)
        self.assertIn("&amp;", escaped)
        self.assertIn("&quot;", escaped)

    def test_inline_markup_converts_safe_subset(self) -> None:
        rendered = inline_markup(
            "**bold** *italic* ~~strike~~ `code` "
            "[link](https://example.com/page)"
        )
        self.assertIn("<b>bold</b>", rendered)
        self.assertIn("<i>italic</i>", rendered)
        self.assertIn("<strike>strike</strike>", rendered)
        self.assertIn("Courier", rendered)
        self.assertIn("link", rendered)
        self.assertIn("https://example.com/page", rendered)

    def test_inline_markup_does_not_allow_markup_injection(self) -> None:
        rendered = inline_markup("<script>alert(1)</script> & **ok**")
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertIn("&amp;", rendered)
        self.assertIn("<b>ok</b>", rendered)

    def test_unsafe_link_target_is_not_linked(self) -> None:
        rendered = inline_markup("[click](javascript:alert(1))")
        self.assertNotIn("href=", rendered)
        self.assertIn("click", rendered)

    def test_render_empty_itinerary_uses_placeholder(self) -> None:
        flowables = render_itinerary("   ", build_styles(), 450)
        self.assertEqual(len(flowables), 1)
        self.assertEqual(flowables[0].getPlainText(), EMPTY_ITINERARY_TEXT)

    def test_render_itinerary_produces_flowables_for_every_block(self) -> None:
        flowables = render_itinerary(
            "# Title\n\n- One\n- Two\n\n| A | B |\n| --- | --- |\n| 1 | 2 |",
            build_styles(),
            450,
        )
        self.assertGreaterEqual(len(flowables), 4)


class FormattingTests(unittest.TestCase):
    def test_indian_digit_grouping(self) -> None:
        self.assertEqual(format_currency(150000), "Rs. 1,50,000")
        self.assertEqual(format_currency(16500), "Rs. 16,500")
        self.assertEqual(format_currency(1234.5), "Rs. 1,234.5")
        self.assertEqual(format_currency(0), "Rs. 0")
        self.assertEqual(format_number(10.0), "10")
        self.assertEqual(format_number(10.25, 2), "10.25")
        self.assertEqual(format_percent(0.125), "12.5%")
        self.assertEqual(format_percent(0.1), "10%")

    def test_sanitize_text_replaces_unsupported_glyphs(self) -> None:
        sanitized = sanitize_text("Café Ω Ж — → अ 中 😀")
        self.assertIn("Café", sanitized)
        self.assertIn("Ω", sanitized)
        self.assertIn("Ж", sanitized)
        self.assertIn("—", sanitized)
        self.assertIn("?", sanitized)
        self.assertNotIn("अ", sanitized)
        self.assertNotIn("中", sanitized)
        self.assertNotIn("😀", sanitized)

    def test_filename_uses_destination_and_date(self) -> None:
        self.assertEqual(
            build_export_filename("Goa", date(2026, 12, 20)),
            "Travel-Plan-Goa-2026-12-20.pdf",
        )

    def test_filename_sanitizes_unsafe_characters(self) -> None:
        filename = build_export_filename(
            '  "Goa"\r\n/../<script>  ', date(2026, 12, 20)
        )
        self.assertTrue(filename.startswith("Travel-Plan-"))
        self.assertTrue(filename.endswith("-2026-12-20.pdf"))
        self.assertNotIn('"', filename)
        self.assertNotIn("/", filename)
        self.assertNotIn("<", filename)
        self.assertNotIn("\r", filename)
        self.assertNotIn("\n", filename)

    def test_filename_falls_back_to_trip_for_empty_or_symbol_destination(self) -> None:
        self.assertEqual(
            build_export_filename("   ", date(2026, 12, 20)),
            "Travel-Plan-Trip-2026-12-20.pdf",
        )
        self.assertEqual(
            build_export_filename("😀😀", date(2026, 12, 20)),
            "Travel-Plan-Trip-2026-12-20.pdf",
        )

    def test_filename_limits_length(self) -> None:
        filename = build_export_filename("A" * 200, date(2026, 12, 20))
        self.assertLessEqual(len(filename), len("Travel-Plan--2026-12-20.pdf") + 40)


if __name__ == "__main__":
    unittest.main()
