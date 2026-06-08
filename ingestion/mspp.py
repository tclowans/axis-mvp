"""
Source: MSPP — Ministère de la Santé Publique et de la Population (Haiti)
ID in inventory: MSPP-HTI
Cadence: weekly
Answers: Q9 (official Haiti health surveillance — cholera, malaria, dengue, mortality)
Effort estimate: L

# TODO — MSPP publishes weekly epidemiological bulletins at https://mspp.gouv.ht/
# These are PDF files with department-level tables. No REST API exists.
#
# Implementation approach:
#
# 1. Scrape bulletin listing page for the latest PDF links:
#      https://mspp.gouv.ht/category/bulletins-epidemiologiques/
#
# 2. Use pdfplumber to extract tables. The bulletin structure is:
#      - Table 1: Syndrome surveillance (ARI, diarrhea, fever) by department
#      - Table 2: Cholera suspected/confirmed cases and deaths by department
#      - Table 3: Malaria cases by department
#
# 3. Map department names to admin1_pcode using a lookup table:
#      {"Artibonite": "HT02", "Centre": "HT03", "Grand'Anse": "HT04",
#       "Nippes": "HT05", "Nord": "HT06", "Nord-Est": "HT07",
#       "Nord-Ouest": "HT08", "Ouest": "HT09", "Sud": "HT10", "Sud-Est": "HT01"}
#
# 4. Disaggregate to admin2 by population weight.
#
# 5. Load cholera data into cholera_surveillance; other indicators into health_indicators.
#
# Language note: bulletins are in French. Column headers may vary slightly week to week.
# Use fuzzy matching (difflib or rapidfuzz) for header detection.
#
# Additional packages needed: pdfplumber>=0.10.0, rapidfuzz>=3.0.0
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "mspp"

BULLETIN_PAGE = "https://mspp.gouv.ht/category/bulletins-epidemiologiques/"

DEPT_TO_PCODE = {
    "Artibonite": "HT02", "Centre": "HT03", "Grand'Anse": "HT04",
    "Nippes": "HT05", "Nord": "HT06", "Nord-Est": "HT07",
    "Nord-Ouest": "HT08", "Ouest": "HT09", "Sud": "HT10", "Sud-Est": "HT01",
}


def fetch():
    raise NotImplementedError(
        "Scrape MSPP bulletin page for latest PDF, then download it. "
        "See module docstring for full implementation approach."
    )


def transform(raw):
    raise NotImplementedError(
        "Parse PDF tables; map dept names to admin1_pcode via DEPT_TO_PCODE; "
        "disaggregate to admin2 by population weight"
    )


def load(records):
    raise NotImplementedError(
        "Route cholera data to cholera_surveillance; "
        "other indicators to health_indicators"
    )


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
