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
LOADING_STAGES_PATH = WEB_ROOT / "assets" / "loading-stages.js"
VIVUS_PATH = WEB_ROOT / "assets" / "vendor" / "vivus.module.js"
LICENSES_DIR = WEB_ROOT / "assets" / "vendor" / "licenses"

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

LICENSE_FILES = (
    "Lucide-LICENSE.txt",
    "Vivus-LICENSE.txt",
    "ATTRIBUTION.md",
)

EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def tag_for(html: str, element_id: str) -> str:
    match = re.search(rf'<[^>]*\bid="{re.escape(element_id)}"[^>]*>', html)
    if match is None:
        raise AssertionError(f"missing element with id={element_id!r}")
    return match.group(0)


def section_for(html: str, element_id: str) -> str:
    match = re.search(
        rf'<section\b[^>]*\bid="{re.escape(element_id)}"[^>]*>.*?</section>',
        html,
        re.DOTALL,
    )
    if match is None:
        raise AssertionError(f"missing section with id={element_id!r}")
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
        self.assertIn("PHRASE_INTERVAL_MS", script.text)

        stages = self.client.get("/assets/loading-stages.js")
        self.assertEqual(stages.status_code, 200, stages.text)
        self.assertIn("javascript", stages.headers["content-type"])
        self.assertIn("STAGES", stages.text)

        vivus = self.client.get("/assets/vendor/vivus.module.js")
        self.assertEqual(vivus.status_code, 200, vivus.text)
        self.assertIn("javascript", vivus.headers["content-type"])
        self.assertIn("export default Vivus", vivus.text)

        for name in LICENSE_FILES:
            with self.subTest(license=name):
                license_response = self.client.get(f"/assets/vendor/licenses/{name}")
                self.assertEqual(license_response.status_code, 200, license_response.text)
                self.assertTrue(license_response.text.strip())

    def test_ui_routes_receive_security_headers(self) -> None:
        for path in (
            "/",
            "/assets/styles.css",
            "/assets/app.js",
            "/assets/loading-stages.js",
            "/assets/vendor/vivus.module.js",
            "/assets/vendor/licenses/Lucide-LICENSE.txt",
            "/assets/vendor/licenses/ATTRIBUTION.md",
        ):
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
        cls.stages_js = read_text(LOADING_STAGES_PATH)
        cls.vivus_js = read_text(VIVUS_PATH)

    def test_form_has_labelled_controls(self) -> None:
        for control in FORM_CONTROLS:
            with self.subTest(control=control):
                tag = tag_for(self.html, control)
                expected_name = control.replace("-", "_")
                self.assertIn(f'for="{control}"', self.html)
                self.assertIn(f'id="{control}"', tag)
                self.assertIn(f'name="{expected_name}"', tag)

    def test_unified_trip_builder_contains_all_controls_and_one_submit(self) -> None:
        builder = section_for(self.html, "trip-builder")
        for control in FORM_CONTROLS:
            with self.subTest(control=control):
                self.assertIn(f'id="{control}"', builder)
        self.assertIn('id="submit-plan"', builder)
        self.assertEqual(self.html.count('id="submit-plan"'), 1)
        self.assertIn("<fieldset", builder)
        self.assertIn("Optional details", builder)

        form_match = re.search(
            r'<form\b[^>]*\bid="trip-form"[^>]*>.*?</form>',
            self.html,
            re.DOTALL,
        )
        self.assertIsNotNone(form_match)
        self.assertIn('id="trip-builder"', form_match.group(0))

        self.assertNotIn('id="preferences"', self.html)
        self.assertNotIn("Shape the trip", self.html)
        self.assertNotIn("01 / 02", self.html)

    def test_state_regions_start_with_only_the_form_visible(self) -> None:
        self.assertNotIn("hidden", tag_for(self.html, "trip-form"))
        for region in ("preparation-view", "plan-view", "error-view"):
            with self.subTest(region=region):
                self.assertIn("hidden", tag_for(self.html, region))

    def test_required_plan_and_error_containers_exist(self) -> None:
        for element_id in (
            "preparation-view",
            "loading-stage-section",
            "loading-stage",
            "status-phrase",
            "skeleton-section",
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

    def test_preparation_view_has_single_stage_synced_phrase_and_skeleton_below(
        self,
    ) -> None:
        self.assertNotIn("illustration-card", self.html)
        self.assertNotIn("travel-illustrations", self.html)
        self.assertNotIn("travel-svg", self.html)
        self.assertEqual(self.html.count('id="loading-stage"'), 1)

        stage = tag_for(self.html, "loading-stage")
        self.assertIn('aria-hidden="true"', stage)

        phrase = tag_for(self.html, "status-phrase")
        self.assertIn('role="status"', phrase)
        self.assertIn('aria-live="polite"', phrase)
        self.assertIn('aria-atomic="true"', phrase)

        self.assertIn("hidden", tag_for(self.html, "long-wait"))

        top_index = self.html.index('id="loading-stage-section"')
        stage_index = self.html.index('id="loading-stage"')
        phrase_index = self.html.index('id="status-phrase"')
        skeleton_section_index = self.html.index('id="skeleton-section"')
        skeleton_index = self.html.index('id="skeleton"')
        self.assertLess(top_index, stage_index)
        self.assertLess(stage_index, phrase_index)
        self.assertLess(phrase_index, skeleton_section_index)
        self.assertLess(skeleton_section_index, skeleton_index)

        positions = [self.html.index(f'data-region="{name}"') for name in SKELETON_REGIONS]
        self.assertEqual(positions, sorted(positions))

    def test_stage_pool_and_interval_contract(self) -> None:
        self.assertIn("const PHRASE_INTERVAL_MS = 4000;", self.js)
        self.assertIn("export const STAGES", self.stages_js)
        self.assertIn("export const LUCIDE_ICONS", self.stages_js)

        entries = re.findall(
            r'\{[^{}]*?\bid:\s*"([^"]+)"[^{}]*?\bicon:\s*"([^"]+)"'
            r'[^{}]*?\bphrase:\s*"([^"]+)"[^{}]*?\}',
            self.stages_js,
        )
        self.assertGreaterEqual(len(entries), 8)
        phrases = [entry[2] for entry in entries]
        self.assertEqual(len(phrases), len(set(phrases)))
        for stage_id, icon, phrase in entries:
            with self.subTest(stage=stage_id):
                self.assertTrue(stage_id.strip())
                self.assertTrue(icon.strip())
                self.assertTrue(phrase.strip())
                self.assertFalse(EMOJI_RE.search(phrase))
                self.assertNotIn("weather", phrase.lower())
                self.assertNotIn("book", phrase.lower())
                self.assertRegex(
                    self.stages_js,
                    rf'(?:"{re.escape(icon)}"|{re.escape(icon)})\s*:',
                )

        self.assertNotIn("<circle", self.stages_js)
        self.assertNotIn("<rect", self.stages_js)
        self.assertNotIn("<svg", self.stages_js)

    def test_sequential_stage_sync_cleanup_and_fallbacks_contract(self) -> None:
        required_tokens = (
            'from "./loading-stages.js"',
            "setInterval(advanceStage, PHRASE_INTERVAL_MS)",
            "stageToken",
            "setPhrase(stage.phrase)",
            "destroyVivus",
            "prefers-reduced-motion",
            'import("./vendor/vivus.module.js")',
            "oneByOne",
            "document.createElementNS",
            "LUCIDE_ICONS",
            "GENERIC_ICON_PATHS",
            "animationAvailable",
        )
        for token in required_tokens:
            with self.subTest(token=token):
                self.assertIn(token, self.js)
        self.assertEqual(self.js.count("setInterval(advanceStage"), 1)
        self.assertIn("clearPreparationTimers", self.js)
        self.assertIn("replaceChildren", self.js)

    def test_preferences_validation_and_recovery_controls_exist(self) -> None:
        self.assertRegex(self.html, r'<section[^>]*id="trip-builder"')
        self.assertIn('id="trip-builder-title"', self.html)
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
        scripts = f"{self.js}\n{self.stages_js}\n{self.vivus_js}"
        for token in ("innerHTML", "insertAdjacentHTML", "document.write"):
            with self.subTest(token=token):
                self.assertNotIn(token, scripts)

    def test_itinerary_markdown_is_rendered_safely(self) -> None:
        for token in (
            "appendInlineMarkdown",
            "safeLinkTarget",
            "itinerary-table",
            "blockquote",
            'createElement("strong")',
            'createElement("code")',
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

        self.assertIn(".loading-stage-svg", self.css)
        self.assertIn(".loading-top", self.css)
        self.assertIn(".loading-plan", self.css)
        reduced_motion_block = self.css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        self.assertIn(".loading-stage-svg", reduced_motion_block)
        self.assertIn("matchMedia", self.js)
        self.assertIn("prefers-reduced-motion", self.js)

    def test_first_page_pairs_sections_on_desktop_and_unifies_loading_card(self) -> None:
        self.assertIn(".trip-form {\n  display: grid;", self.css)
        self.assertIn(
            "grid-template-columns: minmax(0, 1fr) minmax(0, 1.12fr);",
            self.css,
        )
        self.assertIn(".loading-showcase .status-card {", self.css)
        self.assertIn("background: transparent;", self.css)

    def test_no_external_urls_or_emoji_icons(self) -> None:
        combined = f"{self.html}\n{self.css}\n{self.js}\n{self.stages_js}\n{self.vivus_js}"
        self.assertNotRegex(combined, r"https?://")
        self.assertIsNone(EMOJI_RE.search(combined))

    def test_shared_page_assets_are_relative_and_offline_safe(self) -> None:
        self.assertIn('href="./assets/styles.css"', self.html)
        self.assertIn('src="./assets/app.js"', self.html)
        self.assertNotIn("@import", self.css)
        self.assertNotIn("fonts.googleapis.com", self.css)
        self.assertIn('from "./loading-stages.js"', self.js)
        self.assertIn('import("./vendor/vivus.module.js")', self.js)

    def test_open_source_artwork_attribution_and_licenses(self) -> None:
        for name in LICENSE_FILES:
            with self.subTest(license=name):
                self.assertTrue((LICENSES_DIR / name).is_file())

        lucide_license = read_text(LICENSES_DIR / "Lucide-LICENSE.txt")
        self.assertIn("ISC License", lucide_license)
        self.assertIn("Lucide", lucide_license)
        self.assertIn("Feather", lucide_license)
        self.assertIn("The MIT License", lucide_license)

        vivus_license = read_text(LICENSES_DIR / "Vivus-LICENSE.txt")
        self.assertIn("The MIT License", vivus_license)
        self.assertIn("maxwellito", vivus_license)

        attribution = read_text(LICENSES_DIR / "ATTRIBUTION.md")
        self.assertIn("Lucide", attribution)
        self.assertIn("Vivus", attribution)

        self.assertIn("./assets/vendor/licenses/Lucide-LICENSE.txt", self.html)
        self.assertIn("./assets/vendor/licenses/Vivus-LICENSE.txt", self.html)
        self.assertIn("export default Vivus", self.vivus_js)


if __name__ == "__main__":
    unittest.main()
