"""Shared helpers and the common job schema every source maps into."""
from __future__ import annotations

import html
import re
import time

import requests

USER_AGENT = "job-market-tracker/0.1 (open-source portfolio project)"

# Coarse title filter applied at ingestion time so we only store data roles.
# Fine-grained classification (role family, seniority) happens later in SQL.
DATA_ROLE_PATTERN = re.compile(
    r"data|analytics|analyst|business intelligence|\bbi\b|insights|reporting",
    re.IGNORECASE,
)

# Analyst titles that are usually NOT data roles (unless "data" is also in the title).
NON_DATA_ANALYST = re.compile(
    r"behavior analyst|security analyst|soc analyst|intelligence analyst|"
    r"credit analyst|legal analyst|imagery analyst|threat",
    re.IGNORECASE,
)

JOB_FIELDS = [
    "source", "job_id", "title", "company", "url", "published_at",
    "employment_type", "seniority_raw", "location_raw", "timezones",
    "salary_min", "salary_max", "salary_currency", "salary_period",
    "tags", "description",
]


def is_data_role(title: str) -> bool:
    if not title or not DATA_ROLE_PATTERN.search(title):
        return False
    if NON_DATA_ANALYST.search(title) and "data" not in title.lower():
        return False
    return True


def html_to_text(raw: str | None) -> str:
    """Strip HTML tags and collapse whitespace."""
    if not raw:
        return ""
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", raw, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", text)).strip()


def get_json(url: str, params: dict | None = None, retries: int = 3) -> dict | list:
    """GET with a polite User-Agent and simple retry/backoff."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(
                url, params=params, timeout=30, headers={"User-Agent": USER_AGENT}
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")
