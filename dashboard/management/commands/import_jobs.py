import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from core.job_ingestion import import_job_rows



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

        
        result = import_job_rows(rows)

        for message in result["skip_messages"]:
            self.stdout.write(message)

        self.stdout.write(
            f"Added: {result['added']}, Updated: {result['updated']}, "
            f"Unchanged: {result['unchanged']}, Skipped: {result['skipped']}"
        )
        