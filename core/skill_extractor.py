SKILLS = [
    "Python", 
    "Java",
    "JavaScript", 
    "SQL", 
    "C++",
    "Docker", 
    "Kubernetes", 
    "React", 
    "Node", 
    "Angular", 
    "Vue", 
    "Terraform", 
    "Git",
    "Tailwind",
    "REST",
    "Azure", 
    "AWS", 
    "EKS",
    "EC2",
    "S3", 
    "Lambda",
    "Google Cloud", 
    "C#", 
    "Spring",
    "TypeScript", 
    ".NET", 
    "PostgreSQL",
    "SQLite", 
    "MySQL", 
    "NumPY",
    "pandas",
    "Spark", 
    "PySpark",
    "PyTorch",
    "API", 
    "DynamoDB", 
    "ECS", 
    "JSON", 
    "CI/CD", 
    "LLM", 
    "AI", 
    "FastAPI",
    "Flask", 
    "Django",
    "Plotly", 
    "R", 
    "Go", 
    "C", 
    "Perl", 
    "Ruby",
    "SOAP", 
    "PHP",
    "UI",
    "UX",
    "ML",
    ""
]

from collections import Counter
from django.db.models import Count
from dashboard.models import Job, Skill
import re

def extract_skill_counts():
    skills = (
        Skill.objects
        .annotate(
            job_count=Count("jobs")
        )
        .order_by("-job_count")
    )
    return [(skill.name, skill.job_count) for skill in skills]

def get_top_companies(jobs):
    counter = Counter()

    for job in jobs:
        counter[job.company] += 1

    return counter.most_common()

def get_top_locations(jobs):
    counter = Counter()

    for job in jobs:
        counter[job.location] += 1

    return counter.most_common()

# Generic function for list of items
def get_top_values(items, extractor, limit=10):
    counter = Counter()

    for item in items:
        counter[extractor(item)] += 1
    
    return counter.most_common(limit)