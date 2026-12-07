import json
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command, CommandError
from django.test import TestCase

from dashboard.models import IngestionRun, Job, PostingObservation, Skill
from datetime import timedelta
from urllib.parse import urlencode

from django.urls import reverse
from django.utils import timezone

from django.core.files.uploadedfile import SimpleUploadedFile
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject 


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

class LatestSuccessfulRunTests(TestCase):
    def test_covar_views_use_latest_successful_run(self):
        source = "Greenhouse/CoVar"
        now = timezone.now()

        job_fields = {
            "company": "CoVar",
            "location": "Remote",
            "description": "Experience with Python",
            "source": source,
        }
        older_job = Job.objects.create(
            title="Job that left the board",
            url="https://example.com/jobs/older",
            **job_fields,
        )
        current_job = Job.objects.create(
            title="Job still on the board",
            url="https://example.com/jobs/current",
            **job_fields,
        )
        python = Skill.objects.create(name="Python")
        python.jobs.add(older_job, current_job)

        older_run = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now - timedelta(days=2),
        )
        latest_success = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now - timedelta(days=1),
        )
        IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.FAILED,
            finished_at=now,
        )

        PostingObservation.objects.bulk_create([
            PostingObservation(run=older_run, job=older_job, skill_names=["Python"]),
            PostingObservation(run=older_run, job=current_job, skill_names=["Python"]),
            PostingObservation(run=latest_success, job=current_job, skill_names=["Python"]),
        ])

        filters = {"source": source}
        run_url = reverse("import_run_detail", args=[latest_success.pk])
        skill_url = reverse("skill_detail", args=[python.pk])
        filtered_skill_url = f"{skill_url}?{urlencode(filters)}"

        dashboard = self.client.get(reverse("home"), filters)
        self.assertContains(dashboard, f'href="{run_url}"')
        self.assertContains(dashboard, f'href="{filtered_skill_url}"')
        self.assertEqual(list(dashboard.context["jobs"]), [current_job])
        self.assertEqual(dashboard.context["latest_run"], latest_success)

        detail = self.client.get(filtered_skill_url)
        self.assertContains(detail, f'href="{run_url}"')
        self.assertEqual(list(detail.context["jobs"]), [current_job])
        self.assertEqual(detail.context["latest_run"], latest_success)

        history = self.client.get(reverse("import_run_detail", args=[older_run.pk]))
        self.assertEqual(history.status_code, 200)
        self.assertCountEqual(
            [observation.job_id for observation in history.context["observations"]],
            [older_job.pk, current_job.pk],
        )

def make_resume_pdf():
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)

    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
    })

    text = DecodedStreamObject()
    text.set_data(b"BT /F1 12 Tf 72 720 Td (Built Python APIs with Docker.) Tj ET")
    page.replace_contents(text)

    with BytesIO() as buffer:
        writer.write(buffer)
        return SimpleUploadedFile(
            "resume.pdf", buffer.getvalue(), content_type="application/pdf"
        )

class ResumeUploadTests(TestCase):
    def test_pdf_preview_only_changes_coverage_after_saving_edits(self):
        source = "Manual pilot"
        python = Skill.objects.create(name="Python")
        docker = Skill.objects.create(name="Docker")
        sql = Skill.objects.create(name="SQL")

        target_job = Job.objects.create(
            title="Backend Developer",
            company="Example Company",
            location="Remote",
            description="Build Python APIs with Docker.",
            url="https://example.com/jobs/backend",
            source=source,
        )
        target_job.skills.add(python, docker)

        other_job = Job.objects.create(
            title="Data Analyst",
            company="Example Company",
            location="Remote",
            description="Write SQL queries.",
            url="https://example.com/jobs/analyst",
            source="Manual",
        )
        other_job.skills.add(sql)

        query = urlencode({"source": source})
        dashboard_url = f"{reverse('home')}?{query}"

        baseline = self.client.post(dashboard_url, {"skills": "SQL"}, follow=True)
        self.assertEqual(baseline.context["market_coverage"]["coverage"], 0)

        preview = self.client.post(dashboard_url, {
            "action": "detect_resume_skills",
            "resume_pdf": make_resume_pdf(),
        })

        self.assertContains(preview, 'value="Docker, Python"')
        self.assertEqual(preview.context["market_coverage"]["coverage"], 0)
        self.assertEqual(preview.context["selected_source"], source)
        self.assertEqual(self.client.session["my_skills"], ["SQL"])

        saved = self.client.post(dashboard_url, {"skills": "Docker"}, follow=True)

        self.assertRedirects(saved, dashboard_url)
        self.assertEqual(self.client.session["my_skills"], ["Docker"])
        self.assertEqual(saved.context["market_coverage"]["coverage"], 50)
        self.assertEqual(saved.context["selected_source"], source)
        self.assertEqual(list(saved.context["jobs"]), [target_job])