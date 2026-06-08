"""
Source: MENFP — Ministère de l'Éducation Nationale et de la Formation Professionnelle
ID in inventory: MENFP-HTI
Cadence: annual
Answers: Q10 (school infrastructure, enrolment, teacher counts by commune)
Effort estimate: L

# TODO — MENFP publishes annual education statistics reports at http://menfp.gouv.ht/
# No REST API exists. Data is in PDF and occasionally Excel.
#
# Access options:
#
# Option A (recommended): HDX mirror — MENFP data is sometimes published via
#   the Education Cluster on HDX:
#   https://data.humdata.org/group/hti?topic=Education
#   Query: GET https://data.humdata.org/api/3/action/package_search
#          ?q=haiti+education+school&fq=groups:hti&rows=10
#   Download CSV/XLS resource and parse with pandas.
#
# Option B: Education Cluster dashboard at https://www.educationcluster.net/
#   provides commune-level school damage/functionality data (especially post-disaster).
#
# Option C: Direct request to MENFP's statistics unit (DPCE — Direction de la
#   Planification et de la Coopération Externe): dpce@menfp.gouv.ht
#
# Key fields: commune, schools_total, schools_functional, enrolment_total,
#             enrolment_girls, teachers_total, teachers_qualified
#
# Load into education_indicators table with source='menfp'.
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "menfp"


def run():
    raise NotImplementedError(
        "No public API. Check HDX Education Cluster datasets or contact dpce@menfp.gouv.ht. "
        "See module docstring for full approach."
    )


if __name__ == "__main__":
    run()
