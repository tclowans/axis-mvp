"""
Source: NGO Safety (ngosafety.org)
ID in inventory: NGO-SAFETY-HTI
Cadence: weekly
Answers: Q6 (NGO security incidents and access constraints)
Effort estimate: L

# TODO — NGO Safety operates a closed reporting network for NGO security incidents.
# Data is NOT publicly accessible via API.
#
# Access options:
#
# Option A (recommended): Register as an NGO member at https://www.ngosafety.org/
#   Member organizations receive incident reports via email digest and have access
#   to the member portal. No programmatic API is offered.
#
# Option B: The Haiti Humanitarian Country Team (HCT) receives NGO Safety
#   reports as part of the security cluster. If AXIS is deployed within an HCT
#   context, request data-sharing from the security cluster coordinator.
#
# Option C: ACLED (acled.py) captures many of the same incidents from public
#   sources. For MVP, treat ACLED as covering this source's content.
#
# If member access is obtained, implement scraping of the member portal or
# parse the weekly email digest (forwarded to a monitored inbox).
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "ngo_safety"


def run():
    raise NotImplementedError(
        "NGO Safety requires member organization access. "
        "See module docstring. For MVP, ACLED covers similar incident data."
    )


if __name__ == "__main__":
    run()
