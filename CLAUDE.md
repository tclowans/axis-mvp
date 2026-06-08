# AXIS MVP — Claude Code Project Guide

## What This Is

AXIS (Adaptive Cross-Integrated System) is a multi-sector operational intelligence
platform for Haiti. It ingests publicly available data across food security, healthcare,
agriculture, education, and security/access — normalizes it to a shared geospatial spine —
and produces a composite community risk score and a "Common Operating Picture" map dashboard.

This MVP focuses entirely on publicly available data. It does NOT yet integrate
HaitiOne field intelligence, feeding-program telemetry, or True North maritime data.
Those are Phase 2.

---

## Architecture

```
ingestion/          One script per data source. Each script:
                    1. Fetches/downloads raw data
                    2. Normalizes to the AXIS schema (see db/models.py)
                    3. Upserts into PostgreSQL/PostGIS
                    4. Logs run timestamp and record count

db/
  schema.sql        PostGIS schema — run once to initialize
  models.py         SQLAlchemy ORM models (mirrors schema.sql)
  seed/             Static reference data (COD boundaries, WorldPop raster)

scoring/
  risk_engine.py    Rule-based composite risk scorer — runs after ingestion
  weights.yaml      Adjustable weights per indicator and sector

api/
  main.py           FastAPI app — serves GeoJSON risk layer + indicator data

dashboard/
  index.html        Single-file Leaflet.js dashboard (no build step)

tests/              One test file per ingestion script
```

---

## The Data Spine

**Every record in AXIS is keyed to an admin2_pcode.**

Haiti administrative hierarchy:
- Admin 0: Country (HTI)
- Admin 1: Department (10 departments) — `admin1_pcode` e.g. `HT01`
- Admin 2: Commune (145 communes) — `admin2_pcode` e.g. `HT0101` ← PRIMARY KEY

The `admin_boundaries` table is the source of truth for all pcodes. Load it first
from the HDX Common Operational Datasets (COD) before running any other ingestion.

When a source provides data at admin 1 only, disaggregate proportionally by population
weight using the `population` table. When a source provides point data (e.g. ACLED
events, health facilities), spatially join to the commune polygon to assign pcode.

**Never invent pcodes.** If a record cannot be matched to a known pcode, write it to
the `unmatched_records` table with source and raw location string for manual review.

---

## Tech Stack

| Layer | Choice | Rationale |
|---|---|---|
| Database | PostgreSQL 15 + PostGIS 3 | Spatial queries, solid JSON support |
| ORM | SQLAlchemy 2.x | Consistent across ingestion scripts |
| Ingestion | Python 3.11, httpx, geopandas | Fast async HTTP, native spatial |
| Scheduling | cron (MVP) → Airflow (Phase 2) | Start simple |
| API | FastAPI + uvicorn | Lightweight, auto-docs |
| Dashboard | Leaflet.js (CDN) | No build step, works in low-bandwidth |
| Raster | rasterio, numpy | CHIRPS, WorldPop GeoTIFF processing |

Python dependencies are in `requirements.txt`. Install with:
```bash
pip install -r requirements.txt
```

Database connection string is read from env var `AXIS_DB_URL`.
Default for local dev: `postgresql://axis:axis@localhost:5432/axis`

---

## Ingestion Script Pattern

Every script in `ingestion/` follows this pattern:

```python
"""
Source: <Source Name>
ID in inventory: <ID from spreadsheet>
Cadence: <how often to run>
Answers: <Q1 / Q2 / Q6 etc>
Effort estimate: S / M / L
"""

import logging
from db.models import Session, IngestionLog

logger = logging.getLogger(__name__)

def fetch() -> list[dict]:
    """Download/request raw data. Return list of raw records."""
    ...

def transform(raw: list[dict]) -> list[dict]:
    """Normalize to AXIS schema. Always include admin2_pcode."""
    ...

def load(records: list[dict]) -> int:
    """Upsert into DB. Return count of records written."""
    ...

def run():
    raw = fetch()
    records = transform(raw)
    count = load(records)
    IngestionLog.record(source=__name__, count=count)
    logger.info(f"{__name__}: loaded {count} records")

if __name__ == "__main__":
    run()
```

