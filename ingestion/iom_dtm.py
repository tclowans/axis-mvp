"""
Source: IOM DTM Displacement (HDX API)
ID in inventory: IOM-DTM-HTI
Cadence: monthly
"""

import logging
import io
import csv
import datetime
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "iom_dtm"

CSV_URL = (
    "https://data.humdata.org/dataset/230d6112-6379-4078-ab85-10ea7013e246"
    "/resource/f6a2b764-648d-400b-8eb9-2471dc8a219f/download/hti-iom-dtm-from-api-admin-0-to-2.csv"
)
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"}


def run():
    resp = httpx.get(CSV_URL, timeout=60, headers=HEADERS, follow_redirects=True)
    resp.raise_for_status()

    reader = csv.DictReader(io.StringIO(resp.text))
    rows = list(reader)

    # Keep only admin2-level Active operation rows with a pcode
    admin2 = [
        r for r in rows
        if r.get("adminLevel") == "2"
        and r.get("admin2Pcode")
        and r.get("operationStatus") == "Active"
    ]

    # For each pcode keep the most recent reporting date
    latest = {}
    for row in admin2:
        pcode = row["admin2Pcode"].strip().upper()
        date_str = row.get("reportingDate", "")[:10]
        try:
            report_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            continue
        idp_count = int(float(row.get("numPresentIdpInd") or 0))
        if pcode not in latest or report_date > latest[pcode][0]:
            latest[pcode] = (report_date, idp_count)

    with get_conn() as conn:
        with conn.cursor() as cur:
            count = 0
            for pcode, (report_date, idp_count) in latest.items():
                cur.execute("""
                    INSERT INTO iom_displacement_summary
                        (pcode, assessment_date, total_individuals)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (pcode, assessment_date) DO UPDATE SET
                        total_individuals = EXCLUDED.total_individuals
                """, (pcode, report_date, idp_count))
                count += 1
        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: {count} communes loaded")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} IOM DTM rows")
