import json
import re
from html import unescape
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
from unittest.mock import patch

from core.skill_pipeline import SKILL_DETECTOR_VERSION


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

    def test_all_skipped_greenhouse_run_preserves_last_snapchat(self):
        board = "demo"
        source = f"Greenhouse/{board}"
        posting = {
            "internal_job_id": 1,
            "title": "Backend Developer",
            "location": {"name": "Remote"},
            "content": "<p>Experience with Python and Docker.</p>",
            "absolute_url": "https://example.com/jobs/backend",
        }
        invalid_posting = {**posting, "content": ""}
        responses = [
            BytesIO(json.dumps({"jobs": [posting]}).encode("utf-8")),
            BytesIO(json.dumps({"jobs": [invalid_posting]}).encode("utf-8")),
        ]

        with patch("core.greenhouse.urlopen", side_effect=responses):
            call_command("import_greenhouse", board, company="Example", stdout=StringIO())
            # TODO: un-indent after
            with self.assertRaisesMessage(CommandError, "none passed validation"):
                call_command("import_greenhouse", board, company="Example", stdout=StringIO())

        successful_run, failed_run = (
            IngestionRun.objects.filter(source=source).order_by("pk")
        )

        self.assertEqual(successful_run.status, IngestionRun.Status.SUCCEEDED)
        self.assertEqual(failed_run.status, IngestionRun.Status.FAILED)
        self.assertFalse(failed_run.observations.exists())

        response = self.client.get(reverse("home"), {"source": source})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["latest_run"], successful_run)
        self.assertEqual(
            [job.url for job in response.context["jobs"]],
            [posting["absolute_url"]],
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


class CompareGreenhouseRunsTests(TestCase):

    def test_reports_counts_and_all_four_skill_change_groups(self):

        now = timezone.now()
        source = "Greenhouse/demo"

        older = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now - timedelta(days=7)
        )

        newer = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now,
        )

        jobs = {
            number: Job.objects.create(
                title=f"Posting {number}",
                company="Example Company",
                location="Remote",
                description="Sample posting",
                url=f"https://example.com/jobs/{number}",
                source=source,
            )
            for number in range(1, 9)
        }

        older_skills = {1: ["Docker"], 2: ["Docker"], 3: [], 4: ["Docker"], 7: []}
        newer_skills = {
            1: ["Docker"], 3: ["Docker"], 4: [],
            5: ["Docker"], 6: ["Docker"], 8: [],
        }

        for run, snapshot in ((older, older_skills), (newer, newer_skills)):
            PostingObservation.objects.bulk_create([
                PostingObservation(run=run, job=jobs[number], skill_names=skills)
                for number, skills in snapshot.items()
            ])

        output = StringIO()

        call_command(
            "compare_greenhouse_runs",
            str(older.pk),
            str(newer.pk),
            "--skill",
            "Docker",
            stdout=output
        )

        lines = output.getvalue().splitlines()

        expected_lines = [
            f"Older run #{older.pk}: 3 of 5 postings",
            f"Newer run #{newer.pk}: 4 of 6 postings",
            f"New postings mentioning the skill: {jobs[5].pk}, {jobs[6].pk}",
            f"Removed postings mentioning the skill: {jobs[2].pk}",
            f"Continuing postings that gained it: {jobs[3].pk}",
            f"Continuing postings that lost it: {jobs[4].pk}",
            "Posting share: 60.0% -> 66.7%",
            "Change: +6.7 percentage points",
            f"  #{jobs[5].pk}: Posting 5",
        ]

        for expected in expected_lines:
                with self.subTest(expected=expected):
                    self.assertIn(expected, lines)

