from dashboard.models import Job, Skill

SKILLS = [
    "Python",
    "Java",
    "JavaScript",
    "SQL",
    "AWS",
    "Azure",
    "Docker",
    "Terraform",
    "Django",
    "React",
    "Git"
]

def populate_job_skills():
    for job in Job.objects.all():
        job.skills.clear()
        extract_skills_for_job(job)

def extract_skills_for_job(job):
    description = job.description.lower()
    found_skills = []
    for skill_name in SKILLS:
        if skill_name.lower() in description:
            skill, _ = Skill.objects.get_or_create(name=skill_name)
            job.skills.add(skill)
            found_skills.append(skill_name)
    return found_skills


def extract_skills(description):
    found_skills = []
    description = description.lower()
    for skill in SKILLS:
        if skill.lower() in description:
            found_skills.append(skill)
    return found_skills


def sync_job_skills(job):

    found_skils = extract_skills(job.description)

    for skill_name in found_skills:
        skill, _ = Skill.objects.get_or_create(name=skill_name)
        job.skills.add(skill)
        return found_skills