"""Public blogs / articles about splitting expenses with friends in India.

A curated list (found via web search, Dec 2026). Each article is split into
paragraph-sized chunks so the engine can code them like any other post.
"""
from __future__ import annotations

import re

import requests

from collect.common import record, write_jsonl

ARTICLES = [
    "https://www.harpersbazaar.in/culture/story/why-is-going-50-50-with-friends-awkward-1378559-2026-04-20",
    "https://tweakindia.com/culture/discover/splitting-the-bill-evenly-night-out-friends/",
    "https://www.cosmopolitan.in/life/features/a27050/how-talk-your-friends-about-money",
    "https://www.indiehackers.com/post/are-apps-like-splitwise-enough-for-real-world-expense-sharing-2e9cc3c8e9",
    "https://tricount.com/blog/how-do-you-split-travel-expenses-with-friends-in-india-goa-manali-jaipur",
    "https://tricount.com/blog/top-splitwise-alternatives-in-india-2025-which-app-should-you-switch-to",
    "https://www.stanzaliving.com/blog/splitting-expenses-with-roommates-the-complete-guide-to-shared-living-finances",
    "https://www.nobroker.in/blog/how-to-split-bills-with-roommate-or-married-couples-or-live-in-couples",
    "https://www.billcut.com/blogs/roommates-shared-bills",
    "https://coupl.money/blog/coupl-vs-splitwise-couples-india",
    "https://blog.bankbazaar.com/the-art-of-splitting-the-bill/",
    "https://www.hdfcergo.com/blogs/travel-insurance/how-to-split-vacation-costs-with-your-friends",
    "https://community.jupiter.money/t/track-settle-group-expenses/2226",
    "https://www.businessinsider.in/i-never-fight-with-roommates-over-bills-because-of-this-genius-expense-splitting-app/articleshow/57619621.cms",
    "https://www.androidauthority.com/excel-sheets-vs-splitwise-3493094",
    "https://medium.com/chillr/settling-with-friends-made-easy-with-chillr-43cd39aea814",
    # public forum threads (no login needed to read)
    "https://www.teamblind.com/post/dear-fellow-indians-how-do-you-split-bills-with-your-siblings-fpc1cctq",
    "https://www.teamblind.com/post/my-roommate-owe-me1000-and-there-is-no-contractproof-e8vlagsj",
    "https://www.teamblind.com/post/friend-took-interest-free-loan-not-yet-returned-tgrebctg",
    "https://www.teamblind.com/post/maybe-i-want-to-rant-or-am-i-finding-a-pattern-zttqekcx",
    "https://www.teamblind.com/post/close-friend-staying-with-me-for-over-a-month-for-external-work-eievk6wx",
    "https://inkl.com/news/the-splitwise-app-is-excellent-for-divvying-up-the-bill-but-it-can-t-fix-human-nature",
    "https://www.producthunt.com/p/splitwise/splitwise",
]


def _text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|nav|header|footer|aside)[^>]*>.*?</\1>", " ", html)
    paras = re.findall(r"(?is)<(?:p|li|h2|h3)[^>]*>(.*?)</(?:p|li|h2|h3)>", html)
    paras = [re.sub(r"<[^>]+>", " ", p) for p in paras]
    paras = [re.sub(r"\s+", " ", p).strip() for p in paras]
    return "\n".join(p for p in paras if len(p.split()) >= 8)


def chunk(text: str, words: int = 160) -> list[str]:
    out, cur = [], []
    for para in text.split("\n"):
        cur.append(para)
        if sum(len(p.split()) for p in cur) >= words:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def blogs() -> list[dict]:
    rows = []
    for url in ARTICLES:
        try:
            html = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 research"}).text
        except Exception as e:  # noqa: BLE001
            print("blog failed", url, e)
            continue
        for i, c in enumerate(chunk(_text(html))):
            rows.append(record("blog", f"{url}#{i}", c, url=url, source_detail=url.split("/")[2]))
    return rows


if __name__ == "__main__":
    write_jsonl("blogs", blogs())
