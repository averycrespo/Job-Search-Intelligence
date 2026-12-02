# Value set to what is considered a skill gap (subject to change)
ARBITRARY_THRESHOLD_FOR_SKILL_GAPS = 3

# Generic hard-coded user skills
USER_SKILLS = {
    "Python", "Java", "SQL", "Django", "Git", "Terraform", "Pandas"
}

# TODO: Long-term goal: remove hard-coded user skill and make it into a UserProfile object class UserProfile(models.Model)
# or similar strucuture creation with uploaded resume data 



# Find skill gaps based on user's skills and what is missing in the job listing
def find_skill_gaps(skill_counts, user_skills):
    gaps = []
    for skill, count in skill_counts:
        if skill.casefold() not in user_skills and count >= ARBITRARY_THRESHOLD_FOR_SKILL_GAPS:
            gaps.append(
                {
                    "skill": skill, 
                    "count": count
                }
        )
    return gaps



# Calculate skill coverage based upon user's skill versus total skills in job listings
def calculate_skill_coverage(skill_counts, user_skills):
    matching_skills = [
        skill
        for skill, count in skill_counts
        if skill.casefold() in user_skills
    ]

    total_skills = len(skill_counts)
    matched_count = len(matching_skills)

    coverage = (matched_count / total_skills) * 100 if total_skills > 0 else 0

    return {
        "coverage": round(coverage, 1),
        "matched_skills": matching_skills
    }

# Calculate the market coverage scored based on user's skills and total demand
# Weight upon the frequency of each skill rather than each skill being equally important
def calculate_market_coverage_score(skill_counts, user_skills):
    matched_skills = [
        skill
        for skill, count in skill_counts
        if skill.casefold() in user_skills
    ]

    total_demand = sum(
        count
        for skill, count in skill_counts
    )

    matched_demand = sum(
        count
        for skill, count in skill_counts
        if skill.casefold() in user_skills
    )

    coverage = (
        matched_demand / total_demand
    ) * 100 if total_demand > 0 else 0

    return {
        "coverage": round(coverage, 1),
        "matched_demand": matched_demand,
        "total_demand": total_demand,
        "matched_skills": matched_skills
    }

# Return the skill with the highest impact that is missing from the user's skill
def find_highest_impact_skill(skill_counts, user_skills):
    missing_skills = [
        (skill, count)
        for skill, count in skill_counts
        if skill.casefold() not in user_skills
    ]

    return max(
        missing_skills,
        key=lambda x: x[1],
        default=None # Default when no detected skills / all are present
    )