from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.api_helpers import build_client

ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = ROOT / "travel_planner" / "web"
INDEX_PATH = WEB_ROOT / "index.html"
STYLES_PATH = WEB_ROOT / "assets" / "styles.css"
SCRIPT_PATH = WEB_ROOT / "assets" / "app.js"

FORM_CONTROLS = (
    "destination",
    "days",
    "start",
    "date",
    "people",
    "budget",
    "source",
)

SKELETON_REGIONS = ("route", "budget", "itinerary", "attractions", "costs")

EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def tag_for(html: str, element_id: str) -> str:
    match = re.search(rf'<[^>]*\bid="{re.escape(element_id)}"[^>]*>', html)
    if match is None:
        raise AssertionError(f"missing element with id={element_id!r}")
    return match.group(0)


class WebUiServingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = build_client()

    def test_index_is_served_at_root(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn('data-state="idle"', response.text)
        self.assertIn('id="trip-form"', response.text)
        self.assertEqual(response.headers.get("cache-control"), "no-cache")

    def test_assets_are_served_with_correct_content_types(self) -> None:
        styles = self.client.get("/assets/styles.css")
        self.assertEqual(styles.status_code, 200, styles.text)
        self.assertIn("text/css", styles.headers["content-type"])
        self.assertIn("--color-primary", styles.text)

        script = self.client.get("/assets/app.js")
        self.assertEqual(script.status_code, 200, script.text)
        self.assertIn("javascript", script.headers["content-type"])
        self.assertIn("PHRASES", script.text)

    def test_ui_routes_receive_security_headers(self) -> None:
        for path in ("/", "/assets/styles.css", "/assets/app.js"):
            with self.subTest(path=path):
                headers = self.client.get(path).headers
                csp = headers.get("content-security-policy", "")
                self.assertIn("default-src 'self'", csp)
                self.assertIn("script-src 'self'", csp)
                self.assertIn("style-src 'self'", csp)
                self.assertNotIn("unsafe-inline", csp)
                self.assertEqual(headers.get("x-content-type-options"), "nosniff")
                self.assertEqual(headers.get("referrer-policy"), "no-referrer")

    def test_api_responses_stay_free_of_ui_headers(self) -> None:
        response = self.client.post(
            "/api/v1/plans", json={"destination": "Coorg"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn("content-security-policy", response.headers)


class WebUiStaticContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = read_text(INDEX_PATH)
        cls.css = read_text(STYLES_PATH)
        cls.js = read_text(SCRIPT_PATH)

    def test_form_has_labelled_controls(self) -> None:
        for control in FORM_CONTROLS:
            with self.subTest(control=control):
                tag = tag_for(self.html, control)
                expected_name = control.replace("-", "_")
                self.assertIn(f'for="{control}"', self.html)
                self.assertIn(f'id="{control}"', tag)
                self.assertIn(f'name="{expected_name}"', tag)

    def test_state_regions_start_with_only_the_form_visible(self) -> None:
        self.assertNotIn("hidden", tag_for(self.html, "trip-form"))
        for region in ("preparation-view", "plan-view", "error-view"):
            with self.subTest(region=region):
                self.assertIn("hidden", tag_for(self.html, region))

    def test_required_plan_and_error_containers_exist(self) -> None:
        for element_id in (
            "preparation-view",
            "travel-illustrations",
            "status-phrase",
            "long-wait",
            "skeleton",
            "cancel-request",
            "plan-view",
            "plan-title",
            "plan-meta",
            "budget-banner",
            "warnings",
            "route-summary",
            "timing-summary",
            "attractions-list",
            "cost-table",
            "itinerary",
            "new-trip",
            "app-status",
            "error-view",
            "error-title",
            "error-message",
            "retry-plan",
            "start-over",
            "form-error-summary",
        ):
            with self.subTest(element_id=element_id):
                tag_for(self.html, element_id)

    def test_preparation_view_has_illustrations_live_phrase_and_skeletons(self) -> None:
        self.assertGreaterEqual(len(re.findall(r"<svg\b", self.html)), 4)
        illustrations = tag_for(self.html, "travel-illustrations")
        self.assertIn('aria-hidden="true"', illustrations)

        phrase = tag_for(self.html, "status-phrase")
        self.assertIn('role="status"', phrase)
        self.assertIn('aria-live="polite"', phrase)

        self.assertIn("hidden", tag_for(self.html, "long-wait"))

        positions = [self.html.index(f'data-region="{name}"') for name in SKELETON_REGIONS]
        self.assertEqual(positions, sorted(positions))

    def test_phrase_pool_and_interval_contract(self) -> None:
        self.assertIn("const PHRASE_INTERVAL_MS = 4000;", self.js)
        block = self.js.split("const PHRASES", 1)[1].split("];", 1)[0]
        phrases = re.findall(r'"([^"]+)"', block)
        self.assertGreaterEqual(len(set(phrases)), 8)
        for phrase in phrases:
            self.assertTrue(phrase.strip())
            self.assertFalse(EMOJI_RE.search(phrase))

    def test_preferences_validation_and_recovery_controls_exist(self) -> None:
        self.assertRegex(self.html, r'<section[^>]*id="preferences"')
        self.assertIn('id="preferences-title"', self.html)
        summary = tag_for(self.html, "form-error-summary")
        self.assertIn('role="alert"', summary)
        self.assertIn('tabindex="-1"', summary)
        self.assertIn("hidden", summary)
        for control in ("retry-plan", "start-over"):
            self.assertIn("button", tag_for(self.html, control))

    def test_preference_shortcuts_are_not_a_plain_form_grid(self) -> None:
        for hook in (
            'data-step-target="days"',
            'data-step-target="people"',
            'data-destination="Munnar"',
            'data-budget="15000"',
        ):
            self.assertIn(hook, self.html)

    def test_engine_controls_are_not_rendered(self) -> None:
        for control in (
            "location-provider",
            "enrichment-provider",
            "ai-provider",
        ):
            self.assertNotIn(f'id="{control}"', self.html)
        self.assertNotIn('name="model"', self.html)
        self.assertNotIn("location_provider", self.js)
        self.assertNotIn("enrichment_provider", self.js)
        self.assertNotIn("ai_provider", self.js)

    def test_budget_warning_attraction_and_cost_hooks_exist(self) -> None:
        for element_id in (
            "budget-banner",
            "warnings",
            "attractions-list",
            "cost-table",
            "plan-meta",
        ):
            self.assertTrue(tag_for(self.html, element_id))
        self.assertIn('role="status"', tag_for(self.html, "warnings"))
        self.assertRegex(self.js, r"nights\s*===\s*0")

    def test_api_strings_are_never_rendered_as_html(self) -> None:
        self.assertNotRegex(self.js, r"\.innerHTML\b")
        self.assertNotRegex(self.js, r"insertAdjacentHTML")
        self.assertNotRegex(self.js, r"document\.write")

    def test_itinerary_markdown_is_rendered_safely(self) -> None:
        for token in (
            "appendInlineMarkdown",
            "safeLinkTarget",
            "itinerary-table",
            "blockquote",
            "createElement(\"strong\")",
            "createElement(\"code\")",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.js)
        self.assertIn(".itinerary-table", self.css)
        self.assertIn(".itinerary blockquote", self.css)
        self.assertIn("textContent", self.js)
        self.assertIn("replaceChildren", self.js)

    def test_accessibility_and_reduced_motion_rules_exist(self) -> None:
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)
        self.assertIn(":focus-visible", self.css)
        self.assertIn("min-height: 44px", self.css)
        self.assertIn("@media (min-width: 900px)", self.css)
        self.assertIn('aria-live="polite"', tag_for(self.html, "app-status"))
        self.assertIn('role="status"', tag_for(self.html, "app-status"))
        self.assertIn("aria-hidden", self.html)
        self.assertIn("focus-visible", self.css)

    def test_no_external_urls_or_emoji_icons(self) -> None:
        combined = f"{self.html}\n{self.css}\n{self.js}"
        self.assertNotRegex(combined, r"https?://")
        self.assertIsNone(EMOJI_RE.search(combined))

    def test_shared_page_assets_are_relative_and_offline_safe(self) -> None:
        self.assertIn('href="./assets/styles.css"', self.html)
        self.assertIn('src="./assets/app.js"', self.html)
        self.assertNotIn("@import", self.css)
        self.assertNotIn("fonts.googleapis.com", self.css)


if __name__ == "__main__":
    unittest.main()
