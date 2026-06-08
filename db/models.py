import os
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from geoalchemy2 import Geometry
import datetime

DATABASE_URL = os.environ.get("AXIS_DB_URL", "postgresql://axis:axis@localhost:5432/axis")

engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
Base = declarative_base()


class AdminBoundary(Base):
    __tablename__ = "admin_boundaries"

    admin2_pcode = Column(String, primary_key=True)
    admin2_name = Column(String)
    admin1_pcode = Column(String)
    admin1_name = Column(String)
    geom = Column(Geometry("MULTIPOLYGON", srid=4326))


class Population(Base):
    __tablename__ = "population"

    admin2_pcode = Column(String, primary_key=True)
    population = Column(Float)
    source_year = Column(Integer)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class FoodSecurity(Base):
    __tablename__ = "food_security"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)
    ipc_phase = Column(Integer)
    pctfc = Column(Float)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)
    event_date = Column(DateTime)
    event_type = Column(String)
    fatalities = Column(Integer)
    geom = Column(Geometry("POINT", srid=4326))
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class HazardAlert(Base):
    __tablename__ = "hazard_alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)
    alert_type = Column(String)
    severity = Column(String)
    event_date = Column(DateTime)
    geom = Column(Geometry("POINT", srid=4326))
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class HealthFacility(Base):
    __tablename__ = "health_facilities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    name = Column(String)
    facility_type = Column(String)
    geom = Column(Geometry("POINT", srid=4326))
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class Displacement(Base):
    __tablename__ = "displacement"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)
    idp_population = Column(Integer)
    period_start = Column(DateTime)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    score_date = Column(DateTime)
    risk_score = Column(Float)
    ipc_phase = Column(Float)
    pctfc = Column(Float)
    acled_events = Column(Float)
    acled_fatalities = Column(Float)
    hazard_alerts = Column(Float)
    idp_population = Column(Float)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class IntelReport(Base):
    __tablename__ = "intel_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String)
    title = Column(String)
    report_date = Column(DateTime)
    url = Column(String)
    body_excerpt = Column(Text)
    tone = Column(Float)          # GDELT tone score: negative = bad news, positive = good
    domain = Column(String)       # source domain e.g. 'lenouvelliste.com'
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class EducationIndicator(Base):
    """Education indicators from UNESCO UIS, MENFP, HDX — one row per indicator per commune per period."""
    __tablename__ = "education_indicators"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)     # 'HTI' for national-level data
    source = Column(String)           # 'unesco', 'menfp', 'hdx_education'
    indicator_code = Column(String)   # e.g. 'ROFST.1.cp' (out-of-school rate, primary)
    indicator_name = Column(String)
    value = Column(Float)
    unit = Column(String)
    period_start = Column(DateTime)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class ClimateIndicator(Base):
    """Rainfall and climate data from CHIRPS and similar sources per commune per period."""
    __tablename__ = "climate_indicators"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)           # 'chirps', 'usgs_fews_ndvi'
    indicator_type = Column(String)   # 'rainfall_mm', 'ndvi', 'spi' (std precipitation index)
    value = Column(Float)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class HealthIndicator(Base):
    """Stores health indicators from UNICEF, PAHO, MSPP — one row per indicator per commune per period."""
    __tablename__ = "health_indicators"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)           # 'unicef', 'paho', 'mspp'
    indicator_code = Column(String)   # e.g. 'NT_ANT_WHZ_NE2' (wasting), 'IM_DTP3' (DTP3 coverage)
    indicator_name = Column(String)
    value = Column(Float)
    unit = Column(String)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class CholraSurveillance(Base):
    """Weekly cholera case counts from PAHO/MSPP situation reports."""
    __tablename__ = "cholera_surveillance"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    source = Column(String)           # 'paho_cholera', 'mspp'
    week_start = Column(DateTime)
    suspected_cases = Column(Integer)
    confirmed_cases = Column(Integer)
    deaths = Column(Integer)
    attack_rate = Column(Float)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class SecurityAdvisory(Base):
    """Travel / security advisories from State Dept, NGO Safety, etc."""
    __tablename__ = "security_advisories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String)           # 'state_dept', 'ngo_safety'
    scope = Column(String)            # 'HTI' (national) or admin1_pcode
    advisory_level = Column(Integer)  # 1–4 for State Dept; normalize others to same scale
    advisory_text = Column(Text)
    issued_at = Column(DateTime)
    url = Column(String)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class InfrastructureFeature(Base):
    """OSM infrastructure counts per commune — roads, markets, water, schools."""
    __tablename__ = "infrastructure"

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin2_pcode = Column(String)
    feature_type = Column(String)   # 'road_km', 'market', 'water_point', 'school'
    count = Column(Float)           # km for roads, count for points
    source = Column(String, default="osm")
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class UnmatchedRecord(Base):
    __tablename__ = "unmatched_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String)
    raw_location = Column(String)
    raw_data = Column(Text)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow)


class IngestionLog(Base):
    __tablename__ = "ingestion_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    record_count = Column(Integer)
    status = Column(String)

    @classmethod
    def record(cls, source: str, count: int, status: str = "ok"):
        with Session() as session:
            entry = cls(
                source=source,
                completed_at=datetime.datetime.utcnow(),
                record_count=count,
                status=status,
            )
            session.add(entry)
            session.commit()
