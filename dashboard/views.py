from django.shortcuts import render
from django.http import HttpResponse
from .models import Job
from core.skill_extractor import extract_skill_counts, get_top_companies, get_top_locations

# Create your views here.
def home(request):
    jobs = Job.objects.all()
    skill_counts = extract_skill_counts(jobs)
    top_companies = get_top_companies(jobs)
    top_locations = get_top_locations(jobs)

    return render(request,"dashboard/home.html",
    {
        "jobs": jobs,
        "skill_counts": skill_counts,
        "top_companies": top_companies,
        "top_locations": top_locations
    }
    
    )