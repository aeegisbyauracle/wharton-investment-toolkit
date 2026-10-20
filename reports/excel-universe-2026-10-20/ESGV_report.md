# ESGV research

Generated 2026-10-20T07:28:26.258610+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| ticker | ESGV |
| kind | etf |
| provenance.source | Yahoo Finance via yfinance |
| provenance.retrieved_at | 2026-10-20T06:45:51.159296+00:00 |
| provenance.cache_hit | True |
| provenance.first_price_date | 2021-10-11 |
| provenance.last_price_date | 2026-10-19 |
| provenance.price_basis | adjusted total-return proxy; Close for technicals |
| provenance.fundamental_as_of | Provider-specific; retrieval time is not fiscal period |
| provenance.synthetic | False |
| provider_fields.market_cap | UNAVAILABLE |
| provider_fields.pe | 24.189047 |
| provider_fields.forward_pe | UNAVAILABLE |
| provider_fields.price_book | UNAVAILABLE |
| provider_fields.revenue_growth | UNAVAILABLE |
| provider_fields.eps_growth | UNAVAILABLE |
| provider_fields.profit_margin | UNAVAILABLE |
| provider_fields.return_on_equity | UNAVAILABLE |
| provider_fields.free_cash_flow | UNAVAILABLE |
| provider_fields.aum | 13416897536 |
| provider_fields.inception | 2018-09-18 |
| provider_fields.sector | UNAVAILABLE |
| provider_fields.country | UNAVAILABLE |
| provider_fields.currency | USD |
| provider_fields.quote_type | ETF |
| provider_fields.name | Vanguard ESG U.S. Stock ETF |
| provider_fields.debt_equity | UNAVAILABLE |
| provider_fields.provider_expense_ratio_raw | 0.09 |
| provider_fields.expense_ratio | UNAVAILABLE |
| provider_fields.holdings.NVDA | 0.0891658 |
| provider_fields.holdings.AAPL | 0.080584295 |
| provider_fields.holdings.MSFT | 0.0637763 |
| provider_fields.holdings.AMZN | 0.040451698 |
| provider_fields.holdings.GOOGL | 0.0335331 |
| provider_fields.holdings.AVGO | 0.027344 |
| provider_fields.holdings.GOOG | 0.0271386 |
| provider_fields.holdings.META | 0.0266791 |
| provider_fields.holdings.MU | 0.0200946 |
| provider_fields.holdings.TSLA | 0.017347 |
| provider_fields.holdings_complete | False |
| provider_fields.top10_concentration | 0.42611449 |
| provider_fields.sectors.realestate | 0.024600001 |
| provider_fields.sectors.consumer_cyclical | 0.1046 |
| provider_fields.sectors.basic_materials | 0.0163 |
| provider_fields.sectors.consumer_defensive | 0.035099998 |
| provider_fields.sectors.technology | 0.4438 |
| provider_fields.sectors.communication_services | 0.11359999 |
| provider_fields.sectors.financial_services | 0.11560001 |
| provider_fields.sectors.utilities | 0.0013 |
| provider_fields.sectors.industrials | 0.0392 |
| provider_fields.sectors.energy | 0 |
| provider_fields.sectors.healthcare | 0.10590001 |

## CALCULATION

