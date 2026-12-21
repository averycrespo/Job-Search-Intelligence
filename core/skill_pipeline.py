from dashboard.models import Job, Skill
from core.skill_extractor import SKILLS
import re
SKILL_DETECTOR_VERSION = "1"

def populate_job_skills():
    for job in Job.objects.all():
        sync_job_skills(job)

def extract_skills_for_job(job):
    description = job.description.lower()
    found_skills = []
    for skill_name in SKILLS:
        if skill_name.lower() in description:
            skill, _ = Skill.objects.get_or_create(name=skill_name)
            job.skills.add(skill)
            found_skills.append(skill_name)
    return found_skills


# Stricter matching rules for specific technologies
SPECIAL_SKILL_PATTERNS = {
    "Go": re.compile(
        r"(?<!\w)(?:Golang|Go\s+(?:programming|developer|engineer|language))(?!\w)",
        re.IGNORECASE,
    ),
    "R": re.compile(r"(?<![\w&])R(?![\w&])"),
    "C": re.compile(r"(?<!\w)C(?![\w+#])"),
}

def extract_skills(description):
    found_skills = []

    for skill_name in SKILLS:
        special_pattern = SPECIAL_SKILL_PATTERNS.get(skill_name)

        if special_pattern is not None:
            match = special_pattern.search(description)
        else:
            pattern = rf"(?<!\w){re.escape(skill_name)}(?!\w)"
            match = re.search(pattern, description, flags=re.IGNORECASE)

        if match:
            found_skills.append(skill_name)

    return found_skills


def sync_job_skills(job):

    found_skills = extract_skills(job.description)
    skill_objects = []

    for skill_name in found_skills:
        skill, _ = Skill.objects.get_or_create(name=skill_name)
        skill_objects.append(skill)

    job.skills.set(skill_objects)
    return found_skills