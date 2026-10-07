"""
DriverFactory — builds an Appium 2.x Remote WebDriver from config/<platform>.yaml.

Used by the root conftest.py `driver` fixture:

    _driver = DriverFactory.create(platform)   # "ios" | "android"
    yield _driver
    _driver.quit()

The YAML schema it expects:

    appium_server_url: "http://127.0.0.1:4723"
    capabilities:
      platformName: iOS | Android
      automationName: XCUITest | UiAutomator2
      ...
    timeouts:
      implicit_wait: 10        # optional
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


class DriverFactory:
    """Create a fresh Appium driver for the given platform."""

    @staticmethod
    def create(platform: str, config_path: str | Path | None = None):
        platform = platform.lower()
        if platform not in ("ios", "android"):
            raise ValueError(
                f"Unsupported platform '{platform}'. Expected 'ios' or 'android'."
            )

        path = Path(config_path) if config_path else CONFIG_DIR / f"{platform}.yaml"
        server_url, caps, timeouts = _load_config(path)

        options = _build_options(platform, caps)
        driver = webdriver.Remote(server_url, options=options)

        implicit_wait = timeouts.get("implicit_wait")
        if implicit_wait is not None:
            driver.implicitly_wait(implicit_wait)

        return driver


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_config(path: Path) -> tuple[str, dict[str, Any], dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text()) or {}
    server_url = data.get("appium_server_url", "http://127.0.0.1:4723")
    caps = data.get("capabilities") or {}
    if not caps:
        raise ValueError(f"No 'capabilities' section in {path}")
    timeouts = data.get("timeouts") or {}
    return server_url, caps, timeouts


def _build_options(platform: str, caps: dict[str, Any]):
    options = UiAutomator2Options() if platform == "android" else XCUITestOptions()
    for key, value in caps.items():
        options.set_capability(key, value)
    return options
