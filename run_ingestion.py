"""
Run all available ingestion scripts then score.
Skips scripts that require missing API keys.
Usage: python3 run_ingestion.py
"""

import os
import sys
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
logger = logging.getLogger("run_ingestion")

sys.path.insert(0, os.path.dirname(__file__))

results = {}

def run(name, fn):
    try:
        count = fn()
        results[name] = f"✓ {count} records"
    except Exception as e:
        results[name] = f"✗ {e}"
        logger.error(f"{name} failed: {e}")

# --- No auth required ---
from ingestion.usgs_earthquake import run as usgs_run
from ingestion.gdacs import run as gdacs_run
from ingestion.reliefweb import run as reliefweb_run
from ingestion.wfp_hungermap import run as wfp_run
from ingestion.ipc import run as ipc_run
from ingestion.iom_dtm import run as iom_run

run("usgs_earthquake", usgs_run)
run("gdacs", gdacs_run)
run("reliefweb", reliefweb_run)
run("wfp_hungermap", wfp_run)
run("ipc", ipc_run)
run("iom_dtm", iom_run)

# --- Requires ACLED_EMAIL + ACLED_KEY ---
if os.environ.get("ACLED_EMAIL") and os.environ.get("ACLED_KEY"):
    from ingestion.acled import run as acled_run
    run("acled", acled_run)
else:
    results["acled"] = "⚠ skipped (ACLED_EMAIL / ACLED_KEY not set)"

# --- Score ---
from scoring.risk_engine import run as score_run
run("risk_engine", score_run)

print("\n=== Ingestion Results ===")
for name, status in results.items():
    print(f"  {name:25s} {status}")
