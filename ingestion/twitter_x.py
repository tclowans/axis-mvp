"""
Source: Twitter / X API
ID in inventory: TWITTER-HTI
Cadence: hourly (near-real-time signal)
Answers: Q8 (rapid-onset crisis signals — gang activity, floods, protests)
Effort estimate: L

# TODO — X (formerly Twitter) API v2 requires a paid subscription (Basic tier
# minimum at $100/month as of 2024) for meaningful search access.
# Set env vars: X_BEARER_TOKEN
#
# Free tier (1,500 tweets/month) is insufficient for operational monitoring.
# Basic/Pro tier provides filtered stream or recent search.
#
# Recommended approach (Basic tier):
#
#   Recent search:
#     GET https://api.twitter.com/2/tweets/search/recent
#         ?query=(haiti OR #haiti OR ayiti) lang:fr OR lang:en -is:retweet
#         &tweet.fields=created_at,text,author_id,geo,lang
#         &max_results=100
#
#   Run every hour; extract tweets mentioning:
#     - "gang", "bandits", "bandi", "insécurité"  → security signal
#     - "inondation", "flood", "tremblement"       → hazard signal
#     - "faim", "famine", "nourriture"             → food security signal
#     - "choléra", "cholera"                       → health signal
#
#   NLP: count mentions per topic per commune per day (geo is rarely available
#   on tweets; use keyword+location mention heuristics instead).
#
# Free alternative: GDELT (gdelt.py) indexes social media content alongside
# news articles and is already implemented. For MVP, GDELT covers this signal.
#
# Additional packages: tweepy>=4.14.0
"""

import logging
from db.models import IngestionLog

logger = logging.getLogger(__name__)
SOURCE = "twitter_x"


def run():
    raise NotImplementedError(
        "X API requires paid subscription ($100+/month). "
        "For MVP, GDELT (gdelt.py) covers social media signals. "
        "See module docstring for implementation approach when budget permits."
    )


if __name__ == "__main__":
    run()
