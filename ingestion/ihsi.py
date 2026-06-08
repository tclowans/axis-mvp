"""
Source: IHSI — Institut Haïtien de Statistique et d'Informatique
ID in inventory: IHSI-HTI
Cadence: annual (census/survey data; next census was planned for 2023 but delayed)
Answers: Q1 (official Haiti population estimates by commune)
Effort estimate: M

# TODO — IHSI publishes population projections and socioeconomic data at http://www.ihsi.ht/
# No REST API. Data is published as PDF/Excel reports.
#
# Access options:
#
# Option A (recommended for MVP): Use WorldPop (worldpop.py) for population denominators
#   instead of IHSI — WorldPop 2020 data is already loaded and at higher resolution.
#   IHSI data is useful as a cross-check but not required for MVP.
#
# Option B: Download IHSI's 2015 Population Communale projection tables from:
#   http://www.ihsi.ht/pdf/projection/Estimat_PopTotal_18ans_Menag2015.pdf
#   Parse with pdfplumber to extract commune-level population estimates.
#
# Option C: The IHSI 2012 socioeconomic survey (ECVMAS) data is available via
#   the World Bank microdata catalog: https://microdata.worldbank.org/
#   Search "Haiti ECVMAS". Contains commune-level poverty, employment, housing data.
#   Load relevant indicators into education_indicators or a new socioeconomic table.
#
# Key fields: commune, population_total, population_urban, population_rural,
#             households, avg_household_size
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "ihsi"


def run():
    raise NotImplementedError(
        "No public API. For MVP, WorldPop covers population denominators. "
        "See module docstring for IHSI-specific access options."
    )


if __name__ == "__main__":
    run()
