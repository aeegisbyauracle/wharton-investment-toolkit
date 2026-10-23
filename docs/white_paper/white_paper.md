# A Liability-Aware, Risk-Budgeted Portfolio for the Gao Funding Commitment

**Technical white paper supporting the Wharton Global Youth Investment Competition Trading Notes**
Data as of 2026-10-22 (Yahoo Finance via `yfinance`, prices through 2026-10-21) · Config as of 2026-10-17 to 2026-10-22 · Toolkit: `wharton-investment-toolkit`

> **Team to confirm before submitting.** The strategic framing in Sections 1 and 5 is drafted from the case, the configuration and the executed order sizes; the instrument descriptions are fact, but the *reasons* the team chose each position are for the team to state. Section 8 lists open evidence gaps.

> **Evidence document, not a signal engine.** Every figure below is a mechanical output of the team's toolkit over team-editable configuration. Scores, ranks and formula weights are labelled ASSUMPTION; the allocation across stocks, ETFs and bonds is a TEAM DECISION. Sections follow the toolkit's provenance convention: **FACT** (observed or supplied), **CALCULATION** (derived by a stated formula), **ASSUMPTION** (team input, not verified), **TEAM DECISION** (human choice). No number here is a forecast or a recommendation.

---

## 1. Executive summary

**FACT.** The executed book is 20 positions: 7 equity ETFs, 8 single stocks and 5 Treasury/bond ETFs. Orders total **$297,841** against a **$300,000** base, leaving **$2,159 (0.72%) cash**. Sleeve weights: bonds **39.6%**, ETFs **35.8%**, stocks **24.0%**. Equity (ETFs plus stocks) is therefore **59.6%**.

**CALCULATION.** Over the 881-day common sample (2023-04-17 to 2026-10-20) the book, held at order weights, shows annualised volatility of **7.9%**, maximum drawdown of **-8.1%**, Sharpe **1.17** and Sortino **1.75** (risk-free 3.5%), and beta to VT of **0.49**. Bonds carry 39.8% of capital but only **6.0%** of portfolio volatility; equities carry 60.1% of capital and **94.0%** of volatility. That split is the quantitative signature of the structure: a low-variance Treasury reserve with a diversified growth engine on top.

