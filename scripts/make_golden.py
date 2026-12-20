"""Pick ~20 items for hand labelling (stratified: sources x ratings, long enough to code).

Writes data/golden.csv with empty h_* columns. Label them by hand BEFORE
looking at the engine's coding, then run `python -m engine.evaluate`.
"""
import pandas as pd

df = pd.read_csv("data/corpus.csv")
df = df[(df["route"] == "llm") & (df["text"].str.split().str.len().between(12, 160))]
plan = {"play_store": 8, "app_store": 3, "reddit_submission": 3, "reddit_comment": 4, "blog": 2}
picks = []
for src, n in plan.items():
    g = df[df["source"] == src]
    if g.empty:
        continue
    if src in ("play_store", "app_store"):   # half complaints, half praise
        lo, hi = g[g["rating"] <= 2], g[g["rating"] >= 4]
        picks += [lo.sample(min(len(lo), (n + 1) // 2), random_state=11),
                  hi.sample(min(len(hi), n // 2), random_state=11)]
    else:
        picks.append(g.sample(min(len(g), n), random_state=11))
out = pd.concat(picks)[["id", "source", "rating", "text"]]
for c in ("h_relevant", "h_group_type", "h_drivers", "h_notes"):
    out[c] = ""
out.to_csv("data/golden.csv", index=False)
print(f"wrote {len(out)} items to data/golden.csv")
