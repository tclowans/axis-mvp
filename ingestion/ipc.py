"""
Source: IPC Acute Food Insecurity (HDX)
ID in inventory: IPC-HTI
Cadence: monthly (analysis published every 3-6 months for Haiti)

Uses public HDX dataset — no API key required.
Data is at IPC analysis-area level; disaggregated to admin2 by assigning each
commune the dominant phase of the analysis area it falls within.
"""

import logging
import io
import csv
import datetime
import re
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "ipc_hdx"

AREA_CSV_URL = (
    "https://data.humdata.org/dataset/8393830f-5fa2-4b30-8c6d-d95cd0c67572"
    "/resource/2a4fbea2-52f4-4322-b50a-0585bc1ef04b/download/ipc_hti_area_long_latest.csv"
)
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"}


def _extract_pcode(area_name: str):
    """Pull admin1 pcode out of strings like 'Artibonite HT03' or 'Artibonite_HT01+HT05+HT08'."""
    codes = re.findall(r'HT\d{2}', area_name.upper())
    return codes  # may be multiple


def run():
    resp = httpx.get(AREA_CSV_URL, timeout=60, headers=HEADERS, follow_redirects=True)
    resp.raise_for_status()

    reader = csv.DictReader(io.StringIO(resp.text))
    rows = list(reader)

    # Build a map: admin1_pcode -> dominant IPC phase (phase with highest % of pop in 3+)
    # We want the "3+" row's percentage as the severity proxy, and the weighted average phase
    area_phases = {}  # area_name -> {phase_num: pct}
    for row in rows:
        area = row["Area"].strip()
        phase_str = row["Phase"].strip()
        pct_str = row["Percentage"].strip()
        try:
            pct = float(pct_str)
        except ValueError:
            continue
        if phase_str in ("all", "3+"):
            continue
        try:
            phase = int(phase_str)
        except ValueError:
            continue
        if area not in area_phases:
            area_phases[area] = {}
        area_phases[area][phase] = pct

    # Compute weighted average phase per area
    area_dominant = {}  # admin1_pcode -> (dominant_phase, period_start, period_end)
    for row in rows:
        area = row["Area"].strip()
        phase_str = row["Phase"].strip()
        if phase_str != "all":
            continue
        from_str = row.get("From", "").strip()
        to_str = row.get("To", "").strip()
        try:
            period_start = datetime.date.fromisoformat(from_str)
            period_end = datetime.date.fromisoformat(to_str)
        except ValueError:
            continue

        phases = area_phases.get(area, {})
        if not phases:
            continue
        # Weighted average phase
        total_pct = sum(phases.values())
        if total_pct <= 0:
            continue
        avg_phase = sum(p * w for p, w in phases.items()) / total_pct
        dominant = max(1, min(5, round(avg_phase)))

        for pcode in _extract_pcode(area):
            area_dominant[pcode] = (dominant, period_start, period_end)

    if not area_dominant:
        logger.warning("ipc: no area phases parsed")
        log_run(SOURCE, 0)
        return 0

    with get_conn() as conn:
        with conn.cursor() as cur:
            # Get all admin2 communes with their admin1 pcode
            cur.execute("SELECT pcode, SUBSTRING(pcode, 1, 4) FROM admin_boundaries")
            communes = cur.fetchall()  # (admin2_pcode, admin1_pcode)

            count = 0
            for admin2_pcode, admin1_pcode in communes:
                if admin1_pcode not in area_dominant:
                    continue
                phase, period_start, period_end = area_dominant[admin1_pcode]
                cur.execute("""
                    INSERT INTO ipc_classifications
                        (pcode, period_start, period_end, phase, analysis_type, source)
                    VALUES (%s, %s, %s, %s, 'current', %s)
                    ON CONFLICT (pcode, period_start, analysis_type) DO UPDATE SET
                        phase = EXCLUDED.phase,
                        period_end = EXCLUDED.period_end
                """, (admin2_pcode, period_start, period_end, phase, SOURCE))
                count += 1

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"ipc: {count} communes loaded, {len(area_dominant)} analysis areas parsed")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} IPC rows")
