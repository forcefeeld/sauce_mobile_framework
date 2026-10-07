"""
Android Login Page — UIAutomator2 locators for the Sauce Labs My Demo App
login screen. Mirrors the iOS LoginPage interface so step definitions stay
platform-agnostic.
"""

from appium.webdriver.common.appiumby import AppiumBy
from pages.base_page import BasePage


class LoginPage(BasePage):

    # Locators — UIAutomator2 accessibility ids / resource ids
    USERNAME_FIELD = (AppiumBy.ACCESSIBILITY_ID, "Username input field")
    PASSWORD_FIELD = (AppiumBy.ACCESSIBILITY_ID, "Password input field")
    LOGIN_BUTTON   = (AppiumBy.ACCESSIBILITY_ID, "Login button")
    ERROR_MESSAGE  = (AppiumBy.ACCESSIBILITY_ID, "generic-error-message")

    def enter_username(self, username: str):
        self.type_text(self.USERNAME_FIELD, username)

    def enter_password(self, password: str):
        self.type_text(self.PASSWORD_FIELD, password)

    def tap_login(self):
        self.tap(self.LOGIN_BUTTON)

    def login(self, username: str, password: str):
        """Full login flow."""
        self.enter_username(username)
        self.enter_password(password)
        self.tap_login()

    def get_error_message(self) -> str:
        return self.get_text(self.ERROR_MESSAGE)

    def is_error_displayed(self) -> bool:
        return self.is_displayed(self.ERROR_MESSAGE)

    def is_login_button_displayed(self) -> bool:
        return self.is_displayed(self.LOGIN_BUTTON)
