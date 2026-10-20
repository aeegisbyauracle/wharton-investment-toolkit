# GOVT research

Generated 2026-10-20T07:28:26.229918+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| ticker | GOVT |
| kind | etf |
| provenance.source | Yahoo Finance via yfinance |
| provenance.retrieved_at | 2026-10-20T06:45:52.318897+00:00 |
| provenance.cache_hit | True |
| provenance.first_price_date | 2021-10-11 |
| provenance.last_price_date | 2026-10-19 |
| provenance.price_basis | adjusted total-return proxy; Close for technicals |
| provenance.fundamental_as_of | Provider-specific; retrieval time is not fiscal period |
| provenance.synthetic | False |
| provenance.manual_values.effective_duration.value | 5.69 |
| provenance.manual_values.effective_duration.source | https://www.ishares.com/us/literature/fact-sheet/govt-ishares-u-s-treasury-bond-etf-fund-fact-sheet-en-us.pdf |
| provenance.manual_values.effective_duration.as_of | 2026-06-30 |
| provenance.manual_values.effective_duration.note | iShares fact sheet "Effective Duration" field; fact sheet quarter-end date; retrieved 2026-10-16 |
| provenance.manual_values.weighted_avg_maturity.value | 7.62 |
| provenance.manual_values.weighted_avg_maturity.source | https://www.ishares.com/us/literature/fact-sheet/govt-ishares-u-s-treasury-bond-etf-fund-fact-sheet-en-us.pdf |
| provenance.manual_values.weighted_avg_maturity.as_of | 2026-06-30 |
| provenance.manual_values.weighted_avg_maturity.note | iShares fact sheet "Weighted Avg Maturity" field; fact sheet quarter-end date; retrieved 2026-10-16 |
| provider_fields.market_cap | UNAVAILABLE |
| provider_fields.pe | UNAVAILABLE |
| provider_fields.forward_pe | UNAVAILABLE |
| provider_fields.price_book | UNAVAILABLE |
| provider_fields.revenue_growth | UNAVAILABLE |
| provider_fields.eps_growth | UNAVAILABLE |
| provider_fields.profit_margin | UNAVAILABLE |
| provider_fields.return_on_equity | UNAVAILABLE |
| provider_fields.free_cash_flow | UNAVAILABLE |
| provider_fields.aum | 41371131904 |
| provider_fields.inception | 2012-02-14 |
| provider_fields.sector | UNAVAILABLE |
| provider_fields.country | UNAVAILABLE |
| provider_fields.currency | USD |
| provider_fields.quote_type | ETF |
| provider_fields.name | iShares U.S. Treasury Bond ETF |
| provider_fields.debt_equity | UNAVAILABLE |
| provider_fields.provider_expense_ratio_raw | 0.05 |
| provider_fields.expense_ratio | UNAVAILABLE |
| provider_fields.effective_duration | 5.69 |
| provider_fields.weighted_avg_maturity | 7.62 |

## CALCULATION

