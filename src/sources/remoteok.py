"""Remote OK public API (https://remoteok.com/api).

Attribution: job data from Remote OK; every record links back to the Remote OK job page.
The feed returns the ~100 most recent jobs, so running daily builds history over time.
"""
from __future__ import annotations

from .common import get_json, html_to_text, is_data_role

API_URL = "https://remoteok.com/api"


def _normalize(job: dict) -> dict:
    salary_min = job.get("salary_min") or None
    salary_max = job.get("salary_max") or None
    return {
        "source": "remoteok",
        "job_id": str(job["id"]),
        "title": (job.get("position") or "").strip(),
        "company": job.get("company"),
        "url": job.get("url"),
        "published_at": job.get("date"),
        "employment_type": None,
        "seniority_raw": "",
        "location_raw": job.get("location") or "Worldwide",
        "timezones": [],
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_currency": "USD" if salary_min or salary_max else None,
        "salary_period": "annual" if salary_min or salary_max else None,
        "tags": ", ".join(job.get("tags") or []),
        "description": html_to_text(job.get("description")),
    }


def fetch() -> list[dict]:
    data = get_json(API_URL)
    # The first element is a legal/metadata notice, not a job.
    return [
        _normalize(j)
        for j in data
        if isinstance(j, dict) and j.get("id") and is_data_role(j.get("position", ""))
    ]
