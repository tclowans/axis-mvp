"""
Source: BRH — Banque de la République d'Haïti (Haiti Central Bank)
ID in inventory: BRH-HTI
Cadence: monthly
Answers: Q11 (exchange rate, inflation — economic stress proxy)
Effort estimate: M

# TODO — BRH publishes exchange rates and monetary statistics at https://www.brh.ht/
# No REST API. Data is published as HTML tables and occasional Excel files.
#
# Most useful economic indicators for AXIS community risk scoring:
#   - HTG/USD exchange rate (currency depreciation → purchasing power loss)
#   - CPI / inflation rate (from IHSI, published on BRH site)
#   - Fuel price (affects transport costs and food prices)
#
# Implementation approach:
#
# 1. Exchange rate (daily, HTML table):
#    GET https://www.brh.ht/taux-de-change/
#    Parse table with BeautifulSoup. Store in economic_indicators (future table).
#
# 2. CPI (monthly, Excel download):
#    Scrape https://www.brh.ht/statistiques/ for latest Excel, parse with openpyxl.
#
# 3. Fuel prices:
#    Haiti fuel prices are set by the govt and published irregularly.
#    Monitor https://www.brh.ht/ or https://www.finance.gouv.ht/ for updates.
#
# For MVP: the USD/HTG exchange rate alone is a useful macro-level risk signal.
# Load into intel_reports as a numeric note, or add an economic_indicators table.
#
# Additional packages: openpyxl>=3.1.0 (for Excel parsing)
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "brh"


def run():
    raise NotImplementedError(
        "No public API. Scrape BRH exchange rate table from https://www.brh.ht/taux-de-change/ "
        "See module docstring for full approach."
    )


if __name__ == "__main__":
    run()