class RecommendSkillPairTests(TestCase):
    def test_best_pair_reaches_more_postings_than_two_most_common(self):
        source = "Greenhouse/demo"
        run = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=timezone.now(),
        )

        snapshot_skills = [
            ["Python", "Docker", "Kubernetes"],
            ["Python", "Docker", "Kubernetes"],
            ["Python", "Docker", "Kubernetes"],
            ["Python", "Docker"],
            ["Python", "PostgreSQL"],
            ["Python", "PostgreSQL"],
        ]

        for number, skills in enumerate(snapshot_skills, start=1):
            job = Job.objects.create(
                title=f"Posting {number}",
                company="Example Company",
                location="Remote",
                description="Sample posting",
                url=f"https://example.com/jobs/{number}",
                source=source,
            )
            PostingObservation.objects.create(
                run=run,
                job=job,
                skill_names=skills,
            )

        output = StringIO()
        call_command(
            "recommend_skill_pair",
            str(run.pk),
            "--known",
            "Python",
            stdout=output,
        )

        lines = output.getvalue().splitlines()
        self.assertIn(
            "Best pair: Docker + PostgreSQL (6 of 6 postings)",
            lines,
        )
        self.assertIn(
            "Two most common: Docker + Kubernetes (4 of 6 postings)",
            lines,
        )
        self.assertIn("Difference: 2 postings", lines)


