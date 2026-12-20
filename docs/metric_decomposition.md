# Breaking down "shared expenses fully settled within 7 days"

## 1. The metric, stated precisely

**S7 = (expenses added in period whose every participant share is paid ≤ 7 days after the expense was added) / (expenses added in period)**

A share counts as paid if it is paid through the app *or* recorded as paid outside it. Two things about how Splitwise works change how this behaves:

- **Splitwise settles balances, not expenses.** A "settle up" payment lowers a person's net balance with someone. It isn't tied to one expense. So an expense only counts as settled once payments cover it, which means attributing payments to expenses (oldest first is the natural rule). One forgotten ₹40 chai left from last month can hold a whole new trip "open" for the person who owes it.
- **Simplify debts reroutes who pays whom.** After simplification, A may owe C money for an expense C never paid for. The maths is correct, but the debtor often can't recognise the debt.

## 2. Decomposition tree

```
S7  =  Σ over expenses  1[ all k shares settled ≤ 7d ]
     ≈ Π over debtors i in the expense:  p_i(settled ≤ 7d)          ← "weakest link"

p_i(settled ≤7d) = A  Noticed      the debtor sees the balance (on app / shared with them)
                 × B  Agreed       the debtor recognises and accepts the amount
                 × C  Triggered    someone asks, or the group norm says "settle now" (not "after trip")
                 × D  Able & paid  money moves (UPI / cash)
                 × E  Recorded     the payment is marked in Splitwise
```

| Node | What drives it | Product-influenceable? (within brief) | Depends on the people |
|---|---|---|---|
| **k: number of debtors** | Group size, split type | Low (it's the group's choice) | High |
| **A Noticed** | Debtor on app? notifications? WhatsApp-only members | Medium: how a balance is shared | Medium |
| **B Agreed** | Clear breakdown, matches memory, fair split, no simplify-debts surprise, correct maths | **High**: explanation, verification, itemisation | Medium (fairness norms) |
| **C Triggered** | Creditor willingness to ask (awkwardness), batching ("after the trip"), running-tab norms | **Medium**: can't nudge debtors, but can make the creditor's ask easy, specific and blame-free, and give a clear "trip closed" moment | **High** |
| **D Paid** | Cash-flow, UPI handy, amount size | Low (can't change payments) | High |
| **E Recorded** | Paid on GPay/PhonePe/cash, forgot to "record payment" | **High**: reconciliation, "did you already pay?" | Low |

**Why the "weakest link" matters:** if each of 4 debtors independently settles within 7 days with probability 0.8, the expense settles with probability 0.8⁴ ≈ 0.41. Trips (big k, many expenses, batching norm) are structurally disadvantaged against couples (k = 1). Improving the *slowest* person in a group moves S7 more than speeding up people who already pay fast.

## 3. Behaviour by group and expense type (hypotheses to test)

| Segment | k | Typical cadence | Likely bottleneck | S7 expectation |
|---|---|---|---|---|
| Weekend trip friends (4-8) | high | one-off, many expenses over 2-4 days | C (wait for trip end) + B (big messy total, simplify debts) | low |
| Flatmates (2-4) | med | recurring monthly (rent, utilities, groceries) | C (running tab by design) + E | low on paper, but often *intentionally* open |
| Couples | 1 | continuous | C (never settle, by design) | low but not a pain point |
| Colleagues lunch | med | weekly, small | D/E: small amounts, paid instantly on UPI but not recorded | high if paid, otherwise E |
| Family | var | irregular | C (social norms) | low, low pain |

The trip segment combines high stakes (amounts in the thousands), a clear end point and a real wish to close the loop, which makes it the most promising starting segment. The discovery engine and interviews need to confirm this.

## 4. Measuring each node without internal data

| Node | Proxy from users / public data |
|---|---|
| S7 itself | Survey: "For your last group trip/expense, how many days until everyone had paid?" (buckets) |
| k | Survey: group size, number of people who owed |
| A | Interview: "How did X find out they owed you?" |
| B | Engine: % of posts coded `balance_doubt`/`disputed_split`; Survey: "Did you check the amount before paying?" "Did anything look wrong?" |
| C | Engine: `awkward_to_ask`, `waiting_to_batch`, `creditor_doesnt_chase`; Interview: "Did you ask? How? What did you not say?" |
| D | Survey: channel used; engine: `debtor_cashflow` |
| E | Engine: `paid_outside_not_recorded`; Survey: "Did you mark it in Splitwise after paying on UPI?" |

## 5. Where the leverage is

The product can move nodes **B (Agreed)**, **C (Triggered, on the creditor's side)** and **E (Recorded)** without nudging debtors, adding incentives or touching payments. A and D mostly depend on the people involved. The discovery engine ranks drivers inside B/C/E by prevalence × severity × controllability.
