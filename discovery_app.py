"""Splitwise Settle-Speed Discovery Engine (Streamlit).

Tabs: How it works | Opportunity map | Segments | Quiet successes |
      Ask the engine | Code new text | Quality check
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from engine import aggregate as agg
from engine import llm
from engine.codebook import CONTROLLABILITY, METRIC_NODE, Batch
from engine.evaluate import evaluate
from engine.prompts import ASK_SYSTEM, CODER_SYSTEM

DATA = Path(__file__).resolve().parent / "data"
st.set_page_config(page_title="Splitwise settle-speed discovery engine", layout="wide")


@st.cache_data
def load():
    corpus = pd.read_csv(DATA / "corpus.csv")
    df = agg.load() if (DATA / "coded.jsonl").exists() else pd.DataFrame()
    return corpus, df


st.title("Why do shared expenses stay open?")
st.caption("AI discovery engine for the Splitwise Growth goal: % of shared expenses fully settled "
           "within 7 days. Public data only, India storefronts and communities. Unofficial student project.")

if not (DATA / "corpus.csv").exists():
    st.warning("No data yet. Run the collectors and `python -m engine.pipeline` first.")
    st.stop()
corpus, df = load()

with st.sidebar:
    st.header("Controllability weights")
    st.caption("How far a product change can move each driver under the brief's constraints "
               "(no debtor nudges, no incentives, no payment changes). Adjust to stress-test the ranking.")
    ctrl = {k: st.slider(k, 0.0, 1.0, float(v), 0.1) for k, v in CONTROLLABILITY.items()}

tabs = st.tabs(["How it works", "Opportunity map", "Segments", "Quiet successes",
                "Ask the engine", "Code new text", "Quality check"])

# ---------------------------------------------------------------- how it works
with tabs[0]:
    st.markdown("""
**Pipeline**
1. **Collect** public posts: Play Store + App Store reviews (India), Reddit posts and comments from
   Indian city, finance, travel and student subreddits, and blog articles about splitting money.
   Usernames are dropped; emails, phone numbers, UPI IDs and long numbers are masked.
2. **Filter**: dedupe, drop 1-3 word reviews ("nice app"), and keep Reddit/blog text only if it uses
   money-sharing words (split, owe, settle, rent, udhaar, UPI ...).
3. **Code with an LLM** (Gemini, temperature 0, JSON schema): group type, journey stage, settle outcome,
   *delay drivers*, *speed enablers*, payment channel, writer's role, trust in the numbers, what people
   say outside the app, unmet need, and a verbatim quote. A quote that isn't found in the original
   text is flagged.
4. **Re-weight and score**: store reviews are re-weighted to the real Play Store star mix, so
   complainers don't dominate. Each driver is mapped to a step of the metric funnel and scored
   `prevalence x severity (share still open/slow) x controllability`.
5. **Validate**: a hand-labelled golden set measures agreement, and themes must show up in 2+
   source types to count as consistent.
