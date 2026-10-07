"""
Intentionally empty.

The real test suites live under features/ and steps/. This file used to carry
example failures demonstrating the triage categories, but it referenced a
feature file at ai_triage/features/login.feature that no longer exists and
caused pytest collection to crash.

If you want the examples back, move them to a tests/ directory and import
them explicitly — ai_triage/ is now configured as a library in pytest.ini.
"""
