# Discovery engine findings (run of 20 Dec 2026)

## What was analysed
| Source | Collected | Sent to LLM | Coded | Notes |
|---|---|---|---|---|
| Play Store reviews (en) | 5,553 | 5,036 eligible → stratified sample | 2,156 | 508 one-to-three-word reviews counted, not coded |
| App Store reviews (India) | 871 | 802 eligible → sample | 344* | |
| Reddit posts + comments (8 Indian subreddits, via Apify) | 1,470 | 562 after the money-words filter | 562 | 895 were off-topic thread comments |
| Blogs / public forums | 92 chunks | 86 | 86 | 16 articles + public forum threads |
| **Total** | **7,986** | | **3,148** | Gemini 3.5 Flash-Lite (2,688), 3.6 Flash (420), 3.5 Flash (40) |

*Sampled 2,500 store reviews in total, stratified by source × star rating.

## 1. Each source shows a different part of the journey
| | Store reviews | Reddit | Blogs |
|---|---|---|---|
| Main journey stage | Adding expenses (paywall, bugs) | Asking for and getting the money | Norms and fairness |
| Top settle-related driver | Wrong maths / balance doubt (8%) | Awkward to ask (12.6%), debtor avoids (9.8%) | Awkward to ask, disputed split |
| Writer's role | Mostly general | Payer who is owed (114) vs owes (30) | Advice voice |

**Bias handling.** Re-weighting store reviews to the real Play Store star mix (64% 5★, 13% 1★) cuts the paywall theme from 52% raw to 14% of items. Reddit over-represents payers with a grievance, so the engine also counts **enablers** (what made settling fast) and compares items coded *settled within days* with items coded *still open*.

## 2. What separates fast from slow (174 fast vs 179 open items)
| Settled within days: enablers | Still open: drivers |
|---|---|
| Fixed cycle / routine (29) | **Awkward to ask (39)** |
| Pays immediately on UPI (24) | Debtor avoids / ghosts (36) |
| Small trusted group (18) | App limits / paywall (25) |
| **One final number per person (17)** | Wrong maths in the app (21) |
| **Clear itemised breakdown (14)** | Payer doesn't chase (18) |
| | Balance doubt (15) |

Fast settlements have a **structural closing moment**: a routine, an immediate UPI payment, or one clear number. Open balances depend on **someone having to ask**, and the asker is the payer, who pays the social cost.

## 3. Ranked opportunities (prevalence × severity × controllability under the brief's constraints)
1. App limits / paywall: biggest by volume, but low controllability for a Growth PM (it's a pricing decision) and it mainly affects whether expenses get added at all. **Flagged to leadership, not chosen.**
2. **Awkward to ask** (Triggered node): 64% still open or slow, consistent across all 3 source types.
3. Payment handoff friction: mostly requests for in-app UPI, which is out of scope (no payment changes).
4. **Wrong maths / balance doubt / disputed split** (Agreed node): 18-35% still open or slow, high controllability.

## 4. Working hypothesis for primary research
> In friend groups where one person fronts most of the money (trips, outings), balances stay open because **closing them requires the payer to ask**, asking feels petty, and **the debtor can't easily verify the number**, so the ask can turn into an argument. Expenses settle fast when there's a neutral closing moment with one verifiable number per person.

**Segment to test:** friend groups of 4+ on trips and outings, from the payer's or organiser's side.
**Interviews must check:** (a) do payers really avoid asking, or do debtors simply not pay when asked? (b) does a clear itemised number change the debtor's behaviour? (c) how big a role does UPI-outside-the-app plus not recording it play? The engine barely sees this (6 items), which may be the "quiet" bias.

## 5. Known limits
- Play Store reviews were pulled with country=in, but the store mixes in reviews from other countries (some mention euros or mortgages). App Store reviews are India-only.
- Reddit search relevance is noisy: 61% of collected comments were off-topic and filtered out.
- Group type is unknown for 50%+ of store reviews, because reviews rarely say who the group is.
- A single LLM coder, mostly Flash-Lite because of free-tier quota. The golden set measures agreement.
