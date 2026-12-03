import csv
import os
import sys
django.setup()
from core.skill_pipeline import populate_job_skills
from dashboard.models import Job

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

sys.path.insert(0, BASE_DIR)

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "jobintel.settings"
)

import django, json
django.setup()

from dashboard.models import Job

def import_jobs():
    with open(
        "data/jobs.json",
        "r",
        encoding="utf-8"
    ) as f:
        jobs = json.load(f)

    for job in jobs:
        Job.objects.get_or_create(
            url=job["url"],
            defaults={
                "title": job["title"],
                "company": job["company"],
                "location": job["location"],
                "source": job.get("source", "Manual"),
                "description": job["description"]
            }
        )

    print(f"Imported {len(jobs)} jobs")


if __name__ == "__main__":
    import_jobs()
    populate_job_skills()