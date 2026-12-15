-- Repeat a print job
SELECT job_key FROM jobs
WHERE site_key = :site AND owner_key = :actor
  AND job_key = :job AND owner_key IS NOT NULL
