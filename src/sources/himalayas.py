"""Himalayas.app public jobs API (https://himalayas.app/jobs/api).

Attribution: job data from Himalayas; every record keeps the original job URL.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

from .common import get_json, html_to_text, is_data_role

SEARCH_URL = "https://himalayas.app/jobs/api/search"
SEARCH_TERMS = [
    "data analyst",
    "analytics engineer",
    "business intelligence",
    "data engineer",
    "product analyst",
    "reporting analyst",
]
MAX_PAGES_PER_TERM = 10  # 20 jobs per page
REQUEST_DELAY_SEC = 1.0  # be polite to a free API


def _to_iso(epoch: str | int | None) -> str | None:
    if not epoch:
        return None
    return datetime.fromtimestamp(int(epoch), tz=timezone.utc).isoformat()


def _normalize(job: dict) -> dict:
    locations = job.get("locationRestrictions") or []
    return {
        "source": "himalayas",
        "job_id": job["guid"],
        "title": job.get("title", "").strip(),
        "company": job.get("companyName"),
        "url": job.get("applicationLink") or job["guid"],
        "published_at": _to_iso(job.get("pubDate")),
        "employment_type": job.get("employmentType"),
        "seniority_raw": ", ".join(job.get("seniority") or []),
        # An empty restriction list means the job is open worldwide.
        "location_raw": ", ".join(locations) if locations else "Worldwide",
        "timezones": job.get("timezoneRestrictions") or [],
        "salary_min": job.get("minSalary"),
        "salary_max": job.get("maxSalary"),
        "salary_currency": job.get("currency"),
        "salary_period": job.get("salaryPeriod"),
        "tags": ", ".join(job.get("categories") or []),
        "description": html_to_text(job.get("description")),
    }


def fetch() -> list[dict]:
    jobs: dict[str, dict] = {}
    for term in SEARCH_TERMS:
        for page in range(1, MAX_PAGES_PER_TERM + 1):
            data = get_json(SEARCH_URL, params={"q": term, "page": page})
            batch = data.get("jobs", [])
            for raw in batch:
                if raw.get("guid") and is_data_role(raw.get("title", "")):
                    jobs[raw["guid"]] = _normalize(raw)
            time.sleep(REQUEST_DELAY_SEC)
            if len(batch) < 20:
                break
    return list(jobs.values())
