"""
BasePage — shared helpers used by all iOS and Android page objects.
Wraps Appium WebDriver with explicit waits and platform-aware utilities.
"""

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class BasePage:

    DEFAULT_TIMEOUT = 20

    def __init__(self, driver):
        self.driver = driver

    # ── Core waits ────────────────────────────────────────────────────────────

    def wait_for_element(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT):
        """Wait for element to be visible and return it."""
        try:
            return WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(locator)
            )
        except TimeoutException:
            raise TimeoutException(
                f"Element not visible after {timeout}s: {locator}"
            )

    def wait_for_element_clickable(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT):
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )

    def wait_for_element_to_disappear(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT):
        return WebDriverWait(self.driver, timeout).until(
            EC.invisibility_of_element_located(locator)
        )

    # ── Actions ───────────────────────────────────────────────────────────────

    def tap(self, locator: tuple, timeout: int = DEFAULT_TIMEOUT):
        element = self.wait_for_element_clickable(locator, timeout)
        element.click()

    def type_text(self, locator: tuple, text: str, clear_first: bool = True):
        element = self.wait_for_element(locator)
        if clear_first:
            element.clear()
        element.send_keys(text)

    def get_text(self, locator: tuple) -> str:
        return self.wait_for_element(locator).text

    def is_displayed(self, locator: tuple, timeout: int = 5) -> bool:
        try:
            self.wait_for_element(locator, timeout)
            return True
        except (TimeoutException, NoSuchElementException):
            return False

    # ── Scroll helpers ────────────────────────────────────────────────────────

    def scroll_down(self):
        """Scroll down using W3C Actions."""
        size = self.driver.get_window_size()
        start_x = size["width"] // 2
        start_y = int(size["height"] * 0.7)
        end_y = int(size["height"] * 0.3)
        self.driver.swipe(start_x, start_y, start_x, end_y, 800)

    def scroll_to_element(self, locator: tuple, max_scrolls: int = 5):
        """Scroll until element is visible."""
        for _ in range(max_scrolls):
            if self.is_displayed(locator, timeout=2):
                return self.wait_for_element(locator)
            self.scroll_down()
        raise NoSuchElementException(
            f"Element not found after {max_scrolls} scrolls: {locator}"
        )

    # ── Platform utility ──────────────────────────────────────────────────────

    @property
    def platform(self) -> str:
        return self.driver.capabilities.get("platformName", "").lower()

    @property
    def is_ios(self) -> bool:
        return self.platform == "ios"

    @property
    def is_android(self) -> bool:
        return self.platform == "android"