class SkillTrendsTests(TestCase):
    def test_skill_link_preserves_source_and_shows_snapshot_changes(self):
        source = "Greenhouse/R&D + demo"
        now = timezone.now()
        older = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now - timedelta(days=8),
        )
        newer = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now,
        )
        older_skills = {1: ["Docker"], 2: ["Docker"], 3: [], 4: ["Docker"], 7: []}
        newer_skills = {
            1: ["Docker"], 3: ["Docker"], 4: [],
            5: ["Docker"], 6: ["Docker"], 8: [],
        }
        jobs = {
            number: Job.objects.create(
                title=f"Posting {number}",
                company="Example Company",
                location="Remote",
                description="Sample posting",
                url=f"https://example.com/jobs/{number}",
                source=source,
            )
            for number in range(1, 9)
        }
        for run, snapshot in ((older, older_skills), (newer, newer_skills)):
            PostingObservation.objects.bulk_create([
                PostingObservation(run=run, job=jobs[number], skill_names=skills)
                for number, skills in snapshot.items()
            ])

        trends_url = reverse("skill_trends")
        overview = self.client.get(trends_url, {"source": source})
        self.assertContains(overview, "3 of 5 (60.0%)")
        self.assertContains(overview, "4 of 6 (66.7%)")
        self.assertContains(overview, "+6.7")
        link_match = re.search(
            r'<th scope="row">\s*<a href="([^"]+)">\s*Docker\s*</a>\s*</th>',
            overview.content.decode(),
        )
        self.assertIsNotNone(link_match)

        detail = self.client.get(trends_url + unescape(link_match.group(1)))
        self.assertContains(detail, "Posting changes for Docker")
        self.assertEqual(detail.context["selected_source"], source)
        self.assertEqual(detail.context["selected_skill"], "Docker")

        expected_groups = [
            ("New postings mentioning the skill", (5, 6)),
            ("Removed postings mentioning the skill", (2,)),
            ("Continuing postings that gained the skill", (3,)),
            ("Continuing postings that lost the skill", (4,)),
        ]
        actual_groups = [
            (group["label"], [observation.job_id for observation in group["observations"]])
            for group in detail.context["comparison_groups"]
        ]
        self.assertEqual(
            actual_groups,
            [(label, [jobs[number].pk for number in numbers])
             for label, numbers in expected_groups],
        )
        for label, numbers in expected_groups:
            self.assertContains(detail, f"<h3>{label}</h3>", html=True)
            for number in numbers:
                job = jobs[number]
                self.assertContains(
                    detail, f'<a href="{job.url}">{job.title}</a>', html=True
                )

    def test_partial_greenhouse_import_marks_trends_comparison_incomplete(self):
        board = "partial-demo"
        source = f"Greenhouse/{board}"
        kept = {
            "internal_job_id": 1,
            "title": "Backend Engineer",
            "location": {"name": "Remote"},
            "content": "<p>Experience with Docker.</p>",
            "absolute_url": "https://example.com/jobs/kept",
        }
        skipped = {
            **kept,
            "internal_job_id": 2,
            "title": "Platform Engineer",
            "absolute_url": "https://example.com/jobs/skipped",
        }

        responses = [
            BytesIO(json.dumps({"jobs": [kept, skipped]}).encode("utf-8")),
            BytesIO(
                json.dumps({"jobs": [kept, {**skipped, "content": ""}]}).encode("utf-8")
            ),
        ]

        with patch("core.greenhouse.urlopen", side_effect=responses):
            call_command("import_greenhouse", board, company="Example", stdout=StringIO())
            call_command("import_greenhouse", board, company="Example", stdout=StringIO())

        older, newer = IngestionRun.objects.filter(source=source).order_by("pk")
        IngestionRun.objects.filter(pk=older.pk).update(
            finished_at=newer.finished_at - timedelta(days=8)
        )

        self.assertEqual(older.observations.count(), 2)
        self.assertEqual(newer.status, IngestionRun.Status.SUCCEEDED)
        self.assertEqual(newer.skipped, 1)
        self.assertEqual(newer.observations.count(), 1)
        self.assertEqual(newer.detector_version, SKILL_DETECTOR_VERSION)


        url = reverse("skill_trends")
        for filters in ({"source": source}, {"source": source, "skill": "Docker"}):
            with self.subTest(filters=filters):
                response = self.client.get(url, filters)

                self.assertContains(response, "Comparison is incomplete")
                self.assertNotContains(response, "Change (percentage points)")
                self.assertNotContains(response, "Removed postings mentioning the skill")

    def test_detector_version_notice_keeps_comparison_visible(self):
        source = "Greenhouse/version-demo"
        now = timezone.now()

        older = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now - timedelta(days=8),
        )
        newer = IngestionRun.objects.create(
            source=source,
            status=IngestionRun.Status.SUCCEEDED,
            finished_at=now,
            detector_version="1",
        )

        job = Job.objects.create(
            title="Backend Engineer",
            company="Example Company",
            location="Remote",
            description="Experience with Docker.",
            url="https://example.com/jobs/backend",
            source=source,
        )
        for run in (older, newer):
            PostingObservation.objects.create(
                run=run,
                job=job,
                skill_names=["Docker"],
            )

        url = reverse("skill_trends")
        cases = [
            ("2", "Some changes may reflect how skills were detected."),
            ("", "The detector version is unknown for one or both snapshots."),
            ("1", None),
        ]

        for older_version, expected_notice in cases:
            older.detector_version = older_version
            older.save(update_fields=["detector_version"])

            for skill in ("", "Docker"):
                with self.subTest(older_version=older_version, skill=skill):
                    response = self.client.get(
                        url, {"source": source, "skill": skill}
                    )

                    self.assertContains(response, "Change (percentage points)")
                    if expected_notice is None:
                        self.assertIsNone(response.context.get("detector_notice"))
                    else:
                        self.assertContains(response, expected_notice)

class JobFitReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        python = Skill.objects.create(name="Python")
        docker = Skill.objects.create(name="Docker")

        postings = [
            (1, "Backend", "Remote", "Manual", [python]),
            (2, "Backend", "Remote", "Manual", [python, docker]),
            (3, "Backend", "Remote", "Manual", []),
            (4, "Backend", "Remote", "Manual", [docker]),
            (5, "Frontend", "Remote", "Manual", [python]),
            (6, "Backend", "Onsite", "Manual", [python]),
            (7, "Backend", "Remote", "Other", [python]),
        ]

        for job_id, title, location, source, skills in postings:
            job = Job.objects.create(
                pk=job_id,
                title=f"{title} Engineer {job_id}",
                company="Example Company",
                location=location,
                source=source,
                description="Example posting",
                url=f"https://example.com/jobs/{job_id}",
            )
            job.skills.add(*skills)

    def get_job_fit_rows(self, response):
        self.assertEqual(response.status_code, 200)
        payload = re.search(
            r'<script id="dashboard-insights-data" type="application/json">'
            r'(.*?)</script>',
            response.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(payload, "Dashboard JSON payload is missing")
        return json.loads(payload.group(1))["jobFitRows"]

    def test_job_fit_filters_ranking_and_fallback(self):
        session = self.client.session
        session["my_skills"] = ["Python"]
        session.save()

        url = reverse("home")
        filters = {"q": "Backend", "location": "Remote", "source": "Manual"}

        response = self.client.get(url, filters)
        rows = self.get_job_fit_rows(response)

        self.assertEqual([row["id"] for row in rows], [1, 2, 4, 3])
        docker = Skill.objects.get(name="Docker")
        docker_url = (
            reverse("skill_detail", args=[docker.pk])
            + "?"
            + urlencode(filters)
        )
        docker_link = {"name": "Docker", "url": docker_url}

        self.assertEqual(
            [row["missingSkills"] for row in rows],
            [[], [docker_link], [docker_link], []],
        )

        self.assertEqual(rows[-1]["detectedCount"], 0)

        fallback = re.search(
            r'<div id="job-fit-content">\s*(<table>.*?</table>)',
            response.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(fallback, "Django fallback table is missing")
        table = fallback.group(1)
        self.assertIn(f'<a href="{docker_url}">Docker</a>', unescape(table))

        self.assertEqual(
            re.findall(r'<a href="https://example\.com/jobs/(\d+)">', table),
            ["1", "2", "4", "3"],
        )
        last_row = table.rsplit("<tr>", 1)[-1]
        self.assertIn("No skills detected", last_row)

        for filter_name, extra_job_id in [("q", 5), ("location", 6), ("source", 7)]:
            with self.subTest(removed_filter=filter_name):
                remaining_filters = filters.copy()
                del remaining_filters[filter_name]

                response = self.client.get(url, remaining_filters)
                rows = self.get_job_fit_rows(response)
                self.assertCountEqual(
                    [row["id"] for row in rows],
                    [1, 2, 3, 4, extra_job_id],
                )

class AskJobsFormTests(TestCase):
     def test_ask_jobs_preserves_filters_and_renders_evidence(self):
        filters = {
            "q": "Backend",
            "location": "Remote",
            "source": "Manual pilot",
        }
        url = f"{reverse('home')}?{urlencode(filters)}"
        question = "What Docker experience do the postings ask for?"
        form_data = {"action": "ask_jobs", "question": question}

        citation = {
            "answer": "The posting asks for Docker deployment experience.",
            "quote": "Experience deploying applications with Docker.",
            "title": "Backend Engineer",
            "url": "https://example.com/jobs/backend",
        }

        with patch(
            "dashboard.management.commands.ask_jobs.answer_jobs",
            side_effect=[[citation], []],
        ) as answer_jobs:
            response = self.client.post(url, form_data)

            answer_jobs.assert_called_once_with(
                question,
                title="Backend",
                location="Remote",
                source="Manual pilot",
            )
            self.assertContains(response, citation["answer"])
            self.assertContains(response, citation["quote"])
            self.assertContains(
                response,
                '<a href="https://example.com/jobs/backend">Backend Engineer</a>',
                html=True,
            )
            self.assertContains(response, f'value="{question}"')

            answer_jobs.reset_mock()
            response = self.client.post(url, form_data)

            answer_jobs.assert_called_once_with(
                question,
                title="Backend",
                location="Remote",
                source="Manual pilot",
            )
            self.assertContains(
                response,
                '<p role="status">There isn\'t enough evidence in the matching postings to answer.</p>',
                html=True,
            )
            self.assertNotContains(response, citation["url"])

        # Django escapes & in HTML attributes. The form SHOULD retain the filters for the next question
        action = url.replace("&", "&amp;") + "#ask-jobs"
        self.assertContains(response, f'action="{action}"')
