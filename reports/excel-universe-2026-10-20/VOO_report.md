# VOO research

Generated 2026-10-20T07:28:25.605872+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| ticker | VOO |
| kind | etf |
| provenance.source | Yahoo Finance via yfinance |
| provenance.retrieved_at | 2026-10-20T06:45:49.462003+00:00 |
| provenance.cache_hit | True |
| provenance.first_price_date | 2021-10-11 |
| provenance.last_price_date | 2026-10-19 |
| provenance.price_basis | adjusted total-return proxy; Close for technicals |
| provenance.fundamental_as_of | Provider-specific; retrieval time is not fiscal period |
| provenance.synthetic | False |
| provider_fields.market_cap | UNAVAILABLE |
| provider_fields.pe | 24.33639 |
| provider_fields.forward_pe | UNAVAILABLE |
| provider_fields.price_book | 1.8027191 |
| provider_fields.revenue_growth | UNAVAILABLE |
| provider_fields.eps_growth | UNAVAILABLE |
| provider_fields.profit_margin | UNAVAILABLE |
| provider_fields.return_on_equity | UNAVAILABLE |
| provider_fields.free_cash_flow | UNAVAILABLE |
| provider_fields.aum | 1729312194560 |
| provider_fields.inception | 2010-09-07 |
| provider_fields.sector | UNAVAILABLE |
| provider_fields.country | UNAVAILABLE |
| provider_fields.currency | USD |
| provider_fields.quote_type | ETF |
| provider_fields.name | Vanguard S&P 500 ETF |
| provider_fields.debt_equity | UNAVAILABLE |
| provider_fields.provider_expense_ratio_raw | 0.03 |
| provider_fields.expense_ratio | UNAVAILABLE |
| provider_fields.holdings.NVDA | 0.0839263 |
| provider_fields.holdings.AAPL | 0.073804595 |
| provider_fields.holdings.MSFT | 0.0578348 |
| provider_fields.holdings.AMZN | 0.0371372 |
| provider_fields.holdings.GOOGL | 0.0307199 |
| provider_fields.holdings.AVGO | 0.025373198 |
| provider_fields.holdings.GOOG | 0.0245368 |
| provider_fields.holdings.META | 0.024284301 |
| provider_fields.holdings.MU | 0.0182666 |
| provider_fields.holdings.TSLA | 0.0151844 |
| provider_fields.holdings_complete | False |
| provider_fields.top10_concentration | 0.39106809 |
| provider_fields.sectors.realestate | 0.017 |
| provider_fields.sectors.consumer_cyclical | 0.0875 |
| provider_fields.sectors.basic_materials | 0.0156 |
| provider_fields.sectors.consumer_defensive | 0.0433 |
| provider_fields.sectors.technology | 0.4048 |
| provider_fields.sectors.communication_services | 0.0995 |
| provider_fields.sectors.financial_services | 0.1114 |
| provider_fields.sectors.utilities | 0.0188 |
| provider_fields.sectors.industrials | 0.075500004 |
| provider_fields.sectors.energy | 0.034 |
| provider_fields.sectors.healthcare | 0.0926 |

## CALCULATION

