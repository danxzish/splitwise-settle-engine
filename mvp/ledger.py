"""Deterministic money maths. The LLM never does arithmetic: it only parses
and explains. Everything shown to users comes from here.
Amounts are handled in paise (integers) to avoid float drift."""
from __future__ import annotations

from collections import defaultdict


def _p(x: float) -> int:
    return int(round(float(x) * 100))


def split_expense(e: dict) -> dict[str, int]:
    """Return {person: share_in_paise} for one expense; remainder paise go to the
    first participants so shares always sum exactly to the amount."""
    amt = _p(e["amount"])
    people = list(dict.fromkeys(e["participants"]))
    st = e.get("split_type", "equal")
    shares = {s["person"]: s["value"] for s in e.get("shares") or []}
    if st == "exact" and shares:
        out = {p: _p(v) for p, v in shares.items()}
        diff = amt - sum(out.values())
        if diff and out:  # put any rounding gap on the payer's own line, flagged upstream
            k = e["paid_by"] if e["paid_by"] in out else next(iter(out))
            out[k] += diff
        return out
    if st == "shares" and shares:
        w = {p: float(v) for p, v in shares.items() if float(v) > 0}
        tot = sum(w.values())
        out = {p: int(amt * v // tot) for p, v in w.items()}
    else:
        if not people:
            return {}
        out = {p: amt // len(people) for p in people}
    rem = amt - sum(out.values())
    for p in list(out)[:rem]:
        out[p] += 1
    return out


def compute(parsed: dict) -> dict:
    paid, owed = defaultdict(int), defaultdict(int)
    lines = defaultdict(list)          # person -> [(ref, desc, share, payer, amount)]
    for e in parsed["expenses"]:
        sh = split_expense(e)
        paid[e["paid_by"]] += _p(e["amount"])
        for person, s in sh.items():
            owed[person] += s
            lines[person].append({"ref": e["ref"], "what": e["description"], "your_share": s / 100,
                                  "paid_by": e["paid_by"], "total": e["amount"],
                                  "approx": e.get("approximate", False)})
    settled = defaultdict(int)
    for p in parsed.get("payments_already_made") or []:
        settled[p["from_person"]] += _p(p["amount"])
        settled[p["to_person"]] -= _p(p["amount"])
    people = sorted(set(parsed.get("people") or []) | set(paid) | set(owed))
    net = {p: paid[p] - owed[p] + settled[p] for p in people}   # + means is owed money
    return {
        "people": people,
        "paid": {p: paid[p] / 100 for p in people},
        "share": {p: owed[p] / 100 for p in people},
        "already_settled": {p: settled[p] / 100 for p in people},
        "net": {p: net[p] / 100 for p in people},
        "lines": {p: lines[p] for p in people},
        "transfers": min_transfers(net),
        "total_spent": sum(paid.values()) / 100,
        "check_sum_zero": sum(net.values()) == 0,
    }


def min_transfers(net_paise: dict[str, int]) -> list[dict]:
    """Greedy largest-debtor -> largest-creditor. At most n-1 transfers."""
    cred = sorted([[v, p] for p, v in net_paise.items() if v > 0], reverse=True)
    debt = sorted([[-v, p] for p, v in net_paise.items() if v < 0], reverse=True)
    out, i, j = [], 0, 0
    while i < len(debt) and j < len(cred):
        x = min(debt[i][0], cred[j][0])
        if x > 0:
            out.append({"from": debt[i][1], "to": cred[j][1], "amount": x / 100})
        debt[i][0] -= x
        cred[j][0] -= x
        if debt[i][0] == 0:
            i += 1
        if cred[j][0] == 0:
            j += 1
    return out


def pairwise_transfers(parsed: dict) -> list[dict]:
    """'Who you actually owe for what': each participant owes each payer their
    share of that payer's expenses; opposite debts between the same two people
    are netted, nothing is re-routed through third people."""
    pair = defaultdict(int)                 # (debtor, creditor) -> paise
    for e in parsed["expenses"]:
        for person, s in split_expense(e).items():
            if person != e["paid_by"]:
                pair[(person, e["paid_by"])] += s
    for p in parsed.get("payments_already_made") or []:
        pair[(p["from_person"], p["to_person"])] -= _p(p["amount"])
    out, seen = [], set()
    for (a, b), v in pair.items():
        if (a, b) in seen:
            continue
        seen |= {(a, b), (b, a)}
        n = v - pair.get((b, a), 0)
        if n > 0:
            out.append({"from": a, "to": b, "amount": n / 100})
        elif n < 0:
            out.append({"from": b, "to": a, "amount": -n / 100})
    return sorted(out, key=lambda t: (t["from"], -t["amount"]))
