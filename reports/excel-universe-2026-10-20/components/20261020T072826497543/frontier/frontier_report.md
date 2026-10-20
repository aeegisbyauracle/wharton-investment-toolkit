# Allocation trade-offs

Generated 2026-10-20T07:28:27.899064+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| source | Supplied Gao Case Study pages 2–4 |
| retrieval_date | 2026-10-10 (local supplied files) |
| case.contributions.2027 | 300000 |
| case.contributions.2028 | 150000 |
| case.valuation_year | 2033 |
| case.payment_start | 2033 |
| case.payment_count | 10 |
| case.annual_payment | 50000 |
| missing_metrics | No live market yield curve; all forward yields are assumptions |

## CALCULATION

| Field | Value |
| --- | --- |
| .0.stock_weight | 0 |
| .0.expected_return | 0.04 |
| .0.volatility | 0.06 |
| .0.sharpe | 0.083333333 |
| .0.reserve_success | 0.9793 |
| .0.reserve_cushion_success | 0.89136667 |
| .1.stock_weight | 0.1 |
| .1.expected_return | 0.044 |
| .1.volatility | 0.059309358 |
| .1.sharpe | 0.15174671 |
| .1.reserve_success | 0.9871 |
| .1.reserve_cushion_success | 0.9217 |
| .2.stock_weight | 0.2 |
| .2.expected_return | 0.048 |
| .2.volatility | 0.062788534 |
| .2.sharpe | 0.20704417 |
| .2.reserve_success | 0.98793333 |
| .2.reserve_cushion_success | 0.93123333 |
| .3.stock_weight | 0.3 |
| .3.expected_return | 0.052 |
| .3.volatility | 0.069816903 |
| .3.sharpe | 0.24349404 |
| .3.reserve_success | 0.9844 |
| .3.reserve_cushion_success | 0.9281 |
| .4.stock_weight | 0.4 |
| .4.expected_return | 0.056 |
| .4.volatility | 0.079458165 |
| .4.sharpe | 0.26429002 |
| .4.reserve_success | 0.9766 |
| .4.reserve_cushion_success | 0.9159 |
| .5.stock_weight | 0.5 |
| .5.expected_return | 0.06 |
| .5.volatility | 0.090884542 |
| .5.sharpe | 0.27507428 |
| .5.reserve_success | 0.96506667 |
| .5.reserve_cushion_success | 0.90113333 |
| .6.stock_weight | 0.6 |
| .6.expected_return | 0.064 |
| .6.volatility | 0.10350652 |
| .6.sharpe | 0.28017558 |
| .6.reserve_success | 0.95106667 |
| .6.reserve_cushion_success | 0.8854 |
| .7.stock_weight | 0.7 |
| .7.expected_return | 0.068 |
| .7.volatility | 0.11693759 |
| .7.sharpe | 0.28220181 |
| .7.reserve_success | 0.93506667 |
| .7.reserve_cushion_success | 0.86923333 |
| .8.stock_weight | 0.8 |
| .8.expected_return | 0.072 |
| .8.volatility | 0.13092899 |
| .8.sharpe | 0.28259594 |
| .8.reserve_success | 0.92003333 |
| .8.reserve_cushion_success | 0.85376667 |
| .9.stock_weight | 0.9 |
| .9.expected_return | 0.076 |
| .9.volatility | 0.14531896 |
| .9.sharpe | 0.282138 |
| .9.reserve_success | 0.90536667 |
| .9.reserve_cushion_success | 0.83743333 |
| .10.stock_weight | 1 |
| .10.expected_return | 0.08 |
| .10.volatility | 0.16 |
| .10.sharpe | 0.28125 |
| .10.reserve_success | 0.8889 |
| .10.reserve_cushion_success | 0.822 |

## ASSUMPTION

| Field | Value |
| --- | --- |
| stock_return | 0.08 |
| stock_volatility | 0.16 |
| bond_return | 0.04 |
| bond_volatility | 0.06 |
| correlation | 0.2 |
| risk_free_rate | 0.035 |
| reserve_yield | 0.04 |
| reserve_yields.0 | 0.03 |
| reserve_yields.1 | 0.04 |
| reserve_yields.2 | 0.05 |
| cushion | 50000 |
| simulations | 30000 |
| seed | 2026 |
| distribution | normal |
| funding_certainty_target | 0.95 |
| facility_thresholds.0 | 0 |
| facility_thresholds.1 | 50000 |
| facility_thresholds.2 | 100000 |
| facility_thresholds.3 | 125000 |
| facility_thresholds.4 | 150000 |
| facility_thresholds.5 | 200000 |
| inflation_rates.0 | 0.025 |
| inflation_rates.1 | 0.04 |
| pledge_rounding | 25000 |
| pledge_low_quantile | 0.05 |
| pledge_high_quantile | 0.5 |
| methodology | assumptions.md; beginning-year flows; no WInS gains; six growth periods |

## TEAM DECISION

| Field | Value |
| --- | --- |
| interpretation | Highest Sharpe is not automatically suitable. Compare reserve funding probability and flexibility; opportunity set includes dominated allocations. |

