-- Intermediate: which skills each job mentions (title + tags + description).

CREATE OR REPLACE TABLE int_job_skills AS
SELECT
    j.source, j.job_id, j.role_family, j.seniority, j.turkey_eligible,
    s.skill, s.category
FROM int_jobs j
JOIN stg_skills s
  ON regexp_matches(j.title || ' ' || j.tags || ' ' || j.description, s.pattern)
WHERE j.role_family <> 'Other';
