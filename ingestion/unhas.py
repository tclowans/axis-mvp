"""
Source: UNHAS (UN Humanitarian Air Service)
ID in inventory: UNHAS-HTI
Cadence: weekly
Answers: Q7 (humanitarian air access — which airstrips are operational)
Effort estimate: M

# TODO — UNHAS publishes flight schedules and destination lists for Haiti at
# https://www.wfp.org/unhas and via email to registered users.
# No REST API exists.
#
# Access options:
#
# Option A: UNHAS Haiti publishes a weekly flight schedule PDF.
#   URL pattern: https://www.wfp.org/operations/haiti-unhas
#   Scrape the page for the latest schedule PDF, then parse with pdfplumber.
#   Key data: destination airstrip names, frequency per week, status (active/suspended).
#
# Option B: Register as a UNHAS passenger/cargo user at the UNHAS Haiti office
#   (unhas.haiti@wfp.org). Registered users receive the schedule via email.
#
# Option C: HDX — UNHAS sometimes publishes destination lists to:
#   https://data.humdata.org/organization/wfp
#
# Key data for AXIS: list of accessible airstrips per commune, flight frequency
# (proxy for humanitarian access level). Load into infrastructure table
# with feature_type='airstrip_active' or 'airstrip_suspended'.
#
# Haiti UNHAS destinations (as of 2024):
#   Port-au-Prince (MTPP), Cap-Haïtien (MTCH), Jérémie (MTJE),
#   Les Cayes (MTCA), Jacmel (MTJA), Port-de-Paix (MTPP2)
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "unhas"


def fetch():
    raise NotImplementedError(
        "No public API. Scrape UNHAS Haiti flight schedule PDF or "
        "register for email updates at unhas.haiti@wfp.org."
    )


def transform(raw):
    raise NotImplementedError("Parse airstrip destinations and status; map to admin2_pcode")


def load(records):
    raise NotImplementedError("Upsert into infrastructure table with feature_type='airstrip_*'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
