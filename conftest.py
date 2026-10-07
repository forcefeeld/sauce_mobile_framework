"""
conftest.py — root pytest configuration.

Responsibilities:
  1. Register --platform CLI flag (ios / android)
  2. Create and tear down the Appium driver per test
  3. Capture screenshots on failure
  4. Fire AI triage agent on every failure
"""

import os
import json
import pytest
from datetime import datetime
from utils.driver_factory import DriverFactory
from ai_triage.triage_agent import TriageAgent

# ── CLI option ────────────────────────────────────────────────────────────────

def pytest_addoption(parser):
    parser.addoption(
        "--platform",
        action="store",
        default="ios",
        choices=["ios", "android"],
        help="Target mobile platform: 'ios' or 'android' (default: ios)",
    )


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def platform(request) -> str:
    return request.config.getoption("--platform")


@pytest.fixture(scope="function")
def driver(platform):
    """Create a fresh Appium driver for each test, quit on teardown."""
    _driver = DriverFactory.create(platform)
    yield _driver
    _driver.quit()


# ── AI Triage ─────────────────────────────────────────────────────────────────

_triage_agent = None
_triage_results = []


def _get_triage_agent():
    global _triage_agent
    if _triage_agent is None and os.environ.get("ANTHROPIC_API_KEY"):
        _triage_agent = TriageAgent()
    return _triage_agent


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        # Screenshot on failure
        _take_screenshot(item)

        # AI triage
        agent = _get_triage_agent()
        if agent:
            context = {
                "test_name": item.nodeid,
                "test_file": str(item.fspath),
                "test_function": item.name,
                "longrepr": str(report.longrepr),
                "markers": [m.name for m in item.iter_markers()],
                "platform": item.config.getoption("--platform", default="unknown"),
                "scenario": _get_scenario(item),
            }
            print(f"\n[AI Triage] Analyzing: {item.name} ...")
            result = agent.analyze(context)
            _triage_results.append(result)
            report.ai_triage = result
            _print_triage(result)


def pytest_sessionfinish(session, exitstatus):
    if _triage_results:
        path = "triage_report.json"
        with open(path, "w") as f:
            json.dump(_triage_results, f, indent=2)
        print(f"\n[AI Triage] Report saved → {path}")
        _print_summary(_triage_results)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _take_screenshot(item):
    """Grab screenshot from driver fixture if available."""
    driver_fixture = item.funcargs.get("driver")
    if driver_fixture:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = item.name.replace("/", "_").replace("::", "__")
        path = f"screenshots/{safe_name}_{ts}.png"
        os.makedirs("screenshots", exist_ok=True)
        try:
            driver_fixture.save_screenshot(path)
            print(f"\n[Screenshot] {path}")
        except Exception as e:
            print(f"\n[Screenshot] Failed: {e}")


def _get_scenario(item) -> str | None:
    marker = item.get_closest_marker("scenario")
    if marker and marker.args:
        return marker.args[0]
    return None


def _print_triage(result: dict):
    print(f"\n{'='*60}")
    print(f"[AI Triage] {result.get('category', 'unknown').upper()}")
    print(f"Platform   : {result.get('platform', 'unknown')}")
    print(f"Root cause : {result.get('root_cause', '-')}")
    print(f"Confidence : {result.get('confidence', '-')}")
    print(f"Action     : {result.get('recommended_action', '-')}")
    if result.get("fix_hint"):
        print(f"Fix hint   : {result['fix_hint']}")
    print(f"Rerun?     : {result.get('should_rerun', False)}")
    print(f"{'='*60}\n")


def _print_summary(results: list):
    from collections import Counter
    cats = Counter(r.get("category") or "unknown" for r in results)
    platforms = Counter(r.get("platform") or "unknown" for r in results)
    print("\n[AI Triage Summary]")
    print(f"  Total failures triaged : {len(results)}")
    print("  By category:")
    for cat, count in cats.most_common():
        print(f"    {str(cat):<25} {count}")
    print("  By platform:")
    for plat, count in platforms.most_common():
        print(f"    {str(plat):<25} {count}")
