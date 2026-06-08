"""
Source: GDELT Project
ID in inventory: GDELT-HTI
Cadence: daily
Answers: Q8 (media-derived event monitoring, sentiment, crisis signals)
Effort estimate: S

GDELT DOC 2.0 API: public, no auth, rate-limited (~1 req/3s).
Pulls the latest 75 news articles mentioning Haiti, extracts tone score
(negative = crisis language), and stores in intel_reports.

GDELT tone: range roughly -100 (most negative) to +100 (most positive).
Values below -5 are meaningful negative signals.

Also queries for specific high-signal terms: gang, cholera, hunger, flood, earthquake.
"""

import logging
import datetime
import time
import httpx
from db.models import Session, IngestionLog, IntelReport

logger = logging.getLogger(__name__)

GDELT_API = "https://api.gdeltproject.org/api/v2/doc/doc"
SOURCE = "gdelt"

QUERIES = [
    ("haiti", 25),
    ("haiti gang violence", 10),
    ("haiti cholera", 10),
    ("haiti flood earthquake", 10),
    ("haiti hunger food", 10),
    ("site:lenouvelliste.com OR site:alterpresse.org OR site:haitilibre.com", 10),
]


def _fetch_query(query: str, max_records: int) -> list[dict]:
    try:
        resp = httpx.get(
            GDELT_API,
            params={
                "query": query,
                "mode": "artlist",
                "maxrecords": max_records,
                "format": "json",
                "timespan": "3d",   # last 3 days per run
                "sort": "DateDesc",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("articles", [])
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            logger.warning("gdelt: rate limited, sleeping 10s")
            time.sleep(10)
        return []
    except Exception as e:
        logger.warning(f"gdelt: query '{query}' failed: {e}")
        return []


def fetch() -> list[dict]:
    all_articles = []
    seen_urls = set()
    for query, max_records in QUERIES:
        articles = _fetch_query(query, max_records)
        for a in articles:
            url = a.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_articles.append(a)
        time.sleep(3)  # respect GDELT rate limit
    return all_articles


def _parse_date(date_str):
    """GDELT dates: YYYYMMDDTHHMMSSZ"""
    if not date_str:
        return None
    try:
        return datetime.datetime.strptime(date_str[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return None


def transform(articles: list[dict]) -> list[dict]:
    records = []
    for a in articles:
        tone_raw = a.get("tone")
        try:
            tone = float(tone_raw) if tone_raw is not None else None
        except (TypeError, ValueError):
            tone = None

        records.append({
            "source": SOURCE,
            "title": (a.get("title") or "")[:500],
            "report_date": _parse_date(a.get("seendate")),
            "url": a.get("url", "")[:1000],
            "body_excerpt": None,
            "tone": tone,
            "domain": a.get("domain", "")[:200],
        })
    return records


def load(records: list[dict]) -> int:
    if not records:
        return 0
    with Session() as session:
        new_count = 0
        for rec in records:
            existing = session.query(IntelReport).filter_by(url=rec["url"]).first()
            if not existing:
                session.add(IntelReport(**rec))
                new_count += 1
            else:
                existing.tone = rec["tone"]
        session.commit()
    return new_count


def run():
    articles = fetch()
    records = transform(articles)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: {count} new articles ingested (of {len(records)} fetched)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
