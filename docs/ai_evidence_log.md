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

## 2. Golden set (20 items, hand-labelled)
Sample: `data/golden.csv` (8 Play, 3 App Store, 3 Reddit posts, 4 Reddit comments, 2 blog chunks; complaints and praise balanced). Labelled by hand **before** looking at engine output.

| Metric | Result |
|---|---|
| Relevance agreement | _run `python -m engine.evaluate`_ |
| Group-type agreement | |
| Driver set exact match | |
| Driver set mean Jaccard | |

**Where it failed:** _fill from the disagreement table in the app's Quality tab._

## 3. Where AI output was rejected or corrected
1. **"Payment handoff friction" was over-applied.** Many 4-5★ feature requests ("settle across groups in one tap", "add UPI pay inside the app") were coded as a *settling blocker*. They are wishes from people who already settle fine. **Correction:** these aren't counted as evidence of open balances. The opportunity score weights by share-still-open, which is 19.5% here vs 63.5% for *awkward to ask*, and in-app UPI is out of scope under the brief anyway.
2. **The paywall theme would have dominated the ranking.** Raw LLM counts made "app limits / paywall" 52% of items. That's real, but it comes from a 1★ pile-on after Splitwise's daily-expense limit. **Correction:** post-stratified to the true star mix (→ 14%) and flagged as a pricing decision outside the Growth team's levers, not the chosen opportunity.
3. **Relevance was too generous.** 95% of store reviews were coded relevant, including "nice app". **Correction:** they're routed to stage `not_about_settling` with no drivers, so they don't inflate driver prevalence. Prevalence is reported per relevant item, *and* the 1-3 word reviews were cut before coding.
4. _(add one from your golden-set review)_

## 4. Other quality checks
- Verbatim-quote check: 98.3% of the coder's quotes were found word for word in the source text. The rest are flagged in the app.
- Items the model dropped from a batch are logged as `missing_in_output`, never filled in.
- Known limit: Play Store "country=in" still returns some non-Indian reviews (euros, mortgages). App Store data is India-only.
