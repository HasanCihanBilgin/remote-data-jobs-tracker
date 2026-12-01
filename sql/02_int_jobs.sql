-- Intermediate: classify each job (role family, seniority, Turkey eligibility)
-- and annualize salaries so they are comparable.

CREATE OR REPLACE TABLE int_jobs AS
WITH activity AS (
    SELECT source, job_id,
           min(seen_date) AS first_seen,
           max(seen_date) AS last_seen,
           count(*)       AS days_seen
    FROM stg_sightings
    GROUP BY ALL
),
classified AS (
    SELECT
        j.*,
        lower(j.title) AS t,
        lower(j.location_raw) AS loc
    FROM stg_jobs j
)
SELECT
    c.source, c.job_id, c.title, c.company, c.url, c.published_at,
    c.employment_type, c.location_raw, c.tags, c.description,

    -- Role family, checked from most to least specific.
    CASE
        WHEN regexp_matches(t, 'analytics engineer')                                   THEN 'Analytics Engineer'
        WHEN regexp_matches(t, 'data engineer|etl |data platform|data pipeline')       THEN 'Data Engineer'
        WHEN regexp_matches(t, 'data scien|machine learning')                          THEN 'Data Scientist'
        WHEN regexp_matches(t, 'product analyst|growth analyst|product data')          THEN 'Product Analyst'
        WHEN regexp_matches(t, 'business intelligence|\bbi\b|power bi|tableau|reporting|dashboard')
                                                                                        THEN 'BI / Reporting'
        WHEN regexp_matches(t, 'data[a-z &/-]{0,25}analyst|analyst, data|analytics analyst|insights analyst|analytics specialist'
                             || '|data & analytics|data and analytics|marketing analyst|business data analyst'
                             || '|analytics (associate|consultant)|quantitative analyst')
                                                                                        THEN 'Data Analyst'
        ELSE 'Other'
    END AS role_family,

    -- Seniority: title keywords win, then the source's own label.
    CASE
        WHEN regexp_matches(t, '\b(junior|jr\.?|entry|intern|internship|graduate|trainee|associate)\b')
             OR seniority_raw LIKE '%entry%'                                            THEN 'Junior'
        WHEN regexp_matches(t, '\b(senior|sr\.?|lead|principal|staff|head|manager|director|architect)\b')
             OR regexp_matches(seniority_raw, 'senior|manager|director|executive')      THEN 'Senior'
        WHEN seniority_raw LIKE '%mid%' OR regexp_matches(t, '\b(ii|2)\b')             THEN 'Mid'
        ELSE 'Unspecified'
    END AS seniority,

    -- Can someone living in Turkey (UTC+3) apply?
    CASE
        WHEN c.timezones IS NOT NULL AND len(c.timezones) > 0
             AND NOT list_contains(c.timezones, 3.0)                                    THEN 'No'
        WHEN regexp_matches(loc, 'worldwide|anywhere|global|turkey|türkiye')            THEN 'Yes'
        WHEN regexp_matches(loc, 'emea|europe|\bcet\b|eu timezone')                     THEN 'Maybe'
        ELSE 'No'
    END AS turkey_eligible,

    c.salary_currency,
    c.salary_period,
    -- Annualize: hourly * 2080 h, monthly * 12, weekly * 52, daily * 260.
    round(
        ((coalesce(c.salary_min, c.salary_max) + coalesce(c.salary_max, c.salary_min)) / 2)
        * CASE c.salary_period
              WHEN 'hourly'  THEN 2080
              WHEN 'daily'   THEN 260
              WHEN 'weekly'  THEN 52
              WHEN 'monthly' THEN 12
              ELSE 1
          END
    ) AS salary_annual_mid,

    a.first_seen, a.last_seen, a.days_seen,
    a.last_seen = (SELECT max(seen_date) FROM stg_sightings) AS is_open
FROM classified c
LEFT JOIN activity a USING (source, job_id);
