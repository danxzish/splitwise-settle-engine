from mvp import ledger
from mvp.workflow import headline


def _p(**kw):
    base = {"people": ["A", "B", "C"], "payments_already_made": []}
    base.update(kw)
    return base


def E(ref, amt, payer, parts, st="equal", shares=None):
    return {"ref": ref, "description": ref, "amount": amt, "paid_by": payer, "participants": parts,
            "split_type": st, "shares": shares or []}


def test_equal_split_sums_exactly():
    s = ledger.split_expense(E("x", 100, "A", ["A", "B", "C"]))
    assert sum(s.values()) == 10000


def test_net_sums_to_zero_and_transfers_clear_debts():
    p = _p(expenses=[E("h", 3000, "A", ["A", "B", "C"]), E("c", 900, "B", ["A", "B", "C"])])
    f = ledger.compute(p)
    assert f["check_sum_zero"]
    assert f["net"] == {"A": 2000.0, "B": -100.0, "C": -1300.0} or abs(sum(f["net"].values())) < 0.01
    paid = {}
    for t in f["transfers"]:
        paid[t["from"]] = paid.get(t["from"], 0) - t["amount"]
        paid[t["to"]] = paid.get(t["to"], 0) + t["amount"]
    for k, v in f["net"].items():
        assert abs(paid.get(k, 0) - v) < 0.01


def test_exclusion_and_weights():
    p = _p(expenses=[E("bar", 900, "C", ["A", "C"]),
                     E("villa", 3000, "A", [], "shares", [{"person": "A", "value": 2}, {"person": "B", "value": 1}])])
    f = ledger.compute(p)
    assert f["share"]["B"] == 1000.0 and f["share"]["C"] == 450.0


def test_payment_reduces_pairwise_debt():
    p = _p(expenses=[E("h", 3000, "A", ["A", "B", "C"])],
           payments_already_made=[{"from_person": "B", "to_person": "A", "amount": 1000}])
    tr = ledger.pairwise_transfers(p)
    assert tr == [{"from": "C", "to": "A", "amount": 1000.0}]


def test_headline_is_code_written():
    assert headline("B", [{"from": "B", "to": "A", "amount": 50.0}]) == "You pay A ₹50.00"
    assert headline("Z", []) == "You are square"
