"""
Source: PAHO Health Data (Pan American Health Organization)
ID in inventory: PAHO-HTI
Cadence: monthly
Answers: Q9 (health system indicators, disease surveillance)
Effort estimate: M

# TODO — PAHO exposes data through the PLISA open data portal at
# https://opendata.paho.org and through the Core Indicators portal.
# The underlying stack is Opendatasoft; the API pattern is:
#
#   GET https://opendata.paho.org/api/explore/v2.1/catalog/datasets
#   GET https://opendata.paho.org/api/explore/v2.1/catalog/datasets/{dataset_id}/records
#       ?where=country%3D%22Haiti%22&limit=100
#
# At time of writing, the API gateway returns 502. When resolved:
#   1. Enumerate datasets via /catalog/datasets?q=haiti
#   2. Pull records for each relevant dataset (malaria, dengue, cholera, ANC, etc.)
#   3. Data is national-level; load into health_indicators with source='paho'
#      and admin2_pcode='HTI'
#
# Priority indicators:
#   - Maternal mortality ratio
#   - Under-5 mortality rate
#   - Malaria case incidence
#   - Dengue incidence
#   - ANC4 coverage
#   - Skilled birth attendance
#   - DTP3 coverage
#
# Note: UNICEF SDMX API (unicef.py) already provides many of these indicators.
# Treat PAHO as a cross-check / complementary source.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "paho"


def fetch():
    raise NotImplementedError(
        "PAHO Opendatasoft API currently returning 502. "
        "Try: https://opendata.paho.org/api/explore/v2.1/catalog/datasets"
    )


def transform(raw):
    raise NotImplementedError("Map PAHO indicator records to HealthIndicator schema")


def load(records):
    raise NotImplementedError("Upsert into health_indicators with source='paho'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