| Field | Value |
| --- | --- |
| metrics.return_1y | 0.15711216 |
| metrics.return_3y | 0.2313137 |
| metrics.return_5y | 0.11273473 |
| metrics.volatility | 0.18519062 |
| metrics.beta | 1.1026703 |
| metrics.max_drawdown | -0.2881128 |
| metrics.downside_deviation | 0.12925067 |
| metrics.sharpe | 0.48623816 |
| metrics.sortino | 0.69668301 |
| metrics.var | 0.017674521 |
| metrics.cvar | 0.026451654 |
| metrics.calmar | 0.39128678 |
| metrics.skewness | 0.18330826 |
| metrics.excess_kurtosis | 5.7460228 |
| metrics.cornish_fisher_var | 0.016726864 |
| metrics.observations | 1254 |
| metrics.sma20 | 136.6905 |
| metrics.sma50 | 136.1816 |
| metrics.sma200 | 127.7061 |
| metrics.bollinger_middle | 136.6905 |
| metrics.bollinger_upper | 138.8366 |
| metrics.bollinger_lower | 134.5444 |
| metrics.rsi14 | 45.288578 |
| metrics.last_close | 135.28999 |
| metrics.price_to_sma50 | -0.0065471962 |
| metrics.price_to_sma200 | 0.059385517 |
| metrics.price_to_bollinger_upper | -0.025545207 |
| metrics.price_to_bollinger_lower | 0.0055416398 |
| metrics.expense_ratio | UNAVAILABLE |
| metrics.aum | 13416897536 |
| metrics.inception | 2018-09-18 |
| metrics.holdings_count | UNAVAILABLE |
| metrics.top10_concentration | 0.42611449 |
| metrics.client_alignment | UNAVAILABLE |
| metrics.history_years | 8.0876112 |
| metrics.sectors.realestate | 0.024600001 |
| metrics.sectors.consumer_cyclical | 0.1046 |
| metrics.sectors.basic_materials | 0.0163 |
| metrics.sectors.consumer_defensive | 0.035099998 |
| metrics.sectors.technology | 0.4438 |
| metrics.sectors.communication_services | 0.11359999 |
| metrics.sectors.financial_services | 0.11560001 |
| metrics.sectors.utilities | 0.0013 |
| metrics.sectors.industrials | 0.0392 |
| metrics.sectors.energy | 0 |
| metrics.sectors.healthcare | 0.10590001 |
| metrics.sectors_largest_weight | 0.4438 |
| metrics.sectors_coverage | 1 |
| metrics.geography | UNAVAILABLE |
| metrics.geography_largest_weight | UNAVAILABLE |
| metrics.geography_coverage | UNAVAILABLE |
| metrics.volatility_change | 0.0035694816 |
| metrics.portfolio_correlation | 0.94532303 |
| metrics.average_correlation | 0.77577463 |
| metrics.candidate_component_volatility | 0.013869697 |
| metrics.diversification_change | -0.014760891 |
| metrics.sharpe_change | 0.014720583 |
| strategy_rules.0.rule | expense_ratio_lt |
| strategy_rules.0.value | UNAVAILABLE |
| strategy_rules.0.limit | 0.0025 |
| strategy_rules.0.status | UNKNOWN |
| strategy_rules.0.reason | Metric unavailable |
| strategy_rules.1.rule | history_years_gte |
| strategy_rules.1.value | 8.0876112 |
| strategy_rules.1.limit | 5 |
| strategy_rules.1.status | PASS |
| strategy_rules.1.reason | history_years must be gte 5 |
| strategy_rules.2.rule | aum_gte |
| strategy_rules.2.value | 13416897536 |
| strategy_rules.2.limit | UNAVAILABLE |
| strategy_rules.2.status | UNDEFINED |
| strategy_rules.2.reason | Team has not specified a numerical threshold |
| strategy_rules.3.rule | client_alignment_gte |
| strategy_rules.3.value | UNAVAILABLE |
| strategy_rules.3.limit | 1 |
| strategy_rules.3.status | UNKNOWN |
| strategy_rules.3.reason | Metric unavailable |
| score.total | UNAVAILABLE |
| score.observed_score | 58.968934 |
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
| score.categories.diversification.input | 0.42611449 |
| score.categories.diversification.score | 45.647584 |
| score.categories.diversification.weighted_points | 9.1295169 |
| score.categories.diversification.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.risk.metric | volatility |
| score.categories.risk.weight | 0.2 |
| score.categories.risk.good | 0.05 |
| score.categories.risk.bad | 0.35 |
| score.categories.risk.input | 0.18519062 |
| score.categories.risk.score | 54.936461 |
| score.categories.risk.weighted_points | 10.987292 |
| score.categories.risk.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.liquidity_stability.metric | aum |
| score.categories.liquidity_stability.weight | 0.15 |
| score.categories.liquidity_stability.good | 10000000000 |
| score.categories.liquidity_stability.bad | 0 |
| score.categories.liquidity_stability.input | 13416897536 |
| score.categories.liquidity_stability.score | 100 |
| score.categories.liquidity_stability.weighted_points | 15 |
| score.categories.liquidity_stability.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.portfolio_fit.metric | volatility_change |
| score.categories.portfolio_fit.weight | 0.15 |
| score.categories.portfolio_fit.good | -0.02 |
| score.categories.portfolio_fit.bad | 0.02 |
| score.categories.portfolio_fit.input | 0.0035694816 |
| score.categories.portfolio_fit.score | 41.076296 |
| score.categories.portfolio_fit.weighted_points | 6.1614444 |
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
| portfolio_fit.after.annualized_historical_arithmetic_return | 0.071771246 |
| portfolio_fit.after.volatility | 0.10808868 |
| portfolio_fit.after.sharpe | 0.34571123 |
| portfolio_fit.after.diversification_ratio | 1.219403 |
| portfolio_fit.after.weight_hhi | 0.2312999 |
| portfolio_fit.after.max_holding_weight | 0.38 |
| portfolio_fit.after.component_volatility.VT | 0.036041761 |
| portfolio_fit.after.component_volatility.VOO | 0.022921666 |
| portfolio_fit.after.component_volatility.ACWI | 0.010823475 |
| portfolio_fit.after.component_volatility.AAXJ | 0.0073945952 |
| portfolio_fit.after.component_volatility.XLC | 0.0057102596 |
| portfolio_fit.after.component_volatility.ESGV | 0.013869697 |
| portfolio_fit.after.component_volatility.EWT | 0.0042087748 |
| portfolio_fit.after.component_volatility.GOVT | 0.0071184522 |
| portfolio_fit.after.weights.VT | 0.228 |
| portfolio_fit.after.weights.VOO | 0.1425 |
| portfolio_fit.after.weights.ACWI | 0.0684 |
| portfolio_fit.after.weights.AAXJ | 0.0456 |
| portfolio_fit.after.weights.XLC | 0.0342 |
| portfolio_fit.after.weights.ESGV | 0.0785 |
| portfolio_fit.after.weights.EWT | 0.0228 |
| portfolio_fit.after.weights.GOVT | 0.38 |
| portfolio_fit.volatility_change | 0.0035694816 |
| portfolio_fit.diversification_change | -0.014760891 |
| portfolio_fit.sharpe_change | 0.014720583 |
| portfolio_fit.candidate_correlation_with_holdings.VT | 0.96538382 |
| portfolio_fit.candidate_correlation_with_holdings.VOO | 0.9931553 |
| portfolio_fit.candidate_correlation_with_holdings.ACWI | 0.96773304 |
| portfolio_fit.candidate_correlation_with_holdings.AAXJ | 0.66485854 |
| portfolio_fit.candidate_correlation_with_holdings.XLC | 0.82895455 |
| portfolio_fit.candidate_correlation_with_holdings.ESGV | 1 |
| portfolio_fit.candidate_correlation_with_holdings.EWT | 0.69632991 |
| portfolio_fit.candidate_correlation_with_holdings.GOVT | 0.089781879 |
| portfolio_fit.average_correlation | 0.77577463 |
| portfolio_fit.weighted_average_correlation | 0.59472243 |
| portfolio_fit.portfolio_correlation | 0.94532303 |
| portfolio_fit.candidate_component_volatility | 0.013869697 |
| portfolio_fit.holdings_overlap.VT.overlap | 0.2082621 |
| portfolio_fit.holdings_overlap.VT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.VT.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.VT.second_coverage | 0.2245079 |
| portfolio_fit.holdings_overlap.VOO.overlap | 0.39106809 |
| portfolio_fit.holdings_overlap.VOO.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.VOO.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.VOO.second_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.ACWI.overlap | 0.2343494 |
| portfolio_fit.holdings_overlap.ACWI.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.ACWI.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.ACWI.second_coverage | 0.2529501 |
| portfolio_fit.holdings_overlap.AAXJ.overlap | 0 |
| portfolio_fit.holdings_overlap.AAXJ.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.AAXJ.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.AAXJ.second_coverage | 0.43641112 |
| portfolio_fit.holdings_overlap.XLC.overlap | 0.0873508 |
| portfolio_fit.holdings_overlap.XLC.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.XLC.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.XLC.second_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.EWT.overlap | 0 |
| portfolio_fit.holdings_overlap.EWT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.EWT.first_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.EWT.second_coverage | 0.4929224 |
| portfolio_fit.holdings_overlap.GOVT.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.GOVT.status | unavailable |
| portfolio_fit.after_exposures.sectors.weights.realestate | 0.01089948 |
| portfolio_fit.after_exposures.sectors.weights.consumer_cyclical | 0.04968373 |
| portfolio_fit.after_exposures.sectors.weights.basic_materials | 0.01688843 |
| portfolio_fit.after_exposures.sectors.weights.consumer_defensive | 0.02300688 |
| portfolio_fit.after_exposures.sectors.weights.technology | 0.22806602 |
| portfolio_fit.after_exposures.sectors.weights.communication_services | 0.08280727 |
| portfolio_fit.after_exposures.sectors.weights.financial_services | 0.0832031 |
| portfolio_fit.after_exposures.sectors.weights.utilities | 0.01011353 |
| portfolio_fit.after_exposures.sectors.weights.industrials | 0.049210151 |
| portfolio_fit.after_exposures.sectors.weights.energy | 0.01767228 |
| portfolio_fit.after_exposures.sectors.weights.healthcare | 0.04847421 |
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

