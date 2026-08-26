# core/driver_factory.py

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service

def create_driver():
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    service = Service()  # uses PATH msedgedriver automatically

    driver = webdriver.Edge(service=service, options=options)

    driver.implicitly_wait(5)
    driver.set_page_load_timeout(20)

    return driver
