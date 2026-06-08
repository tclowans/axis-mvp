import os
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

app = FastAPI(title="AXIS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DASHBOARD_DIR = Path(__file__).parent.parent / "dashboard"

# Serve dashboard static files at /
app.mount("/static", StaticFiles(directory=str(DASHBOARD_DIR)), name="static")

@app.get("/", include_in_schema=False)
def serve_dashboard():
    return FileResponse(str(DASHBOARD_DIR / "index.html"))


DB_PARAMS = dict(
    host="aws-1-us-west-2.pooler.supabase.com",
    port=6543,
    dbname="postgres",
    user="postgres.zabyuxudqhvstdhhhcnk",
    password="P_2dwd-R.b%YG84",
)


def get_conn():
    return psycopg2.connect(**DB_PARAMS)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/risk")
def risk_geojson():
    """GeoJSON FeatureCollection — one feature per commune with risk score + indicators."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # Try the scored view first; fall back to just boundaries if no scores yet
            cur.execute("""
                SELECT
                    a.pcode           AS admin2_pcode,
                    a.admin2_name,
                    a.admin2_name_fr,
                    a.admin1_name,
                    a.admin1_pcode,
                    p.total           AS population,
                    r.risk_score,
                    r.risk_tier,
                    r.ipc_phase,
                    r.wfp_pct_insecure  AS pctfc,
                    r.acled_events_30d  AS acled_events,
                    r.acled_fatalities_30d AS acled_fatalities,
                    r.idp_count         AS idp_population,
                    r.active_hazards    AS hazard_alerts,
                    ST_AsGeoJSON(a.geom)::json AS geometry
                FROM admin_boundaries a
                LEFT JOIN (
                    SELECT DISTINCT ON (pcode) *
                    FROM risk_scores
                    ORDER BY pcode, score_date DESC
                ) r ON a.pcode = r.pcode
                LEFT JOIN population p
                    ON a.pcode = p.pcode AND p.year = 2020 AND p.source = 'worldpop'
                ORDER BY a.pcode
            """)
            rows = cur.fetchall()

    features = []
    for row in rows:
        geom = row.pop("geometry", None)
        if geom is None:
            continue
        features.append({
            "type": "Feature",
            "geometry": geom,
            "properties": dict(row),
        })

    return {"type": "FeatureCollection", "features": features}


@app.get("/api/risk/{pcode}")
def risk_detail(pcode: str):
    """Latest risk score + all indicator history for a single commune."""
    pcode = pcode.upper()
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT a.pcode, a.admin2_name, a.admin1_name,
                       r.*,
                       p.total AS population
                FROM admin_boundaries a
                LEFT JOIN (
                    SELECT DISTINCT ON (pcode) *
                    FROM risk_scores ORDER BY pcode, score_date DESC
                ) r ON a.pcode = r.pcode
                LEFT JOIN population p ON a.pcode = p.pcode
                    AND p.year = 2020 AND p.source = 'worldpop'
                WHERE a.pcode = %s
            """, (pcode,))
            row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"Commune {pcode} not found")
    return dict(row)


@app.get("/api/alerts")
def alerts():
    """Active hazard alerts (GDACS + USGS last 7 days) as GeoJSON points."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT source, alert_id, alert_time, event_type,
                       severity, description,
                       ST_AsGeoJSON(geom)::json AS geometry
                FROM v_active_alerts
                ORDER BY alert_time DESC
            """)
            rows = cur.fetchall()

    features = []
    for row in rows:
        geom = row.pop("geometry", None)
        features.append({
            "type": "Feature",
            "geometry": geom,
            "properties": dict(row),
        })
    return {"type": "FeatureCollection", "features": features}


@app.get("/api/intel")
def intel():
    """Latest 20 ReliefWeb + GDELT + Le Nouvelliste reports."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT report_id, title, published_at AS date, url,
                       source_org AS source, body_excerpt
                FROM reliefweb_reports
                ORDER BY published_at DESC NULLS LAST
                LIMIT 20
            """)
            rows = cur.fetchall()
    return [dict(r) for r in rows]


@app.get("/api/facilities")
def facilities(type: str = None):
    """All health facilities and NGOs as GeoJSON points.
    Optional ?type=hospital|clinic|ngo|pharmacy|doctors to filter.
    """
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if type:
                cur.execute("""
                    SELECT facility_id, name, facility_type, amenity,
                           operator, operator_type, opening_hours,
                           latitude, longitude,
                           ST_AsGeoJSON(geom)::json AS geometry
                    FROM health_facilities
                    WHERE facility_type = %s
                      AND latitude IS NOT NULL
                    ORDER BY facility_type, name
                """, (type,))
            else:
                cur.execute("""
                    SELECT facility_id, name, facility_type, amenity,
                           operator, operator_type, opening_hours,
                           latitude, longitude,
                           ST_AsGeoJSON(geom)::json AS geometry
                    FROM health_facilities
                    WHERE latitude IS NOT NULL
                    ORDER BY facility_type, name
                """)
            rows = cur.fetchall()

    features = []
    for row in rows:
        geom = row.pop("geometry", None)
        props = dict(row)
        # Parse encoded status from opening_hours field
        oh = props.get("opening_hours") or ""
        if oh.startswith("status:"):
            parts = oh[7:].split("|", 1)
            props["status"] = parts[0]
            props["opening_hours"] = parts[1] if len(parts) > 1 else None
        else:
            props["status"] = "unknown"
        features.append({
            "type": "Feature",
            "geometry": geom,
            "properties": props,
        })
    return {"type": "FeatureCollection", "features": features}


@app.get("/api/status")
def status():
    """Ingestion pipeline status — last run per source."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT DISTINCT ON (source)
                    source, started_at, completed_at, record_count, status
                FROM ingestion_log
                ORDER BY source, started_at DESC
            """)
            rows = cur.fetchall()
    return [dict(r) for r in rows]
