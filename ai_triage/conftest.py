"""
AI Failure Triage Plugin — conftest.py
Hooks into pytest to capture failures and send them to Claude for analysis.
"""

import pytest
import os
import json
from ai_triage.triage_agent import TriageAgent

# Initialize the agent once per session
triage_agent = TriageAgent()
_triage_results = []


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "ai_triage: mark test for AI failure triage"
    )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Intercept test results and trigger triage on failures."""
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        # Gather context for the agent
        failure_context = {
            "test_name": item.nodeid,
            "test_file": str(item.fspath),
            "test_function": item.name,
            "longrepr": str(report.longrepr),
            "markers": [m.name for m in item.iter_markers()],
            "feature_file": _get_feature_file(item),
            "scenario": _get_scenario(item),
        }

        print(f"\n[AI Triage] Analyzing failure: {item.name}...")
        triage_result = triage_agent.analyze(failure_context)
        _triage_results.append(triage_result)

        # Print inline summary during test run
        print(f"\n{'='*60}")
        print(f"[AI Triage] {triage_result['category'].upper()}")
        print(f"Root Cause : {triage_result['root_cause']}")
        print(f"Confidence : {triage_result['confidence']}")
        print(f"Action     : {triage_result['recommended_action']}")
        print(f"{'='*60}\n")

        # Attach triage to the report for use in the HTML report
        report.ai_triage = triage_result


def pytest_sessionfinish(session, exitstatus):
    """Write triage summary JSON after all tests complete."""
    if _triage_results:
        output_path = "triage_report.json"
        with open(output_path, "w") as f:
            json.dump(_triage_results, f, indent=2)
        print(f"\n[AI Triage] Report saved to {output_path}")
        _print_summary(_triage_results)


def _get_feature_file(item):
    """Extract Behave feature file path if available."""
    if hasattr(item, "callspec"):
        return item.callspec.params.get("feature", None)
    return None


def _get_scenario(item):
    """Extract scenario name from BDD markers if available."""
    scenario_marker = item.get_closest_marker("scenario")
    if scenario_marker:
        return scenario_marker.args[0] if scenario_marker.args else None
    return None


def _print_summary(results):
    from collections import Counter
    categories = Counter(r["category"] for r in results)
    print("\n[AI Triage Summary]")
    print(f"  Total failures triaged: {len(results)}")
    for category, count in categories.most_common():
        print(f"  {category:<25} {count}")
