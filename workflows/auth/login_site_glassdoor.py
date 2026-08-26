from private.private import CREDENTIALS, JOBS, LOCATIONS
from config.urls import GLASSDOOR_URL
import random
import time
from core.visited_store import load_visited, save_visited


class LoginSiteGlassDoor:
    def __init__(self, driver, page):
        self.driver = driver
        self.page = page

    def run(self):

        job = random.choice(JOBS)
        loc = random.choice(LOCATIONS)

        self.driver.get(GLASSDOOR_URL)
        self.page.enter_job_title(job)
        time.sleep(random.uniform(2, 4))
        self.page.enter_location(loc)
        self.page.wait_for_human_verification()

        visited = load_visited()
        jobs = self.page.get_job_cards()

        # ensure no same posting has been scraped before
        for job in jobs:
            job_url = job["url"]
            if job_url in visited:
                continue

            self.page.open_job(job_url)
            self.page.scrape_job_details(job)

            visited.add(job_url)
            save_visited(visited)


