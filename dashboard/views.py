from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from .models import Job, Skill, IngestionRun
from django.db.models import Count
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill, USER_SKILLS
from urllib.parse import urlencode
from django.urls import reverse
from django.views.decorators.http import require_POST
from collections import Counter
from datetime import timedelta
from .models import Job, Skill, IngestionRun, PostingObservation
from django.db.models import Count, OuterRef, Subquery
from core.skill_pipeline import extract_skills
from core.resume_parser import extract_pdf_resume_text
from core.skill_learning_plan import find_best_skill_pair 
from core.job_skill_fit import rank_jobs_by_skill_fit
from core.skill_snapshot_diff import compare_skill_snapshots
from django.core.management.base import CommandError


# TODO:  
# python manage.py makemigrations dashboard
# python manage.py migrate 
# python manage.py test dashboard.tests

# visualizations
# move it to postgresql
# deploy it publically

# 4. Scheduled job runs
# python  manage.py import_greenhouse CoVar --company "CoVar" (example)

@require_POST
def update_saved_job(request, job_id):
    job = get_object_or_404(Job, pk=job_id)
    saved_job_ids = set(request.session.get("saved_job_ids", []))


    if request.POST.get("action") == "remove":
        saved_job_ids.discard(job.pk)
    else:
        saved_job_ids.add(job.pk)

    request.session["saved_job_ids"] = sorted(saved_job_ids)

    if request.POST.get("return_to") == "saved_jobs":
        return redirect("saved_jobs")

    home_url = reverse("home")
    filter_query = request.GET.urlencode()
    if filter_query:
        home_url = f"{home_url}?{filter_query}"

    return redirect(home_url)


def saved_jobs(request):
    saved_job_ids = request.session.get("saved_job_ids", [])
    jobs = Job.objects.filter(pk__in=saved_job_ids).order_by("title", "pk")

    return render(request, "dashboard/saved_jobs.html", {"jobs": jobs})

CURRENT_GREENHOUSE_SOURCE = "current-greenhouse"
def filter_jobs_by_source(jobs, source):
    if source == CURRENT_GREENHOUSE_SOURCE:
        successful_runs = IngestionRun.objects.filter(
            source__startswith="Greenhouse/",
            status=IngestionRun.Status.SUCCEEDED,
            finished_at__isnull=False,
        )

        latest_id_for_board = (
            successful_runs.filter(source=OuterRef("source"))
            .order_by("-finished_at", "-pk")
            .values("pk")[:1]
        )
        latest_runs = successful_runs.filter(pk=Subquery(latest_id_for_board))

        current_job_ids = PostingObservation.objects.filter(
            run_id__in=latest_runs.values("pk")
        ).values("job_id")

        return jobs.filter(pk__in=current_job_ids), None

    if source.startswith("Greenhouse/"):
        latest_run = (
            IngestionRun.objects.filter(
                source=source,
                status=IngestionRun.Status.SUCCEEDED,
                finished_at__isnull=False,
            )
            .order_by("-finished_at", "-pk")
            .first()
        )

        if latest_run is None:
            return jobs.none(), None

        observed_job_ids = latest_run.observations.values("job_id")
        return jobs.filter(pk__in=observed_job_ids), latest_run

    if source:
        jobs = jobs.filter(source=source)

    return jobs, None

def skill_detail(request, skill_id):
    skill = get_object_or_404(Skill, pk=skill_id)
    jobs = skill.jobs.all()

    selected_location = request.GET.get("location", "")
    if selected_location:
        jobs = jobs.filter(location=selected_location)

    selected_source = request.GET.get("source", "")
    jobs, latest_run = filter_jobs_by_source(jobs, selected_source)

    

    query = request.GET.get("q", "").strip()
    
    if query:
        jobs = jobs.filter(title__icontains=query)

    related_skills = (
        Skill.objects.filter(jobs__in=jobs)
        .exclude(pk=skill.pk)
        .annotate(job_count=Count("jobs"))
        .order_by("-job_count", "name")[:5]
    )

    filter_params = {}
    if query:
        filter_params["q"] = query

    if selected_location:
        filter_params["location"] = selected_location

    if selected_source:
        filter_params["source"] = selected_source

    filter_query = urlencode(filter_params)

    return render(request,
        "dashboard/skill_detail.html", 
        {
            "skill": skill, 
            "jobs": jobs,
            "query": query,
            "related_skills": related_skills,
            "filter_query": filter_query,
            "latest_run": latest_run
        }
    
    )



