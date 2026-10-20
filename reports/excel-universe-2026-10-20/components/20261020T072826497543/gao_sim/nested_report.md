# Nested simulation from 2031: facility contribution vs flexibility buffer

Generated 2026-10-20T07:28:28.806570+00:00. Rates are decimals; dollar amounts are USD.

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
| summary.as_of | 2026-10-17 |
| summary.outer_paths | 400 |
| summary.inner_paths | 1000 |
| summary.confidence_target | 0.95 |
| summary.share_of_states_meeting_target | 0.9975 |
| summary.floor_median | 225,000 |
| summary.floor_low | 75,000 |
| summary.floor_high | 400,000 |
| summary.contribution_range_low_median_state | 231,879.9 |
| summary.contribution_range_high_median_state | 280,403.52 |
| summary.chosen_fraction_of_surplus | 0.5 |
| summary.rule | floor moved into 2-year Treasuries at the 2031 curve; facility contribution = floor + fraction * surplus; rest = flexibility buffer |
| tradeoff.0.fraction_of_surplus | 0 |
| tradeoff.0.contribution_mean | 227,812.5 |
| tradeoff.0.contribution_p5 | 75,000 |
| tradeoff.0.contribution_p95 | 400,000 |
| tradeoff.0.buffer_mean | 66,980.316 |
| tradeoff.0.buffer_p5 | 10,842.697 |
| tradeoff.0.buffer_p95 | 117,334.16 |
| tradeoff.0.p_buffer_at_least_cushion | 0.7116575 |
| tradeoff.1.fraction_of_surplus | 0.1 |
| tradeoff.1.contribution_mean | 234,510.53 |
| tradeoff.1.contribution_p5 | 82,022.8 |
| tradeoff.1.contribution_p95 | 404,827.4 |
| tradeoff.1.buffer_mean | 60,282.285 |
| tradeoff.1.buffer_p5 | 9,758.4272 |
| tradeoff.1.buffer_p95 | 105,600.75 |
| tradeoff.1.p_buffer_at_least_cushion | 0.649045 |
| tradeoff.2.fraction_of_surplus | 0.2 |
| tradeoff.2.contribution_mean | 241,208.56 |
| tradeoff.2.contribution_p5 | 89,045.6 |
| tradeoff.2.contribution_p95 | 409,654.81 |
| tradeoff.2.buffer_mean | 53,584.253 |
| tradeoff.2.buffer_p5 | 8,674.1575 |
| tradeoff.2.buffer_p95 | 93,867.329 |
| tradeoff.2.p_buffer_at_least_cushion | 0.5629 |
| tradeoff.3.fraction_of_surplus | 0.3 |
| tradeoff.3.contribution_mean | 247,906.59 |
| tradeoff.3.contribution_p5 | 96,080.137 |
| tradeoff.3.contribution_p95 | 414,543.13 |
| tradeoff.3.buffer_mean | 46,886.221 |
| tradeoff.3.buffer_p5 | 7,589.8878 |
| tradeoff.3.buffer_p95 | 82,133.913 |
| tradeoff.3.p_buffer_at_least_cushion | 0.447835 |
| tradeoff.4.fraction_of_surplus | 0.4 |
| tradeoff.4.contribution_mean | 254,604.63 |
| tradeoff.4.contribution_p5 | 102,348.98 |
| tradeoff.4.contribution_p95 | 420,045.18 |
| tradeoff.4.buffer_mean | 40,188.19 |
| tradeoff.4.buffer_p5 | 6,505.6181 |
| tradeoff.4.buffer_p95 | 70,400.497 |
| tradeoff.4.p_buffer_at_least_cushion | 0.301915 |
| tradeoff.5.fraction_of_surplus | 0.5 |
| tradeoff.5.contribution_mean | 261,302.66 |
| tradeoff.5.contribution_p5 | 108,480.23 |
| tradeoff.5.contribution_p95 | 426,153.43 |
| tradeoff.5.buffer_mean | 33,490.158 |
| tradeoff.5.buffer_p5 | 5,421.3484 |
| tradeoff.5.buffer_p95 | 58,667.081 |
| tradeoff.5.p_buffer_at_least_cushion | 0.1403725 |
| tradeoff.6.fraction_of_surplus | 0.6 |
| tradeoff.6.contribution_mean | 268,000.69 |
| tradeoff.6.contribution_p5 | 114,715.16 |
| tradeoff.6.contribution_p95 | 432,607.33 |
| tradeoff.6.buffer_mean | 26,792.127 |
| tradeoff.6.buffer_p5 | 4,337.0787 |
| tradeoff.6.buffer_p95 | 46,933.665 |
| tradeoff.6.p_buffer_at_least_cushion | 0.030955 |
| tradeoff.7.fraction_of_surplus | 0.7 |
| tradeoff.7.contribution_mean | 274,698.72 |
| tradeoff.7.contribution_p5 | 121,081.5 |
| tradeoff.7.contribution_p95 | 439,478.38 |
| tradeoff.7.buffer_mean | 20,094.095 |
| tradeoff.7.buffer_p5 | 3,252.8091 |
| tradeoff.7.buffer_p95 | 35,200.248 |
| tradeoff.7.p_buffer_at_least_cushion | 0.00473 |
| tradeoff.8.fraction_of_surplus | 0.8 |
| tradeoff.8.contribution_mean | 281,396.75 |
| tradeoff.8.contribution_p5 | 126,188.33 |
| tradeoff.8.contribution_p95 | 446,827.99 |
| tradeoff.8.buffer_mean | 13,396.063 |
| tradeoff.8.buffer_p5 | 2,168.5394 |
| tradeoff.8.buffer_p95 | 23,466.832 |
| tradeoff.8.p_buffer_at_least_cushion | 0.0001425 |
| tradeoff.9.fraction_of_surplus | 0.9 |
| tradeoff.9.contribution_mean | 288,094.78 |
| tradeoff.9.contribution_p5 | 131,828.26 |
| tradeoff.9.contribution_p95 | 454,551.21 |
| tradeoff.9.buffer_mean | 6,698.0316 |
| tradeoff.9.buffer_p5 | 1,084.2697 |
| tradeoff.9.buffer_p95 | 11,733.416 |
| tradeoff.9.p_buffer_at_least_cushion | 0 |
| tradeoff.10.fraction_of_surplus | 1 |
| tradeoff.10.contribution_mean | 294,792.82 |
| tradeoff.10.contribution_p5 | 137,413.95 |
| tradeoff.10.contribution_p95 | 462,605.95 |
| tradeoff.10.buffer_mean | 0 |
| tradeoff.10.buffer_p5 | 0 |
| tradeoff.10.buffer_p95 | 0 |
| tradeoff.10.p_buffer_at_least_cushion | 0 |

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
| rule | floor moved into 2-year Treasuries at the 2031 curve; facility contribution = floor + fraction * surplus; rest = flexibility buffer |

## TEAM DECISION

| Field | Value |
| --- | --- |
| decision | Pending team judgment; evidence only, no automatic buy/sell decision |

