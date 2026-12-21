from django.core.management.base import BaseCommand, CommandError

from core.greenhouse import fetch_greenhouse_jobs
from core.job_ingestion import import_job_rows

from django.db import transaction
from django.utils import timezone

from dashboard.models import IngestionRun, Job, PostingObservation

from core.skill_pipeline import SKILL_DETECTOR_VERSION

class Command(BaseCommand):
    help = "Import published postings from one Greenhouse job board."

    def add_arguments(self, parser):
        parser.add_argument("board_token")
        parser.add_argument("--company", required=True)

    def handle(self, *args, **options):
        board_token = options["board_token"]
        run = IngestionRun.objects.create(source=f"Greenhouse/{board_token}")

        try:
            try:
                rows = fetch_greenhouse_jobs(board_token, options["company"])
            except (OSError, ValueError) as error:
                raise CommandError(
                    f"Could not fetch Greenhouse postings: {error}"
                ) from error

            with transaction.atomic():
                result = import_job_rows(rows)

                if rows and not result["job_ids"]:
                    raise CommandError(
                        "Greenhouse returned postings, but none passed validation."
                    )

                observed_jobs = Job.objects.filter(
                    pk__in=result["job_ids"]
                ).prefetch_related("skills")

                PostingObservation.objects.bulk_create([
                    PostingObservation(
                        run=run,
                        job=job,
                        skill_names=sorted(skill.name for skill in job.skills.all()),
                        title_at_import=job.title,
                        location_at_import=job.location
                    )
                    for job in observed_jobs
                ])

                IngestionRun.objects.filter(pk=run.pk).update(
                    status=IngestionRun.Status.SUCCEEDED,
                    finished_at=timezone.now(),
                    detector_version=SKILL_DETECTOR_VERSION,
                    added=result["added"],
                    updated=result["updated"],
                    unchanged=result["unchanged"],
                    skipped=result["skipped"],
                )

        except Exception as error:
            IngestionRun.objects.filter(pk=run.pk).update(
                status=IngestionRun.Status.FAILED,
                finished_at=timezone.now(),
                error_message=str(error),
            )
            raise

        for message in result["skip_messages"]:
            self.stdout.write(message)

        self.stdout.write(
            f"Added: {result['added']}, Updated: {result['updated']}, "
            f"Unchanged: {result['unchanged']}, Skipped: {result['skipped']}"
        )
        self.stdout.write(f"Ingestion run ID: {run.pk}")