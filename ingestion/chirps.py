"""
Source: CHIRPS v2.0 — Climate Hazards Group InfraRed Precipitation with Station data
ID in inventory: CHIRPS-HTI
Cadence: dekadal (every 10 days); monthly climatology available
Answers: Q5 (rainfall anomaly as agricultural / food security risk driver)
Effort estimate: M

CHIRPS data is publicly available via HTTPS/FTP from UCSB.
No API key required. Files are GeoTIFF at 0.05° resolution.

Download URL pattern:
  https://data.chc.ucsb.edu/products/CHIRPS-2.0/global_dekad/tifs/
      chirps-v2.0.{YEAR}.{MONTH}.{DEKAD}.tif.gz
  where DEKAD = 1 (days 1-10), 2 (days 11-20), 3 (days 21-end)

Processing:
  1. Download the GeoTIFF for the latest completed dekad
  2. Crop to Haiti bbox: lat 17.9–20.1, lon -74.5–-71.7
  3. Zonal statistics (mean mm) per admin2 polygon
  4. Compare to 30-year dekadal mean (also on UCSB server) to get anomaly
  5. Load into climate_indicators with indicator_type='rainfall_mm' and 'rainfall_anomaly_pct'

Additional packages needed: rasterio>=1.3.0, rasterstats>=0.19.0 (for zonal_stats)
"""

import logging
import datetime
import os
import math
import httpx
from db.models import Session, IngestionLog, ClimateIndicator, AdminBoundary

logger = logging.getLogger(__name__)

CHIRPS_BASE = "https://data.chc.ucsb.edu/products/CHIRPS-2.0/global_dekad/tifs"
SOURCE = "chirps"
HAITI_BBOX = (17.9, 20.1, -74.5, -71.7)  # lat_min, lat_max, lon_min, lon_max


def _latest_dekad() -> tuple[int, int, int]:
    """Returns (year, month, dekad) for the most recently completed 10-day period."""
    today = datetime.date.today() - datetime.timedelta(days=5)  # lag for processing
    day = today.day
    dekad = 1 if day <= 10 else (2 if day <= 20 else 3)
    return today.year, today.month, dekad


def fetch() -> str:
    """Download latest CHIRPS dekadal GeoTIFF; returns local file path."""
    try:
        import rasterio
        import numpy as np
    except ImportError:
        raise ImportError("pip install rasterio numpy")

    year, month, dekad = _latest_dekad()
    filename = f"chirps-v2.0.{year}.{month:02d}.{dekad}.tif.gz"
    url = f"{CHIRPS_BASE}/{filename}"
    local_path = f"/tmp/{filename}"

    if os.path.exists(local_path.replace(".gz", "")):
        return local_path.replace(".gz", "")

    logger.info(f"chirps: downloading {url}")
    with httpx.stream("GET", url, timeout=120, follow_redirects=True) as r:
        r.raise_for_status()
        with open(local_path, "wb") as f:
            for chunk in r.iter_bytes(chunk_size=65536):
                f.write(chunk)

    import gzip
    with gzip.open(local_path, "rb") as gz:
        with open(local_path.replace(".gz", ""), "wb") as out:
            out.write(gz.read())

    return local_path.replace(".gz", "")


def transform(tiff_path: str) -> list[dict]:
    """Zonal mean rainfall (mm) per admin2 commune."""
    try:
        from rasterstats import zonal_stats
        from geoalchemy2.shape import to_shape
    except ImportError:
        raise ImportError("pip install rasterstats geoalchemy2")

    year, month, dekad = _latest_dekad()
    period_start = datetime.datetime(year, month, 1 + (dekad - 1) * 10)
    period_end = period_start + datetime.timedelta(days=9)

    with Session() as session:
        boundaries = session.query(AdminBoundary).all()

    records = []
    for boundary in boundaries:
        try:
            geom = to_shape(boundary.geom)
            stats = zonal_stats(geom, tiff_path, stats=["mean"], nodata=-9999)
            mean_mm = (stats[0].get("mean") or 0.0) if stats else 0.0
        except Exception as e:
            logger.warning(f"chirps: zonal stats failed for {boundary.admin2_pcode}: {e}")
            continue

        records.append({
            "admin2_pcode": boundary.admin2_pcode,
            "source": SOURCE,
            "indicator_type": "rainfall_mm",
            "value": round(mean_mm, 2),
            "period_start": period_start,
            "period_end": period_end,
        })

    return records


def load(records: list[dict]) -> int:
    if not records:
        return 0
    with Session() as session:
        for rec in records:
            existing = (
                session.query(ClimateIndicator)
                .filter_by(
                    admin2_pcode=rec["admin2_pcode"],
                    source=SOURCE,
                    indicator_type=rec["indicator_type"],
                    period_start=rec["period_start"],
                )
                .first()
            )
            if existing:
                existing.value = rec["value"]
            else:
                session.add(ClimateIndicator(**rec))
        session.commit()
    return len(records)


def run():
    tiff_path = fetch()
    records = transform(tiff_path)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} commune rainfall records")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
