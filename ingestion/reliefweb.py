"""
Source: ReliefWeb Intel Feed
ID in inventory: RELIEFWEB-HTI
Cadence: daily
"""

import logging
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "reliefweb"

API_URL = "https://api.reliefweb.int/v2/reports"


def run():
    resp = httpx.post(
        API_URL,
        params={"appname": "axis-mvp"},
        json={
            "filter": {"field": "country.iso3", "value": "HTI"},
            "limit": 50,
            "sort": ["date:desc"],
            "fields": {"include": ["title", "date", "source", "theme", "format", "url", "body"]},
        },
        timeout=30,
    )
    resp.raise_for_status()
    items = resp.json().get("data", [])

    with get_conn() as conn:
        with conn.cursor() as cur:
            count = 0
            for item in items:
                report_id = int(item["id"])
                fields = item.get("fields", {})
                title = (fields.get("title") or "")[:500]
                date_obj = fields.get("date", {})
                published_at = date_obj.get("created") or date_obj.get("original")
                sources = fields.get("source", [])
                source_org = ", ".join(s.get("name", "") for s in sources)[:200]
                themes = [t.get("name", "") for t in fields.get("theme", [])]
                fmt = (fields.get("format") or [{}])
                fmt_type = fmt[0].get("name", "")[:50] if fmt else ""
                url = fields.get("url", "")[:500]
                body = fields.get("body", "") or ""
                excerpt = body[:500] if body else ""

                cur.execute("""
                    INSERT INTO reliefweb_reports
                        (report_id, title, published_at, country, theme,
                         source_org, format_type, url, body_excerpt, source)
                    VALUES (%s, %s, %s::timestamptz, 'Haiti', %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (report_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        body_excerpt = EXCLUDED.body_excerpt
                """, (report_id, title, published_at, themes,
                      source_org, fmt_type, url, excerpt, SOURCE))
                count += 1

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: {count} reports loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} ReliefWeb reports")