def home(request):

    jobs = Job.objects.all()

    resume_suggestions = None
    resume_error = ""

    is_ask_jobs = (
        request.method == "POST" and 
        request.POST.get("action") == "ask_jobs"
    )

    is_find_remote_jobs = (
        request.method == "POST" and
        request.POST.get("action") == "find_remote_jobs"
    )


    ask_question = ""
    ask_answers = []
    ask_message = ""
    remote_shortlist = []

    # ---------  User Skill Form  --------- 
    if request.method == "POST" and not (is_ask_jobs or is_find_remote_jobs):
        if request.POST.get("action") == "detect_resume_skills":
            upload = request.FILES.get("resume_pdf")

            try:
                if upload is not None:
                    resume_text = extract_pdf_resume_text(upload)
                else:
                    resume_text = request.POST.get("resume_text", "")

                resume_suggestions = sorted(
                    set(extract_skills(resume_text)), key=str.casefold
                )
            except ValueError as error:
                resume_error = str(error)
        else:
            raw_skills = request.POST.get("skills", "")
            request.session["my_skills"] = [
                skill.strip() for skill in raw_skills.split(",") if skill.strip()
            ]
            return redirect(request.get_full_path())

    # Defaulted to MY own saved skills if user has not submitted any skills 
    saved_skills = request.session.get("my_skills", sorted(USER_SKILLS))
    user_skills = {skill.casefold() for skill in saved_skills}


    # --------- User Query for Job Listings --------- 
    query = request.GET.get("q", "").strip()

    
    # Specific location filter
    selected_location = request.GET.get("location", "")

    location_options = (
        Job.objects.exclude(location="")
        .order_by("location")
        .values_list("location", flat=True)
        .distinct()
    )

    if query:
        jobs = jobs.filter(title__icontains=query)
    if selected_location:
        jobs = jobs.filter(location=selected_location)

    selected_source = request.GET.get("source", "")

    source_options = (
        Job.objects.exclude(source="").values_list("source", flat=True)
        .union(
            IngestionRun.objects.filter(source__startswith="Greenhouse/")
            .values_list("source", flat=True)
        )
        .order_by("source")
    )

    jobs, latest_run = filter_jobs_by_source(jobs, selected_source)
    if is_ask_jobs:
        from dashboard.management.commands.ask_jobs import NO_EVIDENCE, answer_jobs

        ask_question = request.POST.get("question", "").strip()
        if not ask_question:
            ask_message = "Enter a question about the matching postings."
        else:
            try:
                ask_answers = answer_jobs(
                    ask_question,
                    title=query,
                    location=selected_location,
                    source=selected_source
                )
            except CommandError:
                ask_message = "Ask Jobs couldn't generate an answer. Try again later."
            else:
                if not ask_answers:
                    ask_message = NO_EVIDENCE

    if is_find_remote_jobs:
            from dashboard.job_shortlist import shortlist_remote_jobs
    
            remote_shortlist = shortlist_remote_jobs(
                request.POST.get("goal", "").strip() or "Find remote software jobs",
                request.session.get("my_skills", []),
                title=query,
                source=selected_source
            )

    jobs = jobs.prefetch_related("skills")
    posting_skills = {
        job.pk: [skill.name for skill in job.skills.all()]
        for job in jobs
    }
    learning_plan = find_best_skill_pair(posting_skills, user_skills)

    job_fit_rows = rank_jobs_by_skill_fit(posting_skills, user_skills)
    jobs_by_id = {job.pk: job for job in jobs}

    for row in job_fit_rows:
        row["job"] = jobs_by_id[row["job_id"]]
    
    import_runs = IngestionRun.objects.order_by("-started_at", "-pk")
    if selected_source == CURRENT_GREENHOUSE_SOURCE:
        import_runs = import_runs.filter(source__startswith="Greenhouse/")
    elif selected_source:
        import_runs = import_runs.filter(source=selected_source)
    
    import_sources = (import_runs.order_by("source").values_list("source", flat=True).distinct())
    
    import_statuses = []
    for source in import_sources:
        source_runs = import_runs.filter(source=source)
        last_success = (
            source_runs.filter(
                status=IngestionRun.Status.SUCCEEDED,
                finished_at__isnull=False,
            )
            .annotate(posting_count=Count("observations"))
            .order_by("-finished_at", "-pk")
            .first()
        )
        import_statuses.append({
            "source": source,
            "last_attempt": source_runs.first(),
            "last_success": last_success
        })

    filter_params = {}
    if query:
        filter_params["q"] = query

    if selected_location:
        filter_params["location"] = selected_location
    if selected_source:
        filter_params["source"] = selected_source

    filter_query = urlencode(filter_params)

    filter_suffix = f"?{filter_query}" if filter_query else ""

    for row in job_fit_rows:
        skills_by_name = {}
        for skill in row["job"].skills.all():
            skills_by_name.setdefault(skill.name.strip().casefold(), skill)

        row["missing_skill_links"] = [
            {
                "name": name,
                "url": reverse(
                    "skill_detail", args=[skills_by_name[name.casefold()].pk],
                ) + filter_suffix,
            }
            for name in row["missing_skills"]
        ]


    skills = (
        Skill.objects.filter(jobs__in=jobs)
        .annotate(job_count=Count("jobs"))
        .order_by("-job_count")
    )

    skill_counts = [(skill.name, skill.job_count) for skill in skills]

    top_companies = get_top_companies(jobs)

    top_locations = get_top_locations(jobs)

    skill_gaps = find_skill_gaps(skill_counts, user_skills)

    coverage_data = calculate_skill_coverage(skill_counts, user_skills)

    market_coverage = calculate_market_coverage_score(skill_counts, user_skills)

    highest_impact_skill = find_highest_impact_skill(skill_counts, user_skills)
    
    recommended_skill = None
    projected_coverage = None
    
    if highest_impact_skill:
        # Next Skill the user should learn 
        recommended_name, _ = highest_impact_skill
        recommended_skill = next(
            (skill for skill in skills if skill.name == recommended_name), 
            None
        )
        recommended_skills = user_skills | {recommended_name.casefold()}
        projected_coverage = calculate_market_coverage_score(
            skill_counts, recommended_skills
        )["coverage"]

    total_jobs = len(jobs)

    missing_skills = [
        skill for skill in skills
        if skill.name.casefold() not in user_skills
    ][:5]

    ranked_missing_skills = []
    for skill in missing_skills:
        # Potential skill coverage if user learned highest_impact_skill
        projected_skills = user_skills | {skill.name.casefold()}
        skill_projected_coverage = calculate_market_coverage_score(
            skill_counts, projected_skills
        )["coverage"]

        ranked_missing_skills.append({
            "skill": skill,
            "posting_share": round(100 * skill.job_count / total_jobs),
            "projected_coverage": skill_projected_coverage,
        })
        
    recommendation = None
    if recommended_skill is not None:
        skill_url = reverse("skill_detail", args=[recommended_skill.pk])
        if filter_query:
            skill_url = f"{skill_url}?{filter_query}"

        recommendation = {
            "name": recommended_skill.name,
            "jobCount": recommended_skill.job_count,
            "url": skill_url,
            "projectedCoverage": projected_coverage,
        }

    insights_data = {
        "source": (
            "Current Greenhouse postings"
            if selected_source == CURRENT_GREENHOUSE_SOURCE
            else selected_source or "All sources"
        ),
        "totalJobs": total_jobs,
        "coverage": market_coverage["coverage"],
        "recommendation": recommendation,
        "jobFitRows": [
            {
                "id": row["job_id"],
                "title": row["job"].title,
                "url": row["job"].url,
                "matchedCount": row["matched_count"],
                "detectedCount": row["detected_count"],
                "missingSkills": row["missing_skill_links"],
            }
            for row in job_fit_rows
        ],
        "learningPlan": {
            "skills": learning_plan["skills"],
            "postingCount": learning_plan["posting_count"],
            "totalPostings": learning_plan["total_postings"],
            "mostCommon": {
                "skills": learning_plan["most_common"]["skills"],
                "postingCount": learning_plan["most_common"]["posting_count"],
            },
        } if learning_plan else None
    }

    return render(request,"dashboard/home.html",
        {
            "query": query,
            "skills_text": ", ".join(saved_skills),
            "skills": skills, 
            "jobs": jobs,
            "skill_counts": skill_counts,
            "top_companies": top_companies,
            "top_locations": top_locations,
            "skill_gaps": skill_gaps,
            "coverage_data": coverage_data, 
            "market_coverage": market_coverage,
            "highest_impact_skill": highest_impact_skill,
            "recommended_skill": recommended_skill,
            "projected_coverage": projected_coverage,
            "location_options": location_options,
            "selected_location": selected_location,
            "filter_query": filter_query,
            "saved_job_ids": request.session.get("saved_job_ids", []),
            "ranked_missing_skills": ranked_missing_skills,
            "total_jobs": total_jobs,
            "source_options": source_options,
            "selected_source": selected_source,
            "import_statuses": import_statuses,
            "latest_run": latest_run,
            "current_greenhouse_source": CURRENT_GREENHOUSE_SOURCE,
            "resume_error": resume_error,
            "resume_suggestions": resume_suggestions,
            "insights_data": insights_data,
            "learning_plan": learning_plan,
            "job_fit_rows": job_fit_rows,
            "ask_question": ask_question,
            "ask_answers": ask_answers,
            "ask_message": ask_message,
            "remote_shortlist": remote_shortlist
        }
    )