**Why this shape (the case).** Laura Gao must fund ten fixed $50,000 payments at the start of 2033 to 2042 "with a high degree of certainty", cannot rely on outside money, and receives $300,000 at the start of 2027 and $150,000 at the start of 2028. The binding risk is therefore *funding shortfall at 2033*, not volatility per se. Our funding engine prices that liability (present value $410,262 at the start of 2033 on the toolkit's placeholder curve; $421,767 at a flat 4%), then tests how the portfolio behaves against it. The 60% equity weight in the book matches the 60% equity policy the funding simulations use for 2027 to 2030 (the policy then glides to 40% in 2031 and 20% in 2032).

**What the paper does.** Section 2 sets out the data and methods. Section 3 gives the liability maths. Sections 4 to 6 give the security-selection screens, portfolio construction and risk analytics. Section 7 covers the funding simulations. Section 8 states limitations and open items the team must close. Appendices A to E hold per-position tables and ready-to-paste Trade Notes evidence lines.

---

## 2. Data, universe and provenance

**FACT.** Prices are Yahoo Finance adjusted closes (a total-return proxy) cached under `data_cache/`; technical indicators use unadjusted Close. A 224-security universe (68 stocks, 114 growth ETFs, 42 bond ETFs) was analysed in the `full-list-2026-10-22` run. Every output file is SHA-256 hashed into a run manifest and frozen under `runs/<timestamp>/`, so each number is traceable to code, config and data.

**CALCULATION.** All joint statistics (correlation, portfolio volatility, VaR, drawdown) use the **common window** where all 20 positions have prices: 881 daily returns from 2023-04-17. The binding constraint is MSGE (spun out in 2023, 881 observations). Single-security statistics in the appendices use each ticker's own five-year history. The two windows are labelled wherever they differ.

**Key data limitations (FACT).**
- The common window contains **no 2020 crash and no 2022 rate shock**. Its worst event is April 2025 (book drawdown -8.1% on 2025-04-08).
- Yahoo provides no daily volume, no verified ETF expense ratios and no usable bond maturity. These fields are left empty and flagged, never guessed (Section 8).
- Fundamentals are provider snapshots at retrieval time, not fiscal-period-aligned.

---

## 3. The liability: annuity-due reserve mathematics

**FACT (case).** Ten nominal payments of $50,000 at the **start** of 2033, 2034, ..., 2042. Contributions: $300,000 (start 2027), $150,000 (start 2028). All flows are start-of-year.

**CALCULATION.** With maturity *m = pay year - 2033* (so *m = 0* is undiscounted) and spot yield *y*:

```
PV(2033) = Σ_{m=0..9}  50,000 / (1 + y)^m
```

| Flat yield | Required reserve at start of 2033 | Saving vs. holding $500,000 cash |
|---|---|---|
| 3% | $439,305 | $60,695 |
| **4%** | **$421,767** | **$78,233** |
| 5% | $405,391 | $94,609 |

On the toolkit's forward curve (a placeholder, see Section 8) the 2033 present value is **$410,262**. Buying the full Treasury ladder in 2027 (defeasance) costs **$322,836** nominal for $500,000 face; waiting until 2031 raises that to $376,947 on the forward curve implied by today's. Inflation sensitivity is reported in 2026 dollars at 2.5% and 4% (for example, the 2027 defeasance cost is $314,962 and $310,419 in 2026 dollars). The payments are fixed nominal amounts; inflation erodes their burden but does not change the dollars owed.

**TEAM DECISION.** What counts as "high degree of certainty" is not defined by the case. The team's working proposal is **P(all ten payments funded) >= 95%**, stored in `simulation.yaml` and `strategy.yaml` as `funding_certainty_target: 0.95`. This is a proposal, not an official rule.

**Link to the book.** The reserve is a duration-matching problem. The five bond holdings (39.6% of capital) are short and intermediate Treasury and investment-grade funds; GOVT carries a **verified effective duration of 5.69 years and weighted-average maturity of 7.62 years** (iShares fact sheet, 2026-06-30), against a liability whose payments run 6 to 15 years out from today. Maturity data for the other four bond ETFs has not yet been verified (Section 8).

---

## 4. Security selection: gates, screens and the scoring model

Selection runs in three mechanical layers. None of them issues a buy or sell instruction.

### 4.1 ETF hard gates (`gates.py`, `config/gates.yaml`)

**ASSUMPTION (team thresholds, dated 2026-10-17).** Top-10 holdings concentration **< 45%**; expense ratio **<= 0.25%**; AUM **>= $100M**; history **>= 5 years for equity ETFs only** (bond ETFs and target-maturity Treasury funds are NOT_APPLICABLE). A missing metric is **UNKNOWN, never PASS**.

**CALCULATION (results on the 12 ETFs in the book; full table in Appendix D).**
- **AUM and history: all PASS** (smallest AUM is XLC at $22.5bn, next USMV at $23.2bn; shortest equity-ETF history is XLC at 8.3 years).
- **Top-10 concentration: PASS for VT (22.5%), VTV (23.6%), USMV (15.3%), RSP (2.6%), VIG (34.5%), VWO (27.2%).** **XLC FAILS at 73.7%** (limit 45%). For the five bond ETFs the top-10 field is UNKNOWN: the data source does not supply a usable figure.
- **Expense ratio: UNKNOWN for all 12 in this run.** Yahoo's raw field has unreliable units, so by design it is displayed as `yahoo_expense_ratio_raw_unverified` and never scored. A verified fee must be entered in `config/verified_fund_data.yaml` with source and date before the cost gate can resolve.
- Overall: 11 INCOMPLETE (a gate is UNKNOWN, none failed), 1 FAIL (XLC).

### 4.2 Stock screen: placeholder threshold rules

`config/scoring.yaml: stock_rules` defines mechanical pass/fail tests (volatility, max drawdown, Sharpe, ROE, profit margin, FCF yield, debt/equity, revenue growth). **ASSUMPTION: these thresholds are placeholders the team has not set.** Verdicts are `FAIL` when failed tests exceed `max_failed_rules` (0), `INCOMPLETE` when nothing failed but some test is unknown, else `PASS`. Of the eight stocks held, NYT, LOPE and LAUR fail no rule; MAT and UMC fail volatility and drawdown limits; WLY fails revenue growth; NWSA fails ROE; MSGE fails volatility and debt/equity (Appendix C). The screen is evidence about *which* tests each name does and does not clear, not a ranking.

### 4.3 Gao percentile scoring model (`scoring_model.py`, `config/scoring_model.yaml`)

**CALCULATION.**
1. **Winsorise** each raw metric at the 1st and 99th percentile.
2. **Percentile-rank within sector** (if a sector has fewer than 5 names it falls back to the whole universe and is flagged). Lower-is-better metrics are inverted.
3. **Average available components into categories.** NaN is never zero-filled. Quality = ROE, profit margin, inverse debt/equity. Valuation = FCF yield and earnings yield (inverse forward P/E; P/E <= 0 ranks worst). Financials drop D/E and FCF yield. Negative equity excludes ROE and ranks leverage worst.
4. **Weighted total, renormalised over available weight, withheld below 75% coverage.**

```
S_i   = Σ_{c∈A_i} ω_c · r̄_{i,c}  /  Σ_{c∈A_i} ω_c
r̄_{i,c} = (1/|K_{i,c}|) · Σ_{k∈K_{i,c}} pctrank_k(x_{i,k})
```

where *A_i* are the categories with data for security *i* and *K_{i,c}* the available components in category *c*.

**ASSUMPTION (weights, validated to sum to 1).** Stocks: risk 0.20, quality 0.25, valuation 0.20, portfolio fit 0.25, technical 0.10. Growth ETFs: cost 0.10, diversification 0.15, risk 0.20, liquidity 0.05, fit 0.25, client alignment 0.25. Bond ETFs use a separate weight set whose client-alignment term is maturity match to the 2033 to 2042 payment window.

**Weight-sensitivity check (CALCULATION).** Because the weights are a team preference rather than a measured quantity, the toolkit redraws them from a Dirichlet distribution and reports how often each name lands in the top five. Among held stocks: **MAT 97%, UMC 87%, NYT 73%, LOPE 63%, WLY 1%, NWSA 0%, MSGE 0%, LAUR 0%**. Ranks that survive reweighting are more informative than ranks that do not.

**Results for the eight stocks (Appendix C).** MAT (score 76.5, rank 1 of 68), NYT (74.0, rank 3), UMC (73.7, rank 4), LOPE (73.1, rank 5), WLY (69.5, rank 11), NWSA (65.2, rank 15), MSGE (58.6, rank 25), LAUR (58.3, rank 26). **Disclosure:** the executed book gives all eight an equal ~3.0% weight. The formula-derived stock-sleeve weights (score divided by volatility, 10% cap) would give MSGE and LAUR **0%** because they fall outside the top-20 eligibility cut. The equal-weight choice for those two is therefore a team decision that departs from the formula, and should be described as such in the Trade Notes.

---

## 5. Portfolio construction

### 5.1 Structure (FACT)

| Sleeve | Positions | Capital | Weight |
|---|---|---|---|
| Bond (reserve) | GOVT, VGSH, VTIP, BSV, SGOV | $118,681 | 39.6% |
| ETF (growth core) | VT, VTV, USMV, RSP, VIG, VWO, XLC | $107,304 | 35.8% |
| Stock (satellite) | NYT, LOPE, WLY, MAT, UMC, MSGE, NWSA, LAUR | $71,857 | 24.0% |
| Cash (rounding) | | $2,159 | 0.7% |
| **Total** | | **$300,000** | **100%** |

**Bond sleeve (FACT: instrument descriptions; maturity verified for GOVT only).** GOVT 10.0% (US Treasury bond fund across maturities), VGSH 10.0% (short-term Treasury), VTIP 8.0% (short-term inflation-protected Treasury), BSV 8.0% (short-term bond), SGOV 3.6% (0 to 3 month Treasury bills). The sleeve is short-dated overall, which keeps interest-rate risk low (sleeve volatility 2.5%). **TEAM DECISION:** the stated purpose of each bond (for example TIPS for inflation protection, T-bills for liquidity) should be written by the team.

**Growth ETFs (FACT: instrument descriptions).** VT 9.0% (global total market), VTV 5.9% (US value), USMV 5.0% (US minimum-volatility factor), RSP 4.0% (equal-weight S&P 500), VIG 2.9% (US dividend growth), VWO 6.0% (emerging markets), XLC 3.0% (communication-services sector). **Stocks (3.0% each):** NYT, NWSA, WLY, MSGE (media and publishing), LOPE and LAUR (education), MAT (toys and entertainment), UMC (semiconductor foundry; NYSE-listed ADR of a Taiwan company).

### 5.2 Risk budget versus capital budget

The sleeve weights are roughly 40 / 36 / 24, but the **Euler risk contributions** (Section 6.2) are roughly 6 / 50 / 44. The part of the book that must be *certain* (bonds) contributes little variance, and the part that must *grow* (equities) is spread across 15 positions, none contributing more than 14.3% of volatility (VT).

**CALCULATION (diversification).** Herfindahl index on capital weights is 0.063, an **effective N of 15.9** positions. On risk shares the effective N is **14.4**. The gap between the two is small, which means risk is not hiding in a few names.

### 5.3 Overlap and non-independence (CALCULATION)

Diversification inside the ETF sleeve is limited by design overlap: **VTV and RSP correlate at 0.95, VTV and VIG at 0.94, VT and RSP at 0.87, VT and VTV at 0.83**. These are broadly the same US large-cap universe, so the seven ETFs do not behave like seven independent bets. The more independent sources of return are emerging markets (VWO, correlation to VT 0.82), the XLC sector tilt, the eight single stocks (average pairwise correlation among themselves 0.19; across all 15 equity positions 0.37), and the bond sleeve (VT to GOVT correlation 0.15, VT to SGOV -0.02). Figure 1 shows the full matrix.

![Correlation](figures/correlation.png)

*Figure 1. Daily-return correlation of the 20 positions on the common window.*

---

## 6. Risk analytics (all on the executed order weights)

### 6.1 Return and tail statistics

**CALCULATION.** Daily returns, weights held at order weights (equivalent to daily rebalancing; a buy-and-hold book would drift toward equities).

| Statistic | Value |
|---|---|
| Observations | 881 daily (2023-04-17 to 2026-10-20) |
| 1-year / 3-year annualised return | 14.2% / 15.4% |
| Annualised volatility (trailing daily) | 7.94% |
| Annualised volatility (Ledoit-Wolf weekly, 156 obs) | 7.36% |
| GARCH(1,1) 21-day forecast volatility | 7.43% (long-run 7.60%) |
| Maximum drawdown | -8.10% (trough 2025-04-08) |
| Sharpe / Sortino (rf 3.5%) | 1.17 / 1.75 |
| Calmar | 1.63 |
| Beta to VT | 0.49 |
| Skewness / excess kurtosis | 0.39 / 9.43 |
| 1-day 95% VaR: historical / Gaussian / Cornish-Fisher | 0.71% / 0.77% / 0.62% |
| 1-day 95% CVaR (expected shortfall) | 1.03% (about $3,100 on $300,000) |
| Worst rolling 21-day return: book / VT | -6.3% / -12.2% |

**Reading the numbers.** Excess kurtosis of 9.4 means returns have far fatter tails than a normal distribution, so the Gaussian VaR (0.77%) is **not** a safe tail estimate. The Cornish-Fisher VaR is *lower* than the Gaussian here (0.62%) because it also credits the positive skew of 0.39; this is a sample-window result and should not be read as evidence that tails are benign, since the window excludes 2020 and 2022. Expected shortfall (1.03%) is the measure to quote. The Sharpe ratio is flattered by a favourable window: three consecutive strong equity years.

**GARCH(1,1) (CALCULATION).** Variance follows
```
σ²_t = ω + α·ε²_{t-1} + β·σ²_{t-1}
```
fitted by Gaussian quasi-maximum likelihood on demeaned returns: ω = 0.0302, **α = 0.092, β = 0.776, persistence α + β = 0.868**. Persistence below 1 means shocks decay; with a half-life of ln(0.5)/ln(0.868) ≈ 4.9 days, volatility clustering in this low-volatility blend is short-lived. The 21-day forecast (7.43%) sits just below trailing volatility (7.94%), implying a calm regime at the sample end rather than a build-up of stress.

![NAV and drawdown](figures/nav_drawdown.png)

*Figure 2. Growth of $1 and drawdown for the executed book at order weights, against VT.*

### 6.2 Risk decomposition (Euler)

**CALCULATION.** Using a Ledoit-Wolf shrunk covariance **Σ̂** (shrinkage intensity δ = 0.101 toward a scaled identity, 156 weekly returns), annualised portfolio volatility is σ_p = √(wᵀΣ̂w) = **7.36%**. Each holding's risk contribution is its capital weight times its marginal contribution:

```
RC_i = w_i · (Σ̂w)_i / σ_p ,      Σ_i RC_i = σ_p
```

Shrinkage matters because with 20 assets and 156 observations the sample covariance is noisy; shrinking stabilises the inverse-sensitive risk shares.

| Sleeve | Capital weight | Share of volatility |
|---|---|---|
| Bond | 39.8% | 6.0% |
| ETF | 36.0% | 49.5% |
| Stock | 24.1% | 44.5% |

(Weights here are normalised to the invested $297,841, so they differ trivially from the 39.6 / 35.8 / 24.0 base-$300,000 weights above.)

![Weight vs risk](figures/risk_vs_weight.png)

*Figure 3. Capital weight versus Euler risk share for each position.*

**Sleeve-level standalone statistics (CALCULATION, common window).**

| Sleeve | Annualised vol | Max drawdown | Sharpe (rf 3.5%) |
|---|---|---|---|
| Bond | 2.5% | -2.3% | -0.01 |
| ETF | 12.0% | -14.3% | 1.02 |
| Stock | 17.1% | -16.0% | 1.19 |

The bond sleeve's near-zero Sharpe is arithmetic, not a defect: when a 3.5% risk-free rate is close to the yield on short Treasuries, excess return is near zero by construction. The reserve sleeve is judged on volatility and drawdown (low), not on Sharpe.

### 6.3 Per-position risk (Appendix B)

Individual 5-year volatilities range from 0.2% (SGOV) to 43.2% (UMC). Each stock is held at ~3.0% of capital but contributes between 3.2% (NYT) and 6.6% (LOPE, MAT) of portfolio volatility, so single names carry roughly 1 to 2.2 times their capital weight in risk, whereas the bond ETFs carry 0.03 to 0.25 times theirs.

---

## 7. Funding-engine evidence (`gao-sim`, `monte-carlo`, `stress`)

The funding engine is **portfolio-agnostic by construction**: it simulates a two-asset policy (equity proxy VT, bond proxy GOVT) against the liability, not the 20-name book. It therefore tests the *policy* the book implements (about 60% equity, 40% bond), not the individual securities. All draws use fixed seeds.

### 7.1 Normal-return Monte Carlo (CALCULATION, ASSUMPTION)

30,000 paths, seed 2026; stocks 8% return / 16% volatility, bonds 4% / 6%, correlation 0.2; $300,000 and $150,000 contributions at the start of 2027 and 2028; reserve bought at the start of 2033 at a 4% yield (required reserve $421,767).

| Allocation policy | P(reserve funded) | P(reserve + $50k cushion funded) | Meets 95% target |
|---|---|---|---|
| **Glide (60% equity to 2030, 40% in 2031, 20% in 2032)** | **95.98%** | 89.41% | Yes |
| Constant 60/40 | 95.11% | 88.54% | Yes |
| High equity (90%) | 90.54% | 83.74% | **No** |

Monte Carlo standard errors are about 0.1 to 0.2 percentage points. The 90% equity policy fails the team's certainty proposal; the glide path clears it by under one point, so the margin is thin and sensitive to the return assumptions. The allocation-versus-success frontier (Sharpe rises with stock weight, 0.28 at 60%, but reserve success falls from 98.8% at 20% stocks to 95.1% at 60%) illustrates the core trade-off: **more equity raises expected return and Sharpe but lowers funding certainty.**

### 7.2 Bootstrap simulation with a stochastic yield curve

20,000 paths from a **joint circular block bootstrap** (6-month blocks) of ten years of monthly (equity, bond, change in 10-year yield) rows, so equity-bond correlation and the bond-yield link are preserved; the curve is the forward curve plus cumulated bootstrapped level shifts and a random-walk slope, floored at zero.

| Strategy (identical scenarios) | P(all 10 funded) | Mean surplus | 5th pct surplus | Expected shortfall | 5% CVaR of surplus |
|---|---|---|---|---|---|
| Lock: Treasury ladder from first contribution | **100.00%** | $177,300 | $129,352 | $0 | $119,365 |
| Grow: invest, buy reserve in 2033 | 99.87% | $279,743 | $112,255 | $26.71 unconditional ($19,783 given a shortfall) | $76,249 |

Surplus is free assets after the reserve (negative means shortfall). The lock strategy gives certainty at a lower mean surplus; the grow strategy gives about $102,000 more mean surplus for a 0.13% shortfall probability. **TEAM DECISION:** the strategy and glide-path timing.

### 7.3 Nested simulation from 2031: the co-sponsor range

From 400 outer paths at 2031, each with 1,000 shared inner paths: the announced floor *F* is moved to 2-year Treasuries (PV = F·DF₂ᵧ); the floor is the largest $25,000 grid value with P(reserve funded after paying F) >= 95%; contribution = F + φ·max(0, surplus), the remainder is a flexibility buffer.

- 99.75% of simulated 2031 states meet the 95% target at some floor.
- Floor across states: median **$225,000**, 5th percentile **$75,000**, maximum $400,000.
- At the chosen φ = 0.5, the contribution range in the median state is **$232,342 to $281,487**.
- Raising φ from 0 to 1 raises the mean contribution and lowers the probability that the buffer covers a $50,000 cushion (71% at φ = 0, 45% at φ = 0.3, falling further), the explicit contribution-versus-flexibility trade-off.

![Nested trade-off](figures/nested_tradeoff.png)

*Figure 4. Nested simulation: contribution and buffer versus φ.*

### 7.4 Deterministic stress tests

Stylised shocks (ASSUMPTION; **not** verified historical replays), applied to the glide policy at the worst tested year:

| Scenario | Stock / bond shock | Value at 2033 | Signed surplus | Reserve funded |
|---|---|---|---|---|
| Dot-com style, 2031 | -22% / +8% | $568,611 | $96,845 | Yes |
| Financial-crisis style, 2031 | -37% / +5% | $522,412 | $50,645 | Yes |
| Covid style, 2031 | -34% / +3% | $522,412 | $50,645 | Yes |

Funding-engine stress (lock vs grow, baseline 7%/3.5%): a 2008-style crash in 2032 cuts the grow strategy's surplus from $190,588 to $121,281 (-$69,307) and a 2022-style stock-and-bond drawdown to $122,785; the 2033 reserve still funds in every scenario, while the lock strategy loses at most $28,000 of surplus and never risks the reserve.

---

## 8. Limitations, open items and disclosures

These matter for the honesty of the Trade Notes. Each is a fact about the current state of the evidence, not a hedge.

1. **XLC fails the top-10 concentration gate** (73.7% vs a 45% limit) and is held at 3.0%. The gate is the team's own rule, so the Trade Notes should say that this is a deliberate sector tilt that does not satisfy the gate, or the position should be revisited.
2. **ETF expense ratios are unverified for all 12 ETFs**, so the cost gate is UNKNOWN across the book. A verified fee with source and date must be added before any fee-based claim is made.
3. **Bond ETF maturity is verified for GOVT only.** The bond-sleeve client-alignment score (30% of the bond score) cannot be computed for VGSH, VTIP, BSV and SGOV until verified weighted-average maturity is added, so bond ETF scores are partial (coverage 0.45).
4. **The Treasury curve in `liabilities.yaml` is an illustrative placeholder.** Replace it with a dated Treasury zero curve before quoting any dollar figure from Sections 3 or 7.
5. **MSGE and LAUR are held at ~3% although the stock-sleeve formula gives them 0%.** Equal-weighting the eight stocks is a team decision; the formula-derived weights for the held names are 4.8% to 7.0% for the top six.
6. **The stock-screen thresholds are placeholders**; five of eight held stocks fail at least one.
7. **The common sample is 3.5 years.** It excludes 2020 and 2022; tail and drawdown figures understate historical extremes. The stress tests in Section 7.4 use stylised shocks.
8. **Foreign-currency exposure is unquantified.** UMC (Taiwan company, USD ADR), VWO and VT's international share carry non-USD economic exposure; it should be checked against the toolkit's 20% FX-flag threshold (a flag, not a block) using verified fund geography data.
9. **Uninvested cash** is $2,159 (0.72%), arising from whole-share rounding.
10. **No automatic decision is made anywhere in this paper.** Ranks, weights and gate results are screens over team-editable config.

---

## Appendix A. Method reference

| Quantity | Definition | Module |
|---|---|---|
| Return, volatility, Sharpe, Sortino | Daily simple returns; annualised by sqrt(252); Sharpe on excess over 3.5% | `risk_metrics.py` |
| VaR / CVaR / Cornish-Fisher | Historical quantile; mean of tail; moment-adjusted quantile with skew and kurtosis | `risk_metrics.py`, `advanced_risk.py` |
| Ledoit-Wolf shrinkage | Σ̂ = δ·μI + (1-δ)·S, δ chosen to minimise expected Frobenius loss | `wins_analytics.py` |
| Euler risk contribution | RC_i = w_i (Σw)_i / σ_p, sums to σ_p | `wins_analytics.py` |
| GARCH(1,1) | σ²_t = ω + αε² + βσ²; QMLE; closed-form multi-step forecast | `advanced_risk.py` |
| Percentile score | Winsorise 1/99, rank within sector, weighted, coverage-renormalised | `scoring_model.py` |
| Dirichlet sensitivity | Random weight draws; top-5 frequency per name | `scoring_model.py` |
| Annuity-due PV | Σ 50,000/(1+y)^m, m = 0..9 | `liabilities.py`, `reserve_model.py` |
| Block bootstrap | 6-month circular blocks of (equity, bond, Δ10y); seed 2026 | `gao_sim.py` |
| Nested simulation | 2031 states; floor to 2y Treasuries; 95% grid search; φ sweep | `nested_sim.py` |
| Walk-forward re-fit | Rolling 2y formation, 6m test, long-only min-variance (SLSQP with analytic Jacobian) | `walk_forward.py` |

Reproduce: `python -m src.cli report --file <list> --full`, `python -m src.cli gao-sim --stage all`, and `python docs/white_paper/build_assets.py` for the order-weight analytics in this paper.

## Appendix B. Per-position risk (executed orders)

Single-security columns use each ticker's own five-year history; risk share and average correlation use the common window and the Ledoit-Wolf covariance.

<!--include:appendix_b_risk-->

## Appendix C. Stock evidence

Scores are 0 to 100 percentile ranks within sector, as above. Formula weight is the stock-sleeve weight from `config/ranking.yaml` (score divided by volatility, 10% cap, top 20 names).

<!--include:appendix_c_stocks-->

## Appendix D. ETF evidence and gate results

Observed scores are partial (coverage shown); no fee or bond maturity is verified except GOVT's duration. UNKNOWN means the data are missing, never PASS.

<!--include:appendix_d_etfs-->

## Appendix E. Trade Notes evidence lines (one per order)

These are **numbers-only drafts** for the empty "Trade Notes" column of the orders table. The toolkit's rule is that the *rationale* is always written by a human; add your own reason for each trade, keep any reflection to 100 words, and do not claim a fact the evidence above does not support.

<!--include:appendix_e_trade_notes-->
