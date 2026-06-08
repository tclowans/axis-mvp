"""
Source: HDX COD Admin Boundaries
ID in inventory: COD-AB-HTI
Cadence: run once (static)
Answers: Q1
Effort estimate: XS
"""

import logging
import httpx
import geopandas as gpd
from db.models import Session, IngestionLog, AdminBoundary

logger = logging.getLogger(__name__)

HDX_URL = "https://data.humdata.org/dataset/cod-ab-hti"


def fetch() -> gpd.GeoDataFrame:
    raise NotImplementedError("Download shapefile from HDX and return GeoDataFrame")


def transform(gdf: gpd.GeoDataFrame) -> list[dict]:
    raise NotImplementedError("Map columns to AdminBoundary schema")


def load(records: list[dict]) -> int:
    raise NotImplementedError("Upsert into admin_boundaries")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=__name__, count=count)
    logger.info(f"{__name__}: loaded {count} records")


if __name__ == "__main__":
    run()
