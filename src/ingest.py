"""Fetch today's jobs from every source and append them to the raw data layer.

Storage layout (all files are committed to git, so history accumulates daily):
  data/raw/jobs/YYYY-MM-DD.jsonl.gz      full details, only for jobs seen for the first time
  data/raw/sightings/YYYY-MM-DD.csv      (source, job_id, seen_date) for every job seen that day

Keeping details only once keeps the repo small, while sightings let us measure
how long each posting stays open.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from datetime import date
from pathlib import Path

import duckdb

from .sources import himalayas, remoteok

ROOT = Path(__file__).resolve().parent.parent
JOBS_DIR = ROOT / "data" / "raw" / "jobs"
SIGHTINGS_DIR = ROOT / "data" / "raw" / "sightings"
SOURCES = {"himalayas": himalayas, "remoteok": remoteok}


def known_job_keys() -> set[tuple[str, str]]:
    """(source, job_id) pairs already stored in earlier detail files."""
    if not any(JOBS_DIR.glob("*.jsonl.gz")):
        return set()
    rows = duckdb.sql(
        f"SELECT DISTINCT source, job_id FROM read_json_auto('{JOBS_DIR}/*.jsonl.gz')"
    ).fetchall()
    return {(s, j) for s, j in rows}


def main() -> int:
    today = date.today().isoformat()
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    SIGHTINGS_DIR.mkdir(parents=True, exist_ok=True)

    fetched: list[dict] = []
    for name, module in SOURCES.items():
        try:
            jobs = module.fetch()
            print(f"[{name}] {len(jobs)} data jobs fetched")
            fetched.extend(jobs)
        except Exception as exc:  # one broken source should not stop the others
            print(f"[{name}] FAILED: {exc}", file=sys.stderr)

    if not fetched:
        print("No jobs fetched from any source; nothing written.", file=sys.stderr)
        return 1

    known = known_job_keys()
    new_jobs = [j for j in fetched if (j["source"], j["job_id"]) not in known]

    jobs_file = JOBS_DIR / f"{today}.jsonl.gz"
    # Append mode so running twice on the same day doesn't lose data.
    with gzip.open(jobs_file, "at", encoding="utf-8") as fh:
        for job in new_jobs:
            fh.write(json.dumps({**job, "first_seen": today}, ensure_ascii=False) + "\n")

    sightings_file = SIGHTINGS_DIR / f"{today}.csv"
    seen = {(j["source"], j["job_id"]) for j in fetched}
    if sightings_file.exists():
        with sightings_file.open() as fh:
            seen |= {(r["source"], r["job_id"]) for r in csv.DictReader(fh)}
    with sightings_file.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["source", "job_id", "seen_date"])
        writer.writerows(sorted((s, j, today) for s, j in seen))

    print(f"{len(new_jobs)} new jobs, {len(seen)} sightings written for {today}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
