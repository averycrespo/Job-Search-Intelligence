from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from .models import Job, Skill
from django.db.models import Count
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill, USER_SKILLS
from urllib.parse import urlencode

# TODO: Skill Detail Page
#       Jobs By Skill Page
#       Related Skills
# TODO:  
# py manage.py makemigrations dashboard
# py manage.py migrate 
# py manage.py test dashboard.tests


def skill_detail(request, skill_id):
    skill = get_object_or_404(Skill, pk=skill_id)
    jobs = skill.jobs.all()

    selected_location = request.GET.get("location", "")
    if selected_location:
        jobs = jobs.filter(location=selected_location)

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

    filter_params = {}
    if query:
        filter_params["q"] = query

    if selected_location:
        filter_params["location"] = selected_location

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

        # Potential skill coverage if user learned highest_impact_skill
        projected_skills = user_skills | {recommended_name.casefold()}
        projected_coverage = calculate_market_coverage_score(skill_counts, projected_skills)["coverage"]
        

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
            "filter_query": filter_query 
        }
    )