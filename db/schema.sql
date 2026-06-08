-- =============================================================================
-- AXIS MVP — PostgreSQL + PostGIS Schema
-- Run once against an empty database with PostGIS extension available.
-- Connection: psql $AXIS_DB_URL -f db/schema.sql
-- =============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================================================
-- REFERENCE / SPINE TABLES
-- Load these first (static data). Everything else foreign-keys to admin2_pcode.
-- =============================================================================

-- Admin boundaries — sourced from HDX COD (Inventory ID: 77)
-- One row per commune (admin2). This is the spatial spine of AXIS.
CREATE TABLE IF NOT EXISTS admin_boundaries (
    pcode           VARCHAR(10)     PRIMARY KEY,        -- e.g. "HT0101"
    admin2_name     VARCHAR(100)    NOT NULL,
    admin2_name_fr  VARCHAR(100),
    admin1_pcode    VARCHAR(8)      NOT NULL,           -- e.g. "HT01"
    admin1_name     VARCHAR(100)    NOT NULL,
    admin0_pcode    VARCHAR(4)      NOT NULL DEFAULT 'HTI',
    geom            GEOMETRY(MultiPolygon, 4326) NOT NULL,
    area_km2        NUMERIC(10, 2),
    source_date     DATE,
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_admin_boundaries_geom
    ON admin_boundaries USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_admin_boundaries_admin1
    ON admin_boundaries (admin1_pcode);

-- Population estimates per commune — sourced from WorldPop (Inventory ID: 60)
CREATE TABLE IF NOT EXISTS population (
    pcode           VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    year            SMALLINT        NOT NULL,
    total           INTEGER         NOT NULL,
    source          VARCHAR(30)     NOT NULL DEFAULT 'worldpop',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (pcode, year, source)
);

-- =============================================================================
-- FOOD SECURITY TABLES
-- =============================================================================

-- IPC Acute Food Insecurity phases per commune (Inventory ID: 2)
CREATE TABLE IF NOT EXISTS ipc_classifications (
    id              UUID            PRIMARY KEY DEFAULT uuid_generate_v4(),
    pcode           VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    period_start    DATE            NOT NULL,
    period_end      DATE            NOT NULL,
    phase           SMALLINT        NOT NULL CHECK (phase BETWEEN 1 AND 5),
    -- Population counts in each phase
    pop_phase1      INTEGER,
    pop_phase2      INTEGER,
    pop_phase3      INTEGER,
    pop_phase4      INTEGER,
    pop_phase5      INTEGER,
    pop_total       INTEGER,
    analysis_type   VARCHAR(20),    -- "current" | "projected"
    source          VARCHAR(30)     NOT NULL DEFAULT 'ipc',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    UNIQUE (pcode, period_start, analysis_type)
);

CREATE INDEX IF NOT EXISTS idx_ipc_pcode ON ipc_classifications (pcode);
CREATE INDEX IF NOT EXISTS idx_ipc_period ON ipc_classifications (period_start DESC);

-- WFP HungerMap daily food security predictions (Inventory ID: 3)
-- Available at admin1 — disaggregated to admin2 by population weight in ingestion script
CREATE TABLE IF NOT EXISTS wfp_food_security (
    id              UUID            PRIMARY KEY DEFAULT uuid_generate_v4(),
    pcode           VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    recorded_date   DATE            NOT NULL,
    -- Prevalence of insufficient food consumption (0–100 %)
    pct_insufficient_food   NUMERIC(5, 2),
    -- Food Consumption Score components where available
    fcs_poor        NUMERIC(5, 2),
    fcs_borderline  NUMERIC(5, 2),
    -- Reduced Coping Strategy Index (rCSI)
    rcsi            NUMERIC(5, 2),
    data_source     VARCHAR(20)     NOT NULL DEFAULT 'wfp_hungermap',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    UNIQUE (pcode, recorded_date, data_source)
);

CREATE INDEX IF NOT EXISTS idx_wfp_fs_pcode ON wfp_food_security (pcode);
CREATE INDEX IF NOT EXISTS idx_wfp_fs_date  ON wfp_food_security (recorded_date DESC);

-- =============================================================================
-- SECURITY & ACCESS TABLES
-- =============================================================================

-- ACLED political violence and protest events (Inventory ID: 37)
CREATE TABLE IF NOT EXISTS acled_events (
    event_id        VARCHAR(20)     PRIMARY KEY,        -- ACLED's own ID
    pcode           VARCHAR(10)     REFERENCES admin_boundaries(pcode),
    event_date      DATE            NOT NULL,
    event_type      VARCHAR(60)     NOT NULL,           -- e.g. "Violence against civilians"
    sub_event_type  VARCHAR(60),
    actor1          VARCHAR(200),
    actor2          VARCHAR(200),
    location        VARCHAR(200),
    admin1          VARCHAR(100),
    admin2          VARCHAR(100),
    latitude        NUMERIC(9, 6)   NOT NULL,
    longitude       NUMERIC(9, 6)   NOT NULL,
    geom            GEOMETRY(Point, 4326),
    fatalities      SMALLINT        NOT NULL DEFAULT 0,
    notes           TEXT,
    source          VARCHAR(30)     NOT NULL DEFAULT 'acled',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_acled_pcode      ON acled_events (pcode);
CREATE INDEX IF NOT EXISTS idx_acled_date       ON acled_events (event_date DESC);
CREATE INDEX IF NOT EXISTS idx_acled_geom       ON acled_events USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_acled_type       ON acled_events (event_type);

-- Pre-aggregated ACLED weekly rollup per commune (materialized for dashboard speed)
CREATE TABLE IF NOT EXISTS acled_weekly_summary (
    pcode           VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    week_start      DATE            NOT NULL,           -- Monday
    event_count     INTEGER         NOT NULL DEFAULT 0,
    fatalities      INTEGER         NOT NULL DEFAULT 0,
    event_types     JSONB,                              -- {type: count, ...}
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (pcode, week_start)
);

CREATE INDEX IF NOT EXISTS idx_acled_weekly_pcode ON acled_weekly_summary (pcode);
CREATE INDEX IF NOT EXISTS idx_acled_weekly_week  ON acled_weekly_summary (week_start DESC);

-- =============================================================================
-- HEALTHCARE TABLES
-- =============================================================================

-- Health facility registry — sourced from Healthsites.io (Inventory ID: 18)
CREATE TABLE IF NOT EXISTS health_facilities (
    facility_id     VARCHAR(50)     PRIMARY KEY,        -- Healthsites UUID
    pcode           VARCHAR(10)     REFERENCES admin_boundaries(pcode),
    name            VARCHAR(200),
    facility_type   VARCHAR(60),                        -- e.g. "hospital", "clinic", "pharmacy"
    amenity         VARCHAR(60),                        -- OSM amenity tag
    operator        VARCHAR(200),
    operator_type   VARCHAR(60),                        -- "government" | "ngo" | "private"
    beds            INTEGER,
    opening_hours   VARCHAR(100),
    latitude        NUMERIC(9, 6),
    longitude       NUMERIC(9, 6),
    geom            GEOMETRY(Point, 4326),
    source          VARCHAR(30)     NOT NULL DEFAULT 'healthsites',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    last_verified   DATE
);

CREATE INDEX IF NOT EXISTS idx_health_facilities_pcode ON health_facilities (pcode);
CREATE INDEX IF NOT EXISTS idx_health_facilities_geom  ON health_facilities USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_health_facilities_type  ON health_facilities (facility_type);

-- Facility counts per commune (summary for risk scoring)
CREATE TABLE IF NOT EXISTS health_facility_summary (
    pcode           VARCHAR(10)     PRIMARY KEY REFERENCES admin_boundaries(pcode),
    total_facilities    INTEGER     NOT NULL DEFAULT 0,
    hospitals           INTEGER     NOT NULL DEFAULT 0,
    clinics             INTEGER     NOT NULL DEFAULT 0,
    total_beds          INTEGER,
    facilities_per_10k  NUMERIC(8, 2),
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- =============================================================================
-- DISPLACEMENT TABLE
-- =============================================================================

-- IOM Displacement Tracking Matrix (Inventory ID: 59)
CREATE TABLE IF NOT EXISTS iom_displacement (
    id              UUID            PRIMARY KEY DEFAULT uuid_generate_v4(),
    pcode           VARCHAR(10)     REFERENCES admin_boundaries(pcode),
    site_id         VARCHAR(30),
    site_name       VARCHAR(200),
    assessment_date DATE            NOT NULL,
    idp_individuals INTEGER         NOT NULL DEFAULT 0,
    idp_households  INTEGER,
    latitude        NUMERIC(9, 6),
    longitude       NUMERIC(9, 6),
    geom            GEOMETRY(Point, 4326),
    displacement_reason VARCHAR(100),
    source          VARCHAR(30)     NOT NULL DEFAULT 'iom_dtm',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    UNIQUE (site_id, assessment_date)
);

CREATE INDEX IF NOT EXISTS idx_iom_pcode ON iom_displacement (pcode);
CREATE INDEX IF NOT EXISTS idx_iom_date  ON iom_displacement (assessment_date DESC);
CREATE INDEX IF NOT EXISTS idx_iom_geom  ON iom_displacement USING GIST (geom);

-- IOM rollup per commune
CREATE TABLE IF NOT EXISTS iom_displacement_summary (
    pcode           VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    assessment_date DATE            NOT NULL,
    total_individuals   INTEGER     NOT NULL DEFAULT 0,
    total_households    INTEGER,
    site_count          INTEGER,
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (pcode, assessment_date)
);

-- =============================================================================
-- HAZARD ALERT TABLES
-- =============================================================================

-- USGS earthquake events (Inventory ID: 69)
CREATE TABLE IF NOT EXISTS usgs_earthquakes (
    usgs_id         VARCHAR(30)     PRIMARY KEY,
    event_time      TIMESTAMPTZ     NOT NULL,
    magnitude       NUMERIC(4, 2)   NOT NULL,
    depth_km        NUMERIC(7, 2),
    latitude        NUMERIC(9, 6)   NOT NULL,
    longitude       NUMERIC(9, 6)   NOT NULL,
    geom            GEOMETRY(Point, 4326),
    place           VARCHAR(200),
    -- nearest commune (may be NULL if offshore)
    pcode           VARCHAR(10)     REFERENCES admin_boundaries(pcode),
    distance_km     NUMERIC(7, 2),  -- distance from event to commune centroid
    mmi             NUMERIC(4, 2),  -- Modified Mercalli Intensity at epicenter
    source          VARCHAR(30)     NOT NULL DEFAULT 'usgs',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_usgs_time ON usgs_earthquakes (event_time DESC);
CREATE INDEX IF NOT EXISTS idx_usgs_geom ON usgs_earthquakes USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_usgs_mag  ON usgs_earthquakes (magnitude DESC);

-- GDACS multi-hazard alerts (Inventory ID: 70)
CREATE TABLE IF NOT EXISTS gdacs_alerts (
    gdacs_id        VARCHAR(30)     PRIMARY KEY,
    alert_time      TIMESTAMPTZ     NOT NULL,
    event_type      VARCHAR(10)     NOT NULL,   -- "TC" | "EQ" | "FL" | "VO" | "DR"
    alert_level     VARCHAR(10)     NOT NULL,   -- "Green" | "Orange" | "Red"
    alert_score     NUMERIC(6, 2),
    event_name      VARCHAR(100),
    latitude        NUMERIC(9, 6),
    longitude       NUMERIC(9, 6),
    geom            GEOMETRY(Point, 4326),
    affected_countries  TEXT[],
    url             TEXT,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    source          VARCHAR(30)     NOT NULL DEFAULT 'gdacs',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_gdacs_time   ON gdacs_alerts (alert_time DESC);
CREATE INDEX IF NOT EXISTS idx_gdacs_active ON gdacs_alerts (is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_gdacs_type   ON gdacs_alerts (event_type);

-- =============================================================================
-- INTEL / NEWS FEED TABLE
-- =============================================================================

-- ReliefWeb humanitarian reports (Inventory ID: 39)
CREATE TABLE IF NOT EXISTS reliefweb_reports (
    report_id       INTEGER         PRIMARY KEY,        -- ReliefWeb numeric ID
    title           VARCHAR(500)    NOT NULL,
    published_at    TIMESTAMPTZ,
    updated_at      TIMESTAMPTZ,
    country         VARCHAR(100),
    theme           TEXT[],                             -- e.g. ["Food and Nutrition", "Health"]
    source_org      VARCHAR(200),
    format_type     VARCHAR(50),                        -- "Situation Report", "Map", etc.
    url             TEXT,
    body_excerpt    TEXT,                               -- first ~500 chars of body
    source          VARCHAR(30)     NOT NULL DEFAULT 'reliefweb',
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_reliefweb_published ON reliefweb_reports (published_at DESC);
CREATE INDEX IF NOT EXISTS idx_reliefweb_theme     ON reliefweb_reports USING GIN (theme);

-- =============================================================================
-- RISK SCORING TABLE
-- =============================================================================

-- Composite risk scores per commune per day, produced by scoring/risk_engine.py
CREATE TABLE IF NOT EXISTS risk_scores (
    pcode               VARCHAR(10)     NOT NULL REFERENCES admin_boundaries(pcode),
    score_date          DATE            NOT NULL,
    -- Composite
    risk_score          NUMERIC(5, 2)   NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_tier           VARCHAR(10)     NOT NULL,   -- "critical" | "high" | "medium" | "low"
    -- Component scores (each 0–100 before weighting)
    food_score          NUMERIC(5, 2),
    security_score      NUMERIC(5, 2),
    health_score        NUMERIC(5, 2),
    displacement_score  NUMERIC(5, 2),
    hazard_score        NUMERIC(5, 2),
    -- Raw indicator values snapshotted for traceability
    ipc_phase           SMALLINT,
    wfp_pct_insecure    NUMERIC(5, 2),
    acled_events_30d    INTEGER,
    acled_fatalities_30d INTEGER,
    idp_count           INTEGER,
    active_hazards      SMALLINT,
    health_facilities   INTEGER,
    -- Metadata
    indicators_available SMALLINT,      -- how many of 6 indicators had data
    engine_version      VARCHAR(20)     NOT NULL DEFAULT '1.0',
    computed_at         TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (pcode, score_date)
);

CREATE INDEX IF NOT EXISTS idx_risk_date  ON risk_scores (score_date DESC);
CREATE INDEX IF NOT EXISTS idx_risk_score ON risk_scores (risk_score DESC);
CREATE INDEX IF NOT EXISTS idx_risk_tier  ON risk_scores (risk_tier);

-- =============================================================================
-- INGESTION LOG TABLE
-- =============================================================================

-- Every ingestion run is logged here for monitoring and debugging
CREATE TABLE IF NOT EXISTS ingestion_log (
    id              UUID            PRIMARY KEY DEFAULT uuid_generate_v4(),
    source          VARCHAR(50)     NOT NULL,           -- matches ingestion script name
    started_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    completed_at    TIMESTAMPTZ,
    record_count    INTEGER,
    status          VARCHAR(10)     NOT NULL DEFAULT 'running',  -- "running" | "success" | "error"
    error_message   TEXT,
    metadata        JSONB                               -- optional: params, fetch URLs, etc.
);

CREATE INDEX IF NOT EXISTS idx_ingestion_log_source ON ingestion_log (source, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_ingestion_log_status ON ingestion_log (status) WHERE status = 'error';

-- =============================================================================
-- UNMATCHED RECORDS TABLE
-- =============================================================================

-- Records that could not be joined to a known admin2_pcode
CREATE TABLE IF NOT EXISTS unmatched_records (
    id              UUID            PRIMARY KEY DEFAULT uuid_generate_v4(),
    source          VARCHAR(50)     NOT NULL,
    raw_location    TEXT,           -- original location string from source
    raw_lat         NUMERIC(9, 6),
    raw_lon         NUMERIC(9, 6),
    raw_admin1      VARCHAR(100),
    raw_admin2      VARCHAR(100),
    raw_record      JSONB,          -- full raw record for manual review
    ingested_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_unmatched_source ON unmatched_records (source, ingested_at DESC);

-- =============================================================================
-- USEFUL VIEWS
-- =============================================================================

-- Latest risk score per commune (for API / dashboard)
CREATE OR REPLACE VIEW v_latest_risk AS
SELECT
    r.*,
    a.admin2_name,
    a.admin2_name_fr,
    a.admin1_name,
    a.geom,
    p.total AS population
FROM risk_scores r
JOIN (
    SELECT pcode, MAX(score_date) AS latest_date
    FROM risk_scores
    GROUP BY pcode
) latest ON r.pcode = latest.pcode AND r.score_date = latest.latest_date
JOIN admin_boundaries a ON r.pcode = a.pcode
LEFT JOIN population p ON r.pcode = p.pcode AND p.year = 2020 AND p.source = 'worldpop';

-- Facility access score per commune (facilities per 10,000 people)
CREATE OR REPLACE VIEW v_health_access AS
SELECT
    f.pcode,
    COUNT(*) AS facility_count,
    COUNT(*) FILTER (WHERE f.facility_type = 'hospital') AS hospitals,
    SUM(f.beds) AS total_beds,
    ROUND(COUNT(*) * 10000.0 / NULLIF(p.total, 0), 2) AS facilities_per_10k
FROM health_facilities f
LEFT JOIN population p ON f.pcode = p.pcode AND p.year = 2020 AND p.source = 'worldpop'
GROUP BY f.pcode, p.total;

-- Active alerts (last 7 days)
CREATE OR REPLACE VIEW v_active_alerts AS
SELECT 'usgs' AS source, usgs_id AS alert_id, event_time AS alert_time,
    'EQ' AS event_type, CAST(magnitude AS TEXT) AS severity,
    place AS description, geom
FROM usgs_earthquakes
WHERE event_time > now() - INTERVAL '7 days'
  AND magnitude >= 3.5
UNION ALL
SELECT 'gdacs', gdacs_id, alert_time, event_type, alert_level,
    event_name, geom
FROM gdacs_alerts
WHERE is_active = TRUE
  AND alert_time > now() - INTERVAL '7 days';
