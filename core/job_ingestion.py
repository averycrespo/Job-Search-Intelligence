from core.skill_pipeline import populate_job_skills
from dashboard.models import Job

def import_job_rows(rows):
    skip_messages = []
    job_ids = set()

    added = 0
    updated = 0
    unchanged = 0
    skipped = 0

    required_fields = ("url", "title", "company", "location", "description")
    for row_number, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            skip_messages.append(f"Skipping row {row_number}: expected a JSON object")
            skipped += 1
            continue

        invalid_fields = []

        for field in required_fields:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                invalid_fields.append(field)

        if invalid_fields:
            skip_messages.append(f"Skipping row {row_number}: missing or invalid "f"{', '.join(invalid_fields)}")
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

        job_ids.add(job.pk)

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
    return {
        "added": added,
        "updated": updated,
        "unchanged": unchanged,
        "skipped": skipped,
        "skip_messages": skip_messages,
        "job_ids": sorted(job_ids)
    }