import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management.base import BaseCommand, CommandError

from dashboard.models import IngestionRun


class Command(BaseCommand):
    help = "Export posting observations from two Greenhouse runs as JSON Lines"

    def add_arguments(self, parser):
        parser.add_argument("run_ids", type=int, nargs=2)
        parser.add_argument("--output", type=Path, required=True)

    def handle(self, *args, **options):
        run_ids = options["run_ids"]
        output = options["output"]

        if run_ids[0] == run_ids[1]:
            raise CommandError("Choose two different run IDs.")

        runs_by_id = IngestionRun.objects.in_bulk(run_ids)
        runs = []

        for run_id in run_ids:
            run = runs_by_id.get(run_id)
            if run is None:
                raise CommandError(f"Import run {run_id} does not exist.")
            if (
                not run.source.startswith("Greenhouse/")
                or run.status != IngestionRun.Status.SUCCEEDED
                or run.finished_at is None
            ):
                raise CommandError(f"Run {run_id} must be a successful Greenhouse run.")
            if not run.observations.exists():
                raise CommandError(f"Run {run_id} has no saved posting observations.")
            runs.append(run)

        count = 0
        try:
            with TemporaryDirectory(dir=output.parent) as directory:
                temporary_output = Path(directory) / output.name
                with temporary_output.open("w", encoding="utf-8", newline="\n") as file:
                    for run in runs:
                        observations = run.observations.order_by("job_id")
                        for observation in observations.iterator():
                            row = {
                                "run_id": run.pk,
                                "job_id": observation.job_id,
                                "source": run.source,
                                "snapshot_at": run.finished_at.isoformat(),
                                "detector_version": run.detector_version,
                                "skipped_count": run.skipped,
                                "skill_names": observation.skill_names,
                            }
                            file.write(json.dumps(row, ensure_ascii=False) + "\n")
                            count += 1

                temporary_output.replace(output)
        except OSError as error:
            raise CommandError(f"Could not write {output}: {error}") from error

        self.stdout.write(
            self.style.SUCCESS(f"Exported {count} posting observations to {output}.")
        )