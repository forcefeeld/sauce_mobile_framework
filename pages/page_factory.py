"""
PageFactory — returns the correct platform-specific page object based on the active driver.

Usage:
    login_page = PageFactory.get(driver, "login")
    products_page = PageFactory.get(driver, "products")
"""

from pages.ios.login_page import LoginPage as iOSLoginPage
from pages.ios.products_page import ProductsPage as iOSProductsPage
from pages.android.login_page import LoginPage as AndroidLoginPage
from pages.android.products_page import ProductsPage as AndroidProductsPage


_PAGE_MAP = {
    "ios": {
        "login":    iOSLoginPage,
        "products": iOSProductsPage,
    },
    "android": {
        "login":    AndroidLoginPage,
        "products": AndroidProductsPage,
    },
}


class PageFactory:

    @staticmethod
    def get(driver, page_name: str):
        platform = driver.capabilities.get("platformName", "").lower()
        pages = _PAGE_MAP.get(platform)
        if not pages:
            raise ValueError(f"No page objects registered for platform: '{platform}'")
        page_class = pages.get(page_name.lower())
        if not page_class:
            raise ValueError(
                f"No page object named '{page_name}' for platform '{platform}'. "
                f"Available: {list(pages.keys())}"
            )
        return page_class(driver)
