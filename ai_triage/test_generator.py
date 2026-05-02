"""
TestGenerator — Generates Page Objects, Gherkin features, and step definitions
from a mobile app screenshot + Appium page source XML, using the Claude API.

Companion to TriageAgent (which analyzes failures). Where TriageAgent closes
the loop AFTER a test runs, TestGenerator opens the loop BEFORE one exists:
given visual + structural evidence of a screen, it produces test artifacts
that match this project's existing conventions.

Typical usage:

    from appium import webdriver
    from ai_triage.test_generator import TestGenerator

    driver = webdriver.Remote(...)
    driver.find_element(...).click()  # navigate to the screen you want covered

    gen = TestGenerator()
    result = gen.generate(
        screen_name="checkout",
        platform="ios",
        screenshot_png=driver.get_screenshot_as_png(),
        page_source_xml=driver.page_source,
        notes="Focus on shipping address validation and payment selection.",
    )
    gen.write_to_disk(result, screen_name="checkout", output_root="./")
"""

import os
import re
import json
import base64
from pathlib import Path
from datetime import datetime

import anthropic


# ── Style anchors embedded in the prompt ──────────────────────────────────────
# These are short excerpts (not full files) that show the model the project's
# conventions for locator tuples, method naming, and Gherkin phrasing.
# Keeping them inline avoids a filesystem dependency at runtime.

BASE_PAGE_EXCERPT = '''\
class BasePage:
    DEFAULT_TIMEOUT = 20

    def __init__(self, driver):
        self.driver = driver

    def wait_for_element(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT): ...
    def tap(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT): ...
    def type_text(self, locator: tuple, text: str, clear_first: bool = True): ...
    def get_text(self, locator: tuple) -> str: ...
    def is_displayed(self, locator: tuple, timeout: int = 5) -> bool: ...
'''

LOGIN_PAGE_EXCERPT = '''\
from appium.webdriver.common.appiumby import AppiumBy
from pages.base_page import BasePage


class LoginPage(BasePage):
    USERNAME_FIELD = (AppiumBy.ACCESSIBILITY_ID, "test-Username")
    PASSWORD_FIELD = (AppiumBy.ACCESSIBILITY_ID, "test-Password")
    LOGIN_BUTTON   = (AppiumBy.ACCESSIBILITY_ID, "test-LOGIN")

    def enter_username(self, username: str):
        self.type_text(self.USERNAME_FIELD, username)

    def login(self, username: str, password: str):
        self.enter_username(username)
        self.enter_password(password)
        self.tap_login()
'''

LOGIN_FEATURE_EXCERPT = '''\
Feature: User login

  Background:
    Given the app is launched

  Scenario: Successful login with valid credentials
    When the user logs in with username "standard_user" and password "secret_sauce"
    Then the products page is displayed
'''

# ── System prompt ─────────────────────────────────────────────────────────────

