"""Turn coded items into comparable opportunity areas.

Two bias corrections (public posts over-represent complainers; quiet
settlements leave no trace):
 1. Post-stratification of store reviews: each review is weighted by
    true_share(rating) / sample_share(rating), using the public Play Store
    rating histogram, so 1-star rants don't dominate prevalence.
 2. Success mining: enablers are counted separately from drivers, mostly
    from 4-5 star reviews and 'how we do it' threads, so what makes
    expenses settle fast is visible next to what keeps them open.
Plus a source-balance check: a theme must appear in >=2 source types to be
called 'consistent'.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from engine.codebook import CONTROLLABILITY, METRIC_NODE

DATA = Path(__file__).resolve().parent.parent / "data"
SOURCE_TYPE = {"play_store": "store", "app_store": "store", "reddit_submission": "reddit",
               "reddit_comment": "reddit", "blog": "blog"}


def load() -> pd.DataFrame:
    corpus = pd.read_csv(DATA / "corpus.csv")
    coded = [json.loads(x) for x in (DATA / "coded.jsonl").read_text().splitlines() if x.strip()]
    c = pd.DataFrame(coded)
    c = c[c.get("coding_error").isna()] if "coding_error" in c else c
    df = corpus.merge(c, on="id", how="inner", suffixes=("", "_c"))
    df["source_type"] = df["source"].map(SOURCE_TYPE).fillna("other")
    for col in ("drivers", "enablers"):
        df[col] = df[col].apply(lambda v: v if isinstance(v, list) else [])
    return add_weights(df)


def add_weights(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["w"] = 1.0
    meta_p = DATA / "raw" / "play_store_meta.json"
    if meta_p.exists():
        hist = json.loads(meta_p.read_text()).get("histogram") or []
        if len(hist) == 5 and sum(hist):
            true = {i + 1: h / sum(hist) for i, h in enumerate(hist)}
            store = df["source_type"] == "store"
            samp = df[store]["rating"].value_counts(normalize=True).to_dict()
            df.loc[store, "w"] = df.loc[store, "rating"].map(
                lambda r: true.get(int(r), 0) / samp.get(r, 1) if r == r else 1.0)
    return df


def explode(df: pd.DataFrame, col: str) -> pd.DataFrame:
    e = df[df["relevant"] == True].explode(col).dropna(subset=[col])  # noqa: E712
    return e.rename(columns={col: "code"}).reset_index(drop=True)


def opportunity_table(df: pd.DataFrame, controllability: dict | None = None) -> pd.DataFrame:
    ctrl = controllability or CONTROLLABILITY
    rel = df[df["relevant"] == True]  # noqa: E712
    total_w = rel["w"].sum()
    e = explode(df, "drivers")
    rows = []
    for code, g in e.groupby("code"):
        open_share = g["outcome"].isin(["still_open", "written_off_or_forgiven", "settled_after_weeks"]).mean()
        prev_w = g["w"].sum() / total_w
        sev = 1 + open_share                               # 1..2
        rows.append({
            "driver": code,
            "metric_node": METRIC_NODE.get(code, "?"),
            "items": len(g),
            "prevalence_raw_%": round(100 * len(g) / len(rel), 1),
            "prevalence_reweighted_%": round(100 * prev_w, 1),
            "sources": g["source_type"].nunique(),
            "group_types": ", ".join(g["group_type"].value_counts().head(3).index),
            "open_or_slow_%": round(100 * open_share, 1),
            "controllability": ctrl.get(code, 0.5),
            "opportunity_score": round(100 * prev_w * sev * ctrl.get(code, 0.5), 2),
            "example": g.sort_values("confidence", ascending=False)["quote"].iloc[0],
        })
    t = pd.DataFrame(rows).sort_values("opportunity_score", ascending=False)
    t["consistent_across_sources"] = t["sources"] >= 2
    return t.reset_index(drop=True)


def enabler_table(df: pd.DataFrame) -> pd.DataFrame:
    e = explode(df, "enablers")
    if e.empty:
        return pd.DataFrame()
    return (e.groupby("code").agg(items=("id", "size"),
                                  from_positive_reviews=("rating", lambda r: int((r >= 4).sum())),
                                  example=("quote", "first"))
              .sort_values("items", ascending=False).reset_index())


def crosstab(df: pd.DataFrame, by: str = "group_type") -> pd.DataFrame:
    e = explode(df, "drivers")
    base = df[df["relevant"] == True].groupby(by).size()  # noqa: E712
    ct = pd.crosstab(e["code"], e[by])
    return (100 * ct / base).round(1).fillna(0)


def evidence_lines(df: pd.DataFrame, limit: int = 60) -> str:
    rows = df[df["relevant"] == True].sort_values("confidence", ascending=False).head(limit)  # noqa: E712
    return "\n".join(
        f"[{r.id}] {r.source} | {r.group_type} | {','.join(r.drivers) or '-'} | "
        f"{','.join(r.enablers) or '-'} | \"{r.quote}\"" for r in rows.itertuples())
