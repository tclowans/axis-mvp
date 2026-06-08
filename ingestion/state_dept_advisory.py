"""
Source: US State Department Travel Advisory — Haiti
ID in inventory: STATE-DEPT-HTI
Cadence: weekly (check for changes; advisories update infrequently)
Answers: Q6 (security/access risk level)
Effort estimate: S

Scrapes the advisory level, date, and summary text from the State Dept HTML page.
Data is national-level; stored against scope='HTI'.
No structured API exists — page is stable HTML.
"""

import logging
import re
import datetime
import httpx
from bs4 import BeautifulSoup
from db.models import Session, IngestionLog, SecurityAdvisory

logger = logging.getLogger(__name__)

URL = "https://travel.state.gov/content/travel/en/traveladvisories/traveladvisories/haiti-travel-advisory.html"
SOURCE = "state_dept"

# Maps advisory text labels to integer levels (1–4)
LEVEL_MAP = {
    "Level 1": 1, "Exercise Normal Precautions": 1,
    "Level 2": 2, "Exercise Increased Caution": 2,
    "Level 3": 3, "Reconsider Travel": 3,
    "Level 4": 4, "Do Not Travel": 4,
}


def fetch() -> str:
    resp = httpx.get(URL, timeout=30, follow_redirects=True)
    resp.raise_for_status()
    return resp.text


def transform(html: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")

    # Advisory level is in an <h4> or <strong> near the top with "Level N" text
    level = None
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "strong", "p"]):
        text = tag.get_text(" ", strip=True)
        for label, val in LEVEL_MAP.items():
            if label.lower() in text.lower():
                level = val
                break
        if level:
            break

    # Issue date — look for a date pattern near "Last Update" or "Updated"
    issued_at = None
    full_text = soup.get_text(" ")
    date_match = re.search(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)"
        r"\s+\d{1,2},?\s+\d{4}",
        full_text,
    )
    if date_match:
        try:
            issued_at = datetime.datetime.strptime(date_match.group(0).replace(",", ""), "%B %d %Y")
        except ValueError:
            pass

    # Summary: first substantive paragraph after the level heading
    summary_el = soup.find("div", class_=re.compile(r"tsg-rwd-main-copy-body|advisory-body|entry-content"))
    advisory_text = summary_el.get_text(" ", strip=True)[:2000] if summary_el else full_text[:2000]

    if level is None:
        logger.warning("state_dept: could not parse advisory level from page")
        return None

    return {
        "source": SOURCE,
        "scope": "HTI",
        "advisory_level": level,
        "advisory_text": advisory_text,
        "issued_at": issued_at,
        "url": URL,
    }


def load(record: dict | None) -> int:
    if not record:
        return 0
    with Session() as session:
        # Keep one row per source/scope — update in place
        existing = session.query(SecurityAdvisory).filter_by(source=SOURCE, scope="HTI").first()
        if existing:
            existing.advisory_level = record["advisory_level"]
            existing.advisory_text = record["advisory_text"]
            existing.issued_at = record["issued_at"]
            existing.recorded_at = datetime.datetime.utcnow()
        else:
            session.add(SecurityAdvisory(**record))
        session.commit()
    return 1


def run():
    html = fetch()
    record = transform(html)
    count = load(record)
    IngestionLog.record(source=SOURCE, count=count)
    logger.info(f"{SOURCE}: advisory level={record['advisory_level'] if record else 'unknown'}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
