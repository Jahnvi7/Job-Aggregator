import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")


def get_connection():
    return psycopg.connect(os.environ["DATABASE_URL"])


if __name__ == "__main__":
    with get_connection() as conn:
        conn.execute("INSERT INTO sources (name) VALUES (%s)", ("TestSource",))
        row = conn.execute(
            "SELECT name FROM sources WHERE name = %s", ("TestSource",)
        ).fetchone()
        print("Read back:", row[0])
        conn.rollback()  # don't keep test data