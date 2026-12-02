from django.shortcuts import redirect, render
from django.http import HttpResponse
from .models import Job
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill, USER_SKILLS

# Create your views here.
def home(request):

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
    # -----------------------------------------------


    # --------- User Query for Job Listings --------- 
    query = request.GET.get("q", "").strip()
    jobs = Job.objects.all()

    if query:
        jobs = jobs.filter(title__icontains=query)
    # -----------------------------------------------

    skill_counts = extract_skill_counts(jobs)
    top_companies = get_top_companies(jobs)
    top_locations = get_top_locations(jobs)
    skill_gaps = find_skill_gaps(skill_counts, user_skills)
    coverage_data = calculate_skill_coverage(skill_counts, user_skills)
    market_coverage = calculate_market_coverage_score(skill_counts, user_skills)
    highest_impact_skill = find_highest_impact_skill(skill_counts, user_skills)

    return render(request,"dashboard/home.html",
        {
            "query": query,
            "skills_text": ", ".join(saved_skills),
            "jobs": jobs,
            "skill_counts": skill_counts,
            "top_companies": top_companies,
            "top_locations": top_locations,
            "skill_gaps": skill_gaps,
            "coverage_data": coverage_data, 
            "market_coverage": market_coverage,
            "highest_impact_skill": highest_impact_skill
        }
    )