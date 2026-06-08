"""
Source: HumanitarianResponse.info (OCHA Haiti operations portal)
ID in inventory: HUMRESPONSE-HTI
Cadence: daily
Answers: Q8 (coordination updates, cluster situation reports, access constraints)
Effort estimate: S

# TODO — HumanitarianResponse.info is OCHA's operational coordination portal.
# The API returns 444/403; content is accessible via ReliefWeb instead.
#
# Recommended approach — two options:
#
# Option A (already implemented via reliefweb.py):
#   OCHA Haiti situation reports are indexed on ReliefWeb. The reliefweb.py
#   ingestion script already captures them. No separate implementation needed.
#
# Option B (cluster reports specifically):
#   Filter ReliefWeb by source to get cluster-specific reports:
#     - Food Security Cluster: source.shortname=FSC
#     - Health Cluster: source.shortname=Health+Cluster
#     - Protection Cluster: source.shortname=Protection+Cluster
#   Extend reliefweb.py with a configurable source filter list.
#
# Option C (HDX datasets published by OCHA Haiti):
#   GET https://data.humdata.org/api/3/action/package_search
#       ?q=haiti&fq=organization:ocha-rowca OR organization:unocha&rows=20
#   Returns OCHA-published datasets including access constraint maps,
#   operational presence data (3W — Who does What Where).
#
# The 3W dataset (Who does What Where) is particularly useful for AXIS:
# it shows which organizations are operating in which communes, a proxy
# for humanitarian coverage gaps.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "humanitarianresponse"


def run():
    logger.info(
        "humanitarianresponse: content captured via reliefweb.py. "
        "For 3W operational presence data, see HDX OCHA datasets. "
        "See module docstring for full approach."
    )
    IngestionLog.record(source=SOURCE, count=0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
