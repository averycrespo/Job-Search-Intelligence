def rank_jobs_by_skill_fit(postings, user_skills):
    known_skills = {name.strip().casefold() for name in user_skills}
    results = []

    for job_id, skill_names in postings.items():
        detected = {}

        for name in skill_names:
            label = name.strip()
            if label:
                detected.setdefault(label.casefold(), label)

        matched = []
        missing = []

        for key in sorted(detected):
            if key in known_skills:
                matched.append(detected[key])
            else:
                missing.append(detected[key])

        detected_count = len(detected)
        matched_count = len(matched)
        match_share = matched_count / detected_count if detected else None

        results.append({
            "job_id": job_id,
            "matched_skills": matched,
            "missing_skills": missing,
            "matched_count": matched_count,
            "detected_count": detected_count,
            "match_share": match_share,
        })

    return sorted(
                results,
                key=lambda row: (
                row["match_share"] is None,
                -(row["match_share"] or 0),
                -row["matched_count"],
                row["job_id"]
            ),
        )
    