"""
Login step definitions — platform-agnostic via PageFactory.
The driver and platform are injected via pytest fixtures in conftest.py.
"""

import pytest
from pytest_bdd import given, when, then, parsers
from pages.page_factory import PageFactory


@given("the app is launched")
def app_launched(driver):
    """Driver is already created by the conftest fixture — nothing to do here."""
    pass


@when(parsers.parse('the user logs in with username "{username}" and password "{password}"'))
def user_logs_in(driver, username, password):
    login_page = PageFactory.get(driver, "login")
    login_page.login(username, password)


@when("the user taps the login button without entering credentials")
def tap_login_without_credentials(driver):
    login_page = PageFactory.get(driver, "login")
    login_page.tap_login()


@then("the products page is displayed")
def products_page_displayed(driver):
    products_page = PageFactory.get(driver, "products")
    assert products_page.is_loaded(), "Products page did not load after login"


@then("an error message is displayed")
def error_message_displayed(driver):
    login_page = PageFactory.get(driver, "login")
    assert login_page.is_error_displayed(), "Expected error message but none was visible"


@then(parsers.parse('the error message contains "{expected_text}"'))
def error_message_contains(driver, expected_text):
    login_page = PageFactory.get(driver, "login")
    actual_message = login_page.get_error_message()
    assert expected_text in actual_message, (
        f"Error message mismatch.\n"
        f"Expected to contain: '{expected_text}'\n"
        f"Actual: '{actual_message}'"
    )
