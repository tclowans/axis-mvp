"""
Source: Le Nouvelliste (Haiti's main French-language newspaper)
ID in inventory: NOUVELLISTE-HTI
Cadence: daily
Answers: Q8 (local news — security incidents, gang activity, humanitarian access)
Effort estimate: M

Le Nouvelliste has an RSS feed and a scrapeable website at https://lenouvelliste.com/

GDELT (gdelt.py) already captures Le Nouvelliste articles via the domain filter
site:lenouvelliste.com. This script provides direct scraping as a complement
for articles that GDELT may miss or for extracting fuller text.

RSS feed (if active): https://lenouvelliste.com/feed/
"""

import logging
import datetime
import httpx
from bs4 import BeautifulSoup
from db.models import Session, IngestionLog, IntelReport

logger = logging.getLogger(__name__)

RSS_URL = "https://lenouvelliste.com/feed/"
SOURCE = "le_nouvelliste"
MAX_ARTICLES = 30


def fetch() -> str:
    """Fetch RSS feed XML."""
    resp = httpx.get(
        RSS_URL,
        timeout=30,
        follow_redirects=True,
        headers={"User-Agent": "axis-mvp/1.0 (humanitarian monitoring)"},
    )
    resp.raise_for_status()
    return resp.text


def transform(xml: str) -> list[dict]:
    soup = BeautifulSoup(xml, "xml")
    items = soup.find_all("item")[:MAX_ARTICLES]
    records = []
    for item in items:
        title = item.find("title")
        link = item.find("link")
        pub_date = item.find("pubDate")
        description = item.find("description")

        url = link.get_text(strip=True) if link else ""
        if not url:
            continue

        report_date = None
        if pub_date:
            try:
                # RSS dates: "Mon, 08 Jun 2026 12:00:00 +0000"
                report_date = datetime.datetime.strptime(
                    pub_date.get_text(strip=True)[:25], "%a, %d %b %Y %H:%M:%S"
                )
            except ValueError:
                pass

        excerpt = ""
        if description:
            desc_soup = BeautifulSoup(description.get_text(), "html.parser")
            excerpt = desc_soup.get_text(" ", strip=True)[:500]

        records.append({
            "source": SOURCE,
            "title": (title.get_text(strip=True) if title else "")[:500],
            "report_date": report_date,
            "url": url[:1000],
            "body_excerpt": excerpt,
            "tone": None,       # GDELT provides tone; this source doesn't
            "domain": "lenouvelliste.com",
        })
    return records


def load(records: list[dict]) -> int:
    if not records:
        return 0
    new_count = 0
    with Session() as session:
        for rec in records:
            if not session.query(IntelReport).filter_by(url=rec["url"]).first():
                session.add(IntelReport(**rec))
                new_count += 1
        session.commit()
    return new_count


def run():
    xml = fetch()
    records = transform(xml)
    count = load(records)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: {count} new articles ingested")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
