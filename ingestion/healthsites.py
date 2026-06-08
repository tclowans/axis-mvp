"""
Source: Healthsites.io Facility Registry
ID in inventory: HEALTHSITES-HTI
Cadence: monthly
Answers: Q9
Effort estimate: S
"""

import logging
from db.models import Session, IngestionLog, HealthFacility

logger = logging.getLogger(__name__)

API_URL = "https://healthsites.io/api/v3/facilities/?country=Haiti"


def fetch() -> list[dict]:
    raise NotImplementedError("GET Healthsites API; requires HEALTHSITES_API_KEY env var")


def transform(raw: list[dict]) -> list[dict]:
    raise NotImplementedError("Spatially join point to admin2 polygon; map to HealthFacility schema")


def load(records: list[dict]) -> int:
    raise NotImplementedError("Upsert into health_facilities table")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=__name__, count=count)
    logger.info(f"{__name__}: loaded {count} records")


if __name__ == "__main__":
    run()
