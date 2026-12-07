from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from .models import Job, Skill
from django.db.models import Count
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill, USER_SKILLS
from urllib.parse import urlencode
from django.urls import reverse
from django.views.decorators.http import require_POST

# TODO:  
# python manage.py makemigrations dashboard
# python manage.py migrate 
# python manage.py test dashboard.tests

# visualizations
# add a larger dataset
# add automated ingestion
# move it to postgresql
# deploy it publically
# 
# create formal ingestion layer 
# data_sources/
# ├── json_importer.py
# ├── csv_importer.py
# ├── linkedin_importer.py
# ├── indeed_importer.py

# Skill snapshots 
# class SkillSnapshot(models.Model): 
# skill count date_captured 
#
# --> for rapid growing skills / skills trending upward / changes in market demand
#
# Future goal : upload resume : extract skills : compare to market 

# 1. historical skill tracking
# 2. resume upload and analysis
# 3. automated ingestion 
# 4. Scheduled job runs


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



def skill_detail(request, skill_id):
    skill = get_object_or_404(Skill, pk=skill_id)
    jobs = skill.jobs.all()

    selected_location = request.GET.get("location", "")
    if selected_location:
        jobs = jobs.filter(location=selected_location)

    selected_source = request.GET.get("source", "")
    if selected_source:
        jobs = jobs.filter(source=selected_source)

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
            "filter_query": filter_query
        }
    
    )



def home(request):

    jobs = Job.objects.all()

    
    # ---------  User Skill Form Submission --------- 
    if request.method == "POST":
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
        Job.objects.exclude(source="")
        .order_by("source")
        .values_list("source", flat=True)
        .distinct()
    )
    if selected_source:
        jobs = jobs.filter(source=selected_source)
    

    filter_params = {}
    if query:
        filter_params["q"] = query

    if selected_location:
        filter_params["location"] = selected_location
    if selected_source:
        filter_params["source"] = selected_source

    filter_query = urlencode(filter_params)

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
            "selected_source": selected_source
        }
    )