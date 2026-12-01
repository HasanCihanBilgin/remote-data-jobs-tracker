# Remote Data Job Market Tracker

An automated pipeline that collects **remote data-role job postings every day**, classifies them,
extracts the skills employers ask for, and answers one practical question:

> *Which remote data jobs can a candidate based in Turkey actually apply to, and what skills do they need?*

📄 **Latest report:** [`reports/latest.md`](reports/latest.md) (refreshed daily by GitHub Actions)

---

## Key findings (first snapshot, 1 Dec 2026 · 711 data roles)

- **Only ~1–3% of "remote" data roles are open to applicants in Turkey.** Most "remote" jobs are
  restricted to the US (≈46%) or to specific countries. *Remote doesn't mean worldwide.*
- **SQL is the one non-negotiable skill:** it appears in 71% of Data Analyst postings and 92% of
  Analytics Engineer postings.
- **Power BI (41%) is now ahead of Tableau (38%)** for Data Analyst roles.
- **Analytics Engineers are expected to know dbt (59%)**. It's the clearest signal separating that role from analysts.
- **Junior roles are rare:** about 13% of Data Analyst postings, and almost none for engineering roles.
- Median annualized salary for junior Data Analysts (USD postings): **~$84K**, mostly US-based roles.

*These numbers come from a single day's snapshot. They become trends as daily history accumulates.*

---

## Architecture

```mermaid
flowchart LR
    A[Himalayas API] --> C[ingest.py]
    B[Remote OK API] --> C
    C -->|new jobs only| D[(data/raw/jobs/*.jsonl.gz)]
    C -->|daily sightings| E[(data/raw/sightings/*.csv)]
    D --> F[DuckDB warehouse]
    E --> F
    S[seeds/skills.csv] --> F
    F --> G[staging → intermediate → marts SQL]
    G --> H[reports/latest.md]
    I[GitHub Actions · daily cron] -.runs.-> C
```

| Layer | Tables | Purpose |
|---|---|---|
| **Staging** | `stg_jobs`, `stg_sightings`, `stg_skills` | Typed, deduplicated raw data |
| **Intermediate** | `int_jobs`, `int_job_skills` | Role family, seniority, Turkey eligibility, annualized salary, skill mentions |
| **Marts** | `mart_role_overview`, `mart_skill_demand`, `mart_salary_benchmarks`, `mart_turkey_open_jobs`, `mart_daily_new_postings` | Business-ready answers |

**Design choices**
- **Incremental storage:** full job details are stored only the first day a job is seen, and every later
  day only records a lightweight *sighting*. The repo stays small, and we can still measure how long
  postings stay open.
- **Warehouse is rebuilt from raw files** on every run (`data/warehouse.duckdb` is not committed), so the
  SQL logic can change without migrations.
- **Rule-based classification in SQL** (`sql/02_int_jobs.sql`) keeps every decision transparent and easy to audit.

## Turkey eligibility logic

| Result | Rule |
|---|---|
| `Yes` | Location is worldwide/anywhere **or** lists Turkey, **and** any timezone restriction includes UTC+3 |
| `Maybe` | Location says EMEA / Europe without a country list (often open to non-EU contractors, so check the posting) |
| `No` | Restricted to countries or timezones that exclude Turkey |

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.pipeline          # ingest → transform → report
```

Explore the warehouse yourself:

```bash
duckdb data/warehouse.duckdb "SELECT * FROM mart_skill_demand WHERE role_family = 'Data Analyst' LIMIT 10"
```

## Project structure

```
src/
  sources/        one module per job board, all mapping to a common schema
  ingest.py       fetch + incremental raw storage
  transform.py    runs sql/*.sql in order against DuckDB
  report.py       renders reports/latest.md from the marts
  pipeline.py     runs all three steps
sql/              staging → intermediate → marts
seeds/skills.csv  skill dictionary (regex patterns), easy to extend
```

## Limitations

- Skill detection is keyword-based: it can't tell "SQL required" from "SQL nice to have".
- Search results come from each board's own relevance ranking, so they are a sample, not a census of the market.
- Salary benchmarks only use postings that publish a USD salary, which skews toward US companies.

## Roadmap

- [ ] Migrate SQL models to **dbt** (tests, docs, lineage)
- [ ] Interactive dashboard (Power BI / Streamlit)
- [ ] Trend analysis once 30+ days of history exist (time-to-fill, skill trends)
- [ ] Add more sources and deduplicate cross-posted jobs

## Data sources & attribution

Job data comes from the public APIs of [Himalayas](https://himalayas.app) and [Remote OK](https://remoteok.com).
Every record links back to the original posting. Please follow each provider's API terms if you fork this project.
The pipeline calls each API once a day with a polite request rate.
