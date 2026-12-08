from django.core.management.base import BaseCommand, CommandError

from core.skill_snapshot_diff import compare_skill_snapshots
from dashboard.models import IngestionRun, Job

class Command(BaseCommand):
    help = "Compare one skill across two successful runs from a Greenhouse board"

    def add_arguments(self, parser):
        parser.add_argument("older_id", type=int)
        parser.add_argument("newer_id", type=int)
        parser.add_argument("--skill", required=True)

    def handle(self, *args, **options):
        runs = IngestionRun.objects.in_bulk( [options["older_id"], options["newer_id"]] )
        older = runs.get( options["older_id"] )
        newer = runs.get( options["newer_id"] )

        if older is None or newer is None:
            raise CommandError("Both import run IDs must exist.")

        if older.source != newer.source or not older.source.startswith("Greenhouse/"):
            raise CommandError("Choose two runs from the same Greenhouse board")

        if any(
            run.status != IngestionRun.Status.SUCCEEDED or run.finished_at is None
            for run in (older, newer)
        ):
            raise CommandError("both runs must have finished successfully")

        if (older.finished_at, older.pk) >= (newer.finished_at, newer.pk):
            raise CommandError("Pass the older run ID first and the newer run ID second")

        skill = options["skill"].strip()
        if not skill:
            raise CommandError("Enter a skill to compare")

        older_snapshot = dict( older.observations.values_list( "job_id", "skill_names") )
        newer_snapshot = dict( newer.observations.values_list( "job_id", "skill_names") )

        result = compare_skill_snapshots(older_snapshot,  newer_snapshot, skill)

        self.stdout.write(f"{skill} | {older.source}")

        self.stdout.write( f"Older run #{older.pk}: {result['older_count']} of {result['older_total']} postings" )
        self.stdout.write( f"Newer run #{newer.pk}: {result['newer_count']} of {result['newer_total']} postings" )

        shares = []

        for prefix in ("older", "newer"):
            count = result[f"{prefix}_count"]
            total = result[f"{prefix}_total"]
            shares.append(100 * count / total if total else None)

        older_share, newer_share = shares

        older_text = f"{older_share:.1f}%" if older_share is not None else "unavailable"
        newer_text = f"{newer_share:.1f}%" if newer_share is not None else "unavailable"

        self.stdout.write(f"Posting share: {older_text} -> {newer_text}")

        if older_share is not None and newer_share is not None:
            change = newer_share - older_share
            self.stdout.write(f"Change: {change:+.1f} percentage points")


        groups = (
            ("New postings mentioning the skill", "new_postings_with_skill"),
            ("Removed postings mentioning the skill", "removed_postings_with_skill"),
            ("Continuing postings that gained it", "continuing_postings_gained_skill"),
            ("Continuing postings that lost it", "continuing_postings_lost_skill"),
        )

        changed_ids = {job_id for _, key in groups for job_id in result[key]}
        titles = dict(
            Job.objects.filter(pk__in=changed_ids).values_list("pk", "title")
        )

        for label, key in groups:
            job_ids = result[key]
            id_text = ", ".join(str(job_id) for job_id in job_ids)
            self.stdout.write(f"{label}: {id_text or 'None'}")

            for job_id in job_ids:
                self.stdout.write(f"  #{job_id}: {titles[job_id]}")
