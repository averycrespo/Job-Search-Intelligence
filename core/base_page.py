# core/base_page.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException
)



class BasePage:

    HUMAN_CHECK = (By.CSS_SELECTOR, "div[data-test='human-verification']")
    def wait_for_human_verification(self):
        try:
            overlay = WebDriverWait(self.driver, 3).until(
                EC.visibility_of_element_located(self.HUMAN_CHECK)
            )
            print(" waiting solve")

            while True:
                try:
                    self.driver.find_element(*self.HUMAN_CHECK)
                    time.sleep(1)
                except:
                    break
            print(" verification cleared — resuming")

        except:
            pass

    def __init__(self, driver):
        self.driver = driver

    # Wait for element ----------
    def wait(self, locator, timeout=10):
        try:
            return WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
        except TimeoutException:
            raise Exception(f"Element not found: {locator}")

    # Safe click ----------
    def safe_click(self, locator, timeout=10):
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(locator)
            )
            element.click()
        except (TimeoutException, ElementClickInterceptedException, StaleElementReferenceException):
            raise Exception(f"Could not click element: {locator}")

    # Safe send keys ----------
    def safe_send_keys(self, locator, text, timeout=10):
        try:
            element = self.wait(locator, timeout)
            element.clear()
            element.send_keys(text)
        except Exception:
            raise Exception(f"Could not send keys to: {locator}")

    # Visibility check ----------
    def is_visible(self, locator, timeout=5):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(locator)
            )
            return True
        except TimeoutException:
            return False

    # Navigation ----------
    def safe_get(self, url):
        self.driver.get(url)
        return self._check_blank_page()

    # Blank page detection ----------
    def _check_blank_page(self):
        source = self.driver.page_source.lower()
        if "error" in source or "not available" in source or len(source) < 50:
            return False
        return True

    # Wait Wall ----------
    def wait_all(self, locator, timeout=20):
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_all_elements_located(locator)
        )
    
    