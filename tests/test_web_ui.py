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


def function_body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    next_match = re.search(r"\n(?:async )?function ", source[start + 1 :])
    end = start + 1 + next_match.start() if next_match else len(source)
    return source[start:end]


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


class ExportUiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = read_text(INDEX_PATH)
        cls.css = read_text(STYLES_PATH)
        cls.js = read_text(SCRIPT_PATH)

    def test_export_controls_live_inside_plan_view(self) -> None:
        plan_view = section_for(self.html, "plan-view")
        for element_id in ("export-plan", "export-status", "export-error"):
            with self.subTest(element_id=element_id):
                self.assertIn(f'id="{element_id}"', plan_view)
        self.assertIn('class="plan-actions"', plan_view)
        self.assertLess(
            plan_view.index('class="plan-actions"'),
            plan_view.index('id="export-status"'),
        )
        self.assertLess(
            plan_view.index('id="export-status"'),
            plan_view.index('id="export-error"'),
        )
        form_match = re.search(
            r'<form\b[^>]*\bid="trip-form"[^>]*>.*?</form>',
            self.html,
            re.DOTALL,
        )
        self.assertIsNotNone(form_match)
        self.assertNotIn('id="export-plan"', form_match.group(0))

    def test_export_button_has_accessible_name_and_decorative_icon(self) -> None:
        plan_view = section_for(self.html, "plan-view")
        button = tag_for(self.html, "export-plan")
        self.assertIn("<button", button)
        self.assertIn('type="button"', button)
        self.assertIn("Export PDF", plan_view)
        self.assertIn('aria-hidden="true"', plan_view)
        self.assertIn('focusable="false"', plan_view)
        actions = re.search(
            r'<div class="plan-actions">.*?</div>',
            plan_view,
            re.DOTALL,
        )
        self.assertIsNotNone(actions)
        self.assertIn('id="export-plan"', actions.group(0))
        self.assertIn('id="new-trip"', actions.group(0))

    def test_export_status_and_error_are_polite_live_regions(self) -> None:
        status = tag_for(self.html, "export-status")
        self.assertIn('role="status"', status)
        self.assertIn('aria-live="polite"', status)
        error = tag_for(self.html, "export-error")
        self.assertIn('role="status"', error)
        self.assertIn('aria-live="polite"', error)
        self.assertIn("hidden", error)
        self.assertIn('id="export-retry"', self.html)
        self.assertIn('id="export-print"', self.html)
        self.assertIn("Try again", self.html)
        self.assertIn("Print instead", self.html)

    def test_export_js_wiring_contract(self) -> None:
        for token in (
            '"/api/v1/plans/pdf"',
            "state.currentPlan",
            "state.exportController",
            "state.exportRequestId",
            "state.exportBusy",
            "window.fetch",
            ".blob()",
            "URL.createObjectURL",
            "URL.revokeObjectURL",
            "Content-Disposition",
            "AbortController",
            "export-plan",
            "handleExport",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.js)

    def test_export_does_not_use_unsafe_html_or_inline_handlers(self) -> None:
        for token in ("innerHTML", "insertAdjacentHTML", "document.write"):
            with self.subTest(token=token):
                self.assertNotIn(token, self.js)
        self.assertNotRegex(self.html, r"\son[a-z]+=")

    def test_plan_action_and_export_styles_exist(self) -> None:
        self.assertIn(".plan-actions", self.css)
        self.assertIn(".export-error", self.css)
        self.assertIn("#export-plan", self.css)

    def test_export_always_uses_direct_pdf_download(self) -> None:
        handle_export = function_body(self.js, "handleExport")
        self.assertNotIn("printPlan", handle_export)
        self.assertNotIn("planNeedsPrintFallback", self.js)
        self.assertNotIn("PDF_SAFE_PATTERN", self.js)
        self.assertIn("window.fetch(EXPORT_URL", handle_export)
        self.assertIn("state.currentPlan", handle_export)
        for token in (
            "printPlan",
            "window.print",
            "afterprint",
            "document.title",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.js)

    def test_export_busy_state_and_duplicate_suppression(self) -> None:
        self.assertIn("state.exportBusy = busy", self.js)
        self.assertIn("setExportBusy(true)", self.js)
        self.assertIn("setExportBusy(false)", self.js)
        self.assertIn("dom.exportPlan.disabled = busy", self.js)
        self.assertIn('setAttribute("aria-busy", busy ? "true" : "false")', self.js)
        self.assertIn('EXPORT_BUSY_LABEL = "Preparing PDF..."', self.js)
        self.assertIn("if (!state.currentPlan || state.exportBusy)", self.js)
        self.assertIn('announceExport("Preparing your PDF.")', self.js)
        self.assertIn('announceExport("PDF downloaded.")', self.js)

    def test_export_failure_recovery_and_error_panel(self) -> None:
        self.assertIn(
            "We could not create the PDF. Your plan is still here.", self.html
        )
        self.assertIn('id="export-retry"', self.html)
        self.assertIn('id="export-print"', self.html)
        self.assertIn("showExportError", self.js)
        self.assertIn("hideExportError", self.js)
        self.assertIn("EXPORT_ERROR_MESSAGE", self.js)
        self.assertIn("dom.exportRetry.addEventListener", self.js)
        self.assertIn("dom.exportPrint.addEventListener", self.js)
        self.assertIn("dom.exportError.hidden = false", self.js)
        self.assertIn("dom.exportError.hidden = true", self.js)

    def test_export_reset_aborts_and_ignores_stale_responses(self) -> None:
        self.assertIn("abortExport({ clearPlan: true })", self.js)
        self.assertIn("abortExport({ clearPlan: false })", self.js)
        self.assertIn("state.exportRequestId += 1", self.js)
        self.assertIn("state.exportController.abort()", self.js)
        self.assertIn("requestId !== state.exportRequestId", self.js)
        self.assertIn("state.currentPlan = safePlan", self.js)
        self.assertIn("state.currentPlan = null", self.js)
        self.assertIn('window.addEventListener("pagehide"', self.js)
        self.assertIn("state.exportController", self.js)
        self.assertIn("AbortController()", self.js)

    def test_export_announcements_are_polite_and_do_not_steal_focus(self) -> None:
        self.assertIn('announceExport("Preparing your PDF.")', self.js)
        status = tag_for(self.html, "export-status")
        self.assertIn('aria-live="polite"', status)
        for function_name in (
            "announceExport",
            "setExportBusy",
            "hideExportError",
            "showExportError",
            "abortExport",
        ):
            with self.subTest(function_name=function_name):
                self.assertNotIn(".focus(", function_body(self.js, function_name))

    def test_export_responsive_action_styles_exist(self) -> None:
        mobile_block = self.css.split("@media (max-width: 640px)", 1)[1]
        self.assertIn(".plan-actions", mobile_block)
        self.assertIn(".plan-actions .button", mobile_block)
        self.assertIn("flex: 1 1 auto", mobile_block)
        self.assertIn("min-height: 44px", self.css)
        self.assertIn(".plan-actions .button:focus-visible", self.css)
        self.assertIn(".export-error-actions", self.css)
        self.assertIn("flex-wrap: wrap", self.css)

    def test_export_stays_same_origin_and_sends_no_telemetry(self) -> None:
        self.assertIn('const EXPORT_URL = "/api/v1/plans/pdf";', self.js)
        self.assertIn("window.fetch(EXPORT_URL", self.js)
        self.assertNotRegex(self.js, r"window\.fetch\(\s*['\"]https?://")
        for token in (
            "sendBeacon",
            "XMLHttpRequest",
            "gtag",
            "analytics",
            "telemetry",
            "google",
        ):
            with self.subTest(token=token):
                self.assertNotIn(token, self.js.lower())
        self.assertNotIn("fonts.googleapis.com", self.css)
        self.assertNotIn("@import", self.css)
        self.assertNotIn("https://", self.html)
        self.assertNotIn("http://", self.html)

    def test_export_does_not_render_server_error_details(self) -> None:
        handle_export = function_body(self.js, "handleExport")
        self.assertIn("showExportError();", handle_export)
        self.assertNotIn("showExportError(data", handle_export)
        self.assertNotIn("showExportError(server", handle_export)
        self.assertIn("throw new Error(\"export_failed\")", handle_export)
        self.assertNotIn("error.message", handle_export)

    def test_export_csp_allows_only_self_connections(self) -> None:
        response = build_client().get("/")
        self.assertEqual(response.status_code, 200, response.text)
        csp = response.headers["content-security-policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)

    def test_print_styles_hide_chrome_and_keep_content_readable(self) -> None:
        self.assertIn("@media print", self.css)
        print_block = self.css.split("@media print", 1)[1]
        self.assertIn("@page", print_block)
        self.assertIn("size: A4", print_block)
        self.assertIn("margin: 16mm", print_block)
        for selector in (
            ".site-header",
            ".hero",
            "#trip-form",
            "#preparation-view",
            "#error-view",
            ".site-footer",
            ".plan-actions",
            "#export-status",
            "#export-error",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, print_block)
        self.assertIn("display: none", print_block)
        self.assertIn("background: #ffffff", print_block)
        self.assertIn("color: #000000", print_block)
        self.assertIn("break-after: avoid", print_block)
        self.assertIn("table-header-group", print_block)
        self.assertIn("break-inside: avoid", print_block)


if __name__ == "__main__":
    unittest.main()
