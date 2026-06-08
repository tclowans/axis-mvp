"""
Source: HDX Haiti Education Datasets
ID in inventory: HDX-EDU-HTI
Cadence: monthly check (data updated infrequently)
Answers: Q10 (school locations, damage assessments, enrolment)
Effort estimate: S

Uses the HDX CKAN API to find and download Haiti education datasets.
No auth required for public datasets.

API:
  GET https://data.humdata.org/api/3/action/package_search
      ?q=education&fq=groups:hti&rows=20
  Returns dataset metadata including resource download URLs.
"""

import logging
import datetime
import httpx
import io
from db.models import Session, IngestionLog, EducationIndicator, UnmatchedRecord

logger = logging.getLogger(__name__)

HDX_SEARCH_URL = "https://data.humdata.org/api/3/action/package_search"
SOURCE = "hdx_education"

# Datasets known to contain Haiti commune-level education data
TARGET_DATASET_KEYWORDS = ["school", "education", "menfp", "ecole"]


def fetch() -> list[dict]:
    """Search HDX for Haiti education datasets; return list of resource metadata."""
    try:
        resp = httpx.get(
            HDX_SEARCH_URL,
            params={"q": "education", "fq": "groups:hti", "rows": 20},
            headers={"User-Agent": "axis-mvp/1.0 (humanitarian data project)"},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        packages = data.get("result", {}).get("results", [])
    except Exception as e:
        raise RuntimeError(f"HDX search failed: {e}")

    resources = []
    for pkg in packages:
        name = pkg.get("name", "").lower()
        title = pkg.get("title", "").lower()
        if not any(kw in name or kw in title for kw in TARGET_DATASET_KEYWORDS):
            continue
        for resource in pkg.get("resources", []):
            fmt = (resource.get("format") or "").upper()
            if fmt in ("CSV", "XLS", "XLSX"):
                resources.append({
                    "dataset_name": pkg.get("name"),
                    "dataset_title": pkg.get("title"),
                    "resource_name": resource.get("name"),
                    "url": resource.get("url"),
                    "format": fmt,
                    "last_modified": resource.get("last_modified"),
                })
    return resources


def transform(resources: list[dict]) -> list[dict]:
    raise NotImplementedError(
        "Download each CSV/XLS resource and map columns to EducationIndicator schema. "
        "Column names vary by dataset — inspect manually first, then implement parser."
    )


def load(records: list[dict]) -> int:
    raise NotImplementedError("Upsert into education_indicators with source='hdx_education'")


def run():
    resources = fetch()
    logger.info(f"{SOURCE}: found {len(resources)} education resources on HDX")
    for r in resources:
        logger.info(f"  {r['dataset_title']} — {r['resource_name']} ({r['format']}) — {r['url']}")
    records = transform(resources)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
