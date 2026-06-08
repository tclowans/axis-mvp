"""
Source: WorldPop Population Grid (Haiti 2020, 100m)
ID in inventory: WORLDPOP-HTI-2020
Cadence: run once (static)
Answers: Q1
Effort estimate: S
"""

import logging
from db.models import Session, IngestionLog, Population

logger = logging.getLogger(__name__)

WORLDPOP_URL = "https://www.worldpop.org/geodata/summary?id=6545"


def fetch() -> str:
    raise NotImplementedError("Download GeoTIFF and return local file path")


def transform(tiff_path: str) -> list[dict]:
    raise NotImplementedError("Zonal stats: sum pixels per admin2 polygon")


def load(records: list[dict]) -> int:
    raise NotImplementedError("Upsert into population table")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=__name__, count=count)
    logger.info(f"{__name__}: loaded {count} records")


if __name__ == "__main__":
    run()
