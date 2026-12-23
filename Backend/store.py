from db import get_connection
import logging

UPSERT_SOURCE = """
    INSERT INTO sources (name) VALUES (%s)
    ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
    RETURNING id
"""

UPSERT_COMPANY = """
    INSERT INTO companies (name, source_id, board) VALUES (%s, %s, %s)
    ON CONFLICT (name) DO UPDATE
    SET source_id = EXCLUDED.source_id, board = EXCLUDED.board
    RETURNING id
"""

CLOSE_MISSING_JOBS = """
    UPDATE jobs SET closed_at = NOW()
    WHERE company_id = %s AND closed_at IS NULL
      AND NOT (external_id = ANY(%s::text[]))
"""

UPSERT_JOB = """
    INSERT INTO jobs (
        company_id, source_id, external_id, title, location, remote,
        posted_date, apply_url, department, employment_type,
        description, scraped_at
    ) VALUES (
        %(company_id)s, %(source_id)s, %(external_id)s, %(title)s,
        %(location)s, %(remote)s, %(posted_date)s, %(apply_url)s,
        %(department)s, %(employment_type)s, %(description)s, %(scraped_at)s
    )
    ON CONFLICT (source_id, company_id, external_id) DO UPDATE SET
        title = EXCLUDED.title,
        location = EXCLUDED.location,
        remote = EXCLUDED.remote,
        posted_date = EXCLUDED.posted_date,
        apply_url = EXCLUDED.apply_url,
        department = EXCLUDED.department,
        employment_type = EXCLUDED.employment_type,
        description = EXCLUDED.description,
        scraped_at = EXCLUDED.scraped_at,
        closed_at = NULL
"""

def save_jobs_to_db(companies, jobs, complete_companies):
    with get_connection() as conn:
        ids = {}
        for company in companies:
            source_id = conn.execute(UPSERT_SOURCE, (company["source"],)).fetchone()[0]
            company_id = conn.execute(
                UPSERT_COMPANY, (company["name"], source_id, company["board"])
            ).fetchone()[0]
            ids[company["name"]] = (company_id, source_id)

        rows = []
        for job in jobs:
            company_id, source_id = ids[job["company"]]
            rows.append({**job, "company_id": company_id, "source_id": source_id})

        with conn.cursor() as cur:
            cur.executemany(UPSERT_JOB, rows)
        closed = 0
        for name in complete_companies:
            company_id = ids[name][0]
            seen = [job["external_id"] for job in jobs if job["company"] == name]
            closed += conn.execute(CLOSE_MISSING_JOBS, (company_id, seen)).rowcount
        logging.info("Closed: %s", closed)

    logging.info("Saved to database: %s", len(rows))