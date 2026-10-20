# XLC research

Generated 2026-10-20T07:28:28.005369+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| ticker | XLC |
| kind | etf |
| provenance.source | Yahoo Finance via yfinance |
| provenance.retrieved_at | 2026-10-20T06:45:50.767387+00:00 |
| provenance.cache_hit | True |
| provenance.first_price_date | 2021-10-11 |
| provenance.last_price_date | 2026-10-19 |
| provenance.price_basis | adjusted total-return proxy; Close for technicals |
| provenance.fundamental_as_of | Provider-specific; retrieval time is not fiscal period |
| provenance.synthetic | False |
| provider_fields.market_cap | UNAVAILABLE |
| provider_fields.pe | 16.152426 |
| provider_fields.forward_pe | UNAVAILABLE |
| provider_fields.price_book | UNAVAILABLE |
| provider_fields.revenue_growth | UNAVAILABLE |
| provider_fields.eps_growth | UNAVAILABLE |
| provider_fields.profit_margin | UNAVAILABLE |
| provider_fields.return_on_equity | UNAVAILABLE |
| provider_fields.free_cash_flow | UNAVAILABLE |
| provider_fields.aum | 22528514048 |
| provider_fields.inception | 2018-06-18 |
| provider_fields.sector | UNAVAILABLE |
| provider_fields.country | UNAVAILABLE |
| provider_fields.currency | USD |
| provider_fields.quote_type | ETF |
| provider_fields.name | State Street Communication Services Select Sector SPDR ETF |
| provider_fields.debt_equity | UNAVAILABLE |
| provider_fields.provider_expense_ratio_raw | 0.08 |
| provider_fields.expense_ratio | UNAVAILABLE |
| provider_fields.holdings.META | 0.2215855 |
| provider_fields.holdings.GOOGL | 0.1163416 |
| provider_fields.holdings.GOOG | 0.093324296 |
| provider_fields.holdings.WBD | 0.0493856 |
| provider_fields.holdings.DIS | 0.0448427 |
| provider_fields.holdings.TTWO | 0.0437669 |
| provider_fields.holdings.T | 0.043206703 |
| provider_fields.holdings.APP | 0.0423991 |
| provider_fields.holdings.VZ | 0.0410698 |
| provider_fields.holdings.TMUS | 0.040953398 |
| provider_fields.holdings_complete | False |
| provider_fields.top10_concentration | 0.7368756 |
| provider_fields.sectors.realestate | 0 |
| provider_fields.sectors.consumer_cyclical | 0 |
| provider_fields.sectors.basic_materials | 0 |
| provider_fields.sectors.consumer_defensive | 0 |
| provider_fields.sectors.technology | 0 |
| provider_fields.sectors.communication_services | 1 |
| provider_fields.sectors.financial_services | 0 |
| provider_fields.sectors.utilities | 0 |
| provider_fields.sectors.industrials | 0 |
| provider_fields.sectors.energy | 0 |
| provider_fields.sectors.healthcare | 0 |

## CALCULATION

