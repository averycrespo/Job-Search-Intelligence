def compare_skill_snapshots(older, newer, skill_name):
    target = skill_name.strip().casefold()

    def matching_ids(snapshot):
        return {
            job_id
            for job_id, skill_names in snapshot.items()
            if any(name.casefold() == target for name in skill_names)
        }

    older_ids = set(older)
    newer_ids = set(newer)
    continuing_ids = older_ids & newer_ids

    older_matches = matching_ids(older)
    newer_matches = matching_ids(newer)

    return {
        "older_total": len(older),
        "newer_total": len(newer),
        "older_count": len(older_matches),
        "newer_count": len(newer_matches),
        "new_postings_with_skill": sorted(newer_matches - older_ids),
        "removed_postings_with_skill": sorted(older_matches - newer_ids),
        "continuing_postings_gained_skill": sorted(
            continuing_ids & (newer_matches - older_matches)
        ),
        "continuing_postings_lost_skill": sorted(
            continuing_ids & (older_matches - newer_matches)
        ),
    }