"""The MVP pipeline: parse (LLM, structured) -> compute (code) -> explain (LLM, structured)
-> verify (code: every number in the explanation must exist in the ledger)."""
from __future__ import annotations

import json
import re

from engine import llm
from mvp import ledger
from mvp.prompts import CARDS_SYSTEM, PARSE_SYSTEM
from mvp.schema import Cards, Parsed

NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def parse(notes: str, trip_people: str = "") -> dict:
    user = f"TRIP MEMBERS (if given): {trip_people or 'not given'}\n\nNOTES:\n<<<\n{notes[:12000]}\n>>>"
    out = llm.generate(PARSE_SYSTEM, user, schema=Parsed, use_cache=False)
    out.pop("_model", None)
    return out


def apply_answers(parsed: dict, edits: list[dict]) -> dict:
    """Edits come from the review table the user corrected; replace expenses wholesale."""
    if edits:
        parsed = {**parsed, "expenses": edits}
    return parsed


def _allowed_numbers(facts: dict) -> set[str]:
    s = json.dumps(facts)
    nums = set()
    for n in NUM.findall(s):
        v = float(n.replace(",", ""))
        nums |= {f"{v:g}", f"{v:,.0f}", f"{v:.0f}", f"{v:,.2f}", f"{v:.2f}", f"{v:,.1f}"}
    return nums


def explain(parsed: dict, mode: str = "pairwise") -> tuple[dict, dict, list[str]]:
    facts = ledger.compute(parsed)
    facts["transfers_used"] = (ledger.pairwise_transfers(parsed) if mode == "pairwise"
                               else facts["transfers"])
    facts["transfer_mode"] = mode
    payload = {k: facts[k] for k in ("people", "paid", "share", "already_settled", "net",
                                     "lines", "transfers_used", "transfer_mode", "total_spent")}
    payload["total_spent_text"] = rs(facts["total_spent"])
    payload["approximate_items"] = [e["ref"] for e in parsed["expenses"] if e.get("approximate")]
    cards = llm.generate(CARDS_SYSTEM, "LEDGER FACTS:\n" + json.dumps(payload, ensure_ascii=False),
                         schema=Cards, use_cache=False)
    cards.pop("_model", None)
    # guard: drop any explanation line that contains a number not in the facts
    ok = _allowed_numbers(payload) | {str(i) for i in range(0, 32)}
    problems = []
    for c in cards.get("cards", []):
        keep = []
        for line in c.get("why", []):
            bad = [n for n in NUM.findall(line["text"]) if n.rstrip(".") not in ok and n.replace(",", "") not in ok]
            if bad:
                problems.append(f"{c['person']}: removed a line with unverified number(s) {bad}")
            else:
                keep.append(line)
        c["why"] = keep
    # anyone the model skipped gets a plain, code-written card
    have = {c["person"] for c in cards.get("cards", [])}
    for person in facts["people"]:
        if person not in have:
            why = [{"text": f"{l['what']}: your share {rs(l['your_share'])} of {rs(l['total'])} paid by {l['paid_by']}"}
                   for l in facts["lines"][person]]
            if facts["paid"][person]:
                why.append({"text": f"You paid {rs(facts['paid'][person])} in total"})
            cards.setdefault("cards", []).append({"person": person, "headline": "", "why": why,
                                                  "likely_doubt": ""})
            problems.append(f"{person}: card written by code (model skipped this person)")
    # headlines are always written by code from the transfers, never by the model
    for c in cards.get("cards", []):
        c["headline"] = headline(c["person"], facts["transfers_used"])
    return facts, cards, problems


def rs(x: float) -> str:
    """₹ amount, no paise when it's a whole number."""
    return f"₹{x:,.0f}" if abs(x - round(x)) < 0.005 else f"₹{x:,.2f}"


def headline(person: str, transfers: list[dict]) -> str:
    pay = [t for t in transfers if t["from"] == person]
    get = [t for t in transfers if t["to"] == person]
    parts = []
    if pay:
        parts.append("You pay " + ", ".join(f"{t['to']} {rs(t['amount'])}" for t in pay))
    if get:
        parts.append("You get " + ", ".join(f"{rs(t['amount'])} from {t['from']}" for t in get))
    return "; ".join(parts) or "You are square"
