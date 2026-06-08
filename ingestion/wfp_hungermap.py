"""
Source: WFP HungerMap LIVE
ID in inventory: WFP-HUNGERMAP-HTI
Cadence: daily
"""

import logging
import datetime
import httpx
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
SOURCE = "wfp_hungermap"
COUNTRY_URL = "https://api.hungermapdata.org/v2/info/country/HTI"


def _get_population_weights(cur) -> dict:
    cur.execute("SELECT pcode, total FROM population WHERE year = 2020 AND source = 'worldpop'")
    rows = cur.fetchall()
    total = sum(r[1] for r in rows if r[1])
    if not total:
        return {}
    return {r[0]: r[1] / total for r in rows if r[1]}


def run():
    try:
        resp = httpx.get(COUNTRY_URL, timeout=30)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        logger.error(f"wfp_hungermap: fetch failed: {e}")
        log_run(SOURCE, 0, status="error", error=str(e))
        return 0

    # Navigate the response — structure varies slightly by version
    body = raw.get("body", raw)
    indicators = body.get("indicators", body)

    pctfc = None
    for key in ("fcs", "pctfc", "insufficientFood", "prevalenceOfInsufficiency"):
        val = indicators.get(key)
        if val is None:
            continue
        if isinstance(val, dict):
            pctfc = val.get("prevalence") or val.get("value")
        else:
            pctfc = float(val)
        break

    if pctfc is None:
        logger.warning("wfp_hungermap: could not parse pctfc from response")
        log_run(SOURCE, 0)
        return 0

    if pctfc > 1:
        pctfc = pctfc / 100.0

    today = datetime.date.today()

    with get_conn() as conn:
        with conn.cursor() as cur:
            weights = _get_population_weights(cur)

            if not weights:
                # No population data yet — load one national row against a placeholder
                cur.execute("""
                    INSERT INTO wfp_food_security (pcode, recorded_date, pct_insufficient_food, data_source)
                    SELECT pcode, %s, %s, %s FROM admin_boundaries LIMIT 1
                    ON CONFLICT (pcode, recorded_date, data_source) DO UPDATE
                        SET pct_insufficient_food = EXCLUDED.pct_insufficient_food
                """, (today, round(pctfc * 100, 2), SOURCE))
                count = 1
            else:
                count = 0
                for pcode in weights:
                    cur.execute("""
                        INSERT INTO wfp_food_security (pcode, recorded_date, pct_insufficient_food, data_source)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (pcode, recorded_date, data_source) DO UPDATE
                            SET pct_insufficient_food = EXCLUDED.pct_insufficient_food
                    """, (pcode, today, round(pctfc * 100, 2), SOURCE))
                    count += 1

        conn.commit()

    log_run(SOURCE, count)
    logger.info(f"{SOURCE}: pctfc={pctfc:.1%}, loaded {count} commune rows")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Loaded {run()} rows")
