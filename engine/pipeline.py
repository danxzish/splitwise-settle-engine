"""Discovery engine pipeline.

  raw/*.jsonl ──► 1 prefilter (dedupe, PII already scrubbed, relevance gate)
              ──► 2 LLM coding (Gemini, structured output, batches of 20)
              ──► 3 aggregate (re-weighting, opportunity scores)   -> engine/aggregate.py

Run:  python -m engine.pipeline --max-items 2500
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from engine import llm
from engine.codebook import Batch
from engine.prompts import CODER_SYSTEM

DATA = Path(__file__).resolve().parent.parent / "data"
RAW = DATA / "raw"
CORPUS = DATA / "corpus.csv"
CODED = DATA / "coded.jsonl"

GATE = re.compile(
    r"split|owe|owed|owing|pay(?:ing)? (?:me )?back|paid back|settle|splitwise|share of|my share|"
    r"rent|bill|expense|flatmate|roommate|room ?mate|trip|udhaar|udhar|paise|lend|lent|borrow|"
    r"upi|gpay|phonepe|paytm|treat|contribut|dutch|50.?50|kitty|pool", re.I)


def load_raw() -> pd.DataFrame:
    frames = [pd.read_json(p, lines=True) for p in sorted(RAW.glob("*.jsonl")) if p.stat().st_size]
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return df


def prefilter(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df["text"].fillna("").astype(str)
    df["n_words"] = df["text"].str.split().str.len()
    df["norm"] = df["text"].str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.strip()
    df = df.drop_duplicates("id")
    df["dup_text"] = df.duplicated("norm") & (df["n_words"] > 3)
    store = df["source"].isin(["play_store", "app_store"])
    # Reviews are all about Splitwise; very short ones carry no journey detail.
    df["route"] = "llm"
    df.loc[store & (df["n_words"] < 4), "route"] = "generic_short"
    # Reddit/blog: must mention money-sharing vocabulary, else off-topic.
    df.loc[~store & ~df["text"].str.contains(GATE), "route"] = "off_topic"
    df.loc[df["dup_text"], "route"] = "duplicate"
    return df.drop(columns=["norm"])


def _batch_prompt(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        meta = f"source={r['source']}"
        if r.get("rating") == r.get("rating") and r.get("rating") is not None:
            meta += f" rating={int(r['rating'])}"
        if r.get("source_detail"):
            meta += f" ({str(r['source_detail'])[:40]})"
        lines.append(f"<item id=\"{r['id']}\" {meta}>\n{r['text'][:1500]}\n</item>")
    return "Code these items:\n\n" + "\n\n".join(lines)


def code_items(df: pd.DataFrame, batch_size: int = 40, max_items: int | None = None) -> list[dict]:
    todo = df[df["route"] == "llm"]
    store = todo["source"].isin(["play_store", "app_store"])
    if max_items and store.sum() > max_items:
        # Store reviews are sampled, stratified by source x star rating so the
        # sample keeps the corpus mix. Reddit/blog items are always coded in full.
        st_ = todo[store]
        frac = max_items / len(st_)
        key = st_["source"] + st_["rating"].fillna(0).astype(int).astype(str)
        st_ = pd.concat([g.sample(max(1, round(len(g) * frac)), random_state=7)
                         for _, g in st_.groupby(key)])
        golden_p = DATA / "golden.csv"
        golden_ids = set(pd.read_csv(golden_p)["id"]) if golden_p.exists() else set()
        extra = todo[store & todo["id"].isin(golden_ids) & ~todo["id"].isin(st_["id"])]
        todo = pd.concat([st_, extra, todo[~store]])   # golden-set items are always coded
    done = {}
    if CODED.exists():
        for line in CODED.read_text().splitlines():
            d = json.loads(line)
            done[d["id"]] = d
    rows = [r for r in todo.to_dict("records") if r["id"] not in done]
    print(f"coding {len(rows)} new items ({len(done)} cached)")
    with CODED.open("a", encoding="utf-8") as f:
        for i in range(0, len(rows), batch_size):
            chunk = rows[i:i + batch_size]
            out = llm.generate(CODER_SYSTEM, _batch_prompt(chunk), schema=Batch)
            got = {o["id"]: {**o, "model": out.get("_model")} for o in out.get("items", [])}
            for r in chunk:
                o = got.get(r["id"])
                if o is None:          # model dropped an item: record it, don't invent
                    o = {"id": r["id"], "coding_error": "missing_in_output"}
                elif o.get("quote") and o["quote"].lower()[:40] not in r["text"].lower():
                    o["quote_verbatim"] = False   # hallucinated / paraphrased quote flag
                else:
                    o["quote_verbatim"] = True
                done[r["id"]] = o
                f.write(json.dumps(o, ensure_ascii=False) + "\n")
            print(f"  {min(i + batch_size, len(rows))}/{len(rows)}")
    return list(done.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-items", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=40)
    a = ap.parse_args()
    df = prefilter(load_raw())
    df.to_csv(CORPUS, index=False)
    print(df.groupby(["source", "route"]).size())
    if not llm.available():
        print("GEMINI_API_KEY not set: corpus written, coding skipped.")
        return
    code_items(df, a.batch_size, a.max_items)


if __name__ == "__main__":
    main()
