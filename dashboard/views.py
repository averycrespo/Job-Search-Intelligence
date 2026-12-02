from django.shortcuts import render
from django.http import HttpResponse
from .models import Job
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations
from core.skill_gap import find_skill_gaps, calculate_skill_coverage, calculate_market_coverage_score, find_highest_impact_skill

# Create your views here.
def home(request):
    jobs = Job.objects.all()
    skill_counts = extract_skill_counts(jobs)
    top_companies = get_top_companies(jobs)
    top_locations = get_top_locations(jobs)
    skill_gaps = find_skill_gaps(skill_counts)
    coverage_data = calculate_skill_coverage(skill_counts)
    market_coverage = calculate_market_coverage_score(skill_counts)
    highest_impact_skill = find_highest_impact_skill(skill_counts)

    return render(request,"dashboard/home.html",
        {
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