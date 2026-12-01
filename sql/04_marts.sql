-- Marts: business-ready tables that the report and dashboards read from.

-- 1) Share of postings that mention each skill, per role family.
CREATE OR REPLACE TABLE mart_skill_demand AS
WITH totals AS (
    SELECT role_family, count(*) AS jobs
    FROM int_jobs WHERE role_family <> 'Other'
    GROUP BY ALL
),
mentions AS (
    SELECT role_family, skill, category, count(DISTINCT source || job_id) AS jobs_mentioning
    FROM int_job_skills
    GROUP BY ALL
)
SELECT
    m.role_family, m.skill, m.category, m.jobs_mentioning,
    t.jobs                                           AS total_jobs,
    round(100.0 * m.jobs_mentioning / t.jobs, 1)     AS pct_of_jobs
FROM mentions m
JOIN totals t USING (role_family)
ORDER BY m.role_family, pct_of_jobs DESC;

-- 2) Open roles a Turkey-based candidate can apply to, junior-friendly first.
CREATE OR REPLACE TABLE mart_turkey_open_jobs AS
SELECT
    title, company, role_family, seniority, turkey_eligible, location_raw,
    salary_annual_mid, salary_currency, first_seen, url, source
FROM int_jobs
WHERE role_family <> 'Other'
  AND turkey_eligible IN ('Yes', 'Maybe')
  AND is_open
ORDER BY
    CASE seniority WHEN 'Junior' THEN 1 WHEN 'Unspecified' THEN 2 WHEN 'Mid' THEN 3 ELSE 4 END,
    turkey_eligible DESC,  -- 'Yes' before 'Maybe'
    first_seen DESC;

-- 3) Salary benchmarks (USD only, to keep the comparison fair).
CREATE OR REPLACE TABLE mart_salary_benchmarks AS
SELECT
    role_family, seniority,
    count(*)                                         AS jobs_with_salary,
    round(quantile_cont(salary_annual_mid, 0.25))    AS p25_usd,
    round(median(salary_annual_mid))                 AS median_usd,
    round(quantile_cont(salary_annual_mid, 0.75))    AS p75_usd
FROM int_jobs
WHERE role_family <> 'Other'
  AND salary_currency = 'USD'
  AND salary_annual_mid BETWEEN 10000 AND 500000   -- drop obvious data-entry errors
GROUP BY ALL
HAVING count(*) >= 3
ORDER BY role_family, seniority;

-- 4) Market overview by role family.
CREATE OR REPLACE TABLE mart_role_overview AS
SELECT
    role_family,
    count(*)                                                     AS open_jobs,
    count(*) FILTER (WHERE seniority = 'Junior')                 AS junior_jobs,
    count(*) FILTER (WHERE turkey_eligible = 'Yes')              AS turkey_yes,
    count(*) FILTER (WHERE turkey_eligible = 'Maybe')            AS turkey_maybe,
    round(100.0 * count(*) FILTER (WHERE turkey_eligible <> 'No') / count(*), 1) AS pct_turkey_accessible
FROM int_jobs
WHERE role_family <> 'Other' AND is_open
GROUP BY ALL
ORDER BY open_jobs DESC;

-- 5) New postings per day (becomes a trend line as history builds up).
CREATE OR REPLACE TABLE mart_daily_new_postings AS
SELECT first_seen AS day, role_family, count(*) AS new_jobs
FROM int_jobs
WHERE role_family <> 'Other'
GROUP BY ALL
ORDER BY day, role_family;