# -----------------------------------------------------------------------
def latest_week_observations(runs, week):
    run = runs.filter(
        finished_at__gte=week,
        finished_at__lt=week + timedelta(days=7),
    ).order_by("-finished_at", "-pk").first()

    if run is None:
        return None, {}

    return  run, dict(run.observations.values_list("job_id", "skill_names"))
# -----------------------------------------------------------------------

def skill_trends(request):
    runs = IngestionRun.objects.filter(status=IngestionRun.Status.SUCCEEDED, finished_at__isnull=False,)
    sources = list(runs.order_by("source").values_list("source", flat=True).distinct())
    source = request.GET.get("source")
    if source not in sources:
        source = sources[0] if sources else ""

    runs = runs.filter(source=source)
    weeks = list(runs.datetimes("finished_at", "week", order="DESC")[:2])
    context = {"sources": sources, "selected_source": source}

    if len(weeks) < 2:
        context["message"] = "This source needs successful runs in two different weeks."
        return render(request, "dashboard/skill_trends.html", context)

    newer_week, older_week = weeks
    older_run, older = latest_week_observations(runs, older_week)
    newer_run, newer = latest_week_observations(runs, newer_week)

    older_version = older_run.detector_version
    newer_version = newer_run.detector_version

    if not older or not newer:
        context["message"] = "One of the selected runs has no saved posting observations."
        return render(request, "dashboard/skill_trends.html", context)


    if older_run.skipped or newer_run.skipped:
        context["message"] = (
            "Comparison is incomplete because one or more postings were skipped during import."
        )
        return render(request, "dashboard/skill_trends.html", context)
    if not older_version or not newer_version:
        context["detector_notice"] = ("The detector version is unknown for one or both snapshots.")
    elif older_version != newer_version:
        context["detector_notice"] = (
            f"These snapshots used different skill detector version "
            f"({older_version} and {newer_version}). "
            "Some changes may reflect how skills were detected."
        )
    old_counts = Counter(skill for names in older.values() for skill in set(names))
    new_counts = Counter(skill for names in newer.values() for skill in set(names))

    rows = []

    for skill in old_counts.keys() | new_counts.keys():
        old_share = 100 * old_counts[skill] / len(older)
        new_share = 100 * new_counts[skill] / len(newer)

        rows.append({
            "skill": skill,
            "old_count": old_counts[skill],
            "new_count": new_counts[skill],
            "old_share": old_share,
            "new_share": new_share,
            "change": round(new_share - old_share, 1) or 0,
        })

    rows.sort(key=lambda row: (-row["change"], row["skill"]))
    saved_skills = request.session.get("my_skills", sorted(USER_SKILLS))
    known_skills = {skill.strip().casefold() for skill in saved_skills}

    rising_missing_skills = [
        row for row in rows
        if row["change"] > 0 and row["skill"].casefold() not in known_skills
    ]

    selected_skill = request.GET.get("skill", "").strip()

    if selected_skill:
        comparison = compare_skill_snapshots(older, newer, selected_skill)
        groups = (
            ("New postings mentioning the skill", "new_postings_with_skill", newer_run.pk),
            ("Removed postings mentioning the skill", "removed_postings_with_skill", older_run.pk),
            ("Continuing postings that gained the skill", "continuing_postings_gained_skill", newer_run.pk),
            ("Continuing postings that lost the skill", "continuing_postings_lost_skill", older_run.pk),
        )

        job_ids = { job_id for _, key, _ in groups for job_id in comparison[ key ] }
        
        observations = PostingObservation.objects.filter(
            run_id__in=( older_run.pk, newer_run.pk ),
            job_id__in=job_ids,
        ).select_related("job")

        observations_by_key = {
            (observation.run_id, observation.job_id): observation
            for observation in observations
        }

        context[ "selected_skill" ] = selected_skill
        context[ "comparison_groups" ] = [
            {
                "label": label,
                "observations": [
                    observations_by_key[ (run_id, job_id) ]
                    for job_id in comparison[ key ]
                ],
            }
            for label, key, run_id in groups
        ]

    context.update({
        "older_week": older_week,
        "newer_week": newer_week,
        "old_total": len(older),
        "new_total": len(newer),
        "rows": rows,
        "rising_missing_skills": rising_missing_skills
    })
    return render(request, "dashboard/skill_trends.html", context)

def import_history(request):
    runs = IngestionRun.objects.annotate(
        posting_count=Count("observations")
    ).order_by("-started_at", "-pk")

    return render(request, "dashboard/import_history.html", {"runs": runs})

def import_run_detail(request, run_id):
    run = get_object_or_404(IngestionRun, pk=run_id)
    observations = run.observations.select_related("job").order_by(
        "job__title", "job_id"
    )

    postings_with_skills = sum(
        1 for observation in observations if observation.skill_names
    )
    postings_without_skills = len(observations) - postings_with_skills

    return render(request, "dashboard/import_run_detail.html", {
        "run": run,
        "observations": observations,
        "postings_with_skills": postings_with_skills,
        "postings_without_skills": postings_without_skills,
    })