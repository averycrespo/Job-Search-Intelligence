import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from core.skill_pipeline import populate_job_skills
from dashboard.models import Job



# Usage: py manage.py import_jobs data/jobs.json
class Command(BaseCommand):
    help = "Import job postings from a JSON file."

    def add_arguments(self, parser):
        parser.add_argument("path", type=Path, help="Path to the jobs JSON file")

    def handle(self, *args, **options):
        path = options["path"]

        try: 
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise CommandError(f"Could not read {path}: {e}") from e

        if not isinstance(rows, list):
            raise CommandError("Expected a JSON list of job postings.")

        added = 0
        updated = 0
        unchanged = 0
        skipped = 0

        required_fields = ("url", "title", "company", "location", "description")
        for row_number, row in enumerate(rows, start=1):
            if not isinstance(row, dict):
                self.stdout.write(f"Skipping row {row_number}: expected a JSON object")
                skipped += 1
                continue

            invalid_fields = []

            for field in required_fields:
                value = row.get(field)
                if not isinstance(value, str) or not value.strip():
                    invalid_fields.append(field)

            if invalid_fields:
                self.stdout.write(f"Skipping row {row_number}: missing or invalid "f"{', '.join(invalid_fields)}")
                skipped += 1
                continue

            incoming = {
                "title": row["title"],
                "company": row["company"],
                "location": row["location"],
                "source": row.get("source", "Manual"),
                "description": row["description"]
            }


            job, created = Job.objects.get_or_create(
                url=row["url"],
                defaults=incoming
            )

            if created:
                added += 1
                continue

            changed = {
                field: value
                for field, value in incoming.items()
                if getattr(job, field) != value
            }

            if not changed: 
                unchanged += 1
                continue

            for field, value in changed.items():
                setattr(job, field, value)

            job.save(update_fields=list(changed))
            updated += 1

        populate_job_skills()
        self.stdout.write(f"Added: {added}, Updated: {updated}, Unchanged: {unchanged}, Skipped: {skipped}"
)
        