"""Golden-set evaluation: engine coding vs hand labels.

data/golden.csv columns (filled by hand, BEFORE looking at engine output):
  id, text, h_relevant (1/0), h_group_type, h_drivers (semicolon list), h_notes
Run: python -m engine.evaluate
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def evaluate(golden_path: Path = DATA / "golden.csv", coded_path: Path = DATA / "coded.jsonl"):
    g = pd.read_csv(golden_path).fillna("")
    g = g[g["h_relevant"].astype(str).str.strip() != ""]
    coded = {json.loads(x)["id"]: json.loads(x) for x in coded_path.read_text().splitlines() if x.strip()}
    rows = []
    for r in g.itertuples():
        c = coded.get(r.id)
        if not c or "relevant" not in c:
            continue
        hd = {d.strip() for d in str(r.h_drivers).split(";") if d.strip()}
        ed = set(c.get("drivers") or [])
        rows.append({
            "id": r.id,
            "text": r.text[:140],
            "relevant_agree": int(str(r.h_relevant)) == int(bool(c["relevant"])),
            "group_agree": str(r.h_group_type) == c.get("group_type"),
            "drivers_human": ";".join(sorted(hd)),
            "drivers_engine": ";".join(sorted(ed)),
            "drivers_exact": hd == ed,
            "drivers_jaccard": (len(hd & ed) / len(hd | ed)) if (hd | ed) else 1.0,
            "missed": ";".join(sorted(hd - ed)),
            "extra": ";".join(sorted(ed - hd)),
        })
    res = pd.DataFrame(rows)
    if res.empty:
        return res, {}
    summary = {
        "n": len(res),
        "relevance_agreement_%": round(100 * res["relevant_agree"].mean(), 1),
        "group_type_agreement_%": round(100 * res["group_agree"].mean(), 1),
        "drivers_exact_match_%": round(100 * res["drivers_exact"].mean(), 1),
        "drivers_mean_jaccard": round(res["drivers_jaccard"].mean(), 2),
    }
    return res, summary


if __name__ == "__main__":
    res, s = evaluate()
    print(json.dumps(s, indent=2))
    if not res.empty:
        print(res[~res["drivers_exact"]][["id", "drivers_human", "drivers_engine"]].to_string())
