"""
Example tests — these show how AI triage integrates with your existing pytest suite.
No changes needed to test code. Triage fires automatically on any failure.
"""

import pytest
import time


# ── Real bug example ─────────────────────────────────────────────────────────

def test_login_success():
    """This would normally call your page object / API layer."""
    response = {"status": 200, "redirect": "/dashboard"}
    assert response["status"] == 200
    assert response["redirect"] == "/dashboard"


def test_login_invalid_password():
    """Simulated assertion failure — AI triage will classify this."""
    error_message = ""  # Bug: error message not returned
    assert error_message == "Invalid credentials", (
        f"Expected error message but got: '{error_message}'"
    )


# ── Flaky test example ────────────────────────────────────────────────────────

def test_page_load_time():
    """Timing-sensitive — AI triage will likely flag as flaky_test."""
    start = time.time()
    time.sleep(0.05)  # Simulate fast load
    elapsed = time.time() - start
    assert elapsed < 0.01, f"Page load took {elapsed:.3f}s, expected < 0.01s"


# ── Environment issue example ─────────────────────────────────────────────────

def test_database_connection():
    """Simulated DB connection failure — AI triage will classify as environment_issue."""
    raise ConnectionRefusedError(
        "[Errno 111] Connection refused to postgres://localhost:5432/testdb"
    )


# ── Test code defect example ──────────────────────────────────────────────────

def test_user_count():
    """Poorly written test with a hardcoded assumption."""
    users = ["alice", "bob", "charlie"]
    # Wrong assertion — off-by-one, test code bug
    assert len(users) == 4, f"Expected 4 users, got {len(users)}"


# ── BDD-style test using pytest-bdd ──────────────────────────────────────────
# If you're using pytest-bdd, your steps look like this and triage fires the same way

try:
    from pytest_bdd import scenario, given, when, then

    @scenario("features/login.feature", "Successful login with valid credentials")
    def test_bdd_login():
        pass

    @given("the login page is displayed")
    def login_page():
        pass  # Replace with your page object call

    @when("the user enters valid credentials")
    def enter_credentials():
        pass  # Replace with your step implementation

    @then("the user is redirected to the dashboard")
    def check_redirect():
        result = {"redirect": "/wrong-page"}  # Simulated failure
        assert result["redirect"] == "/dashboard"

except ImportError:
    pass  # pytest-bdd not installed — native pytest tests still work
