"""
Source: MarineTraffic (vessel tracking)
ID in inventory: MARINETRAFFIC-HTI
Cadence: daily
Answers: Q7 (port activity, vessel arrivals at Haitian ports)
Effort estimate: M

# TODO — MarineTraffic requires a paid API subscription.
# Register at https://www.marinetraffic.com/en/ais-api-services
# Set env var: MARINETRAFFIC_API_KEY
#
# Relevant API calls (once credentialed):
#
#   Vessels in port:
#     GET https://services.marinetraffic.com/api/expectedarrivals/v:2/{API_KEY}
#         ?portid=2674   (Port-au-Prince LOCODE: HTPAP)
#         &portid=2198   (Cap-Haïtien LOCODE: HTCAP)
#
#   Port calls (past N days):
#     GET https://services.marinetraffic.com/api/portcalls/v:4/{API_KEY}
#         ?portid=2674&fromdate=YYYY-MM-DD
#
# Key metrics for AXIS: vessel arrivals per week at major ports, cargo type,
# deadweight tonnage (proxy for food/fuel import capacity).
#
# Haiti's main ports:
#   Port-au-Prince (HTPAP) — MarineTraffic port ID 2674
#   Cap-Haïtien (HTCAP) — MarineTraffic port ID 2198
#   Saint-Marc (HTSAM)
#   Miragoane (HTMIR)
#
# Load into a new port_activity table or aggregate to admin2 commune level
# (Port-au-Prince → HT0911, Cap-Haïtien → HT0601).
#
# Free alternative: AIS Hub (aishub.net) provides raw AIS data for registered
# non-commercial users — see ingestion/aishub.py (future).
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "marine_traffic"

HAITI_PORTS = {
    "Port-au-Prince": {"port_id": 2674, "admin2_pcode": "HT0911"},
    "Cap-Haïtien": {"port_id": 2198, "admin2_pcode": "HT0601"},
}


def fetch():
    raise NotImplementedError(
        "Requires paid MarineTraffic API key (MARINETRAFFIC_API_KEY). "
        "See module docstring for endpoint details."
    )


def transform(raw):
    raise NotImplementedError("Aggregate vessel arrivals per port per week")


def load(records):
    raise NotImplementedError("Upsert into port_activity or infrastructure table")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
