# Laura's operating reserve and growth model

Generated 2026-10-20T07:28:27.217956+00:00. Rates are decimals; dollar amounts are USD.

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
| reserve_sensitivity.0.yield | 0.03 |
| reserve_sensitivity.0.required_reserve | 439,305.45 |
| reserve_sensitivity.0.saving_vs_cash | 60,694.554 |
| reserve_sensitivity.0.break_even_reserve | -0.0042359391 |
| reserve_sensitivity.0.break_even_with_cushion | 0.014882923 |
| reserve_sensitivity.1.yield | 0.04 |
| reserve_sensitivity.1.required_reserve | 421,766.58 |
| reserve_sensitivity.1.saving_vs_cash | 78,233.419 |
| reserve_sensitivity.1.break_even_reserve | -0.011371922 |
| reserve_sensitivity.1.break_even_with_cushion | 0.0083693648 |
| reserve_sensitivity.2.yield | 0.05 |
| reserve_sensitivity.2.required_reserve | 405,391.08 |
| reserve_sensitivity.2.saving_vs_cash | 94,608.916 |
| reserve_sensitivity.2.break_even_reserve | -0.018260598 |
| reserve_sensitivity.2.break_even_with_cushion | 0.0021037099 |
| future_values.0.return | 0.04 |
| future_values.0.value | 562,093.64 |
| future_values.0.draft_value | 562094 |
| future_values.0.difference_from_draft | -0.3590912 |
| future_values.1.return | 0.05 |
| future_values.1.value | 593,470.93 |
| future_values.1.draft_value | 593471 |
| future_values.1.difference_from_draft | -0.0734375 |
| future_values.2.return | 0.06 |
| future_values.2.value | 626,289.57 |
| future_values.2.draft_value | 626290 |
| future_values.2.difference_from_draft | -0.4296832 |
| future_values.3.return | 0.07 |
| future_values.3.value | 660,601.87 |
| future_values.3.draft_value | 660602 |
| future_values.3.difference_from_draft | -0.1348403 |
| draft_reserve_audit.0.yield | 0.03 |
| draft_reserve_audit.0.draft | 439305 |
| draft_reserve_audit.0.recalculated | 439,305.45 |
| draft_reserve_audit.0.difference | 0.44609396 |
| draft_reserve_audit.1.yield | 0.04 |
| draft_reserve_audit.1.draft | 421767 |
| draft_reserve_audit.1.recalculated | 421,766.58 |
| draft_reserve_audit.1.difference | -0.41947354 |
| draft_reserve_audit.2.yield | 0.05 |
| draft_reserve_audit.2.draft | 405391 |
| draft_reserve_audit.2.recalculated | 405,391.08 |
| draft_reserve_audit.2.difference | 0.083782203 |
| ladder_cost | 421,766.58 |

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
| strategies.glide.2027 | 0.6 |
| strategies.glide.2028 | 0.6 |
| strategies.glide.2029 | 0.6 |
| strategies.glide.2030 | 0.6 |
| strategies.glide.2031 | 0.4 |
| strategies.glide.2032 | 0.2 |
| strategies.constant_60_40.2027 | 0.6 |
| strategies.constant_60_40.2028 | 0.6 |
| strategies.constant_60_40.2029 | 0.6 |
| strategies.constant_60_40.2030 | 0.6 |
| strategies.constant_60_40.2031 | 0.6 |
| strategies.constant_60_40.2032 | 0.6 |
| strategies.high_equity.2027 | 0.9 |
| strategies.high_equity.2028 | 0.9 |
| strategies.high_equity.2029 | 0.9 |
| strategies.high_equity.2030 | 0.9 |
| strategies.high_equity.2031 | 0.9 |
| strategies.high_equity.2032 | 0.9 |
| cushion | 50000 |
| funding_certainty_target | 0.95 |

