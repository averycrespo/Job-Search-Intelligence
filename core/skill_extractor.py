SKILLS = [
    "Python", 
    "Java",
    "JavaScript", 
    "SQL", 
    "C++",
    "Docker", 
    "Kubernetes", 
    "AWS", 
    "React", 
    "Node", 
    "Angular", 
    "Vue", 
    "Terraform", 
    "Git",
    "React",
    "Tailwind",
    "REST",
    "Azure", 
    "AWS", 
    "Google Cloud", 
]

from collections import Counter

from dashboard.models import Job

def extract_skill_counts(jobs):
    counter = Counter()

    for job in Job.objects.all():
        description = job.description.lower()

        for skill in SKILLS:
            if skill.lower() in description:
                counter[skill] += 1

    return counter.most_common() 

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