| Field | Value |
| --- | --- |
| metrics.return_1y | -0.019255326 |
| metrics.return_3y | 0.041128199 |
| metrics.return_5y | -0.0078866065 |
| metrics.volatility | 0.059991899 |
| metrics.beta | 0.043305488 |
| metrics.max_drawdown | -0.16176664 |
| metrics.downside_deviation | 0.043547058 |
| metrics.sharpe | -0.6760982 |
| metrics.sortino | -0.93141573 |
| metrics.var | 0.0058205938 |
| metrics.cvar | 0.0081728999 |
| metrics.calmar | -0.048752985 |
| metrics.skewness | 0.063947297 |
| metrics.excess_kurtosis | 2.6947734 |
| metrics.cornish_fisher_var | 0.0059660497 |
| metrics.observations | 1254 |
| metrics.sma20 | 21.927 |
| metrics.sma50 | 22.1888 |
| metrics.sma200 | 22.68175 |
| metrics.bollinger_middle | 21.927 |
| metrics.bollinger_upper | 22.125907 |
| metrics.bollinger_lower | 21.728093 |
| metrics.rsi14 | 49.24316 |
| metrics.last_close | 22.01 |
| metrics.price_to_sma50 | -0.0080581096 |
| metrics.price_to_sma200 | -0.029616314 |
| metrics.price_to_bollinger_upper | -0.0052385142 |
| metrics.price_to_bollinger_lower | 0.01297433 |
| metrics.expense_ratio | UNAVAILABLE |
| metrics.aum | 41371131904 |
| metrics.inception | 2012-02-14 |
| metrics.holdings_count | UNAVAILABLE |
| metrics.top10_concentration | UNAVAILABLE |
| metrics.client_alignment | UNAVAILABLE |
| metrics.history_years | 14.680356 |
| metrics.sectors_largest_weight | UNAVAILABLE |
| metrics.sectors_coverage | UNAVAILABLE |
| metrics.geography | UNAVAILABLE |
| metrics.geography_largest_weight | UNAVAILABLE |
| metrics.geography_coverage | UNAVAILABLE |
| metrics.volatility_change | -0.004191548 |
| metrics.portfolio_correlation | 0.33154211 |
| metrics.average_correlation | 0.21096621 |
| metrics.candidate_component_volatility | 0.009235715 |
| metrics.diversification_change | 0.017173342 |
| metrics.sharpe_change | -0.023626601 |
| strategy_rules.0.rule | expense_ratio_lt |
| strategy_rules.0.value | UNAVAILABLE |
| strategy_rules.0.limit | 0.0025 |
| strategy_rules.0.status | UNKNOWN |
| strategy_rules.0.reason | Metric unavailable |
| strategy_rules.1.rule | history_years_gte |
| strategy_rules.1.value | 14.680356 |
| strategy_rules.1.limit | 5 |
| strategy_rules.1.status | PASS |
| strategy_rules.1.reason | history_years must be gte 5 |
| strategy_rules.2.rule | aum_gte |
| strategy_rules.2.value | 41371131904 |
| strategy_rules.2.limit | UNAVAILABLE |
| strategy_rules.2.status | UNDEFINED |
| strategy_rules.2.reason | Team has not specified a numerical threshold |
| score.total | UNAVAILABLE |
| score.observed_score | 86.811408 |
| score.coverage | 0.5 |
| score.categories.cost.metric | expense_ratio |
| score.categories.cost.weight | 0.25 |
| score.categories.cost.good | 0 |
| score.categories.cost.bad | 0.01 |
| score.categories.cost.input | UNAVAILABLE |
| score.categories.cost.score | UNAVAILABLE |
| score.categories.cost.weighted_points | UNAVAILABLE |
| score.categories.cost.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.diversification.metric | top10_concentration |
| score.categories.diversification.weight | 0.2 |
| score.categories.diversification.good | 0.1 |
| score.categories.diversification.bad | 0.7 |
| score.categories.diversification.input | UNAVAILABLE |
| score.categories.diversification.score | UNAVAILABLE |
| score.categories.diversification.weighted_points | UNAVAILABLE |
| score.categories.diversification.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.risk.metric | volatility |
| score.categories.risk.weight | 0.2 |
| score.categories.risk.good | 0.05 |
| score.categories.risk.bad | 0.35 |
| score.categories.risk.input | 0.059991899 |
| score.categories.risk.score | 96.669367 |
| score.categories.risk.weighted_points | 19.333873 |
| score.categories.risk.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.liquidity_stability.metric | aum |
| score.categories.liquidity_stability.weight | 0.15 |
| score.categories.liquidity_stability.good | 10000000000 |
| score.categories.liquidity_stability.bad | 0 |
| score.categories.liquidity_stability.input | 41371131904 |
| score.categories.liquidity_stability.score | 100 |
| score.categories.liquidity_stability.weighted_points | 15 |
| score.categories.liquidity_stability.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.portfolio_fit.metric | volatility_change |
| score.categories.portfolio_fit.weight | 0.15 |
| score.categories.portfolio_fit.good | -0.02 |
| score.categories.portfolio_fit.bad | 0.02 |
| score.categories.portfolio_fit.input | -0.004191548 |
| score.categories.portfolio_fit.score | 60.47887 |
| score.categories.portfolio_fit.weighted_points | 9.0718305 |
| score.categories.portfolio_fit.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.client_alignment.metric | client_alignment |
| score.categories.client_alignment.weight | 0.05 |
| score.categories.client_alignment.good | 5 |
| score.categories.client_alignment.bad | 1 |
| score.categories.client_alignment.input | UNAVAILABLE |
| score.categories.client_alignment.score | UNAVAILABLE |
| score.categories.client_alignment.weighted_points | UNAVAILABLE |
| score.categories.client_alignment.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.interpretation | Illustrative team preference; not a recommendation or validated return predictor |
| portfolio_fit.before.annualized_historical_arithmetic_return | 0.068998652 |
| portfolio_fit.before.volatility | 0.1045192 |
| portfolio_fit.before.sharpe | 0.33099065 |
| portfolio_fit.before.diversification_ratio | 1.2341639 |
| portfolio_fit.before.weight_hhi | 0.25036 |
| portfolio_fit.before.max_holding_weight | 0.4 |
| portfolio_fit.before.component_volatility.VT | 0.037796212 |
| portfolio_fit.before.component_volatility.VOO | 0.023917818 |
| portfolio_fit.before.component_volatility.ACWI | 0.011348084 |
| portfolio_fit.before.component_volatility.AAXJ | 0.0078457246 |
| portfolio_fit.before.component_volatility.XLC | 0.0059573486 |
| portfolio_fit.before.component_volatility.ESGV | 0.0052519487 |
| portfolio_fit.before.component_volatility.EWT | 0.0044461268 |
| portfolio_fit.before.component_volatility.GOVT | 0.0079559363 |
| portfolio_fit.before.weights.VT | 0.24 |
| portfolio_fit.before.weights.VOO | 0.15 |
| portfolio_fit.before.weights.ACWI | 0.072 |
| portfolio_fit.before.weights.AAXJ | 0.048 |
| portfolio_fit.before.weights.XLC | 0.036 |
| portfolio_fit.before.weights.ESGV | 0.03 |
| portfolio_fit.before.weights.EWT | 0.024 |
| portfolio_fit.before.weights.GOVT | 0.4 |
| portfolio_fit.observations | 1254 |
| portfolio_fit.period_start | 2021-10-20 |
| portfolio_fit.period_end | 2026-10-19 |
| portfolio_fit.before_exposures.sectors.weights.realestate | 0.0101784 |
| portfolio_fit.before_exposures.sectors.weights.consumer_cyclical | 0.0467934 |
| portfolio_fit.before_exposures.sectors.weights.basic_materials | 0.0169194 |
| portfolio_fit.before_exposures.sectors.weights.consumer_defensive | 0.0223704 |
| portfolio_fit.before_exposures.sectors.weights.technology | 0.2167116 |
| portfolio_fit.before_exposures.sectors.weights.communication_services | 0.081186601 |
| portfolio_fit.before_exposures.sectors.weights.financial_services | 0.081498 |
| portfolio_fit.before_exposures.sectors.weights.utilities | 0.0105774 |
| portfolio_fit.before_exposures.sectors.weights.industrials | 0.049737001 |
| portfolio_fit.before_exposures.sectors.weights.energy | 0.0186024 |
| portfolio_fit.before_exposures.sectors.weights.healthcare | 0.0454518 |
| portfolio_fit.before_exposures.sectors.coverage | 0.6000264 |
| portfolio_fit.before_exposures.sectors.unmapped_weight | 0.3999736 |
| portfolio_fit.before_exposures.geography.coverage | 0 |
| portfolio_fit.before_exposures.geography.unmapped_weight | 1 |
| portfolio_fit.after.annualized_historical_arithmetic_return | 0.065240888 |
| portfolio_fit.after.volatility | 0.10032765 |
| portfolio_fit.after.sharpe | 0.30736404 |
| portfolio_fit.after.diversification_ratio | 1.2513372 |
| portfolio_fit.after.weight_hhi | 0.2664499 |
| portfolio_fit.after.max_holding_weight | 0.43 |
| portfolio_fit.after.component_volatility.VT | 0.035665547 |
| portfolio_fit.after.component_volatility.VOO | 0.022542827 |
| portfolio_fit.after.component_volatility.ACWI | 0.010707943 |
| portfolio_fit.after.component_volatility.AAXJ | 0.0074094851 |
| portfolio_fit.after.component_volatility.XLC | 0.0056180838 |
| portfolio_fit.after.component_volatility.ESGV | 0.0049520769 |
| portfolio_fit.after.component_volatility.EWT | 0.0041959737 |
| portfolio_fit.after.component_volatility.GOVT | 0.009235715 |
| portfolio_fit.after.weights.VT | 0.228 |
| portfolio_fit.after.weights.VOO | 0.1425 |
| portfolio_fit.after.weights.ACWI | 0.0684 |
| portfolio_fit.after.weights.AAXJ | 0.0456 |
| portfolio_fit.after.weights.XLC | 0.0342 |
| portfolio_fit.after.weights.ESGV | 0.0285 |
| portfolio_fit.after.weights.EWT | 0.0228 |
| portfolio_fit.after.weights.GOVT | 0.43 |
| portfolio_fit.volatility_change | -0.004191548 |
| portfolio_fit.diversification_change | 0.017173342 |
| portfolio_fit.sharpe_change | -0.023626601 |
| portfolio_fit.candidate_correlation_with_holdings.VT | 0.11703712 |
| portfolio_fit.candidate_correlation_with_holdings.VOO | 0.076633561 |
| portfolio_fit.candidate_correlation_with_holdings.ACWI | 0.11577686 |
| portfolio_fit.candidate_correlation_with_holdings.AAXJ | 0.11442039 |
| portfolio_fit.candidate_correlation_with_holdings.XLC | 0.078756062 |
| portfolio_fit.candidate_correlation_with_holdings.ESGV | 0.089781879 |
| portfolio_fit.candidate_correlation_with_holdings.EWT | 0.095323821 |
| portfolio_fit.candidate_correlation_with_holdings.GOVT | 1 |
| portfolio_fit.average_correlation | 0.21096621 |
| portfolio_fit.weighted_average_correlation | 0.4612285 |
| portfolio_fit.portfolio_correlation | 0.33154211 |
| portfolio_fit.candidate_component_volatility | 0.009235715 |
| portfolio_fit.holdings_overlap.VT.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.VT.status | unavailable |
| portfolio_fit.holdings_overlap.VOO.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.VOO.status | unavailable |
| portfolio_fit.holdings_overlap.ACWI.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.ACWI.status | unavailable |
| portfolio_fit.holdings_overlap.AAXJ.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.AAXJ.status | unavailable |
| portfolio_fit.holdings_overlap.XLC.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.XLC.status | unavailable |
| portfolio_fit.holdings_overlap.ESGV.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.ESGV.status | unavailable |
| portfolio_fit.holdings_overlap.EWT.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.EWT.status | unavailable |
| portfolio_fit.after_exposures.sectors.weights.realestate | 0.00966948 |
| portfolio_fit.after_exposures.sectors.weights.consumer_cyclical | 0.04445373 |
| portfolio_fit.after_exposures.sectors.weights.basic_materials | 0.01607343 |
| portfolio_fit.after_exposures.sectors.weights.consumer_defensive | 0.02125188 |
| portfolio_fit.after_exposures.sectors.weights.technology | 0.20587602 |
| portfolio_fit.after_exposures.sectors.weights.communication_services | 0.077127271 |
| portfolio_fit.after_exposures.sectors.weights.financial_services | 0.0774231 |
| portfolio_fit.after_exposures.sectors.weights.utilities | 0.01004853 |
| portfolio_fit.after_exposures.sectors.weights.industrials | 0.047250151 |
| portfolio_fit.after_exposures.sectors.weights.energy | 0.01767228 |
| portfolio_fit.after_exposures.sectors.weights.healthcare | 0.04317921 |
| portfolio_fit.after_exposures.sectors.coverage | 0.57002508 |
| portfolio_fit.after_exposures.sectors.unmapped_weight | 0.42997492 |
| portfolio_fit.after_exposures.geography.coverage | 0 |
| portfolio_fit.after_exposures.geography.unmapped_weight | 1 |

