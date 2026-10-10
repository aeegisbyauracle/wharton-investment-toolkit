# Source requirements and implementation map
Official supplied PDFs control case facts; Laura Gao Investment Strategy is a team draft. User's direct instruction overrides the handoff's README request: no README is included. No trades or submissions are authorized by these documents.

## Case facts (Gao Case Study, pages 2–4)
Beginning of 2027: $300,000. Beginning of 2028: $150,000. No other pre-2033 cash flows. Beginning of 2033 valuation precedes the first payment and facility allocation. Ten nominal $50,000 payments at the beginning of 2033–2042; no inflation escalation. High funding certainty must be defined and justified by the team. Outside money cannot cover these payments. Preserve flexibility and communicate a credible 2031 facility range with its interval probability. Taxes, Taiwan legal setup, total facility cost and post-2042 operations are out of scope. WInS gains are excluded from long-term capital.

## Deliverables (Guide pp. 3–5; Trading Notes pp. 1–2; IPS pp. 1–3)
- Oct 9 roster; Oct 23 Trading Notes; Nov 6 IPS and trading freeze; Dec 4 Final Report and school documentation. User-provided portal text specifies 5 p.m. Eastern Time, no extensions, submission through SurveyMonkey Apply. Nov 9 final report instructions are not yet supplied.
- Three executed WInS notes, verbatim, with a reflection of at most 100 words EACH. Do not invent trades or notes.
- IPS: title page (official team name, first names/last initials, WInS username), at most two strategy pages, 50-word pitch, 500-word IPS, Times New Roman 12, double spacing, 1-inch margins, PDF <=5 MB. No graphics, attachments, links, footnotes or formal citations. Calculations belong in supporting research/final report, not pasted into IPS.
- IPS strategy is fixed after the deadline; later reports evaluate it. This toolkit does not submit deliverables or assert simulator eligibility of any ticker.

## Modules and acceptance criteria
- data_provider: provider protocol, Yahoo adjusted prices, TTL cache, refresh, documented manual overrides, offline synthetic demonstration.
- risk_metrics / technicals / stock_analysis / etf_analysis: historical evidence, unavailable metrics explicit, distinct stock and ETF reports and configurable ETF checks.
- portfolio_analysis: aligned observations, candidate weight funded by proportional sales, covariance risk contribution, correlations, concentration, partial/full overlap.
- scoring: visible anchors/weights, coverage, no buy/sell instruction.
- reserve_model: annuity due, maturity-matched idealized ladder, break-even, inflation sensitivity.
- monte_carlo: six growth periods, beginning-year contributions, reproducible common random paths, comparisons, 2031 conditional pledge analysis.
- stress_testing: visible draft shocks in each late year; worst tested year selected, no claim of genuine historical replay.
- reporting / cli: Markdown/CSV/JSON/PNG with provenance, assumptions and team decisions separated. screen/correlations/frontier/compare commands.
- tests: formula benchmarks, timing, validation, missing data, cache, reproducibility and command smoke tests.

## Draft analyses that require reproduction
Reserve at 3/4/5%, future values at 4–7%, reserve and cushion break-even, 200,000-path normal-return simulation (8%/16% equities, 4%/6% bonds, correlation .2), three late shocks, allocation/Sharpe sweep at 3.5% risk-free, conditional pledge ranges from $500k/$560k/$620k in 2031. Extra requested evidence: correlations and inflation purchasing power. Proposed draft holdings are installed as an EXAMPLE portfolio, not asserted actual WInS positions.
