"""
Source: ACLED Security Events
ID in inventory: ACLED-HTI
Cadence: weekly
Requires: ACLED_EMAIL, ACLED_KEY env vars
Register free at: https://acleddata.com/register/
"""

import os
import logging
import datetime
import math
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "acled"
API_URL = "https://api.acleddata.com/acled/read"
LOOKBACK_DAYS = 90


def _pcode_for_point(lat, lon, boundaries):
    """Return pcode of nearest commune centroid (approximate spatial join)."""
    best, dist = None, float("inf")
    for pcode, c_lat, c_lon in boundaries:
        if c_lat is None:
            continue
        dlat = math.radians(lat - c_lat)
        dlon = math.radians(lon - c_lon)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat))*math.cos(math.radians(c_lat))*math.sin(dlon/2)**2
        d = 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        if d < dist:
            dist, best = d, pcode
    return best


def run():
    email = os.environ.get("ACLED_EMAIL")
    key = os.environ.get("ACLED_KEY")
    if not email or not key:
        logger.error("ACLED_EMAIL and ACLED_KEY must be set in .env")
        return 0

    since = (datetime.date.today() - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()

    resp = httpx.get(
        API_URL,
        params={
            "email": email,
            "key": key,
            "country": "Haiti",
            "event_date": since,
            "event_date_where": ">=",
            "limit": 5000,
            "fields": "event_id_cnty|event_date|event_type|sub_event_type|actor1|actor2|location|admin1|admin2|latitude|longitude|fatalities|notes",
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    events = data.get("data", [])

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pcode, ST_Y(ST_Centroid(geom)), ST_X(ST_Centroid(geom)) FROM admin_boundaries")
            boundaries = cur.fetchall()

            count = 0
            for e in events:
                try:
                    lat = float(e.get("latitude", 0))
                    lon = float(e.get("longitude", 0))
                except (TypeError, ValueError):
                    continue

                pcode = _pcode_for_point(lat, lon, boundaries)
                event_id = e.get("event_id_cnty", "")

                cur.execute("""
                    INSERT INTO acled_events
                        (event_id, pcode, event_date, event_type, sub_event_type,
                         actor1, actor2, location, admin1, admin2,
                         latitude, longitude, geom, fatalities, notes, source)
                    VALUES (%s, %s, %s::date, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s)
                    ON CONFLICT (event_id) DO UPDATE SET
                        pcode = EXCLUDED.pcode,
                        fatalities = EXCLUDED.fatalities
                """, (
                    event_id, pcode, e.get("event_date"),
                    (e.get("event_type") or "")[:60],
                    (e.get("sub_event_type") or "")[:60],
                    (e.get("actor1") or "")[:200],
                    (e.get("actor2") or "")[:200],
                    (e.get("location") or "")[:200],
                    (e.get("admin1") or "")[:100],
                    (e.get("admin2") or "")[:100],
                    lat, lon, lon, lat,
                    int(e.get("fatalities") or 0),
                    (e.get("notes") or "")[:2000],
                    SOURCE,
                ))
                count += 1

            # Refresh weekly summary
            cur.execute("""
                INSERT INTO acled_weekly_summary (pcode, week_start, event_count, fatalities, event_types)
                SELECT
                    pcode,
                    date_trunc('week', event_date)::date AS week_start,
                    COUNT(*) AS event_count,
                    SUM(fatalities) AS fatalities,
                    jsonb_object_agg(event_type, cnt) AS event_types
                FROM (
                    SELECT pcode, event_date, fatalities, event_type,
                           COUNT(*) OVER (PARTITION BY pcode, date_trunc('week', event_date), event_type) AS cnt
                    FROM acled_events WHERE pcode IS NOT NULL
                ) sub
                WHERE pcode IS NOT NULL
                GROUP BY pcode, week_start
                ON CONFLICT (pcode, week_start) DO UPDATE SET
                    event_count = EXCLUDED.event_count,
                    fatalities = EXCLUDED.fatalities,
                    event_types = EXCLUDED.event_types
            """)

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: {count} events loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} ACLED events")
