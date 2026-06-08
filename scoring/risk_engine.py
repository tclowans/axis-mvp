"""
AXIS Risk Engine — computes composite risk_score (0–100) per commune per day.
Weights loaded from scoring/weights.yaml.
Runs after ingestion scripts complete.
"""

import logging
import datetime
import yaml
import math
from pathlib import Path
from db.connection import get_conn, log_run

logger = logging.getLogger(__name__)
WEIGHTS_PATH = Path(__file__).parent / "weights.yaml"


def load_weights() -> dict:
    with open(WEIGHTS_PATH) as f:
        return yaml.safe_load(f)["indicators"]


def _minmax(values: list, invert=False) -> list:
    """Normalize list to 0–1. Missing values (None) get the median."""
    nums = [v for v in values if v is not None]
    if not nums:
        return [0.5] * len(values)
    mn, mx = min(nums), max(nums)
    if mx == mn:
        normed = [0.5 if v is not None else None for v in values]
    else:
        normed = [(v - mn) / (mx - mn) if v is not None else None for v in values]
    median = sorted(n for n in normed if n is not None)[len(nums) // 2]
    result = [median if v is None else v for v in normed]
    if invert:
        result = [1 - v for v in result]
    return result


def fetch_indicators(cur, score_date: datetime.date) -> list[dict]:
    """Pull latest indicator values per commune."""

    # IPC phase — latest classification
    cur.execute("""
        SELECT DISTINCT ON (pcode) pcode, phase
        FROM ipc_classifications
        WHERE analysis_type = 'current' OR analysis_type IS NULL
        ORDER BY pcode, period_start DESC
    """)
    ipc = {r[0]: r[1] for r in cur.fetchall()}

    # WFP pct_insufficient_food — latest
    cur.execute("""
        SELECT DISTINCT ON (pcode) pcode, pct_insufficient_food
        FROM wfp_food_security ORDER BY pcode, recorded_date DESC
    """)
    wfp = {r[0]: r[1] for r in cur.fetchall()}

    # ACLED events + fatalities last 30 days
    cur.execute("""
        SELECT pcode, COUNT(*) AS events, SUM(fatalities) AS fatalities
        FROM acled_events
        WHERE event_date >= %s AND pcode IS NOT NULL
        GROUP BY pcode
    """, (score_date - datetime.timedelta(days=30),))
    acled = {r[0]: (r[1], r[2] or 0) for r in cur.fetchall()}

    # Active hazard alerts (USGS + GDACS) — count per commune proximity
    cur.execute("""
        SELECT pcode, COUNT(*) FROM usgs_earthquakes
        WHERE event_time >= now() - INTERVAL '30 days' AND magnitude >= 3.5
          AND pcode IS NOT NULL
        GROUP BY pcode
    """)
    usgs_counts = {r[0]: r[1] for r in cur.fetchall()}

    cur.execute("""
        SELECT COUNT(*) FROM gdacs_alerts WHERE is_active = true
    """)
    active_gdacs = cur.fetchone()[0]

    # IDP displacement — latest
    cur.execute("""
        SELECT DISTINCT ON (pcode) pcode, total_individuals
        FROM iom_displacement_summary ORDER BY pcode, assessment_date DESC
    """)
    idp = {r[0]: r[1] for r in cur.fetchall()}

    # All communes
    cur.execute("SELECT pcode FROM admin_boundaries ORDER BY pcode")
    all_pcodes = [r[0] for r in cur.fetchall()]

    rows = []
    for pcode in all_pcodes:
        acled_ev, acled_fat = acled.get(pcode, (0, 0))
        hazards = usgs_counts.get(pcode, 0) + (1 if active_gdacs > 0 else 0)
        rows.append({
            "pcode": pcode,
            "ipc_phase": ipc.get(pcode),
            "wfp_pct_insecure": float(wfp[pcode]) if pcode in wfp else None,
            "acled_events_30d": int(acled_ev),
            "acled_fatalities_30d": int(acled_fat),
            "active_hazards": int(hazards),
            "idp_count": idp.get(pcode),
        })

    return rows


def compute_scores(rows: list[dict], weights: dict) -> list[dict]:
    pcodes = [r["pcode"] for r in rows]

    indicators = {
        "ipc_phase":          [r["ipc_phase"] for r in rows],
        "pctfc":              [r["wfp_pct_insecure"] for r in rows],
        "acled_events":       [r["acled_events_30d"] for r in rows],
        "acled_fatalities":   [r["acled_fatalities_30d"] for r in rows],
        "hazard_alerts":      [r["active_hazards"] for r in rows],
        "idp_population":     [r["idp_count"] for r in rows],
    }

    normed = {k: _minmax(v) for k, v in indicators.items()}

    results = []
    for i, pcode in enumerate(pcodes):
        score = 0.0
        available = 0
        for ind_key, w_info in weights.items():
            w = w_info["weight"]
            ind_map = {
                "ipc_phase": "ipc_phase",
                "pctfc": "pctfc",
                "acled_events": "acled_events",
                "acled_fatalities": "acled_fatalities",
                "hazard_alerts": "hazard_alerts",
                "idp_population": "idp_population",
            }
            mapped = ind_map.get(ind_key, ind_key)
            if mapped in normed:
                score += normed[mapped][i] * w
                if indicators[mapped][i] is not None:
                    available += 1

        score = round(score * 100, 1)
        if score >= 75:
            tier = "critical"
        elif score >= 50:
            tier = "high"
        elif score >= 25:
            tier = "medium"
        else:
            tier = "low"

        row = rows[i]
        results.append({
            "pcode": pcode,
            "risk_score": score,
            "risk_tier": tier,
            "ipc_phase": row["ipc_phase"],
            "wfp_pct_insecure": row["wfp_pct_insecure"],
            "acled_events_30d": row["acled_events_30d"],
            "acled_fatalities_30d": row["acled_fatalities_30d"],
            "idp_count": row["idp_count"],
            "active_hazards": row["active_hazards"],
            "indicators_available": available,
        })

    return results


def run():
    weights = load_weights()
    today = datetime.date.today()

    with get_conn() as conn:
        with conn.cursor() as cur:
            rows = fetch_indicators(cur, today)
            scores = compute_scores(rows, weights)

            count = 0
            for s in scores:
                cur.execute("""
                    INSERT INTO risk_scores
                        (pcode, score_date, risk_score, risk_tier,
                         ipc_phase, wfp_pct_insecure, acled_events_30d,
                         acled_fatalities_30d, idp_count, active_hazards,
                         indicators_available, computed_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now())
                    ON CONFLICT (pcode, score_date) DO UPDATE SET
                        risk_score = EXCLUDED.risk_score,
                        risk_tier = EXCLUDED.risk_tier,
                        ipc_phase = EXCLUDED.ipc_phase,
                        wfp_pct_insecure = EXCLUDED.wfp_pct_insecure,
                        acled_events_30d = EXCLUDED.acled_events_30d,
                        acled_fatalities_30d = EXCLUDED.acled_fatalities_30d,
                        active_hazards = EXCLUDED.active_hazards,
                        indicators_available = EXCLUDED.indicators_available,
                        computed_at = now()
                """, (
                    s["pcode"], today, s["risk_score"], s["risk_tier"],
                    s["ipc_phase"], s["wfp_pct_insecure"],
                    s["acled_events_30d"], s["acled_fatalities_30d"],
                    s["idp_count"], s["active_hazards"],
                    s["indicators_available"],
                ))
                count += 1

        conn.commit()

    log_run("risk_engine", count)
    logger.info(f"risk_engine: scored {count} communes for {today}")
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Scored {run()} communes")
