"""Trip Close-out: turn messy trip notes into a balance everyone can verify.

An AI-native MVP for the Splitwise Growth goal (expenses settled within 7 days).
The LLM parses messy notes and explains; code does all the maths; the user
reviews before anything is shown; the app never contacts anyone or moves money.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from engine import llm
from mvp import workflow
from mvp.ledger import compute
from mvp.workflow import rs

st.set_page_config(page_title="Trip Close-out", page_icon="🧾", layout="centered")

EXAMPLE = """Goa trip 12-15 Dec, 5 of us: me, Rahul, Priya, Aman, Sneha
Rahul ne villa ke 14,500 diye (3 nights)
cab to airport + back mera tha 3200
Priya paid dinners mostly, approx 6k total
Aman didn't drink so not in the bar bill - bar 4,800 paid by Sneha
scooty rent 2 days 1600, Rahul B paid
Aman already sent me 1000 on gpay
Sneha left a day early so maybe less for villa?
"""

st.title("🧾 Trip Close-out")
st.write("Back from a group trip? Paste your notes, receipts list or Splitwise export. You get one "
         "number per person that everyone can **check in 10 seconds**, plus a neutral message to close "
         "the trip. You review everything first.")
st.info("This tool never messages anyone, never moves money and stores nothing. Please don't paste "
        "UPI IDs, phone numbers or bank details.", icon="🔒")

if not llm.available():
    st.error("The app owner hasn't set a Gemini API key yet (Streamlit secret GEMINI_API_KEY).")
    st.stop()

ss = st.session_state

# ---------------------------------------------------------------- 1. input
st.header("1 · Paste what you have")
notes = st.text_area("Trip notes (any format, English or Hinglish)", EXAMPLE, height=220)
members = st.text_input("Who was on the trip? (optional, comma separated)", "")
if st.button("Read my notes", type="primary"):
    with st.spinner("Reading notes..."):
        try:
            ss.parsed = workflow.parse(notes, members)
            ss.pop("result", None)
        except Exception as e:  # noqa: BLE001
            st.error(f"The AI couldn't read that right now ({str(e)[:120]}). Try again in a minute.")

if "parsed" not in ss:
    st.stop()
p = ss.parsed

# ---------------------------------------------------------------- 2. review
st.header("2 · Check what I understood")
if p.get("name_merges"):
    st.caption("Merged names: " + "; ".join(p["name_merges"]))
if p.get("questions"):
    st.warning("**A few things were unclear.** I've used the assumptions below. Fix them in the "
               "table if they're wrong.")
    for q in p["questions"]:
        st.markdown(f"- **{q['question']}** ({q['why_it_matters']})  \n  *Assuming:* {q['default_assumption']}")

rows = [{"ref": e["ref"], "what": e["description"], "amount": e["amount"], "paid_by": e["paid_by"],
         "split_between": ", ".join(e["participants"]), "split": e["split_type"],
         "weights / exact": ", ".join(f"{s['person']}:{s['value']:g}" for s in e.get("shares") or []),
         "approx": e.get("approximate", False), "from your notes": e["source_text"]} for e in p["expenses"]]
edited = st.data_editor(pd.DataFrame(rows), num_rows="dynamic", width='stretch', hide_index=True,
                        column_config={"split": st.column_config.SelectboxColumn(options=["equal", "exact", "shares"]),
                                       "from your notes": st.column_config.TextColumn(disabled=True)})
pays = p.get("payments_already_made") or []
if pays:
    st.write("**Payments already made**")
    pay_df = st.data_editor(pd.DataFrame([{"from": x["from_person"], "to": x["to_person"], "amount": x["amount"],
                                           "from your notes": x["source_text"]} for x in pays]),
                            num_rows="dynamic", width='stretch', hide_index=True)
else:
    pay_df = pd.DataFrame(columns=["from", "to", "amount"])
if p.get("ignored_text"):
    with st.expander("Text I ignored"):
        st.write(p["ignored_text"])


def _rows_to_expenses(df: pd.DataFrame) -> list[dict]:
    out = []
    for i, r in df.fillna("").iterrows():
        if not str(r["what"]).strip() or not r["amount"]:
            continue
        shares = []
        for part in str(r.get("weights / exact", "")).split(","):
            if ":" in part:
                k, v = part.split(":", 1)
                try:
                    shares.append({"person": k.strip(), "value": float(v)})
                except ValueError:
                    pass
        people = [x.strip() for x in str(r["split_between"]).split(",") if x.strip()]
        out.append({"ref": r.get("ref") or f"E{i + 1}", "description": r["what"], "amount": float(r["amount"]),
                    "paid_by": str(r["paid_by"]).strip(), "participants": people or [x["person"] for x in shares],
                    "split_type": r.get("split") or "equal", "shares": shares,
                    "approximate": bool(r.get("approx")), "source_text": r.get("from your notes", "")})
    return out


reviewed = {**p, "expenses": _rows_to_expenses(edited),
            "payments_already_made": [{"ref": f"P{i + 1}", "from_person": str(r["from"]).strip(),
                                       "to_person": str(r["to"]).strip(), "amount": float(r["amount"] or 0),
                                       "source_text": ""} for i, r in pay_df.fillna("").iterrows() if r["amount"]]}
reviewed["people"] = sorted({x for e in reviewed["expenses"] for x in e["participants"] + [e["paid_by"]]})

# ---------------------------------------------------------------- 3. close out
st.header("3 · Close the trip")
mode = st.radio("How should people pay?", ["pairwise", "fewest"], horizontal=True,
                format_func=lambda m: {"pairwise": "Pay the people who actually paid for you (easiest to verify)",
                                       "fewest": "Fewest payments (Splitwise-style simplify)"}[m])
if st.button("Build the close-out", type="primary"):
    with st.spinner("Doing the maths and writing the breakdowns..."):
        try:
            ss.result = workflow.explain(reviewed, mode)
        except Exception as e:  # noqa: BLE001
            st.error(f"Couldn't write the breakdowns right now ({str(e)[:120]}). The numbers are below anyway.")
            facts = compute(reviewed)
            ss.result = (facts, {"group_message": "", "cards": []}, [])

if "result" in ss:
    facts, cards, problems = ss.result
    if not facts["check_sum_zero"]:
        st.error("The balances don't add up to zero. Please check the table.")
    c1, c2 = st.columns(2)
    c1.metric("Total spent", f"₹{facts['total_spent']:,.0f}")
    c2.metric("Payments needed", len(facts.get("transfers_used", facts["transfers"])))
    st.subheader("Who pays whom")
    for t in facts.get("transfers_used", facts["transfers"]):
        st.markdown(f"- **{t['from']}** → **{t['to']}**: {rs(t['amount'])}")
    st.subheader("Everyone's numbers")
    st.dataframe(pd.DataFrame({"paid": facts["paid"], "fair share": facts["share"],
                               "paid back already (+) / received (−)": facts["already_settled"], "net (+ is owed)": facts["net"]}),
                 width='stretch')
    if cards.get("group_message"):
        st.subheader("Message to close the trip (copy and paste it yourself)")
        st.code(cards["group_message"], language=None, wrap_lines=True)
    if cards.get("cards"):
        st.subheader("Personal breakdowns")
        for c in cards["cards"]:
            with st.expander(f"{c['person']}: {c['headline']}"):
                for line in c["why"]:
                    st.markdown(f"- {line['text']}")
                st.caption(f"Likely question: {c['likely_doubt']}")
                st.code(c["headline"] + "\n" + "\n".join("• " + x["text"] for x in c["why"]), language=None,
                        wrap_lines=True)
    if problems:
        with st.expander("Quality checks"):
            st.write(problems)
    st.caption("Approximate amounts are marked in the table. If anyone disagrees, edit the table and rebuild. "
               "Once people have paid, record the payments in Splitwise.")
