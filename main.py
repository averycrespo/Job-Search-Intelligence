from core.driver_factory import create_driver
from config.urls import LINKEDIN_URL, GLASSDOOR_URL, INDEED_URL
from pages.site_glassdoor_page import SiteGlassDoorPage
from workflows.auth.login_site_glassdoor import LoginSiteGlassDoor

driver = create_driver()

LoginSiteGlassDoor(driver, SiteGlassDoorPage(driver)).run()
input("Press Enter")