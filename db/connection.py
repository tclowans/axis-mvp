import os
from dotenv import load_dotenv
import psycopg2
import psycopg2.extras

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

_PARAMS = dict(
    host=os.environ.get("DB_HOST", "aws-1-us-west-2.pooler.supabase.com"),
    port=int(os.environ.get("DB_PORT", 6543)),
    dbname=os.environ.get("DB_NAME", "postgres"),
    user=os.environ.get("DB_USER", "postgres.zabyuxudqhvstdhhhcnk"),
    password=os.environ.get("DB_PASS", "P_2dwd-R.b%YG84"),
)


def get_conn():
    return psycopg2.connect(**_PARAMS)


def log_run(source: str, count: int, status: str = "success", error: str = None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ingestion_log (source, completed_at, record_count, status, error_message)
                VALUES (%s, now(), %s, %s, %s)
            """, (source, count, status, error))
        conn.commit()
