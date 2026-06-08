"""
Source: WFP VAM (Vulnerability Analysis and Mapping)
ID in inventory: WFP-VAM-HTI
Cadence: monthly
Answers: Q2 (food security monitoring, market prices, rCSI)
Effort estimate: M

# TODO — WFP VAM data is published at https://dataviz.vam.wfp.org but the
# REST API (api.vam.wfp.org) requires registration with WFP VAM team.
#
# To request access:
#   1. Email geonode@wfp.org or use the contact form at dataviz.vam.wfp.org
#   2. Request API credentials for the Haiti country dataset
#   3. Set env vars: WFP_VAM_USER, WFP_VAM_KEY
#
# Known endpoints once credentialed:
#   GET /dataviz/v2/adm1/graphs/mddw?adm0Code=36   (dietary diversity - Haiti adm0=36)
#   GET /dataviz/v2/adm1/graphs/fcs?adm0Code=36    (food consumption score)
#   GET /dataviz/v2/adm1/graphs/rcsi?adm0Code=36   (reduced coping strategy index)
#
# Data is at admin1; disaggregate to admin2 by population weight (same pattern
# as wfp_hungermap.py).
#
# Key fields to extract: fcs_poor, fcs_borderline, rcsi_score, mddw_score
# Load into food_security table with source='wfp_vam'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "wfp_vam"


def fetch():
    raise NotImplementedError(
        "Requires WFP VAM API credentials. "
        "Request access at https://dataviz.vam.wfp.org"
    )


def transform(raw):
    raise NotImplementedError("Disaggregate admin1 FCS/rCSI to admin2 by population weight")


def load(records):
    raise NotImplementedError("Upsert into food_security with source='wfp_vam'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