GENERATOR_SYSTEM_PROMPT = """You are a senior mobile QA automation engineer.
You generate test artifacts for a pytest + pytest-bdd + Appium 2.x framework that
uses the Page Object Model and supports both iOS (XCUITest) and Android (UiAutomator2).

You will be given:
  1. A screenshot of a single screen of the app under test
  2. The Appium page source XML for that screen
  3. The platform (ios or android)
  4. A short screen name (snake_case)
  5. Style anchors: excerpts of the project's BasePage, an example LoginPage, and an example feature file

You must produce three artifacts that match the project's conventions:

A. PAGE OBJECT CLASS
   - File path: pages/<platform>/<screen_name>_page.py
   - Inherits from BasePage (import: from pages.base_page import BasePage)
   - Class name: PascalCase of <screen_name> + "Page" (e.g. checkout -> CheckoutPage)
   - Locators are uppercase tuple constants like (AppiumBy.ACCESSIBILITY_ID, "...")
   - Prefer accessibility-id selectors when present in the page source; fall back to
     iOS predicates (-ios predicate string) or Android UiSelector (-android uiautomator)
     ONLY when accessibility-id is unavailable. Avoid brittle XPath unless nothing else works.
   - Action methods use snake_case verbs (tap_*, enter_*, get_*, is_*_displayed)

B. GHERKIN FEATURE FILE
   - File path: features/<screen_name>.feature
   - Use the existing phrasing style (Given/When/Then in past or present tense)
   - Include a Background step "Given the app is launched" and at least one happy-path
     and one negative-path Scenario

C. STEP DEFINITIONS
   - File path: steps/<screen_name>_steps.py
   - Use pytest-bdd decorators: @given, @when, @then with parsers.parse for arguments
   - Steps wire to page object methods (do not duplicate locator logic in steps)

Respond ONLY with a single valid JSON object — no markdown fences, no preamble, no commentary.
The JSON must have exactly these top-level keys:

{
  "page_object_code":     "<full Python file content for the page object>",
  "feature_file_content": "<full .feature file content>",
  "step_defs_code":       "<full Python file content for the step definitions>",
  "selector_warnings":    ["<short note for each locator you chose that may be brittle>"],
  "elements_identified":  ["<short label for each interactable element you found>"]
}

If the screenshot or page source is too sparse to produce confident output, still return
the JSON with whatever can be generated and list concerns in selector_warnings.
"""


