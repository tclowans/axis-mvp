"""
Source: Copernicus Data Space (Sentinel-1/2 satellite imagery)
ID in inventory: COPERNICUS-HTI
Cadence: weekly (Sentinel-2 revisit ~5 days at equator)
Answers: Q5/Q7 (land cover change, flood extent, agricultural stress)
Effort estimate: L

# TODO — Copernicus requires free registration at https://dataspace.copernicus.eu/
# Set env vars: COPERNICUS_USER, COPERNICUS_PASSWORD (or OAuth2 token)
#
# API: OData / STAC
#   Authentication:
#     POST https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token
#         grant_type=password&username={USER}&password={PASS}&client_id=cdse-public
#
#   Search Sentinel-2 L2A over Haiti bbox:
#     GET https://catalogue.dataspace.copernicus.eu/odata/v1/Products
#         ?$filter=Collection/Name eq 'SENTINEL-2' and
#          ContentDate/Start gt 2026-05-01T00:00:00.000Z and
#          OData.CSC.Intersects(area=geography'SRID=4326;POLYGON((-74.5 17.9,-71.7 17.9,-71.7 20.1,-74.5 20.1,-74.5 17.9))')
#         &$top=10&$orderby=ContentDate/Start desc
#
# Processing pipeline (heavy — recommend running on cloud VM):
#   1. Download L2A tiles covering Haiti
#   2. Compute NDVI (vegetation health) per admin2 using rasterio + zonal_stats
#   3. Compare to baseline NDVI for same period in prior years (anomaly detection)
#   4. Load NDVI anomaly into climate_indicators with indicator_type='ndvi_anomaly'
#
# For flood detection: Sentinel-1 SAR backscatter change detection
# For crop monitoring: NDVI time series from Sentinel-2
#
# Simpler alternative: use Google Earth Engine (see earthengine.py) which
# provides a Python API with pre-processed NDVI composites.
#
# Additional packages: sentinelsat>=1.3.0 or requests-oauthlib, rasterio, rasterstats
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "copernicus"


def run():
    raise NotImplementedError(
        "Requires Copernicus Data Space account (COPERNICUS_USER, COPERNICUS_PASSWORD). "
        "See module docstring. Consider Google Earth Engine as simpler alternative."
    )


if __name__ == "__main__":
    run()