""")
    vol = corpus.groupby(["source", "route"]).size().unstack(fill_value=0)
    vol["total"] = vol.sum(axis=1)
    st.subheader("Volume analysed")
    st.dataframe(vol, width='stretch')
    if not df.empty:
        c1, c2, c3 = st.columns(3)
        c1.metric("LLM-coded items", len(df))
        c2.metric("Relevant to shared money", int(df["relevant"].sum()))
        c3.metric("Verbatim-quote rate", f"{100 * df['quote_verbatim'].mean():.0f}%")

if df.empty:
    for t in tabs[1:5]:
        with t:
            st.info("Coding hasn't run yet.")
else:
    rel = df[df["relevant"] == True]  # noqa: E712
    # ------------------------------------------------------------ opportunity
    with tabs[1]:
        opp = agg.opportunity_table(df, ctrl)
        st.subheader("Opportunity areas, ranked")
        st.caption("opportunity_score = re-weighted prevalence x (1 + share still open/slow) x controllability")
        import altair as alt  # noqa: PLC0415
        st.altair_chart(alt.Chart(opp).mark_bar(color="#1f6fb2").encode(
            x=alt.X("opportunity_score:Q", title="Opportunity score"),
            y=alt.Y("driver:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
            tooltip=["driver", "metric_node", "items", "prevalence_reweighted_%", "open_or_slow_%"]),
            use_container_width=True)
        st.dataframe(opp, width='stretch', hide_index=True)
        st.subheader("By step of the metric funnel")
        st.dataframe(opp.groupby("metric_node")[["items", "prevalence_reweighted_%", "opportunity_score"]]
                     .sum().sort_values("opportunity_score", ascending=False), width='stretch')
    # ------------------------------------------------------------ segments
    with tabs[2]:
        by = st.selectbox("Cut drivers by", ["group_type", "role", "source_type", "channel", "trust"])
        st.caption("% of relevant items in each column that mention the driver")
        st.dataframe(agg.crosstab(df, by), width='stretch')
        c1, c2 = st.columns(2)
        c1.write("**How people settle (when mentioned)**")
        c1.dataframe(rel[rel["channel"] != "unknown"]["channel"].value_counts())
        c2.write("**Trust in the numbers**")
        c2.dataframe(rel["trust"].value_counts())
        st.write("**What people say to each other outside the app**")
        talk = rel[rel["talk_outside_app"].fillna("") != ""][["group_type", "talk_outside_app", "url"]]
        st.dataframe(talk.head(50), width='stretch', hide_index=True)
    # ------------------------------------------------------------ successes
    with tabs[3]:
        st.caption("Expenses that settle quietly leave little trace, so the engine codes what made "
                   "settling fast, mostly from 4-5 star reviews and 'how we do it' threads.")
        st.dataframe(agg.enabler_table(df), width='stretch', hide_index=True)
        st.write("**Unmet needs (free text, most common words)**")
        needs = rel["unmet_need"].fillna("").str.lower()
        st.dataframe(needs[needs != ""].value_counts().head(30))

# ---------------------------------------------------------------- ask
with tabs[4]:
    st.write("Ask a discovery question. The answer cites the coded posts it uses.")
    q = st.text_input("Question", "Why do trip balances stay open longer than flatmate balances?")
    gt = st.multiselect("Restrict to group types", sorted(df["group_type"].unique()) if not df.empty else [])
    if st.button("Ask", disabled=df.empty or not llm.available()):
        sub = df if not gt else df[df["group_type"].isin(gt)]
        words = [w for w in re.findall(r"[a-z]{4,}", q.lower())]
        sub = sub.assign(_hit=sub["text"].str.lower().apply(lambda t: sum(w in t for w in words)))
        sub = sub.sort_values(["_hit", "confidence"], ascending=False)
        stats = agg.opportunity_table(sub, ctrl)[["driver", "items", "prevalence_reweighted_%"]].to_string(index=False)
        ctx = f"STATS (n={int(sub['relevant'].sum())} relevant items)\n{stats}\n\nEVIDENCE\n" + agg.evidence_lines(sub, 80)
        ans = llm.generate(ASK_SYSTEM, f"{ctx}\n\nQUESTION: {q}", temperature=0.2, use_cache=False)
        cited = set(re.findall(r"\[([A-Z]{2}-[0-9a-f]{10})\]", ans))
        bad = cited - set(sub["id"])
        st.markdown(ans)
        if bad:
            st.error(f"{len(bad)} citation(s) not in the evidence were given and should be ignored: {bad}")
        with st.expander("Cited posts"):
            st.dataframe(df[df["id"].isin(cited)][["id", "source", "text", "url"]], hide_index=True)
    if not llm.available():
        st.info("Set GEMINI_API_KEY in Streamlit secrets to enable live questions.")

# ---------------------------------------------------------------- live coding
with tabs[5]:
    st.write("Paste any review, Reddit comment or interview note. The engine codes it live, the same way "
             "it coded the corpus.")
    txt = st.text_area("Text", "Goa trip ka hisaab abhi tak pending hai, 3 mahine ho gaye. Main hi sabka "
                       "advance kiya tha but baar baar maangna awkward lagta hai. Splitwise pe simplify "
                       "debts ke baad numbers bhi samajh nahi aate.")
    if st.button("Code it", disabled=not llm.available()):
        out = llm.generate(CODER_SYSTEM, f'<item id="LIVE-0000000000" source=user_input>\n{txt}\n</item>',
                           schema=Batch, use_cache=False)
        item = out["items"][0] if out.get("items") else {}
        st.json(item)
        if item.get("drivers"):
            st.write("Funnel steps hit: " + ", ".join(sorted({METRIC_NODE.get(d, '?') for d in item["drivers"]})))

# ---------------------------------------------------------------- quality
with tabs[6]:
    if (DATA / "golden.csv").exists() and (DATA / "coded.jsonl").exists():
        res, summ = evaluate()
        if summ:
            cols = st.columns(len(summ))
            for c, (k, v) in zip(cols, summ.items()):
                c.metric(k, v)
            st.write("**Disagreements**")
            st.dataframe(res[~res["drivers_exact"] | ~res["relevant_agree"]], hide_index=True,
                         width='stretch')
        else:
            st.info("Golden set not labelled yet.")
    if not df.empty:
        st.write("**Items whose quote was not found verbatim in the source (possible hallucination)**")
        st.dataframe(df[df["quote_verbatim"] == False][["id", "quote", "text"]].head(30), hide_index=True)  # noqa: E712