| Field | Value |
| --- | --- |
| metrics.return_1y | -0.03019332 |
| metrics.return_3y | 0.19283089 |
| metrics.return_5y | 0.07273664 |
| metrics.volatility | 0.21052993 |
| metrics.beta | 1.0150291 |
| metrics.max_drawdown | -0.44196082 |
| metrics.downside_deviation | 0.14890976 |
| metrics.sharpe | 0.27686656 |
| metrics.sortino | 0.39143637 |
| metrics.var | 0.02114651 |
| metrics.cvar | 0.030989861 |
| metrics.calmar | 0.16457712 |
| metrics.skewness | 0.022941942 |
| metrics.excess_kurtosis | 3.8633737 |
| metrics.cornish_fisher_var | 0.020325838 |
| metrics.observations | 1254 |
| metrics.sma20 | 111.5645 |
| metrics.sma50 | 111.88 |
| metrics.sma200 | 113.46555 |
| metrics.bollinger_middle | 111.5645 |
| metrics.bollinger_upper | 113.78765 |
| metrics.bollinger_lower | 109.34134 |
| metrics.rsi14 | 44.955663 |
| metrics.last_close | 110.09 |
| metrics.price_to_sma50 | -0.015999314 |
| metrics.price_to_sma200 | -0.029749589 |
| metrics.price_to_bollinger_upper | -0.032496127 |
| metrics.price_to_bollinger_lower | 0.0068469192 |
| metrics.expense_ratio | UNAVAILABLE |
| metrics.aum | 22528514048 |
| metrics.inception | 2018-06-18 |
| metrics.holdings_count | UNAVAILABLE |
| metrics.top10_concentration | 0.7368756 |
| metrics.client_alignment | UNAVAILABLE |
| metrics.history_years | 8.3394935 |
| metrics.sectors.realestate | 0 |
| metrics.sectors.consumer_cyclical | 0 |
| metrics.sectors.basic_materials | 0 |
| metrics.sectors.consumer_defensive | 0 |
| metrics.sectors.technology | 0 |
| metrics.sectors.communication_services | 1 |
| metrics.sectors.financial_services | 0 |
| metrics.sectors.utilities | 0 |
| metrics.sectors.industrials | 0 |
| metrics.sectors.energy | 0 |
| metrics.sectors.healthcare | 0 |
| metrics.sectors_largest_weight | 1 |
| metrics.sectors_coverage | 1 |
| metrics.geography | UNAVAILABLE |
| metrics.geography_largest_weight | UNAVAILABLE |
| metrics.geography_coverage | UNAVAILABLE |
| metrics.volatility_change | 0.0032447926 |
| metrics.portfolio_correlation | 0.78602556 |
| metrics.average_correlation | 0.65788482 |
| metrics.candidate_component_volatility | 0.014569887 |
| metrics.diversification_change | 0.0006699809 |
| metrics.sharpe_change | 0.0010271981 |
| strategy_rules.0.rule | expense_ratio_lt |
| strategy_rules.0.value | UNAVAILABLE |
| strategy_rules.0.limit | 0.0025 |
| strategy_rules.0.status | UNKNOWN |
| strategy_rules.0.reason | Metric unavailable |
| strategy_rules.1.rule | history_years_gte |
| strategy_rules.1.value | 8.3394935 |
| strategy_rules.1.limit | 5 |
| strategy_rules.1.status | PASS |
| strategy_rules.1.reason | history_years must be gte 5 |
| strategy_rules.2.rule | aum_gte |
| strategy_rules.2.value | 22528514048 |
| strategy_rules.2.limit | UNAVAILABLE |
| strategy_rules.2.status | UNDEFINED |
| strategy_rules.2.reason | Team has not specified a numerical threshold |
| strategy_rules.3.rule | client_alignment_gte |
| strategy_rules.3.value | UNAVAILABLE |
| strategy_rules.3.limit | 1 |
| strategy_rules.3.status | UNKNOWN |
| strategy_rules.3.reason | Metric unavailable |
| score.total | UNAVAILABLE |
| score.observed_score | 43.687439 |
| score.coverage | 0.7 |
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
| score.categories.diversification.input | 0.7368756 |
| score.categories.diversification.score | 0 |
| score.categories.diversification.weighted_points | 0 |
| score.categories.diversification.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.risk.metric | volatility |
| score.categories.risk.weight | 0.2 |
| score.categories.risk.good | 0.05 |
| score.categories.risk.bad | 0.35 |
| score.categories.risk.input | 0.21052993 |
| score.categories.risk.score | 46.490023 |
| score.categories.risk.weighted_points | 9.2980047 |
| score.categories.risk.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.liquidity_stability.metric | aum |
| score.categories.liquidity_stability.weight | 0.15 |
| score.categories.liquidity_stability.good | 10000000000 |
| score.categories.liquidity_stability.bad | 0 |
| score.categories.liquidity_stability.input | 22528514048 |
| score.categories.liquidity_stability.score | 100 |
| score.categories.liquidity_stability.weighted_points | 15 |
| score.categories.liquidity_stability.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.portfolio_fit.metric | volatility_change |
| score.categories.portfolio_fit.weight | 0.15 |
| score.categories.portfolio_fit.good | -0.02 |
| score.categories.portfolio_fit.bad | 0.02 |
| score.categories.portfolio_fit.input | 0.0032447926 |
| score.categories.portfolio_fit.score | 41.888018 |
| score.categories.portfolio_fit.weighted_points | 6.2832028 |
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
| portfolio_fit.after.annualized_historical_arithmetic_return | 0.070183343 |
| portfolio_fit.after.volatility | 0.10776399 |
| portfolio_fit.after.sharpe | 0.33201784 |
| portfolio_fit.after.diversification_ratio | 1.2348338 |
| portfolio_fit.after.weight_hhi | 0.2318699 |
| portfolio_fit.after.max_holding_weight | 0.38 |
| portfolio_fit.after.component_volatility.VT | 0.035906636 |
| portfolio_fit.after.component_volatility.VOO | 0.022859644 |
| portfolio_fit.after.component_volatility.ACWI | 0.010784712 |
| portfolio_fit.after.component_volatility.AAXJ | 0.0073302255 |
| portfolio_fit.after.component_volatility.XLC | 0.014569887 |
| portfolio_fit.after.component_volatility.ESGV | 0.0050245356 |
| portfolio_fit.after.component_volatility.EWT | 0.0041489424 |
| portfolio_fit.after.component_volatility.GOVT | 0.0071394106 |
| portfolio_fit.after.weights.VT | 0.228 |
| portfolio_fit.after.weights.VOO | 0.1425 |
| portfolio_fit.after.weights.ACWI | 0.0684 |
| portfolio_fit.after.weights.AAXJ | 0.0456 |
| portfolio_fit.after.weights.XLC | 0.0842 |
| portfolio_fit.after.weights.ESGV | 0.0285 |
| portfolio_fit.after.weights.EWT | 0.0228 |
| portfolio_fit.after.weights.GOVT | 0.38 |
| portfolio_fit.volatility_change | 0.0032447926 |
| portfolio_fit.diversification_change | 0.0006699809 |
| portfolio_fit.sharpe_change | 0.0010271981 |
| portfolio_fit.candidate_correlation_with_holdings.VT | 0.78169609 |
| portfolio_fit.candidate_correlation_with_holdings.VOO | 0.81788894 |
| portfolio_fit.candidate_correlation_with_holdings.ACWI | 0.78541734 |
| portfolio_fit.candidate_correlation_with_holdings.AAXJ | 0.49258327 |
| portfolio_fit.candidate_correlation_with_holdings.XLC | 1 |
| portfolio_fit.candidate_correlation_with_holdings.ESGV | 0.82895455 |
| portfolio_fit.candidate_correlation_with_holdings.EWT | 0.47778228 |
| portfolio_fit.candidate_correlation_with_holdings.GOVT | 0.078756062 |
| portfolio_fit.average_correlation | 0.65788482 |
| portfolio_fit.weighted_average_correlation | 0.49432228 |
| portfolio_fit.portfolio_correlation | 0.78602556 |
| portfolio_fit.candidate_component_volatility | 0.014569887 |
| portfolio_fit.holdings_overlap.VT.overlap | 0.0445001 |
| portfolio_fit.holdings_overlap.VT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.VT.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.VT.second_coverage | 0.2245079 |
| portfolio_fit.holdings_overlap.VOO.overlap | 0.079541001 |
| portfolio_fit.holdings_overlap.VOO.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.VOO.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.VOO.second_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.ACWI.overlap | 0.050451101 |
| portfolio_fit.holdings_overlap.ACWI.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.ACWI.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.ACWI.second_coverage | 0.2529501 |
| portfolio_fit.holdings_overlap.AAXJ.overlap | 0 |
| portfolio_fit.holdings_overlap.AAXJ.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.AAXJ.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.AAXJ.second_coverage | 0.43641112 |
| portfolio_fit.holdings_overlap.ESGV.overlap | 0.0873508 |
| portfolio_fit.holdings_overlap.ESGV.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.ESGV.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.ESGV.second_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.EWT.overlap | 0 |
| portfolio_fit.holdings_overlap.EWT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.EWT.first_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.EWT.second_coverage | 0.4929224 |
| portfolio_fit.holdings_overlap.GOVT.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.GOVT.status | unavailable |
| portfolio_fit.after_exposures.sectors.weights.realestate | 0.00966948 |
| portfolio_fit.after_exposures.sectors.weights.consumer_cyclical | 0.04445373 |
| portfolio_fit.after_exposures.sectors.weights.basic_materials | 0.01607343 |
| portfolio_fit.after_exposures.sectors.weights.consumer_defensive | 0.02125188 |
| portfolio_fit.after_exposures.sectors.weights.technology | 0.20587602 |
| portfolio_fit.after_exposures.sectors.weights.communication_services | 0.12712727 |
| portfolio_fit.after_exposures.sectors.weights.financial_services | 0.0774231 |
| portfolio_fit.after_exposures.sectors.weights.utilities | 0.01004853 |
| portfolio_fit.after_exposures.sectors.weights.industrials | 0.047250151 |
| portfolio_fit.after_exposures.sectors.weights.energy | 0.01767228 |
| portfolio_fit.after_exposures.sectors.weights.healthcare | 0.04317921 |
| portfolio_fit.after_exposures.sectors.coverage | 0.62002508 |
| portfolio_fit.after_exposures.sectors.unmapped_weight | 0.37997492 |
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
| role | satellite |
| portfolio_status | Configured weights; initial file is the draft example, verify actual positions |
| decision | Pending team judgment |

## DATA QUALITY

| Field | Value |
| --- | --- |
| missing_metrics.0 | expense_ratio |
| missing_metrics.1 | holdings_count |
| missing_metrics.2 | client_alignment |
| missing_metrics.3 | geography |
| missing_metrics.4 | geography_largest_weight |
| missing_metrics.5 | geography_coverage |
| warnings.0 | Expense ratio requires a verified decimal override; raw Yahoo field is not assumed to have reliable units. |

