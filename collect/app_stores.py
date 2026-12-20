"""Public app-store reviews for Splitwise (India storefronts only, no login).

Play Store: google-play-scraper (public review endpoint), country=in, lang=en.
App Store:  Apple's public customer-reviews RSS feed for the India storefront.
Also saves the Play Store rating histogram, used later to re-weight
complaint-heavy samples back to the true rating mix.
"""
from __future__ import annotations

import json
import time

import requests
from google_play_scraper import Sort, app, reviews

from collect.common import RAW_DIR, record, write_jsonl

PLAY_ID = "com.Splitwise.SplitwiseMobile"
IOS_ID = "458023433"


def play_store(max_reviews: int = 6000) -> list[dict]:
    rows, token = [], None
    for sort in (Sort.NEWEST, Sort.MOST_RELEVANT):
        token, got = None, 0
        while got < max_reviews // 2:
            batch, token = reviews(PLAY_ID, lang="en", country="in", sort=sort,
                                   count=200, continuation_token=token)
            if not batch:
                break
            for r in batch:
                rows.append(record("play_store", r["reviewId"], r.get("content") or "",
                                   date=r.get("at"), rating=r.get("score"),
                                   score=r.get("thumbsUpCount"), source_detail=f"sort={sort.name}",
                                   url=f"https://play.google.com/store/apps/details?id={PLAY_ID}"))
            got += len(batch)
            if token is None:
                break
            time.sleep(0.5)
    meta = app(PLAY_ID, lang="en", country="in")
    (RAW_DIR / "play_store_meta.json").write_text(json.dumps({
        "score": meta.get("score"), "ratings": meta.get("ratings"),
        "histogram": meta.get("histogram"), "installs": meta.get("installs"),
    }, indent=2))
    return rows


def app_store() -> list[dict]:
    rows = []
    for sort in ("mostrecent", "mosthelpful"):
        for page in range(1, 11):
            url = f"https://itunes.apple.com/in/rss/customerreviews/page={page}/id={IOS_ID}/sortby={sort}/json"
            try:
                feed = requests.get(url, timeout=30).json().get("feed", {})
            except Exception as e:  # noqa: BLE001
                print("app store page failed", page, e)
                break
            entries = feed.get("entry", [])
            if isinstance(entries, dict):
                entries = [entries]
            entries = [e for e in entries if "im:rating" in e]
            if not entries:
                break
            for e in entries:
                rows.append(record("app_store", e["id"]["label"], e["content"]["label"],
                                   title=e["title"]["label"], date=e["updated"]["label"],
                                   rating=int(e["im:rating"]["label"]),
                                   score=int(e.get("im:voteSum", {}).get("label", 0)),
                                   source_detail=f"sort={sort}",
                                   url=f"https://apps.apple.com/in/app/splitwise/id{IOS_ID}"))
            time.sleep(0.5)
    return rows


if __name__ == "__main__":
    write_jsonl("play_store", play_store())
    write_jsonl("app_store", app_store())
