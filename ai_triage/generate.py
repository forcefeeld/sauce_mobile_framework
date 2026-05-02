"""
ai_triage.generate — CLI to generate Page Object + Feature + Step defs for a
single screen of the app under test.

Workflow:
    1. You launch the app and manually navigate to the screen you want covered.
    2. You run this CLI in another terminal, pointing it at the running Appium
       session (it reuses the same session if --reuse-session is set, otherwise
       it creates a fresh one — but you'd need to navigate again in the fresh one).
    3. The CLI captures screenshot + page_source, sends them to Claude via
       TestGenerator, and writes pages/<platform>/<screen>_page.py,
       features/<screen>.feature, and steps/<screen>_steps.py.

Examples:

    # Default: read config/ios.yaml, create a new session, generate for "checkout"
    python -m ai_triage.generate --screen checkout --platform ios

    # Don't write files — just print the JSON the model returned
    python -m ai_triage.generate --screen cart --platform android --dry-run

    # Provide guidance to the model
    python -m ai_triage.generate \\
        --screen product_details --platform ios \\
        --notes "Focus on the Add-to-Cart button and image carousel."
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions

from ai_triage.test_generator import TestGenerator


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = PROJECT_ROOT / "ai_triage" / "runs"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="python -m ai_triage.generate",
        description="Generate Page Object + Feature + Step defs for one app screen.",
    )
    p.add_argument(
        "--screen", required=True,
        help="snake_case name of the screen, e.g. checkout, product_details",
    )
    p.add_argument(
        "--platform", required=True, choices=["ios", "android"],
        help="Target platform — selects config/<platform>.yaml by default",
    )
    p.add_argument(
        "--config", default=None,
        help="Path to platform YAML (defaults to config/<platform>.yaml)",
    )
    p.add_argument(
        "--server-url", default=None,
        help="Override appium_server_url from the YAML",
    )
    p.add_argument(
        "--notes", default=None,
        help="Free-text guidance passed to the model (focus areas, edge cases)",
    )
    p.add_argument(
        "--model", default=None,
        help="Override the default Claude model (e.g. claude-opus-4-6)",
    )
    p.add_argument(
        "--max-tokens", type=int, default=4096,
        help="Max tokens for the model response (default: 4096)",
    )
    p.add_argument(
        "--output-root", default=str(PROJECT_ROOT),
        help="Where to write generated artifacts (default: project root)",
    )
    p.add_argument(
        "--overwrite", action="store_true",
        help="Overwrite existing page/feature/step files if they exist",
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Capture + generate, but do not write any files",
    )
    return p.parse_args(argv)


def load_capabilities(config_path: Path) -> tuple[str, dict]:
    """Read the project's YAML and return (server_url, capabilities)."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    data = yaml.safe_load(config_path.read_text())
    server_url = data.get("appium_server_url", "http://127.0.0.1:4723")
    caps = data.get("capabilities") or {}
    if not caps:
        raise ValueError(f"No 'capabilities' section in {config_path}")
    return server_url, caps


def build_options(platform: str, caps: dict):
    """Convert a plain caps dict into the typed Appium 2.x Options object."""
    options = UiAutomator2Options() if platform == "android" else XCUITestOptions()
    for key, value in caps.items():
        options.set_capability(key, value)
    return options


def open_appium_session(server_url: str, options) -> webdriver.Remote:
    print(f"[generate] Connecting to Appium at {server_url} ...", file=sys.stderr)
    driver = webdriver.Remote(server_url, options=options)
    print(f"[generate] Connected. Session: {driver.session_id}", file=sys.stderr)
    return driver


def save_run_artifact(payload: dict, screen: str, platform: str) -> Path:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    path = RUNS_DIR / f"{stamp}_{platform}_{screen}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    config_path = (
        Path(args.config) if args.config
        else PROJECT_ROOT / "config" / f"{args.platform}.yaml"
    )
    server_url, caps = load_capabilities(config_path)
    if args.server_url:
        server_url = args.server_url
    options = build_options(args.platform, caps)

    driver = open_appium_session(server_url, options)
    try:
        print("[generate] Capturing screenshot + page source ...", file=sys.stderr)
        screenshot_png = driver.get_screenshot_as_png()
        page_source_xml = driver.page_source
    finally:
        # We want the session torn down even if capture fails so the user
        # doesn't end up with an orphan Appium session hogging the device.
        driver.quit()
        print("[generate] Appium session closed.", file=sys.stderr)

    print(
        f"[generate] Calling Claude (screen={args.screen}, platform={args.platform}) ...",
        file=sys.stderr,
    )
    gen = TestGenerator(model=args.model)
    result = gen.generate(
        screen_name=args.screen,
        platform=args.platform,
        screenshot_png=screenshot_png,
        page_source_xml=page_source_xml,
        notes=args.notes,
        max_tokens=args.max_tokens,
    )

    # Always persist a JSON audit record — useful when the model errors out
    # or when comparing successive runs against the same screen.
    audit_path = save_run_artifact(result, args.screen, args.platform)
    print(f"[generate] Audit record: {audit_path}", file=sys.stderr)

    if result.get("error"):
        print(f"[generate] ERROR: {result['error']}", file=sys.stderr)
        return 2

    if result["selector_warnings"]:
        print("[generate] Selector warnings from the model:", file=sys.stderr)
        for w in result["selector_warnings"]:
            print(f"  - {w}", file=sys.stderr)

    if args.dry_run:
        print("[generate] --dry-run: not writing files. JSON result:", file=sys.stderr)
        print(json.dumps(
            {k: v for k, v in result.items()
             if k in ("screen_name", "platform", "elements_identified",
                      "selector_warnings", "model", "stop_reason")},
            indent=2,
        ))
        # Print artifact bodies separately so they're easy to eyeball
        for label, key in (
            ("PAGE OBJECT", "page_object_code"),
            ("FEATURE",     "feature_file_content"),
            ("STEP DEFS",   "step_defs_code"),
        ):
            print(f"\n----- {label} -----")
            print(result[key])
        return 0

    written = gen.write_to_disk(
        result, output_root=args.output_root, overwrite=args.overwrite
    )
    print("[generate] Wrote:", file=sys.stderr)
    for name, path in written.items():
        print(f"  {name:12s} -> {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
