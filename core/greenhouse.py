import json
import re
from html import unescape
from urllib.parse import quote
from urllib.request import urlopen

from django.utils.html import strip_tags

def description_text(content):
    if not isinstance(content, str):
        return "" 
    
    html = unescape(content)
    html = re.sub(
        r"<br\b[^>]*>|</(?:p|div|li|h[1-6])\s*>",
        "\n",
        html,
        flags=re.IGNORECASE,
    )
    return unescape(strip_tags(html)).strip()

def fetch_greenhouse_jobs(board_token, company):
    token = quote(board_token, safe="")
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"

    with urlopen(url, timeout=20) as response:
        payload = json.load(response)

        postings = payload.get("jobs") if isinstance(payload, dict) else None
        if not isinstance(postings, list):
            raise ValueError("Greenhouse response did not contain a jobs list.")

        rows = []
        for posting in postings:
            if not isinstance(posting, dict):
                raise ValueError("Greenhouse returned an invalid posting.")
            if posting.get("internal_job_id") is None:
                continue

            location = posting.get("location")
            rows.append({
                "title": posting.get("title", ""),
                "company": company,
                "location": location.get("name", "") if isinstance(location, dict) else None,
                "description": description_text(posting.get("content")),
                "url": posting.get("absolute_url", ""),
                "source": f"Greenhouse/{board_token}",
            })

        return rows