## ASSUMPTION

| Field | Value |
| --- | --- |
| risk_free | 0.035 |
| research.benchmark | VT |
| research.lookback_years | 5 |
| research.cache_hours | 24 |
| research.correlation_threshold | 0.9 |
| research.candidate_weight | 0.05 |
| research.min_observations | 60 |
| research.var_confidence | 0.95 |
| score_anchors.cost.metric | expense_ratio |
| score_anchors.cost.weight | 0.25 |
| score_anchors.cost.good | 0 |
| score_anchors.cost.bad | 0.01 |
| score_anchors.diversification.metric | top10_concentration |
| score_anchors.diversification.weight | 0.2 |
| score_anchors.diversification.good | 0.1 |
| score_anchors.diversification.bad | 0.7 |
| score_anchors.risk.metric | volatility |
| score_anchors.risk.weight | 0.2 |
| score_anchors.risk.good | 0.05 |
| score_anchors.risk.bad | 0.35 |
| score_anchors.liquidity_stability.metric | aum |
| score_anchors.liquidity_stability.weight | 0.15 |
| score_anchors.liquidity_stability.good | 10000000000 |
| score_anchors.liquidity_stability.bad | 0 |
| score_anchors.portfolio_fit.metric | volatility_change |
| score_anchors.portfolio_fit.weight | 0.15 |
| score_anchors.portfolio_fit.good | -0.02 |
| score_anchors.portfolio_fit.bad | 0.02 |
| score_anchors.client_alignment.metric | client_alignment |
| score_anchors.client_alignment.weight | 0.05 |
| score_anchors.client_alignment.good | 5 |
| score_anchors.client_alignment.bad | 1 |
| methodology | assumptions.md; historical daily risk, total-return prices, no automatic buy/sell signals |

## TEAM DECISION

| Field | Value |
| --- | --- |
| role | bond |
| portfolio_status | Configured weights; initial file is the draft example, verify actual positions |
| decision | Pending team judgment |

## DATA QUALITY

| Field | Value |
| --- | --- |
| missing_metrics.0 | expense_ratio |
| missing_metrics.1 | holdings_count |
| missing_metrics.2 | top10_concentration |
| missing_metrics.3 | client_alignment |
| missing_metrics.4 | sectors_largest_weight |
| missing_metrics.5 | sectors_coverage |
| missing_metrics.6 | geography |
| missing_metrics.7 | geography_largest_weight |
| missing_metrics.8 | geography_coverage |
| warnings.0 | Expense ratio requires a verified decimal override; raw Yahoo field is not assumed to have reliable units. |
| warnings.1 | Manual/provider-reference overrides are dated observations and do not refresh with --refresh. |

