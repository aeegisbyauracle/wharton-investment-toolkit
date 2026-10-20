# Monte Carlo 2027-2033: lock early vs grow then buy reserve

Generated 2026-10-20T07:28:28.434862+00:00. Rates are decimals; dollar amounts are USD.

## FACT

| Field | Value |
| --- | --- |
| simulation_as_of | 2026-10-17 |
| curve_as_of | 2026-10-17 |
| curve_source | ASSUMPTION - illustrative placeholder, replace with verified Treasury zero curve |
| seed | 2026 |
| history_as_of | 2026-10-19 |
| history_source | Yahoo Finance via yfinance |
| history_months | 120 |

## CALCULATION

| Field | Value |
| --- | --- |
| .0.strategy | lock_early_treasury_ladder |
| .0.as_of | 2026-10-17 |
| .0.paths | 20000 |
| .0.p_all_10_funded | 1 |
| .0.p_funded_std_error | 0 |
| .0.meets_certainty_target | True |
| .0.expected_shortfall_unconditional | 0 |
| .0.expected_shortfall_given_shortfall | 0 |
| .0.cvar_5pct_surplus | 119,153.17 |
| .0.surplus_mean | 177,007.35 |
| .0.surplus_p5 | 129,059.06 |
| .0.surplus_p25 | 156,442.22 |
| .0.surplus_p50 | 176,042.43 |
| .0.surplus_p75 | 196,695.73 |
| .0.surplus_p95 | 228,153.63 |
| .0.surplus_mean_2026usd_infl_0.025 | 148,910.13 |
| .0.surplus_p50_2026usd_infl_0.025 | 148,098.37 |
| .0.expected_shortfall_2026usd_infl_0.025 | 0 |
| .0.surplus_mean_2026usd_infl_0.04 | 134,511.04 |
| .0.surplus_p50_2026usd_infl_0.04 | 133,777.78 |
| .0.expected_shortfall_2026usd_infl_0.04 | 0 |
| .1.strategy | grow_then_buy_reserve_2033 |
| .1.as_of | 2026-10-17 |
| .1.paths | 20000 |
| .1.p_all_10_funded | 0.9986 |
| .1.p_funded_std_error | 0.00026438986 |
| .1.meets_certainty_target | True |
| .1.expected_shortfall_unconditional | 27.14327 |
| .1.expected_shortfall_given_shortfall | 19,388.05 |
| .1.cvar_5pct_surplus | 75,523.242 |
| .1.surplus_mean | 278,419.91 |
| .1.surplus_p5 | 111,334.04 |
| .1.surplus_p25 | 203,199.98 |
| .1.surplus_p50 | 272,525.56 |
| .1.surplus_p75 | 346,923.64 |
| .1.surplus_p95 | 464,912.96 |
| .1.surplus_mean_2026usd_infl_0.025 | 234,224.99 |
| .1.surplus_p50_2026usd_infl_0.025 | 229,266.28 |
| .1.expected_shortfall_2026usd_infl_0.025 | 22.83469 |
| .1.surplus_mean_2026usd_infl_0.04 | 211,576.25 |
| .1.surplus_p50_2026usd_infl_0.04 | 207,097.03 |
| .1.expected_shortfall_2026usd_infl_0.04 | 20.626655 |

## ASSUMPTION