---

## Sprint 1 Sources (build these first, in order)

### 1. HDX COD Admin Boundaries — `ingestion/hdx_cod_boundaries.py`
- URL: https://data.humdata.org/dataset/cod-ab-hti
- Format: Shapefile / GeoJSON
- Load the admin2 polygon layer into `admin_boundaries`
- This must succeed before anything else runs
- Effort: XS

### 2. WorldPop Population Grid — `ingestion/worldpop.py`
- URL: https://www.worldpop.org/geodata/summary?id=6545 (Haiti 2020, 100m)
- Format: GeoTIFF
- Zonal stats: sum population pixels within each admin2 polygon
- Load per-commune totals into `population`
- Effort: S

### 3. IPC Food Security Phases — `ingestion/ipc.py`
- URL: https://www.ipcinfo.org/ipc-country-analysis/en/?country=HTI
- API: https://docs.api.ipcinfo.org (requires free API key)
- Load phase (1–5), period, and population-in-phase per admin2
- Effort: M

### 4. WFP HungerMap LIVE — `ingestion/wfp_hungermap.py`
- URL: https://hungermap.wfp.org/
- API: https://api.hungermapdata.org/v2/info/country/HTI (no auth for country summary)
- Provides daily predicted prevalence of insufficient food consumption (pctfc)
- Available at admin1; disaggregate to admin2 by population weight
- Effort: M

### 5. ACLED Security Events — `ingestion/acled.py`
- URL: https://acleddata.com/data-export-tool/
- API: https://api.acleddata.com/acled/read (requires free registration + API key)
- Env vars: `ACLED_EMAIL`, `ACLED_KEY`
- Filter: `country=Haiti`, pull last 90 days on first run, then weekly delta
- Spatially join event lat/lon to admin2 polygon → assign pcode
- Aggregate: event count, fatalities, event types per admin2 per week
- Effort: M

### 6. USGS Earthquake Feed — `ingestion/usgs_earthquake.py`
- URL: https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php
- Feed: past 30 days, M2.5+, GeoJSON — no auth required
- Filter to bbox: lat 17.9–20.1, lon -74.5–-71.7 (Haiti)
- Effort: S

### 7. GDACS Hazard Alerts — `ingestion/gdacs.py`
- URL: https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?fromDate=...
- Filter eventtype to TC (tropical cyclone), EQ (earthquake), FL (flood)
- Filter to Haiti bbox
- Effort: S

### 8. ReliefWeb Intel Feed — `ingestion/reliefweb.py`
- URL: https://api.reliefweb.int/v1/reports?appname=axis-mvp&filter[field]=country.iso3&filter[value]=HTI
- Pull latest 50 reports per run; store title, date, URL, body excerpt
- Effort: S

### 9. Healthsites.io Facility Registry — `ingestion/healthsites.py`
- URL: https://healthsites.io/api/v3/facilities/?api-key=<KEY>&country=Haiti
- Env var: `HEALTHSITES_API_KEY` (free registration)
- Load into `health_facilities` with geometry point → assign admin2_pcode via spatial join
- Effort: S

### 10. IOM DTM Displacement — `ingestion/iom_dtm.py`
- URL: https://dtm.iom.int/haiti — download latest dataset from HDX
- HDX dataset: https://data.humdata.org/dataset/haiti-master-list-report
- CSV with IDP site location, population; spatial join to admin2
- Effort: M

---

## Risk Scoring

After all ingestion scripts run, execute `scoring/risk_engine.py`.

The engine computes a composite `risk_score` (0–100) per admin2 per day.
Scores are stored in the `risk_scores` table and served by the API.

### Indicator Inputs (Sprint 1)

