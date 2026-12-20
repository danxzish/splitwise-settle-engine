"""Reddit via Apify's 'Reddit Scraper Lite' (public pages, no login session).

Reddit refuses unauthenticated API calls from cloud/CI IP ranges (403), so
this collector runs the scraper on Apify's infrastructure. Needs APIFY_TOKEN.
Cost guard: MAX_TOTAL results overall (~$0.0018 each on the free tier).
"""
from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal

from apify_client import ApifyClient

from collect.common import record, write_jsonl

COMMUNITIES = ["india", "indiasocial", "bangalore", "mumbai", "delhi", "pune",
               "hyderabad", "personalfinanceindia"]
SEARCHES = ["splitwise", "split expenses friends", "friend owes me money", "pay me back",
            "flatmate rent split", "trip expenses split"]
PER_COMMUNITY = int(os.environ.get("REDDIT_PER_COMMUNITY", "250"))


def run() -> list[dict]:
    client = ApifyClient(os.environ["APIFY_TOKEN"])
    rows = []
    for c in COMMUNITIES:
        inp = {"searches": SEARCHES, "searchCommunityName": c, "searchPosts": True,
               "searchComments": False, "sort": "relevance", "time": "all",
               "maxItems": PER_COMMUNITY, "maxPostCount": 15, "maxComments": 25,
               "skipCommunity": True, "skipUserPosts": True, "includeNSFW": False}
        try:
            r = client.actor("trudax/reddit-scraper-lite").call(
                run_input=inp, run_timeout=timedelta(minutes=30),
                max_total_charge_usd=Decimal("0.60"))  # cost cap per community
        except Exception as e:  # noqa: BLE001
            print("apify run failed", c, e)
            continue
        n0 = len(rows)
        ds = r["defaultDatasetId"] if isinstance(r, dict) else getattr(r, "default_dataset_id", None)
        if not ds:
            print("no dataset for", c, r)
            continue
        for it in client.dataset(ds).iterate_items():
            kind = "comment" if it.get("dataType") == "comment" else "submission"
            text = f"{it.get('title') or ''}\n{it.get('body') or ''}".strip()
            if not text or text in ("[deleted]", "[removed]"):
                continue
            rows.append(record(f"reddit_{kind}", it.get("id") or it.get("parsedId") or it.get("url"),
                               text, title=it.get("title") or "", url=it.get("url") or "",
                               date=it.get("createdAt") or "", score=it.get("upVotes"),
                               source_detail=f"r/{it.get('communityName') or c}"))
        print(f"r/{c}: +{len(rows) - n0}", flush=True)
        write_jsonl("reddit", rows)
    return rows


if __name__ == "__main__":
    write_jsonl("reddit", run())
