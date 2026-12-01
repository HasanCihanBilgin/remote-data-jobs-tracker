-- Staging: one clean row per job, plus one row per daily sighting.

CREATE OR REPLACE TABLE stg_jobs AS
SELECT
    source,
    job_id,
    trim(title)                                   AS title,
    company,
    url,
    TRY_CAST(published_at AS TIMESTAMPTZ)         AS published_at,
    employment_type,
    lower(coalesce(seniority_raw, ''))            AS seniority_raw,
    coalesce(location_raw, 'Worldwide')           AS location_raw,
    TRY_CAST(timezones AS DOUBLE[])               AS timezones,
    TRY_CAST(salary_min AS DOUBLE)                AS salary_min,
    TRY_CAST(salary_max AS DOUBLE)                AS salary_max,
    upper(salary_currency)                        AS salary_currency,
    lower(salary_period)                          AS salary_period,
    coalesce(tags, '')                            AS tags,
    coalesce(description, '')                     AS description,
    CAST(first_seen AS DATE)                      AS first_seen
FROM read_json_auto('data/raw/jobs/*.jsonl.gz', union_by_name = true)
-- A job can only appear in one detail file, but guard against re-runs anyway.
QUALIFY row_number() OVER (PARTITION BY source, job_id ORDER BY first_seen) = 1;

CREATE OR REPLACE TABLE stg_sightings AS
SELECT DISTINCT source, CAST(job_id AS VARCHAR) AS job_id, CAST(seen_date AS DATE) AS seen_date
FROM read_csv('data/raw/sightings/*.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_skills AS
SELECT * FROM read_csv('seeds/skills.csv', header = true, delim = ',', quote = '"', all_varchar = true);
