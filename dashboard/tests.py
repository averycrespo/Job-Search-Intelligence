import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command, CommandError
from django.test import TestCase

from dashboard.models import Job, Skill


class ImportJobTests(TestCase):
    # Valid and Invalid Job posting test case 
    def test_imports_valid_job_and_skips_rows_without_url(self):
        valid_job = {
            "url": "https://example.com/jobs/backend",
            "title": "Backend Developer",
            "company": "Example Company",
            "location": "Remote", 
            "description": "HUGE experience with Python and Docker"
        }
        invalid_job = valid_job.copy()
        
        del invalid_job["url"]

        output = StringIO()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "jobs.json"
            path.write_text(json.dumps([valid_job, invalid_job]), encoding="utf-8")
            call_command("import_jobs", str(path), stdout=output)

        self.assertEqual(Job.objects.count(), 1)
        job = Job.objects.get(url=valid_job["url"])
        self.assertEqual(
            set(job.skills.values_list("name", flat=True)),
            {"Python", "Docker"}
        )
        self.assertIn("Added: 1, Updated: 0, Unchanged: 0, Skipped: 1", output.getvalue())

    # Existing job with updated description 
    def test_updates_existing_job_and_leaves_repeat_unchanged(self):
        posting = {
            "url": "https://example.com/jobs/backend",
            "title": "Backend Developer",
            "company": "Example Company",
            "location": "Remote",
            "description": "Experience with Python and Docker",
        }

        with TemporaryDirectory() as directory:
            path = Path(directory) / "jobs.json"
            path.write_text(json.dumps([posting]), encoding="utf-8")

            added_output = StringIO()
            call_command("import_jobs", str(path), stdout=added_output)
            job = Job.objects.get(url=posting["url"])
            self.assertSetEqual(
                set(job.skills.values_list("name", flat=True)), {"Python", "Docker"}
            )

            posting["description"] = "Experience with Python"
            path.write_text(json.dumps([posting]), encoding="utf-8")

            updated_output = StringIO()
            call_command("import_jobs", str(path), stdout=updated_output)
            updated_job = Job.objects.get(url=posting["url"])
            self.assertEqual(updated_job.pk, job.pk)
            self.assertEqual(updated_job.description, posting["description"])
            self.assertSetEqual(
                set(updated_job.skills.values_list("name", flat=True)), {"Python"}
            )

            unchanged_output = StringIO()
            call_command("import_jobs", str(path), stdout=unchanged_output)

        self.assertEqual(Job.objects.count(), 1)
        self.assertIn(
            "Added: 1, Updated: 0, Unchanged: 0, Skipped: 0", added_output.getvalue()
        )
        self.assertIn(
            "Added: 0, Updated: 1, Unchanged: 0, Skipped: 0", updated_output.getvalue()
        )
        self.assertIn(
            "Added: 0, Updated: 0, Unchanged: 1, Skipped: 0", unchanged_output.getvalue()
        )


    def test_rejects_json_object_instead_of_list(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "jobs.json"
            path.write_text(
                json.dumps({"title": "Backend Developer"}),
                encoding="utf-8",
            )

            with self.assertRaisesMessage(
                CommandError, "Expected a JSON list of job postings."
            ):
                call_command("import_jobs", str(path))

        self.assertEqual(Job.objects.count(), 0)