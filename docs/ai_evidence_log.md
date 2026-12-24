# AI Evidence Log: Splitwise settle-speed discovery engine

**Engine:** https://splitwise-settle-engine-disc.streamlit.app (code: https://github.com/danxzish/splitwise-settle-engine) · **MVP:** https://splitwise-settle-engine.streamlit.app
**Run date:** 20 Dec 2026 · **Coder model:** Gemini 3.5 Flash-Lite (2,688 items), 3.6 Flash (420) and 3.5 Flash (40); the model switches when a free-tier daily quota runs out, temperature 0, JSON-schema output

## 1. Sources and volume
| Source | How collected | Raw items | After filters | LLM-coded |
|---|---|---|---|---|
| Google Play reviews (lang=en, country=in) | google-play-scraper, public endpoint, newest + most relevant | 5,553 | 5,036 | 2,156 (stratified sample) |
| Apple App Store reviews (India storefront) | Apple public customer-reviews RSS | 871 | 802 | 344 (stratified sample) |
| Reddit posts + comments | Apify "Reddit Scraper Lite" on public pages, 8 Indian subreddits × 6 search terms | 1,470 | 562 | 562 (all) |
| Blogs and public forum threads | 23 curated URLs, paragraph chunks | 92 | 86 | 86 (all) |
| **Total** | | **7,986** | | **3,148** |

Filters: exact duplicates removed (22); reviews of under 4 words counted but not coded (577); Reddit and blog text kept only if it used money-sharing words (901 dropped as off-topic). PII: usernames are never stored, and emails, phone numbers, UPI IDs, PAN and long numbers are masked before anything reaches the LLM.

**Accounting for who doesn't post:** (1) store reviews are post-stratified to the real Play Store rating histogram (195k ratings), (2) *enablers* of fast settlement are coded separately, mostly from 4-5★ reviews, (3) themes must appear in 2+ source types to count as consistent, (4) the gaps go to interviews (see Part 3 of the deck).

## 2. Golden set (20 items)
Sample: `data/golden.csv` (8 Play, 3 App Store, 3 Reddit posts, 4 Reddit comments, 2 blog chunks; complaints and praise balanced, drawn at random within each source).

**How it was labelled:** first-pass labels were **AI-drafted** by a second, independent model pass (Claude) working from the post text and the codebook only, without seeing the engine's output. _Status: pending human review. Once reviewed and corrected by hand, update this line to "AI-drafted, human-reviewed" and re-run `python -m engine.evaluate`._ Until then, the scores below measure **agreement between two AI coders**, not accuracy against a human gold standard.

| Metric | Engine vs labels (n = 20) |
|---|---|
| Relevance agreement | 95% (19/20) |
| Group-type agreement | 65% (13/20) |
| Driver set exact match | 85% (17/20) |
| Driver set mean Jaccard | 0.92 |

**Where it failed:**
- **Group type is the weakest field (65%).** The engine picks a specific group even when the text mixes several or names none, despite the prompt's "use unknown" rule. Examples: a review about a flat *and* college friends was coded `flatmates`, a personal loan to a friend was coded `colleagues` (nothing in the text says colleague), and "trips away with mates" sits on the trip vs friends_outings boundary. **Implication:** segment cuts by group type are directional only, and the codebook needs a sharper trip/outing definition.
- **It under-codes co-occurring drivers.** In 3 of 20 items the engine caught one driver and missed a second, e.g. it coded *awkward_to_ask* but not *debtor_avoids* on "waited patiently for over a month and still I am the one who needs to cook stories up". Prevalence of social drivers is therefore likely a slight **under**-estimate.
- **Relevance:** 1 miss, an app recommendation for personal spend tracking coded as relevant.

## 3. Where AI output was rejected or corrected
1. **"Payment handoff friction" was over-applied.** Many 4-5★ feature requests ("settle across groups in one tap", "add UPI pay inside the app") were coded as a *settling blocker*. They are wishes from people who already settle fine. **Correction:** these aren't counted as evidence of open balances. The opportunity score weights by share-still-open, which is 19.5% here vs 63.5% for *awkward to ask*, and in-app UPI is out of scope under the brief anyway.
2. **The paywall theme would have dominated the ranking.** Raw LLM counts made "app limits / paywall" 52% of items. That's real, but it comes from a 1★ pile-on after Splitwise's daily-expense limit. **Correction:** post-stratified to the true star mix (→ 14%) and flagged as a pricing decision outside the Growth team's levers, not the chosen opportunity.
3. **Relevance was too generous.** 95% of store reviews were coded relevant, including "nice app". **Correction:** they're routed to stage `not_about_settling` with no drivers, so they don't inflate driver prevalence. Prevalence is reported per relevant item, *and* the 1-3 word reviews were cut before coding.
4. _(add one from your golden-set review)_

## 4. Other quality checks
- Verbatim-quote check: 98.3% of the coder's quotes were found word for word in the source text. The rest are flagged in the app.
- Items the model dropped from a batch are logged as `missing_in_output`, never filled in.
- Known limit: Play Store "country=in" still returns some non-Indian reviews (euros, mortgages). App Store data is India-only.