class TestGenerator:
    """Generates page objects, features, and step defs for a single screen."""

    DEFAULT_MODEL = "claude-sonnet-4-6"

    def __init__(self, model: str | None = None):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model or self.DEFAULT_MODEL

    # ── Public API ────────────────────────────────────────────────────────────

    def generate(
        self,
        screen_name: str,
        platform: str,
        screenshot_png: bytes,
        page_source_xml: str,
        notes: str | None = None,
        max_tokens: int = 4096,
    ) -> dict:
        """
        Generate page object + feature + step defs for one screen.

        Args:
            screen_name: snake_case screen identifier (e.g. "checkout")
            platform: "ios" or "android"
            screenshot_png: raw PNG bytes (e.g. driver.get_screenshot_as_png())
            page_source_xml: Appium driver.page_source string
            notes: optional free-text guidance (user stories, focus areas, edge cases)
            max_tokens: response budget; raise if generated artifacts are truncated

        Returns:
            dict with the four generator fields plus metadata (timestamp, model, etc.)
        """
        platform = platform.lower()
        if platform not in ("ios", "android"):
            raise ValueError(f"platform must be 'ios' or 'android', got: {platform!r}")

        if not self._is_valid_screen_name(screen_name):
            raise ValueError(
                f"screen_name must be snake_case ([a-z][a-z0-9_]*), got: {screen_name!r}"
            )

        screenshot_b64 = base64.standard_b64encode(screenshot_png).decode("ascii")

        user_blocks = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": screenshot_b64,
                },
            },
            {
                "type": "text",
                "text": self._build_text_prompt(
                    screen_name=screen_name,
                    platform=platform,
                    page_source_xml=page_source_xml,
                    notes=notes,
                ),
            },
        ]

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=GENERATOR_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_blocks}],
            )
            raw = message.content[0].text.strip()
            result = self._safe_json_loads(raw)
            stop_reason = message.stop_reason
        except anthropic.APIError as e:
            return self._error_result(
                screen_name, platform,
                error=f"Anthropic API error: {e}",
            )

        if "error" in result:
            return self._error_result(
                screen_name, platform,
                error=result["error"],
                raw=result.get("raw"),
            )

        # Surface a warning if the response was truncated by max_tokens
        warnings = list(result.get("selector_warnings") or [])
        if stop_reason == "max_tokens":
            warnings.append(
                f"Response was truncated at max_tokens={max_tokens}; "
                "increase max_tokens and regenerate."
            )

        return {
            "screen_name": screen_name,
            "platform": platform,
            "page_object_code":     result.get("page_object_code", ""),
            "feature_file_content": result.get("feature_file_content", ""),
            "step_defs_code":       result.get("step_defs_code", ""),
            "selector_warnings":    warnings,
            "elements_identified":  result.get("elements_identified") or [],
            "model":                self.model,
            "stop_reason":          stop_reason,
            "timestamp":            datetime.utcnow().isoformat(),
        }

    def write_to_disk(
        self,
        result: dict,
        output_root: str | os.PathLike = ".",
        overwrite: bool = False,
    ) -> dict:
        """
        Write the three generated artifacts into the project tree.

        Layout:
            <output_root>/pages/<platform>/<screen_name>_page.py
            <output_root>/features/<screen_name>.feature
            <output_root>/steps/<screen_name>_steps.py

        Returns dict mapping artifact name -> written path (or None if empty).
        """
        screen = result["screen_name"]
        platform = result["platform"]
        root = Path(output_root)

        targets = {
            "page_object": root / "pages" / platform / f"{screen}_page.py",
            "feature":     root / "features" / f"{screen}.feature",
            "step_defs":   root / "steps" / f"{screen}_steps.py",
        }
        contents = {
            "page_object": result.get("page_object_code") or "",
            "feature":     result.get("feature_file_content") or "",
            "step_defs":   result.get("step_defs_code") or "",
        }

        written = {}
        for name, path in targets.items():
            body = contents[name]
            if not body.strip():
                written[name] = None
                continue
            if path.exists() and not overwrite:
                raise FileExistsError(
                    f"{path} already exists. Pass overwrite=True to replace it."
                )
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
            written[name] = str(path)

        return written

    # ── Internals ─────────────────────────────────────────────────────────────

    @staticmethod
    def _is_valid_screen_name(name: str) -> bool:
        return bool(re.fullmatch(r"[a-z][a-z0-9_]*", name or ""))

    def _build_text_prompt(
        self,
        screen_name: str,
        platform: str,
        page_source_xml: str,
        notes: str | None,
    ) -> str:
        # Page source can be huge on complex screens; cap it so we don't blow the
        # context window. 60k chars is a generous cap that still leaves room for
        # the system prompt, style anchors, and a 4k-token response.
        MAX_XML = 60_000
        truncated = ""
        if len(page_source_xml) > MAX_XML:
            page_source_xml = page_source_xml[:MAX_XML]
            truncated = f"\n[NOTE: page source truncated to first {MAX_XML} chars]"

        sections = [
            f"Screen name : {screen_name}",
            f"Platform    : {platform}",
            "",
            "── Style anchor: BasePage (excerpt) ──",
            BASE_PAGE_EXCERPT,
            "── Style anchor: example LoginPage (iOS) ──",
            LOGIN_PAGE_EXCERPT,
            "── Style anchor: example feature file ──",
            LOGIN_FEATURE_EXCERPT,
            "── Appium page source XML ──",
            page_source_xml + truncated,
        ]
        if notes:
            sections += ["── Additional notes from QA engineer ──", notes]

        sections.append(
            "\nGenerate the three artifacts as specified in the system prompt. "
            "Respond with ONE JSON object only."
        )
        return "\n".join(sections)

    @staticmethod
    def _safe_json_loads(raw: str) -> dict:
        """Tolerate occasional markdown fencing around the JSON payload."""
        text = raw.strip()
        if text.startswith("```"):
            # strip ```json ... ``` or ``` ... ```
            text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
            text = re.sub(r"\n?```\s*$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            return {"error": f"Could not parse JSON from model response: {e}", "raw": raw}

    @staticmethod
    def _error_result(screen_name: str, platform: str, error: str, raw: str | None = None) -> dict:
        return {
            "screen_name": screen_name,
            "platform": platform,
            "page_object_code": "",
            "feature_file_content": "",
            "step_defs_code": "",
            "selector_warnings": [error],
            "elements_identified": [],
            "model": None,
            "stop_reason": None,
            "timestamp": datetime.utcnow().isoformat(),
            "error": error,
            "raw_response": raw,
        }
