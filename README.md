# Splitwise settle-speed discovery engine

AI discovery engine for the goal: **raise the % of shared expenses fully settled within 7 days**.
Unofficial student case study. Public data only (no logged-in pages, no app scraping).

```
collect/  (Play Store, App Store India, Reddit via PullPush, blogs)  -> data/raw/*.jsonl
engine/pipeline.py   prefilter -> Gemini structured coding (engine/codebook.py)  -> data/coded.jsonl
engine/aggregate.py  re-weighting + opportunity scores
engine/evaluate.py   golden-set agreement
discovery_app.py     Streamlit UI
```

Run: `pip install -r requirements.txt`, then `python -m collect.app_stores && python -m collect.reddit && python -m collect.blogs`,
then `GEMINI_API_KEY=... python -m engine.pipeline --max-items 2500`, then `streamlit run discovery_app.py`.
Or run the **collect-and-code** GitHub Action (needs the `GEMINI_API_KEY` repo secret).
