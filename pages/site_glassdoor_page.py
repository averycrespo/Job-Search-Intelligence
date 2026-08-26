from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from core.base_page import BasePage
import random

class SiteGlassDoorPage(BasePage):

        # SIGN_IN = (By.CSS_SELECTOR, "button[aria-label='sign in'] span")
        SIGN_IN = (By.CSS_SELECTOR, "a[data-test='sign-in-link']")
        JOB_TITLE_INPUT = (By.ID, "searchBar-jobTitle")
        LOCATION_INPUT = (By.ID, "searchBar-location")

        # get_job_cards
        JOB_CARD = (By.CSS_SELECTOR, "li[data-test='job-card']")
        JOB_TITLE = (By.CSS_SELECTOR, "a[data-test='job-title']")
        COMPANY = (By.CSS_SELECTOR, "div[data-test='job-info'] span[data-test='employer-name']")
        LOCATION = (By.CSS_SELECTOR, "div[data-test='job-info'] span[data-test='location']")

        # open_job
        JOB_DESCRIPTION = (By.CSS_SELECTOR, "div[data-test='job-description']")
        
        # scrape_job_details
        JOB_TITLE = (By.CSS_SELECTOR, "h1[data-test='job-title']")
        COMPANY_NAME = (By.CSS_SELECTOR, "div[data-test='employer-name']")
        LOCATION = (By.CSS_SELECTOR, "div[data-test='location']")
        RATING = (By.CSS_SELECTOR, "span[data-test='rating']")
        SALARY = (By.CSS_SELECTOR, "div[data-test='salary']")
        BENEFITS = (By.CSS_SELECTOR, "div[data-test='benefits']")
        DESCRIPTION = (By.CSS_SELECTOR, "div[data-test='job-description']")

        def enter_username(self, username):
            field = self.wait(self.USERNAME_INPUT)
            field.clear()
            field.send_keys(username)

        def enter_password(self, password):
            field = self.wait(self.PASSWORD_INPUT)
            field.clear()
            field.send_keys(password)

        def submit(self):
            self.safe_click(self.SUBMIT_BUTTON)

        # Signin Glassdoor (WORK IN PROGRESS)
        def click_sign_in(self):
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(self.SIGN_IN)
            )

            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)

            WebDriverWait(self.driver, 10).until(
                EC.visibility_of(element)
            )

            self.driver.execute_script("""
                const el = arguments[0];
                el.dispatchEvent(new MouseEvent('click', {
                    view: window,
                    bubbles: true,
                    cancelable: true
                }));
            """, element)
        
        def enter_job_title(self, text):
            field = self.wait(self.JOB_TITLE_INPUT)
            field.clear()
            field.send_keys(text)

        def enter_location(self, text):
            field = self.wait(self.LOCATION_INPUT)
            field.clear()
            field.send_keys(text + Keys.ENTER)

        def get_job_cards(self):
            cards = self.wait_all(self.JOB_CARD)
            results = []

            for card in cards:
                try:
                    title_el = card.find_element(*self.JOB_TITLE)
                    company_el = card.find_element(*self.COMPANY)
                    location_el = card.find_element(*self.LOCATION)

                    job_url = title_el.get_attribute("href")
                    job_title = title_el.text.strip()
                    company = company_el.text.strip()
                    location = location_el.text.strip()

                    results.append({
                        "title": job_title,
                        "company": company,
                        "location": location,
                        "url": job_url,
                        "id": job_url.split("/")[-1]
                    })

                except Exception:
                    continue

            return results

        def open_job(self, job_url):
            self.driver.get(job_url)
            self.wait(self.JOB_DESCRIPTION)

        def scrape_job_details(self):
            details = {}

            # Title
            try:
                details["title"] = self.driver.find_element(*self.JOB_TITLE).text.strip()
            except:
                details["title"] = None

            # Company
            try:
                details["company"] = self.driver.find_element(*self.COMPANY_NAME).text.strip()
            except:
                details["company"] = None

            # Location
            try:
                details["location"] = self.driver.find_element(*self.LOCATION).text.strip()
            except:
                details["location"] = None

            # Rating
            try:
                details["rating"] = self.driver.find_element(*self.RATING).text.strip()
            except:
                details["rating"] = None

            # Salary
            try:
                details["salary"] = self.driver.find_element(*self.SALARY).text.strip()
            except:
                details["salary"] = None

            # Benefits
            try:
                details["benefits"] = self.driver.find_element(*self.BENEFITS).text.strip()
            except:
                details["benefits"] = None

            # Description
            try:
                desc_el = self.driver.find_element(*self.DESCRIPTION)
                details["description"] = desc_el.text.strip()
            except:
                details["description"] = None

            return details
        