"""
Source: USGS Earthquake Feed
ID in inventory: USGS-EQ
Cadence: daily
"""

import logging
import math
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "usgs"

FEED_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query"
    "?format=geojson&minmagnitude=2.5"
    "&minlatitude=17.9&maxlatitude=20.1"
    "&minlongitude=-74.5&maxlongitude=-71.7"
    "&orderby=time&limit=500"
)


def _nearest_pcode(lat: float, lon: float, boundaries: list):
    """Return (pcode, distance_km) of nearest commune centroid."""
    best_pcode, best_dist = None, float("inf")
    for pcode, c_lat, c_lon in boundaries:
        if c_lat is None or c_lon is None:
            continue
        dlat = math.radians(lat - c_lat)
        dlon = math.radians(lon - c_lon)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat))*math.cos(math.radians(c_lat))*math.sin(dlon/2)**2
        d = 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        if d < best_dist:
            best_dist, best_pcode = d, pcode
    return best_pcode, round(best_dist, 1)


def run():
    resp = httpx.get(FEED_URL, timeout=30)
    resp.raise_for_status()
    features = resp.json().get("features", [])

    with get_conn() as conn:
        with conn.cursor() as cur:
            # Load commune centroids for proximity matching
            cur.execute("SELECT pcode, ST_Y(ST_Centroid(geom)), ST_X(ST_Centroid(geom)) FROM admin_boundaries")
            boundaries = cur.fetchall()

            count = 0
            for f in features:
                p = f["properties"]
                coords = f["geometry"]["coordinates"]
                lon, lat, depth = coords[0], coords[1], coords[2] if len(coords) > 2 else None
                usgs_id = f["id"]
                event_time = p.get("time")  # epoch ms
                mag = p.get("mag")
                place = p.get("place", "")[:200]

                pcode, dist_km = _nearest_pcode(lat, lon, boundaries)

                cur.execute("""
                    INSERT INTO usgs_earthquakes
                        (usgs_id, event_time, magnitude, depth_km, latitude, longitude,
                         geom, place, pcode, distance_km, source)
                    VALUES (%s, to_timestamp(%s/1000.0), %s, %s, %s, %s,
                            ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s, %s)
                    ON CONFLICT (usgs_id) DO UPDATE SET
                        magnitude = EXCLUDED.magnitude,
                        pcode = EXCLUDED.pcode
                """, (usgs_id, event_time, mag, depth, lat, lon,
                      lon, lat, place, pcode, dist_km, SOURCE))
                count += 1

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: {count} earthquakes loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} earthquake events")
