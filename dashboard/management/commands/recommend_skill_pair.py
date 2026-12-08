from django.core.management.base import BaseCommand, CommandError

from core.skill_learning_plan import find_best_skill_pair
from dashboard.models import IngestionRun


class Command(BaseCommand):
    help = "Recommend two skills from a saved Greenhouse snapshot."

    def add_arguments(self, parser):
        parser.add_argument("run_id", type=int)
        parser.add_argument("--known", default="", help="Comma-separated known skills")

    def handle(self, *args, **options):
        run = IngestionRun.objects.filter(pk=options["run_id"]).first()

        if run is None:
            raise CommandError("Import run not found.")

        if (
            not run.source.startswith("Greenhouse/")
            or run.status != IngestionRun.Status.SUCCEEDED
            or run.finished_at is None
        ):
            raise CommandError("Choose a finished, successful Greenhouse run.")

        postings = dict(run.observations.values_list("job_id", "skill_names"))
        known_skills = options["known"].split(",")
        result = find_best_skill_pair(postings, known_skills)

        self.stdout.write(f"{run.source} | Run #{run.pk}")

        if result is None:
            self.stdout.write("Fewer than two missing skills appear in this snapshot.")
            return

        best_names = " + ".join(result["skills"])
        best_count = result["posting_count"]
        total = result["total_postings"]

        common_names = " + ".join(result["most_common"]["skills"])
        common_count = result["most_common"]["posting_count"]

        self.stdout.write(f"Best pair: {best_names} ({best_count} of {total} postings)")
        self.stdout.write(
            f"Two most common: {common_names} ({common_count} of {total} postings)"
        )
        self.stdout.write(f"Difference: {best_count - common_count} postings")

        job_ids = ", ".join(str(job_id) for job_id in result["posting_ids"])
        self.stdout.write(f"Posting IDs for best pair: {job_ids}")