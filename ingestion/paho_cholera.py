"""
Source: PAHO Cholera Haiti Surveillance
ID in inventory: PAHO-CHOLERA-HTI
Cadence: weekly
Answers: Q9 (active disease outbreak tracking)
Effort estimate: M

# TODO — PAHO publishes weekly cholera situation reports for Haiti at
# https://www.paho.org/en/cholera-haiti (English) and
# https://www.paho.org/fr/cholera-haiti (French).
#
# Reports are PDF with structured tables (week, cumulative cases, deaths by dept).
# No structured API exists. Implementation options:
#
# Option A (recommended): Use pdfplumber or camelot to extract tables from
#   the weekly PDF. The PDF URL pattern is predictable; scrape the page for
#   the latest link.
#
#   from urllib.parse import urljoin
#   import pdfplumber, requests, re
#   page = requests.get("https://www.paho.org/en/cholera-haiti")
#   pdf_links = re.findall(r'href="([^"]+\.pdf)"', page.text)
#
# Option B: MSPP (mspp.py) publishes the same weekly data in French.
#   If MSPP scraping is implemented, skip this source.
#
# Data schema: weekly suspected/confirmed cases and deaths by department (admin1).
# Disaggregate to admin2 by population weight.
# Load into cholera_surveillance table.
#
# Additional packages needed: pdfplumber>=0.10.0
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "paho_cholera"

BULLETIN_PAGE = "https://www.paho.org/en/cholera-haiti"


def fetch():
    raise NotImplementedError(
        "No structured API. Scrape PDF from PAHO cholera bulletin page. "
        "See module docstring for implementation approach."
    )


def transform(raw):
    raise NotImplementedError(
        "Parse PDF tables; map departments to admin1_pcode; "
        "disaggregate to admin2 by population weight"
    )


def load(records):
    raise NotImplementedError("Upsert into cholera_surveillance table")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