| Field | Value |
| --- | --- |
| simulation.as_of | 2026-10-17 |
| simulation.seed | 2026 |
| simulation.simulations | 20000 |
| simulation.start_year | 2027 |
| simulation.end_year | 2033 |
| simulation.history.tickers.equity | VT |
| simulation.history.tickers.bond | GOVT |
| simulation.history.tickers.yield10 | ^TNX |
| simulation.history.lookback_years | 10 |
| simulation.history.block_months | 6 |
| simulation.history.demo.as_of | 2026-10-09 |
| simulation.history.demo.months | 120 |
| simulation.history.demo.equity.mean | 0.0065 |
| simulation.history.demo.equity.vol | 0.045 |
| simulation.history.demo.bond.mean | 0.003 |
| simulation.history.demo.bond.vol | 0.015 |
| simulation.history.demo.equity_bond_corr | 0.15 |
| simulation.history.demo.dy10.vol | 0.002 |
| simulation.history.demo.bond_duration | 6 |
| simulation.curve_dynamics.slope_sigma_annual | 0.004 |
| simulation.policies.equity_weight.2027 | 0.6 |
| simulation.policies.equity_weight.2028 | 0.6 |
| simulation.policies.equity_weight.2029 | 0.6 |
| simulation.policies.equity_weight.2030 | 0.6 |
| simulation.policies.equity_weight.2031 | 0.4 |
| simulation.policies.equity_weight.2032 | 0.2 |
| simulation.policies.lock_order | earliest |
| simulation.risk.tail | 0.05 |
| simulation.risk.funding_certainty_target | 0.95 |
| simulation.nested.from_year | 2031 |
| simulation.nested.outer_paths | 400 |
| simulation.nested.inner_paths | 1000 |
| simulation.nested.seed | 20310 |
| simulation.nested.floor_instrument_years | 2 |
| simulation.nested.floor_step | 25000 |
| simulation.nested.floor_max | 400000 |
| simulation.nested.confidence | 0.95 |
| simulation.nested.facility_fractions.0 | 0 |
| simulation.nested.facility_fractions.1 | 0.1 |
| simulation.nested.facility_fractions.2 | 0.2 |
| simulation.nested.facility_fractions.3 | 0.3 |
| simulation.nested.facility_fractions.4 | 0.4 |
| simulation.nested.facility_fractions.5 | 0.5 |
| simulation.nested.facility_fractions.6 | 0.6 |
| simulation.nested.facility_fractions.7 | 0.7 |
| simulation.nested.facility_fractions.8 | 0.8 |
| simulation.nested.facility_fractions.9 | 0.9 |
| simulation.nested.facility_fractions.10 | 1 |
| simulation.nested.chosen_fraction | 0.5 |
| simulation.nested.range_quantiles.0 | 0.05 |
| simulation.nested.range_quantiles.1 | 0.95 |
| simulation.nested.cushion | 50000 |
| simulation.stress.as_of | 2026-10-17 |
| simulation.stress.baseline.equity_return | 0.07 |
| simulation.stress.baseline.bond_return | 0.035 |
| simulation.stress.scenarios.crash_2008_style_2032.year | 2032 |
| simulation.stress.scenarios.crash_2008_style_2032.equity | -0.37 |
| simulation.stress.scenarios.crash_2008_style_2032.bond | 0.05 |
| simulation.stress.scenarios.crash_2008_style_2032.level_shift | -0.015 |
| simulation.stress.scenarios.yields_2pct_2033.curve_flat_2033 | 0.02 |
| simulation.stress.scenarios.drawdown_2022_style_2032.year | 2032 |
| simulation.stress.scenarios.drawdown_2022_style_2032.equity | -0.18 |
| simulation.stress.scenarios.drawdown_2022_style_2032.bond | -0.13 |
| simulation.stress.scenarios.drawdown_2022_style_2032.level_shift | 0.025 |
| liabilities.as_of | 2026-10-17 |
| liabilities.base_year | 2026 |
| liabilities.inflation_rates.0 | 0.025 |
| liabilities.inflation_rates.1 | 0.04 |
| liabilities.contributions.2027 | 300000 |
| liabilities.contributions.2028 | 150000 |
| liabilities.liabilities.first_year | 2033 |
| liabilities.liabilities.count | 10 |
| liabilities.liabilities.annual_payment | 50000 |
| liabilities.curve.as_of | 2026-10-17 |
| liabilities.curve.source | ASSUMPTION - illustrative placeholder, replace with verified Treasury zero curve |
| liabilities.curve.reference_year | 2027 |
| liabilities.curve.maturities.0 | 0.5 |
| liabilities.curve.maturities.1 | 1 |
| liabilities.curve.maturities.2 | 2 |
| liabilities.curve.maturities.3 | 3 |
| liabilities.curve.maturities.4 | 5 |
| liabilities.curve.maturities.5 | 7 |
| liabilities.curve.maturities.6 | 10 |
| liabilities.curve.maturities.7 | 20 |
| liabilities.curve.maturities.8 | 30 |
| liabilities.curve.rates.0 | 0.037 |
| liabilities.curve.rates.1 | 0.0375 |
| liabilities.curve.rates.2 | 0.038 |
| liabilities.curve.rates.3 | 0.039 |
| liabilities.curve.rates.4 | 0.04 |
| liabilities.curve.rates.5 | 0.0415 |
| liabilities.curve.rates.6 | 0.043 |
| liabilities.curve.rates.7 | 0.047 |
| liabilities.curve.rates.8 | 0.046 |
| liabilities.curve.floor | 0 |
| method | Joint circular block bootstrap of monthly returns; stochastic 2033 curve = forward curve + bootstrapped 10y yield level + random-walk slope; surplus = free assets after reserve; shortfall = negative surplus; lock strategy's reserve cost is the unlocked remainder |

## TEAM DECISION

| Field | Value |
| --- | --- |
| decision | Pending team judgment; evidence only, no automatic buy/sell decision |

