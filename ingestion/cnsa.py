"""
Source: CNSA Haiti (Coordination Nationale de la Sécurité Alimentaire)
ID in inventory: CNSA-HTI
Cadence: quarterly (CNSA publishes food security bulletins ~4x/year)
Answers: Q2 (official Haitian govt food security assessment)
Effort estimate: L

# TODO — CNSA publishes data via PDF bulletins and a web dashboard at
# https://www.cnsahaiti.org/. There is no public REST API.
#
# Data access options:
#
# Option A (recommended): CNSA participates in IPC analyses for Haiti —
#   their data is already captured by ipc.py. Treat CNSA as a validation
#   source rather than a separate ingestion target.
#
# Option B: Scrape the CNSA dashboard at https://www.cnsahaiti.org/
#   The site is built on WordPress; the dashboard tables may be scrapeable
#   with BeautifulSoup. Key tables: commune-level food security phases,
#   IDP population, coping strategies.
#
# Option C: Contact CNSA directly (info@cnsahaiti.org) for data-sharing
#   agreement — they have commune-level datasets not published publicly.
#
# Load into food_security table with source='cnsa'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "cnsa"


def fetch():
    raise NotImplementedError(
        "No public API. See options in module docstring. "
        "Recommend treating CNSA as covered by ipc.py for MVP."
    )


def transform(raw):
    raise NotImplementedError("Parse CNSA bulletin data; map commune names to admin2_pcode")


def load(records):
    raise NotImplementedError("Upsert into food_security with source='cnsa'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
