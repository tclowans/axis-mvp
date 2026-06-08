"""
Source: UNOCHA Haiti
ID in inventory: UNOCHA-HTI
Cadence: daily
Answers: Q6 (humanitarian coordination, access constraints, situation reports)
Effort estimate: S

UNOCHA publishes situation reports and flash updates to ReliefWeb.
Rather than maintaining a separate ingestion script, UNOCHA content is captured
by reliefweb.py filtered to source=OCHA.

# TODO — two options:

# Option A (recommended for MVP):
#   Extend reliefweb.py to filter by OCHA as a source alongside all Haiti reports.
#   Add source filter to the ReliefWeb API call:
#     &filter[conditions][1][field]=source.shortname&filter[conditions][1][value]=OCHA
#   OCHA reports will then appear in intel_reports with source='reliefweb_ocha'.

# Option B (for structured access constraints data):
#   OCHA publishes access constraint maps to HDX:
#     https://data.humdata.org/dataset/haiti-access-constraints
#   These are shapefiles with passability ratings per road segment.
#   Load into a separate access_constraints table for the logistics layer.
#   This requires a spatial join to admin2 boundaries.

# For now, run reliefweb.py to capture UNOCHA situation reports.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "unocha"


def run():
    logger.info(
        "unocha: OCHA reports are ingested via reliefweb.py. "
        "See module docstring for structured access constraint data options."
    )
    IngestionLog.record(source=SOURCE, count=0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
