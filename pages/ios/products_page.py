"""
iOS Products Page — XCUITest locators for the Sauce Labs My Demo App products
list (the first screen shown after a successful login).
"""

from appium.webdriver.common.appiumby import AppiumBy
from pages.base_page import BasePage


class ProductsPage(BasePage):

    # Locators — XCUITest accessibility identifiers
    PRODUCTS_TITLE   = (AppiumBy.ACCESSIBILITY_ID, "products screen")
    PRODUCT_ITEM     = (AppiumBy.ACCESSIBILITY_ID, "store item")
    PRODUCT_NAME     = (AppiumBy.ACCESSIBILITY_ID, "store item text")
    PRODUCT_PRICE    = (AppiumBy.ACCESSIBILITY_ID, "store item price")
    ADD_TO_CART_BTN  = (AppiumBy.ACCESSIBILITY_ID, "Add To Cart button")
    CART_ICON        = (AppiumBy.ACCESSIBILITY_ID, "cart badge")
    SORT_BUTTON      = (AppiumBy.ACCESSIBILITY_ID, "sort button")
    MENU_BUTTON      = (AppiumBy.ACCESSIBILITY_ID, "tab bar option menu")

    def is_loaded(self) -> bool:
        """Products list is visible — used as the post-login landing check."""
        return self.is_displayed(self.PRODUCTS_TITLE) or self.is_displayed(self.PRODUCT_ITEM)

    def product_count(self) -> int:
        return len(self.driver.find_elements(*self.PRODUCT_ITEM))

    def tap_first_product(self):
        self.tap(self.PRODUCT_ITEM)

    def add_first_product_to_cart(self):
        self.tap(self.ADD_TO_CART_BTN)

    def open_cart(self):
        self.tap(self.CART_ICON)

    def open_menu(self):
        self.tap(self.MENU_BUTTON)
