CREATE OR REPLACE VIEW unique_jobs AS
SELECT DISTINCT ON (
    company_id,
    lower(trim(title)),
    lower(trim(coalesce(location, ''))),
    md5(coalesce(description, ''))
) *
FROM jobs
WHERE closed_at IS NULL
ORDER BY
    company_id,
    lower(trim(title)),
    lower(trim(coalesce(location, ''))),
    md5(coalesce(description, '')),
    id;