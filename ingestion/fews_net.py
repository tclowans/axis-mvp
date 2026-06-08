"""
Source: FEWS NET Food Security Early Warning
ID in inventory: FEWS-HTI
Cadence: monthly (new outlooks published ~monthly)
Answers: Q2 (food security projections by livelihood zone)
Effort estimate: M

# TODO — no public REST API exists. Data access options:
#
# Option A (recommended): Download IPC-compatible shapefiles from the FEWS NET
#   data portal: https://fews.net/data-portal
#   Files are GeoJSON/SHP with columns: LZCODE, CS (current status), ML1, ML2
#   (projected phases). Spatial join LZCODE polygons to admin2 boundaries.
#
# Option B: Email data@fews.net to request API access (FEWS NET does provide
#   data feeds to registered partners).
#
# Option C: HDX mirror — FEWS NET publishes some datasets to HDX:
#   https://data.humdata.org/organization/fews-net
#
# Once data is obtained, load into food_security table with source='fews_net',
# mapping CS → ipc_phase (FEWS uses same 1-5 scale as IPC).
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "fews_net"


def fetch():
    raise NotImplementedError(
        "No public API. Download shapefiles from https://fews.net/data-portal "
        "or HDX mirror at https://data.humdata.org/organization/fews-net"
    )


def transform(raw):
    raise NotImplementedError("Spatial join livelihood zone polygons to admin2; map CS phase to ipc_phase")


def load(records):
    raise NotImplementedError("Upsert into food_security with source='fews_net'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
