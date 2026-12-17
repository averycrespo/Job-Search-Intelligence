from core.job_skill_fit import rank_jobs_by_skill_fit
from dashboard.management.commands.search_jobs import find_jobs
from dashboard.models import Job

def shortlist_remote_jobs(goal, saved_skills, *, title="", source=""):
    candidates = {}

    for search_title in dict.fromkeys((title, "")):
        matches = find_jobs(
            goal,
            title=search_title,
            location="Remote",
            source=source,
        )
        for _, document in matches:
            candidates[ document.job_id ] = document.job

        if len(candidates) >= 3:
            break

    jobs = Job.objects.filter(pk__in=candidates).prefetch_related("skills")
    jobs_by_id = {job.pk: job for job in jobs}
    postings = {
        job.pk: [ skill.name for skill in job.skills.all() ]
        for job in jobs_by_id.values()
    }

    ranked = rank_jobs_by_skill_fit(postings, saved_skills)

    return [
        {
            "job": jobs_by_id[ row["job_id"] ], 
            "matched_skills": row["matched_skills"],
            "missing_skills": row["missing_skills"],
            "detected_count": row["detected_count"],
        }
        for row in ranked[:3]
    ]