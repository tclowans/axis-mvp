"""
Source: HumanitarianAction.info — Humanitarian Response Plan (HRP) Haiti 2025
ID in inventory: HRP-HTI-2025
Cadence: annual (plan published once; progress reports quarterly)
Answers: Q8 (official humanitarian needs and funding overview)
Effort estimate: S

# TODO — The HRP is a planning document, not a live data feed.
# Most useful data points are static reference values for contextualizing scores.
#
# Access options:
#
# Option A (recommended): FTS (Financial Tracking Service) — OCHA's funding tracker
#   provides live funding data against HRP requirements:
#     GET https://fts.unocha.org/api/v2/fts/flow?planid=1175&format=json
#   Returns funding flows (pledged, committed, paid) by cluster.
#   Useful as a "humanitarian response capacity" indicator.
#
# Option B: Download HRP PDF from https://humanitarianaction.info/plan/1175
#   Parse with pdfplumber for needs estimates per sector and department.
#   These are annual figures — update once per year.
#
# Option C: ReliefWeb strategic response plan search:
#   GET https://api.reliefweb.int/v1/reports?appname=axis-mvp
#       &filter[field]=country.iso3&filter[value]=HTI
#       &filter[conditions][1][field]=theme.name&filter[conditions][1][value]=Humanitarian+Financing
#
# For MVP: use FTS API (Option A) to show % of HRP funded per cluster.
# This is a useful dashboard indicator for the coordination layer.
#
# FTS API docs: https://fts.unocha.org/api-docs
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "hrp"

FTS_API = "https://fts.unocha.org/api/v2/fts/flow"
HRP_PLAN_ID = 1175  # Haiti HRP 2025


def fetch():
    raise NotImplementedError(
        "Implement FTS API call: "
        f"GET {FTS_API}?planid={HRP_PLAN_ID}&format=json "
        "No auth required. Returns funding flows by cluster."
    )


def transform(raw):
    raise NotImplementedError("Map FTS funding data to intel_reports or a new coordination_indicators table")


def load(records):
    raise NotImplementedError("Store HRP funding % per cluster")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
