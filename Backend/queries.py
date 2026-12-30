from psycopg.rows import dict_row
from db import get_connection
import re

def search_jobs(keyword, location, remote, posted_after, limit, offset):
    conditions = []
    params = []

    if keyword:
        conditions.append("j.title ILIKE %s")
        params.append(f"%{keyword}%")
    if location:
        conditions.append("j.location ~* %s")
        params.append(rf"(^|[^[:alnum:]]){re.escape(location)}($|[^[:alnum:]])")
    if remote is not None:
        conditions.append("j.remote = %s")
        params.append(remote)
    if posted_after:
        conditions.append("j.posted_date >= %s")
        params.append(posted_after)

    where = "WHERE " + " AND ".join(conditions) if conditions else ""

    with get_connection() as conn:
        cur = conn.cursor(row_factory=dict_row)

        total = cur.execute(
            f"SELECT COUNT(*) AS total FROM unique_jobs j {where}", params
        ).fetchone()["total"]

        rows = cur.execute(
            f"""
            SELECT j.id, j.title, c.name AS company, s.name AS source,
                   j.location, j.remote, j.posted_date, j.apply_url,
                   j.department, j.employment_type
            FROM unique_jobs j
            JOIN companies c ON c.id = j.company_id
            JOIN sources s ON s.id = j.source_id
            {where}
            ORDER BY j.posted_date DESC NULLS LAST, j.id DESC
            LIMIT %s OFFSET %s
            """,
            params + [limit, offset],
        ).fetchall()

    return total, rows

def get_job(job_id):
    with get_connection() as conn:
        cur = conn.cursor(row_factory=dict_row)
        return cur.execute(
            """
            SELECT j.id, j.title, c.name AS company, s.name AS source,
                   j.location, j.remote, j.posted_date, j.apply_url,
                   j.department, j.employment_type, j.description
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            JOIN sources s ON s.id = j.source_id
            WHERE j.id = %s AND j.closed_at IS NULL
            """,
            (job_id,),
        ).fetchone()

COMPANY_SELECT = """
    SELECT c.id, c.name, s.name AS source
    FROM companies c
    JOIN sources s ON s.id = c.source_id
"""

def list_companies():
    with get_connection() as conn:
        cur = conn.cursor(row_factory=dict_row)
        return cur.execute(COMPANY_SELECT + " ORDER BY c.name").fetchall()

def get_company(company_id):
    with get_connection() as conn:
        cur = conn.cursor(row_factory=dict_row)
        return cur.execute(
            COMPANY_SELECT + " WHERE c.id = %s", (company_id,)
        ).fetchone()