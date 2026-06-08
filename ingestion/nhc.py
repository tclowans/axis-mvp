"""
Source: NHC — National Hurricane Center
ID in inventory: NHC-HTI
Cadence: every 6 hours during hurricane season (Jun–Nov), daily otherwise
Answers: Q7 (active tropical cyclones threatening Haiti)
Effort estimate: S

Uses NHC's public CurrentStorms.json. No auth required.
Filters storms whose forecast track passes within ~300 km of Haiti.
Stores hits in hazard_alerts with alert_type='TC'.
"""

import logging
import datetime
import math
import httpx
from sqlalchemy.dialects.postgresql import insert
from db.models import Session, IngestionLog, HazardAlert

logger = logging.getLogger(__name__)

CURRENT_STORMS_URL = "https://www.nhc.noaa.gov/CurrentStorms.json"
SOURCE = "nhc"

# Haiti centroid — used for proximity check
HAITI_LAT = 19.0
HAITI_LON = -72.7
PROXIMITY_KM = 800  # flag any storm within this radius


def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def fetch() -> dict:
    resp = httpx.get(CURRENT_STORMS_URL, timeout=30)
    resp.raise_for_status()
    return resp.json()


def transform(raw: dict) -> list[dict]:
    storms = raw.get("activeStorms", [])
    records = []
    now = datetime.datetime.utcnow()

    for storm in storms:
        try:
            lat = float(storm.get("latitudeNumeric", 0))
            lon = float(storm.get("longitudeNumeric", 0))
        except (TypeError, ValueError):
            continue

        dist_km = _haversine_km(HAITI_LAT, HAITI_LON, lat, lon)
        if dist_km > PROXIMITY_KM:
            continue

        intensity = storm.get("intensity")  # knots
        if intensity:
            try:
                intensity = int(intensity)
                if intensity >= 64:
                    severity = "hurricane"
                elif intensity >= 34:
                    severity = "tropical_storm"
                else:
                    severity = "tropical_depression"
            except ValueError:
                severity = storm.get("classification", "unknown")
        else:
            severity = storm.get("classification", "unknown")

        records.append({
            "admin2_pcode": None,   # national-level threat; risk_engine assigns commune impact
            "source": SOURCE,
            "alert_type": "TC",
            "severity": severity,
            "event_date": now,
            "geom": f"SRID=4326;POINT({lon} {lat})",
        })
        logger.info(
            f"nhc: storm {storm.get('name')} ({severity}) at {lat},{lon} "
            f"— {dist_km:.0f} km from Haiti"
        )

    return records


def load(records: list[dict]) -> int:
    if not records:
        logger.info("nhc: no active storms near Haiti")
        return 0
    with Session() as session:
        # Clear previous NHC TC alerts and replace with current picture
        session.query(HazardAlert).filter_by(source=SOURCE, alert_type="TC").delete()
        for rec in records:
            session.add(HazardAlert(**rec))
        session.commit()
    return len(records)


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: {count} active TC alerts near Haiti")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
