"""Shared helpers for collectors: one normalised record format + PII scrubbing.

Every collected item becomes a dict with exactly these keys:
    id, source, source_detail, url, date, rating, score, title, text
Author names / handles are never stored.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

_PII = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"\b[\w.\-]{2,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|apl|icici|sbi|hdfc\w*|kotak|yesbank|axisbank)\b", re.I), "[upi-id]"),
    (re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"), "[phone]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[pan]"),
    (re.compile(r"(?<!\d)\d{11,18}(?!\d)"), "[number]"),
    (re.compile(r"\bu/[A-Za-z0-9_-]+"), "u/[user]"),
]


def scrub(text: str) -> str:
    text = text or ""
    for pat, rep in _PII:
        text = pat.sub(rep, text)
    return re.sub(r"\s+", " ", text).strip()


def make_id(source: str, native_id: str) -> str:
    return source[:2].upper() + "-" + hashlib.sha1(f"{source}:{native_id}".encode()).hexdigest()[:10]


def record(source, native_id, text, *, url="", date="", rating=None, score=None,
           title="", source_detail=""):
    return {
        "id": make_id(source, str(native_id)),
        "source": source,
        "source_detail": source_detail,
        "url": url,
        "date": str(date)[:10],
        "rating": rating,
        "score": score,
        "title": scrub(title),
        "text": scrub(text),
    }


def write_jsonl(name: str, rows: list[dict]) -> Path:
    path = RAW_DIR / f"{name}.jsonl"
    seen, out = set(), []
    for r in rows:
        if r["id"] in seen or not r["text"]:
            continue
        seen.add(r["id"])
        out.append(r)
    with path.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[{name}] wrote {len(out)} rows -> {path}")
    return path
