from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from .models import Job, Skill
from django.db.models import Count
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill, USER_SKILLS


# TODO: Skill Detail Page
#       Jobs By Skill Page
#       Related Skills

def skill_detail(request, skill_id):
    skill = get_object_or_404(Skill, pk=skill_id)
    jobs = skill.jobs.all()
    query = request.GET.get("q", "").strip()
    if query:
        jobs = jobs.filter(title__icontains=query)
    return render(request,
        "dashboard/skill_detail.html", 
        {
            "skill": skill, 
            "jobs": jobs,
            "query": query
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
    

    if query:
        jobs = jobs.filter(title__icontains=query)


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
    if highest_impact_skill:
        recommended_name, _ = highest_impact_skill
        recommended_skill = next(
            (skill for skill in skills if skill.name == recommended_name), 
            None
        )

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
            "recommended_skill": recommended_skill
        }
    )