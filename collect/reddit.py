"""Public Reddit posts + comments from Indian communities (no login).

Primary: PullPush (public Reddit archive API). Fallback: Reddit's public
search .json endpoint. Only public subreddit content is fetched; usernames
are never stored.
"""
from __future__ import annotations

import time

import requests

from collect.common import record, write_jsonl

SUBREDDITS = [
    "india", "AskIndia", "indiasocial", "IndianPersonalFinance", "personalfinanceindia",
    "IndiaInvestments", "bangalore", "mumbai", "delhi", "pune", "hyderabad", "chennai",
    "kolkata", "gurgaon", "noida", "indiatravel", "IndianStudents", "Indian_Academia",
    "developersIndia", "TwoXIndia", "india_flatmates", "FlatmatesInBangalore",
]
QUERIES = [
    "splitwise", "split expenses", "split the bill", "owe me money", "pay me back",
    "not paying back", "flatmate rent", "roommate bills", "trip expenses", "settle up",
    "borrowed money friend", "UPI pay back",
]
UA = {"User-Agent": "research-script/0.1 (public data, student case study)"}
PP = "https://api.pullpush.io/reddit/search"


def _get(url, params):
    for attempt in range(2):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=40)
            if r.status_code == 200:
                return r.json()
            print("  status", r.status_code, url)
        except Exception as e:  # noqa: BLE001
            print("  error", e)
        time.sleep(3 * (attempt + 1))
    return None


def pullpush(max_per_query: int = 100, budget_s: int = 55 * 60) -> list[dict]:
    rows, t0 = [], time.time()
    for q in QUERIES:
        if time.time() - t0 > budget_s:
            print("time budget reached, stopping", flush=True)
            break
        for kind in ("submission", "comment"):
            for sub in SUBREDDITS:
                data = _get(f"{PP}/{kind}/", {"q": q, "subreddit": sub, "size": max_per_query})
                for d in (data or {}).get("data", []):
                    if kind == "submission":
                        text = (d.get("selftext") or "")
                        title = d.get("title") or ""
                        if text in ("[removed]", "[deleted]"):
                            text = ""
                        if not (title or text):
                            continue
                        url = "https://www.reddit.com" + d.get("permalink", "")
                    else:
                        text, title = d.get("body") or "", ""
                        if text in ("[removed]", "[deleted]"):
                            continue
                        url = "https://www.reddit.com" + (d.get("permalink") or "")
                    rows.append(record(f"reddit_{kind}", d.get("id"), f"{title}\n{text}".strip(),
                                       title=title, date=time.strftime("%Y-%m-%d", time.gmtime(d.get("created_utc", 0))),
                                       score=d.get("score"), url=url,
                                       source_detail=f"r/{d.get('subreddit', sub)} q={q}"))
                time.sleep(0.6)
        print(f"query '{q}': {len(rows)} rows so far", flush=True)
        write_jsonl("reddit", rows)   # checkpoint so a timeout never loses data
    return rows


def reddit_json(limit: int = 100) -> list[dict]:
    """Fallback if PullPush is down: Reddit public search JSON (submissions only)."""
    rows = []
    for sub in SUBREDDITS:
        for q in QUERIES:
            data = _get(f"https://www.reddit.com/r/{sub}/search.json",
                        {"q": q, "restrict_sr": 1, "limit": limit, "sort": "relevance", "t": "all"})
            for c in (data or {}).get("data", {}).get("children", []):
                d = c["data"]
                rows.append(record("reddit_submission", d["id"], f"{d.get('title','')}\n{d.get('selftext','')}",
                                   title=d.get("title", ""), score=d.get("score"),
                                   date=time.strftime("%Y-%m-%d", time.gmtime(d.get("created_utc", 0))),
                                   url="https://www.reddit.com" + d.get("permalink", ""),
                                   source_detail=f"r/{sub} q={q}"))
            time.sleep(2)
    return rows


if __name__ == "__main__":
    rows = pullpush()
    if len(rows) < 200:  # PullPush down or thin
        print("PullPush returned little; trying Reddit public JSON")
        rows += reddit_json()
    write_jsonl("reddit", rows)
