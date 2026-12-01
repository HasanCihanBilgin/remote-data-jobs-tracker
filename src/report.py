"""Write reports/latest.md from the mart tables."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse.duckdb"
REPORT_PATH = ROOT / "reports" / "latest.md"


def md_table(con: duckdb.DuckDBPyConnection, query: str) -> str:
    rel = con.sql(query)
    cols, rows = rel.columns, rel.fetchall()
    if not rows:
        return "_No data yet._\n"
    fmt = lambda v: "" if v is None else (f"{v:,.0f}" if isinstance(v, float) and v >= 1000 else str(v))
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v).replace("|", "/") for v in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def main() -> int:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    total, days = con.sql(
        "SELECT count(*), count(DISTINCT first_seen) FROM int_jobs WHERE role_family <> 'Other'"
    ).fetchall()[0]
    sections = [
        f"# Remote Data Job Market Report\n",
        f"_Generated {date.today().isoformat()} · {total:,} data roles tracked over {days} day(s). "
        "Sources: [Himalayas](https://himalayas.app), [Remote OK](https://remoteok.com)._\n",
        "## Market overview (open roles)\n",
        md_table(con, "SELECT * FROM mart_role_overview"),
        "## Top 15 skills for Data Analyst roles\n",
        md_table(con, """
            SELECT skill, category, jobs_mentioning, pct_of_jobs AS "% of jobs"
            FROM mart_skill_demand WHERE role_family = 'Data Analyst'
            ORDER BY pct_of_jobs DESC LIMIT 15"""),
        "## Skill demand across role families (% of postings)\n",
        md_table(con, """
            PIVOT (SELECT role_family, skill, pct_of_jobs FROM mart_skill_demand
                   WHERE skill IN ('SQL','Python','Excel','Power BI','Tableau','dbt','Snowflake','Airflow','Statistics'))
            ON skill USING first(pct_of_jobs) GROUP BY role_family ORDER BY role_family"""),
        "## Salary benchmarks (USD, annualized)\n",
        md_table(con, "SELECT * FROM mart_salary_benchmarks"),
        "## Open roles a Turkey-based candidate can apply to\n",
        md_table(con, """
            SELECT '[' || replace(title, '|', '/') || '](' || url || ')' AS role, company,
                   role_family, seniority, turkey_eligible AS eligible, first_seen
            FROM mart_turkey_open_jobs LIMIT 30"""),
    ]
    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(sections))
    print(f"wrote {REPORT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
