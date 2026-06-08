"""
Source: OpenStreetMap via Overpass API
ID in inventory: OSM-HTI
Cadence: weekly
Pulls hospitals, clinics, doctors, health posts, and NGO/humanitarian offices for Haiti.
Operational status derived from OSM tags: operational_status, opening_hours, disused:*.
"""

import logging
import math
import time
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "osm"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
BBOX = "17.9,-74.5,20.1,-71.7"

def _q(amenity_value):
    return (
        f'[out:json][timeout:25];'
        f'(node["amenity"="{amenity_value}"]({BBOX});'
        f'way["amenity"="{amenity_value}"]({BBOX}););'
        f'out center tags;'
    )

def _q_office(office_value):
    return (
        f'[out:json][timeout:25];'
        f'(node["office"="{office_value}"]({BBOX});'
        f'way["office"="{office_value}"]({BBOX}););'
        f'out center tags;'
    )

QUERIES = [
    ("hospital",    _q("hospital")),
    ("clinic",      _q("clinic")),
    ("doctors",     _q("doctors")),
    ("pharmacy",    _q("pharmacy")),
    ("ngo",         _q_office("ngo")),
    ("humanitarian",_q_office("humanitarian")),
]

_STATUS_MAP = {
    "operational": "open",
    "open": "open",
    "yes": "open",
    "fully operational": "open",
    "partially_operational": "open",
    "partial": "open",
    "non-operational": "closed",
    "closed": "closed",
    "no": "closed",
    "destroyed": "closed",
    "damaged": "closed",
    "not_operational": "closed",
}


def _derive_status(tags: dict) -> str:
    for k in tags:
        if k.startswith("disused:"):
            return "closed"
    raw = (
        tags.get("operational_status")
        or tags.get("paho:operational_status")
        or tags.get("health_facility:operational_status")
        or ""
    ).lower().strip()
    if raw in _STATUS_MAP:
        return _STATUS_MAP[raw]
    damage = tags.get("damage_status", "").lower()
    if damage in ("destroyed", "severe", "heavy"):
        return "closed"
    if damage in ("none", "light", "moderate"):
        return "open"
    if tags.get("opening_hours"):
        return "open"
    return "unknown"


def _facility_type(tags: dict) -> str:
    if tags.get("office") in ("ngo", "humanitarian", "charity"):
        return "ngo"
    return tags.get("amenity") or tags.get("healthcare") or "facility"


def _operator_type(tags: dict) -> str:
    op = (tags.get("operator:type") or "").lower()
    if "ngo" in op or "non_profit" in op or "humanitarian" in op:
        return "ngo"
    if "government" in op or "public" in op:
        return "government"
    if "private" in op:
        return "private"
    op_name = (tags.get("operator") or "").lower()
    ngo_kw = ("msf", "oxfam", "care ", "unicef", "wfp", "who ", "icrc", "red cross",
               "croix rouge", "plan ", "save the", "acf", "mercy", " ngo", " ong")
    if any(kw in op_name for kw in ngo_kw):
        return "ngo"
    return "unknown"


def _nearest_pcode(lat, lon, boundaries):
    best, dist = None, float("inf")
    for pcode, c_lat, c_lon in boundaries:
        if c_lat is None:
            continue
        dlat = math.radians(lat - c_lat)
        dlon = math.radians(lon - c_lon)
        a = (math.sin(dlat / 2) ** 2
             + math.cos(math.radians(lat)) * math.cos(math.radians(c_lat))
             * math.sin(dlon / 2) ** 2)
        d = 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        if d < dist:
            dist, best = d, pcode
    return best


def run():
    logger.info("osm: fetching Haiti health facilities and NGOs from Overpass...")
    elements = []
    seen_ids = set()
    for label, query in QUERIES:
        for attempt in range(3):
            try:
                if attempt > 0:
                    time.sleep(12 * attempt)
                resp = httpx.get(
                    OVERPASS_URL,
                    params={"data": query},
                    headers={"User-Agent": "axis-mvp/1.0"},
                    timeout=60,
                )
                resp.raise_for_status()
                batch = resp.json().get("elements", [])
                new = [e for e in batch if f"{e['type']}:{e['id']}" not in seen_ids]
                for e in new:
                    seen_ids.add(f"{e['type']}:{e['id']}")
                elements.extend(new)
                logger.info(f"osm: {label}: {len(new)} elements")
                break
            except Exception as exc:
                logger.warning(f"osm: {label} attempt {attempt+1} failed: {exc}")
        time.sleep(3)
    logger.info(f"osm: {len(elements)} raw elements fetched")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT pcode, ST_Y(ST_Centroid(geom)), ST_X(ST_Centroid(geom)) FROM admin_boundaries"
            )
            boundaries = cur.fetchall()

            count = 0
            for el in elements:
                tags = el.get("tags", {})
                name = (tags.get("name") or tags.get("name:fr") or "")[:200]

                if el["type"] == "node":
                    lat, lon = el.get("lat"), el.get("lon")
                else:
                    center = el.get("center", {})
                    lat, lon = center.get("lat"), center.get("lon")

                if lat is None or lon is None:
                    continue

                facility_id = f"osm:{el['type']}:{el['id']}"
                pcode = _nearest_pcode(lat, lon, boundaries)
                ftype = _facility_type(tags)
                op_status = _derive_status(tags)
                op_type = _operator_type(tags)

                # Encode op_status into opening_hours field since schema has no status col
                # Prefix with "status:" so the API can parse it
                status_val = f"status:{op_status}"
                if tags.get("opening_hours"):
                    status_val = f"status:{op_status}|{tags['opening_hours'][:80]}"

                cur.execute("""
                    INSERT INTO health_facilities
                        (facility_id, pcode, name, facility_type, amenity,
                         operator, operator_type, opening_hours,
                         latitude, longitude, geom, source, last_verified)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                            %s, CURRENT_DATE)
                    ON CONFLICT (facility_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        pcode = EXCLUDED.pcode,
                        operator = EXCLUDED.operator,
                        operator_type = EXCLUDED.operator_type,
                        opening_hours = EXCLUDED.opening_hours,
                        last_verified = CURRENT_DATE
                """, (
                    facility_id, pcode, name, ftype,
                    (tags.get("amenity") or tags.get("office") or tags.get("healthcare") or "")[:60],
                    (tags.get("operator") or "")[:200],
                    op_type,
                    status_val[:100],
                    lat, lon, lon, lat,
                    SOURCE,
                ))
                count += 1

            cur.execute("""
                INSERT INTO health_facility_summary (pcode, total_facilities)
                SELECT pcode, COUNT(*) FROM health_facilities GROUP BY pcode
                ON CONFLICT (pcode) DO UPDATE SET
                    total_facilities = EXCLUDED.total_facilities
            """)

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"osm: {count} facilities loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} OSM facilities")