| Field | Value |
| --- | --- |
| metrics.return_1y | 0.16607512 |
| metrics.return_3y | 0.23145669 |
| metrics.return_5y | 0.12774073 |
| metrics.volatility | 0.16897905 |
| metrics.beta | 1.010231 |
| metrics.max_drawdown | -0.24520728 |
| metrics.downside_deviation | 0.11788693 |
| metrics.sharpe | 0.59564202 |
| metrics.sortino | 0.8537929 |
| metrics.var | 0.016325232 |
| metrics.cvar | 0.024385714 |
| metrics.calmar | 0.52094998 |
| metrics.skewness | 0.13993611 |
| metrics.excess_kurtosis | 6.5997173 |
| metrics.cornish_fisher_var | 0.015127936 |
| metrics.observations | 1254 |
| metrics.sma20 | 708.9055 |
| metrics.sma50 | 706.5008 |
| metrics.sma200 | 667.07315 |
| metrics.bollinger_middle | 708.9055 |
| metrics.bollinger_upper | 718.90947 |
| metrics.bollinger_lower | 698.90153 |
| metrics.rsi14 | 47.013337 |
| metrics.last_close | 704.59998 |
| metrics.price_to_sma50 | -0.0026904819 |
| metrics.price_to_sma200 | 0.056255936 |
| metrics.price_to_bollinger_upper | -0.019904445 |
| metrics.price_to_bollinger_lower | 0.0081534326 |
| metrics.expense_ratio | UNAVAILABLE |
| metrics.aum | 1729312194560 |
| metrics.inception | 2010-09-07 |
| metrics.holdings_count | UNAVAILABLE |
| metrics.top10_concentration | 0.39106809 |
| metrics.client_alignment | UNAVAILABLE |
| metrics.history_years | 16.117728 |
| metrics.sectors.realestate | 0.017 |
| metrics.sectors.consumer_cyclical | 0.0875 |
| metrics.sectors.basic_materials | 0.0156 |
| metrics.sectors.consumer_defensive | 0.0433 |
| metrics.sectors.technology | 0.4048 |
| metrics.sectors.communication_services | 0.0995 |
| metrics.sectors.financial_services | 0.1114 |
| metrics.sectors.utilities | 0.0188 |
| metrics.sectors.industrials | 0.075500004 |
| metrics.sectors.energy | 0.034 |
| metrics.sectors.healthcare | 0.0926 |
| metrics.sectors_largest_weight | 0.4048 |
| metrics.sectors_coverage | 1 |
| metrics.geography | UNAVAILABLE |
| metrics.geography_largest_weight | UNAVAILABLE |
| metrics.geography_coverage | UNAVAILABLE |
| metrics.volatility_change | 0.0027831024 |
| metrics.portfolio_correlation | 0.94362064 |
| metrics.average_correlation | 0.77203093 |
| metrics.candidate_component_volatility | 0.030964771 |
| metrics.diversification_change | -0.013378488 |
| metrics.sharpe_change | 0.022195484 |
| strategy_rules.0.rule | expense_ratio_lt |
| strategy_rules.0.value | UNAVAILABLE |
| strategy_rules.0.limit | 0.0025 |
| strategy_rules.0.status | UNKNOWN |
| strategy_rules.0.reason | Metric unavailable |
| strategy_rules.1.rule | history_years_gte |
| strategy_rules.1.value | 16.117728 |
| strategy_rules.1.limit | 5 |
| strategy_rules.1.status | PASS |
| strategy_rules.1.reason | history_years must be gte 5 |
| strategy_rules.2.rule | top10_concentration_lt |
| strategy_rules.2.value | 0.39106809 |
| strategy_rules.2.limit | 0.4 |
| strategy_rules.2.status | PASS |
| strategy_rules.2.reason | top10_concentration must be lt 0.4 |
| strategy_rules.3.rule | aum_gte |
| strategy_rules.3.value | 1729312194560 |
| strategy_rules.3.limit | UNAVAILABLE |
| strategy_rules.3.status | UNDEFINED |
| strategy_rules.3.reason | Team has not specified a numerical threshold |
| score.total | UNAVAILABLE |
| score.observed_score | 62.603043 |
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
| score.categories.diversification.input | 0.39106809 |
| score.categories.diversification.score | 51.488651 |
| score.categories.diversification.weighted_points | 10.29773 |
| score.categories.diversification.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.risk.metric | volatility |
| score.categories.risk.weight | 0.2 |
| score.categories.risk.good | 0.05 |
| score.categories.risk.bad | 0.35 |
| score.categories.risk.input | 0.16897905 |
| score.categories.risk.score | 60.340315 |
| score.categories.risk.weighted_points | 12.068063 |
| score.categories.risk.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.liquidity_stability.metric | aum |
| score.categories.liquidity_stability.weight | 0.15 |
| score.categories.liquidity_stability.good | 10000000000 |
| score.categories.liquidity_stability.bad | 0 |
| score.categories.liquidity_stability.input | 1729312194560 |
| score.categories.liquidity_stability.score | 100 |
| score.categories.liquidity_stability.weighted_points | 15 |
| score.categories.liquidity_stability.formula | clip(100*(input-bad)/(good-bad),0,100) |
| score.categories.portfolio_fit.metric | volatility_change |
| score.categories.portfolio_fit.weight | 0.15 |
| score.categories.portfolio_fit.good | -0.02 |
| score.categories.portfolio_fit.bad | 0.02 |
| score.categories.portfolio_fit.input | 0.0027831024 |
| score.categories.portfolio_fit.score | 43.042244 |
| score.categories.portfolio_fit.weighted_points | 6.4563366 |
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
| portfolio_fit.after.annualized_historical_arithmetic_return | 0.07230146 |
| portfolio_fit.after.volatility | 0.1073023 |
| portfolio_fit.after.sharpe | 0.35318613 |
| portfolio_fit.after.diversification_ratio | 1.2207854 |
| portfolio_fit.after.weight_hhi | 0.2426999 |
| portfolio_fit.after.max_holding_weight | 0.38 |
| portfolio_fit.after.component_volatility.VT | 0.036047732 |
| portfolio_fit.after.component_volatility.VOO | 0.030964771 |
| portfolio_fit.after.component_volatility.ACWI | 0.01082559 |
| portfolio_fit.after.component_volatility.AAXJ | 0.0073940025 |
| portfolio_fit.after.component_volatility.XLC | 0.005700747 |
| portfolio_fit.after.component_volatility.ESGV | 0.0050296836 |
| portfolio_fit.after.component_volatility.EWT | 0.0042082191 |
| portfolio_fit.after.component_volatility.GOVT | 0.0071315577 |
| portfolio_fit.after.weights.VT | 0.228 |
| portfolio_fit.after.weights.VOO | 0.1925 |
| portfolio_fit.after.weights.ACWI | 0.0684 |
| portfolio_fit.after.weights.AAXJ | 0.0456 |
| portfolio_fit.after.weights.XLC | 0.0342 |
| portfolio_fit.after.weights.ESGV | 0.0285 |
| portfolio_fit.after.weights.EWT | 0.0228 |
| portfolio_fit.after.weights.GOVT | 0.38 |
| portfolio_fit.volatility_change | 0.0027831024 |
| portfolio_fit.diversification_change | -0.013378488 |
| portfolio_fit.sharpe_change | 0.022195484 |
| portfolio_fit.candidate_correlation_with_holdings.VT | 0.96930646 |
| portfolio_fit.candidate_correlation_with_holdings.VOO | 1 |
| portfolio_fit.candidate_correlation_with_holdings.ACWI | 0.97222404 |
| portfolio_fit.candidate_correlation_with_holdings.AAXJ | 0.6562848 |
| portfolio_fit.candidate_correlation_with_holdings.XLC | 0.81788894 |
| portfolio_fit.candidate_correlation_with_holdings.ESGV | 0.9931553 |
| portfolio_fit.candidate_correlation_with_holdings.EWT | 0.69075431 |
| portfolio_fit.candidate_correlation_with_holdings.GOVT | 0.076633561 |
| portfolio_fit.average_correlation | 0.77203093 |
| portfolio_fit.weighted_average_correlation | 0.59060554 |
| portfolio_fit.portfolio_correlation | 0.94362064 |
| portfolio_fit.candidate_component_volatility | 0.030964771 |
| portfolio_fit.holdings_overlap.VT.overlap | 0.2082621 |
| portfolio_fit.holdings_overlap.VT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.VT.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.VT.second_coverage | 0.2245079 |
| portfolio_fit.holdings_overlap.ACWI.overlap | 0.2343494 |
| portfolio_fit.holdings_overlap.ACWI.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.ACWI.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.ACWI.second_coverage | 0.2529501 |
| portfolio_fit.holdings_overlap.AAXJ.overlap | 0 |
| portfolio_fit.holdings_overlap.AAXJ.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.AAXJ.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.AAXJ.second_coverage | 0.43641112 |
| portfolio_fit.holdings_overlap.XLC.overlap | 0.079541001 |
| portfolio_fit.holdings_overlap.XLC.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.XLC.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.XLC.second_coverage | 0.7368756 |
| portfolio_fit.holdings_overlap.ESGV.overlap | 0.39106809 |
| portfolio_fit.holdings_overlap.ESGV.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.ESGV.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.ESGV.second_coverage | 0.42611449 |
| portfolio_fit.holdings_overlap.EWT.overlap | 0 |
| portfolio_fit.holdings_overlap.EWT.status | partial holdings overlap LOWER BOUND |
| portfolio_fit.holdings_overlap.EWT.first_coverage | 0.39106809 |
| portfolio_fit.holdings_overlap.EWT.second_coverage | 0.4929224 |
| portfolio_fit.holdings_overlap.GOVT.overlap | UNAVAILABLE |
| portfolio_fit.holdings_overlap.GOVT.status | unavailable |
| portfolio_fit.after_exposures.sectors.weights.realestate | 0.01051948 |
| portfolio_fit.after_exposures.sectors.weights.consumer_cyclical | 0.04882873 |
| portfolio_fit.after_exposures.sectors.weights.basic_materials | 0.01685343 |
| portfolio_fit.after_exposures.sectors.weights.consumer_defensive | 0.02341688 |
| portfolio_fit.after_exposures.sectors.weights.technology | 0.22611602 |
| portfolio_fit.after_exposures.sectors.weights.communication_services | 0.082102271 |
| portfolio_fit.after_exposures.sectors.weights.financial_services | 0.0829931 |
| portfolio_fit.after_exposures.sectors.weights.utilities | 0.01098853 |
| portfolio_fit.after_exposures.sectors.weights.industrials | 0.051025151 |
| portfolio_fit.after_exposures.sectors.weights.energy | 0.01937228 |
| portfolio_fit.after_exposures.sectors.weights.healthcare | 0.04780921 |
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
| role | core |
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

