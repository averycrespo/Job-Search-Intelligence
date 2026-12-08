from collections import defaultdict
from itertools import combinations

def find_best_skill_pair(postings, user_skills):
    known_skills = {name.strip().casefold() for name in user_skills}
    postings_by_skill = defaultdict(set)
    skill_names = {}

    for job_id, skills in postings.items():
        for name in skills:
            key = name.strip().casefold()
            if not key or key in known_skills:
                continue

            postings_by_skill[key].add(job_id)
            skill_names.setdefault(key, name.strip())

    best_pair = None
    best_posting_ids = set()

    for first, second in combinations(sorted(postings_by_skill), 2):
        combined_ids = postings_by_skill[first] | postings_by_skill[second]
        if len(combined_ids) > len(best_posting_ids):
            best_pair = (first, second)
            best_posting_ids = combined_ids

    if best_pair is None:
        return None

    first, second = best_pair

    most_common = sorted( postings_by_skill, key=lambda key: ( -len( postings_by_skill[key] ), key ), )[:2]

    common_first, common_second = most_common
    common_posting_ids = ( postings_by_skill[ common_first ] | postings_by_skill[ common_second] )


    return {
        "skills": (skill_names[first], skill_names[second]),
        "individual_counts": (
            len(postings_by_skill[first]),
            len(postings_by_skill[second]),
        ),
        "posting_count": len(best_posting_ids),
        "posting_ids": sorted(best_posting_ids),
        "total_postings": len(postings),
        "most_common": {
            "skills": (skill_names[common_first], skill_names[common_second]),
            "posting_count": len(common_posting_ids),
        }
    }