| Indicator | Source | Weight | Direction |
|---|---|---|---|
| IPC phase | IPC | 25% | Higher phase = higher risk |
| Food consumption prevalence | WFP HungerMap | 20% | Higher pct = higher risk |
| ACLED event count (30d) | ACLED | 20% | More events = higher risk |
| ACLED fatalities (30d) | ACLED | 10% | More = higher risk |
| Active hazard alerts | GDACS/USGS | 15% | Any active = elevated |
| IDP population | IOM DTM | 10% | More IDPs = higher risk |

Weights are configurable in `scoring/weights.yaml` — do not hardcode them.

Each indicator is normalized to 0–1 using min-max scaling across all communes
before applying weights. A commune with missing data for an indicator gets the
national median for that indicator (not zero).

---

## API Endpoints

`GET /api/risk` — GeoJSON FeatureCollection, one feature per commune, with
`risk_score` and all indicator values as properties. Used by the dashboard map.

`GET /api/risk/{pcode}` — Detail for a single commune.

`GET /api/alerts` — Active hazard alerts (GDACS + USGS) as GeoJSON points.

`GET /api/intel` — Latest 20 ReliefWeb reports, JSON array.

`GET /api/health` — Liveness check. Returns `{"status": "ok"}`.

---

## Dashboard

`dashboard/index.html` is a single self-contained file. No npm, no bundler.
It loads Leaflet.js and Chart.js from CDN.

Layout:
- Full-screen Leaflet map, choropleth by `risk_score` (green → red)
- Left sidebar: top 5 highest-risk communes, active alerts, latest intel items
- Click commune polygon → popup with all indicator breakdown
- Toggle buttons to switch map layer between sectors (food / security / health)

Dashboard calls `http://localhost:8000/api/...` by default.
Set `AXIS_API_BASE` in `dashboard/config.js` to override for production.

---

## Environment Variables

```bash
AXIS_DB_URL=postgresql://axis:axis@localhost:5432/axis
ACLED_EMAIL=your@email.com
ACLED_KEY=your_acled_api_key
HEALTHSITES_API_KEY=your_healthsites_key
IPC_API_KEY=your_ipc_key        # optional for MVP — can use static downloads
```

Copy `.env.example` to `.env` and fill in values. Never commit `.env`.

---

## Running Locally

```bash
# 1. Start PostgreSQL with PostGIS
docker compose up -d db

# 2. Initialize schema
psql $AXIS_DB_URL -f db/schema.sql

# 3. Seed static data (boundaries + population) — run once
python ingestion/hdx_cod_boundaries.py
python ingestion/worldpop.py

# 4. Run dynamic ingestion
python ingestion/ipc.py
python ingestion/wfp_hungermap.py
python ingestion/acled.py
python ingestion/usgs_earthquake.py
python ingestion/gdacs.py
python ingestion/reliefweb.py
python ingestion/healthsites.py
python ingestion/iom_dtm.py

# 5. Score
python scoring/risk_engine.py

# 6. Start API
uvicorn api.main:app --reload

# 7. Open dashboard
open dashboard/index.html
```

---

## Conventions

- All timestamps stored as UTC, column name `recorded_at`
- All geometry stored as `GEOMETRY(Point, 4326)` or `GEOMETRY(MultiPolygon, 4326)`
- Source name stored as a short string constant e.g. `"acled"`, `"ipc"`, `"wfp_hungermap"`
- Upserts use `ON CONFLICT (source, pcode, period_start) DO UPDATE` pattern
- Log every ingestion run to `ingestion_log` table (source, started_at, completed_at, record_count, status)
- Tests live in `tests/test_<script_name>.py` and use pytest + responses (mock HTTP)
- Comments in code reference source ID from the AXIS Public Data Sources Inventory spreadsheet

---

## What This MVP Does NOT Do

- Real-time streaming (Airflow/Kafka is Phase 2)
- Predictive analytics or ML models (Phase 2)
- HaitiOne field intelligence integration (Phase 2)
- True North maritime corridor data (Phase 2)
- User authentication on the dashboard (Phase 2)
- Automated alerting / notifications (Phase 2)
