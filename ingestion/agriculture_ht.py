"""
Source: Haiti Ministry of Agriculture (MARNDR)
ID in inventory: MARNDR-HTI
Cadence: seasonal (planting/harvest reports ~4x/year)
Answers: Q5 (crop production estimates, agricultural damage)
Effort estimate: L

# TODO — MARNDR publishes crop bulletins at https://agriculture.gouv.ht/
# No REST API. Content is in French, published as PDF bulletins.
#
# Access options:
#
# Option A (recommended): MARNDR data flows into FEWS NET and IPC analyses.
#   For MVP, FEWS NET (fews_net.py) and IPC (ipc.py) already capture
#   MARNDR's assessments in a structured form. Treat this source as covered.
#
# Option B: Scrape https://agriculture.gouv.ht/actualites/ for recent bulletins.
#   Parse PDFs with pdfplumber. Key tables: production estimates by department,
#   crop calendar, input distribution.
#
# Option C: FAO GIEWS (https://www.fao.org/giews/) incorporates MARNDR data
#   in country briefs. Scrape the Haiti GIEWS page.
#
# Key fields: crop_type, department, area_planted_ha, production_est_mt,
#             damage_pct (from flooding/drought), season
#
# Load into a new agricultural_indicators table or reuse climate_indicators
# with indicator_type='crop_production_mt'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "marndr"


def run():
    raise NotImplementedError(
        "No public API. For MVP, FEWS NET and IPC cover MARNDR data. "
        "See module docstring for direct scrape approach."
    )


if __name__ == "__main__":
    run()
