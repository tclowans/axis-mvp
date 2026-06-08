"""
Source: GDACS Hazard Alerts
ID in inventory: GDACS
Cadence: daily
"""

import logging
import datetime
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "gdacs"

API_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"


def run():
    today = datetime.date.today()
    from_date = (today - datetime.timedelta(days=30)).isoformat()

    resp = httpx.get(
        API_URL,
        params={
            "fromDate": from_date,
            "toDate": today.isoformat(),
            "alertlevel": "Orange,Red",
            "eventtype": "TC,EQ,FL",
            "bbox": "-74.5,17.9,-71.7,20.1",
        },
        timeout=30,
        headers={"Accept": "application/json"},
    )

    # GDACS returns GeoJSON FeatureCollection
    if resp.status_code != 200:
        logger.warning(f"gdacs: HTTP {resp.status_code}")
        log_run(SOURCE, 0)
        return 0

    try:
        data = resp.json()
    except Exception:
        # GDACS sometimes returns XML; skip silently
        log_run(SOURCE, 0)
        return 0

    features = data.get("features", [])

    # Filter to Haiti bbox — GDACS API bbox param is unreliable
    HAITI_BBOX = (-74.5, 17.9, -71.7, 20.1)

    def near_haiti(feat):
        geom = feat.get("geometry")
        if not geom or geom.get("type") != "Point":
            return True  # keep if no geometry (can't tell)
        lon, lat = geom["coordinates"][0], geom["coordinates"][1]
        return HAITI_BBOX[0] <= lon <= HAITI_BBOX[2] and HAITI_BBOX[1] <= lat <= HAITI_BBOX[3]

    features = [f for f in features if near_haiti(f)]

    with get_conn() as conn:
        with conn.cursor() as cur:
            count = 0
            for f in features:
                p = f.get("properties", {})
                geom = f.get("geometry")

                gdacs_id = str(p.get("eventid", ""))
                if not gdacs_id:
                    continue

                alert_time = p.get("fromdate")
                event_type = p.get("eventtype", "")[:10]
                alert_level = p.get("alertlevel", "")[:10]
                alert_score = p.get("alertscore")
                event_name = str(p.get("eventname", "") or "")[:100]
                url = str(p.get("url", {}).get("report", "") if isinstance(p.get("url"), dict) else p.get("url", ""))[:500]

                lat = lon = None
                if geom and geom.get("type") == "Point":
                    lon, lat = geom["coordinates"][0], geom["coordinates"][1]

                cur.execute("""
                    INSERT INTO gdacs_alerts
                        (gdacs_id, alert_time, event_type, alert_level, alert_score,
                         event_name, latitude, longitude, geom, url, is_active, source)
                    VALUES (%s, %s::timestamptz, %s, %s, %s, %s, %s, %s,
                            CASE WHEN %s IS NOT NULL AND %s IS NOT NULL
                                 THEN ST_SetSRID(ST_MakePoint(%s, %s), 4326)
                                 ELSE NULL END,
                            %s, true, %s)
                    ON CONFLICT (gdacs_id) DO UPDATE SET
                        alert_level = EXCLUDED.alert_level,
                        is_active = true
                """, (gdacs_id, alert_time, event_type, alert_level, alert_score,
                      event_name, lat, lon,
                      lon, lat, lon, lat,
                      url, SOURCE))
                count += 1

            # Mark old alerts inactive
            cur.execute("""
                UPDATE gdacs_alerts SET is_active = false
                WHERE source = %s AND alert_time < now() - INTERVAL '7 days'
            """, (SOURCE,))

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: {count} alerts loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} GDACS alerts")
