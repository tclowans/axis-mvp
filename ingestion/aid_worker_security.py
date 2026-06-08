"""
Source: Aid Worker Security Database (Humanitarian Outcomes)
ID in inventory: AWSD-HTI
Cadence: monthly
Answers: Q6 (attacks on humanitarian workers)
Effort estimate: M

# TODO — The Aid Worker Security Database is at https://www.aidworkersecurity.org/
# Incident data is searchable via a web UI but has no public REST API.
#
# Access options:
#
# Option A: Download the full dataset in CSV format from the download page:
#   https://www.aidworkersecurity.org/incidents/report
#   Select country=Haiti, export to CSV. Automate with a scheduled browser session
#   or by POST-ing the form (inspect network requests in browser dev tools).
#
# Option B: The dataset is also published annually to HDX:
#   https://data.humdata.org/dataset/aid-worker-security-incidents
#   Use the HDX CKAN API to download:
#     GET https://data.humdata.org/api/3/action/package_show?id=aid-worker-security-incidents
#
# Key fields: country, year, month, latitude, longitude, attack_type, means_of_attack,
#             victim_org_type, nationals_killed, internationals_killed
#
# Spatially join lat/lon to admin2 → load into security_events with source='awsd'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "aid_worker_security"

HDX_DATASET_ID = "aid-worker-security-incidents"


def fetch():
    raise NotImplementedError(
        "No public API. Download CSV from HDX dataset 'aid-worker-security-incidents' "
        "or scrape the report export at https://www.aidworkersecurity.org/incidents/report"
    )


def transform(raw):
    raise NotImplementedError("Filter to Haiti; spatial join to admin2; load into security_events")


def load(records):
    raise NotImplementedError("Upsert into security_events with source='awsd'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
