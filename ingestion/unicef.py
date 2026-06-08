"""
Source: UNICEF Global Data (via SDMX API)
ID in inventory: UNICEF-HTI
Cadence: monthly (data updated ~annually but checking monthly catches new releases)
Answers: Q9 (child health indicators — stunting, wasting, vaccination, U5MR)
Effort estimate: S

Public SDMX API, no auth required.
Data is national-level only; loaded against a synthetic 'HTI' pcode
and disaggregated to admin2 by population weight in the risk_engine.
"""

import logging
import datetime
import httpx
from db.models import Session, IngestionLog, HealthIndicator

logger = logging.getLogger(__name__)

SDMX_URL = (
    "https://sdmx.data.unicef.org/ws/public/sdmxapi/rest/data/"
    "UNICEF,GLOBAL_DATAFLOW,1.0/HTI..?format=sdmx-json&lastNObservations=1"
)
SOURCE = "unicef"

# Indicators most relevant to AXIS community risk scoring
TARGET_INDICATORS = {
    "NT_ANT_WHZ_NE2": "Wasting prevalence (weight-for-height <-2SD)",
    "NT_ANT_HAZ_NE2": "Stunting prevalence (height-for-age <-2SD)",
    "IM_DTP3": "DTP3 immunization coverage",
    "IM_MCV2": "Measles 2nd-dose coverage",
    "CME_MRM0": "Infant mortality rate (per 1000 live births)",
    "CME_MRY0T4": "Under-5 mortality rate (per 1000 live births)",
    "MNCH_ANC4": "Antenatal care (4+ visits)",
    "MNCH_SAB": "Births attended by skilled health personnel",
    "WS_PPL_W-SM": "Population using safely managed drinking water",
    "WS_PPL_S-SM": "Population using safely managed sanitation",
}


def fetch() -> dict:
    resp = httpx.get(SDMX_URL, timeout=60, headers={"Accept": "application/json"})
    resp.raise_for_status()
    return resp.json()


def transform(raw: dict) -> list[dict]:
    """Parse SDMX-JSON into flat indicator rows keyed to national pcode 'HTI'."""
    structure = raw.get("structure", {})
    dimensions = structure.get("dimensions", {}).get("series", [])
    time_dimensions = structure.get("dimensions", {}).get("observation", [])

    # Build index → code maps for each dimension
    dim_values = {}
    for dim in dimensions:
        dim_values[dim["id"]] = [v["id"] for v in dim.get("values", [])]

    # Time periods list
    time_periods = [v["id"] for v in (time_dimensions[0].get("values", []) if time_dimensions else [])]

    datasets = raw.get("dataSets", [])
    if not datasets:
        return []

    series = datasets[0].get("series", {})
    records = []

    for key, series_data in series.items():
        indices = [int(i) for i in key.split(":")]

        # Extract indicator code from the INDICATOR dimension
        indicator_code = None
        for i, dim in enumerate(dimensions):
            if dim["id"] == "INDICATOR" and i < len(indices):
                vals = dim.get("values", [])
                idx = indices[i]
                if idx < len(vals):
                    indicator_code = vals[idx]["id"]
                break

        if indicator_code not in TARGET_INDICATORS:
            continue

        observations = series_data.get("observations", {})
        for obs_idx_str, obs_values in observations.items():
            obs_idx = int(obs_idx_str)
            value = obs_values[0] if obs_values else None
            if value is None:
                continue
            try:
                value = float(value)
            except (TypeError, ValueError):
                continue

            period_str = time_periods[obs_idx] if obs_idx < len(time_periods) else None
            period_dt = None
            if period_str:
                try:
                    period_dt = datetime.datetime.strptime(period_str[:4], "%Y")
                except ValueError:
                    pass

            records.append({
                "admin2_pcode": "HTI",   # national-level; risk_engine disaggregates
                "source": SOURCE,
                "indicator_code": indicator_code,
                "indicator_name": TARGET_INDICATORS[indicator_code],
                "value": value,
                "unit": None,
                "period_start": period_dt,
                "period_end": period_dt,
            })

    return records


def load(records: list[dict]) -> int:
    if not records:
        return 0
    with Session() as session:
        for rec in records:
            existing = (
                session.query(HealthIndicator)
                .filter_by(
                    source=rec["source"],
                    admin2_pcode=rec["admin2_pcode"],
                    indicator_code=rec["indicator_code"],
                    period_start=rec["period_start"],
                )
                .first()
            )
            if existing:
                existing.value = rec["value"]
            else:
                session.add(HealthIndicator(**rec))
        session.commit()
    return len(records)


def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: loaded {count} records ({len(set(r['indicator_code'] for r in records))} indicators)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
