"""
Source: UNESCO UIS (Institute for Statistics)
ID in inventory: UNESCO-UIS-HTI
Cadence: annual (data updated once per year, typically Q3)
Answers: Q10 (education access, completion, out-of-school rates)
Effort estimate: S

Public API, no auth required.
Base: https://api.uis.unesco.org/api/public/data/indicators

# TODO — The indicator code format requires verification. Known working patterns:
#   ?indicator={CODE}&geo=HTI&format=json
#
# Priority indicators for AXIS:
#   ROFST.1.cp     Out-of-school rate, primary (%)
#   ROFST.2.cp     Out-of-school rate, lower secondary (%)
#   COMPLETION.1   Primary completion rate (%)
#   COMPLETION.2   Lower secondary completion rate (%)
#   NERA.1.cp      Net enrolment rate, primary (%)
#   PTRHC.1        Pupil-teacher ratio, primary
#
# To discover valid codes, query the indicator metadata endpoint:
#   GET https://api.uis.unesco.org/api/public/data/indicators/metadata?format=json
#
# Data is national-level; load against admin2_pcode='HTI'.
# Disaggregate to admin2 by under-5 population from worldpop if needed.
"""

import logging
import datetime
import httpx
from db.models import Session, IngestionLog, EducationIndicator

logger = logging.getLogger(__name__)

API_BASE = "https://api.uis.unesco.org/api/public/data/indicators"
SOURCE = "unesco"

TARGET_INDICATORS = {
    "ROFST.1.cp": "Out-of-school rate, primary (%)",
    "ROFST.2.cp": "Out-of-school rate, lower secondary (%)",
    "COMPLETION.1": "Primary completion rate (%)",
    "COMPLETION.2": "Lower secondary completion rate (%)",
    "NERA.1.cp": "Net enrolment rate, primary (%)",
    "PTRHC.1": "Pupil-teacher ratio, primary",
}


def fetch() -> list[dict]:
    # TODO: verify indicator codes against metadata endpoint before running
    raise NotImplementedError(
        "Verify indicator codes at: "
        "https://api.uis.unesco.org/api/public/data/indicators/metadata?format=json "
        "then implement fetch loop over TARGET_INDICATORS"
    )
    records = []
    for code, name in TARGET_INDICATORS.items():
        try:
            resp = httpx.get(
                API_BASE,
                params={"indicator": code, "geo": "HTI", "format": "json"},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            for row in data.get("records", []):
                row["_indicator_code"] = code
                row["_indicator_name"] = name
                records.append(row)
        except Exception as e:
            logger.warning(f"unesco: indicator {code} failed: {e}")
    return records


def transform(raw: list[dict]) -> list[dict]:
    raise NotImplementedError("Map UIS response fields to EducationIndicator schema")


def load(records: list[dict]) -> int:
    raise NotImplementedError("Upsert into education_indicators with source='unesco'")


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records")


if __name__ == "__main__":
    run()
