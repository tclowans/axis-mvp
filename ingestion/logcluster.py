"""
Source: Logistics Cluster Haiti
ID in inventory: LOGCLUSTER-HTI
Cadence: weekly
Answers: Q7 (logistics capacity, access routes, common transport services)
Effort estimate: M

# TODO — The Logistics Cluster publishes operational data at:
#   https://logcluster.org/countries/HTI
#   https://dlca.logcluster.org/display/public/DLCA/Haiti (road network assessments)
#
# No REST API exists. Data access options:
#
# Option A (recommended): HDX mirror — Logistics Cluster publishes some Haiti
#   datasets to HDX. Query:
#     GET https://data.humdata.org/api/3/action/package_search
#         ?q=logistics+haiti&fq=organization:wfp-logistics-cluster
#   Available datasets may include: common transport services schedule,
#   road access status, warehousing locations.
#
# Option B: ReliefWeb — Logistics Cluster situation reports are indexed at
#   https://reliefweb.int/source/logistics-cluster
#   Extend reliefweb.py to filter by source=Logistics Cluster.
#
# Option C: Direct outreach — logistics.cluster@wfp.org can provide
#   structured data exports under a data-sharing agreement.
#
# Key data for AXIS: road accessibility ratings per commune (passable/impassable),
# active transport routes (ports, airstrips). Load into infrastructure table
# with feature_type='road_access' and 'airstrip'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "logcluster"


def fetch():
    raise NotImplementedError(
        "No public API. Check HDX for WFP Logistics Cluster Haiti datasets, "
        "or extend reliefweb.py to capture Logistics Cluster situation reports."
    )


def transform(raw):
    raise NotImplementedError("Map road access / transport route data to infrastructure schema")


def load(records):
    raise NotImplementedError("Upsert into infrastructure table")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
