import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.scoring_model import (
    load_model,
    maturity_alignment,
    pct_rank,
    score_etfs,
    score_stocks,
    weight_sensitivity,
    winsorize,
)

CFG = load_model(Path(__file__).resolve().parents[1])


def test_all_weight_sets_sum_to_one():
    for key in ("stock_weights", "etf_growth_weights", "etf_bond_weights"):
        assert math.isclose(sum(CFG[key].values()), 1.0)
    assert CFG["stock_weights"] == {
        "risk": 0.20, "quality": 0.25, "valuation": 0.20, "portfolio_fit": 0.25, "technical": 0.10
    }
    assert CFG["etf_growth_weights"]["client_alignment"] == 0.25


def test_load_rejects_bad_weights(tmp_path):
    (tmp_path / "config").mkdir()
    text = (Path(__file__).resolve().parents[1] / "config/scoring_model.yaml").read_text()
    (tmp_path / "config/scoring_model.yaml").write_text(text.replace("risk: 0.20, quality", "risk: 0.30, quality"))
    with pytest.raises(ValueError, match="sum to 1"):
        load_model(tmp_path)


def test_winsorize_clips_extremes_and_keeps_nan():
    s = pd.Series(list(range(100)) + [10_000, np.nan], dtype=float)
    w = winsorize(s)
    assert w.max() < 10_000 and np.isnan(w.iloc[-1])


def test_pct_rank_direction_and_nan():
    r = pct_rank(pd.Series([1.0, 2.0, 3.0, np.nan]))
    assert r.iloc[0] == 0 and r.iloc[2] == 1 and np.isnan(r.iloc[3])
    assert pct_rank(pd.Series([1.0, 2.0, 3.0]), higher_is_better=False).iloc[0] == 1


def stock_frame(n=12, sector="technology"):
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "ticker": [f"T{i}" for i in range(n)],
            "sector": sector,
            "roe": rng.uniform(0.05, 0.4, n),
            "profit_margin": rng.uniform(0.02, 0.3, n),
            "debt_to_equity": rng.uniform(0.1, 2, n),
            "fcf_yield": rng.uniform(0.0, 0.08, n),
            "forward_pe": rng.uniform(10, 40, n),
            "volatility": rng.uniform(0.15, 0.4, n),
            "vol_change": rng.uniform(-0.01, 0.02, n),
            "price_to_sma200": rng.uniform(-0.1, 0.3, n),
        }
    )


def test_ranks_are_within_sector():
    a, b = stock_frame(6, "technology"), stock_frame(6, "utilities")
    b["ticker"] = [f"U{i}" for i in range(6)]
    out = score_stocks(pd.concat([a, b]), CFG)
    # the same inputs in two sectors produce identical in-sector scores
    assert np.allclose(out.iloc[:6]["risk_score"].to_numpy(), out.iloc[6:]["risk_score"].to_numpy())
    assert out["risk_score"].between(0, 100).all()


def test_nan_is_never_zero_filled():
    df = stock_frame()
    full = score_stocks(df, CFG)
    df2 = df.copy()
    df2.loc[0, "forward_pe"] = np.nan
    df2.loc[0, "fcf_yield"] = np.nan  # whole valuation category missing for T0
    out = score_stocks(df2, CFG)
    assert np.isnan(out.loc[0, "valuation_score"])
    assert out.loc[0, "coverage"] == pytest.approx(0.80)
    cols = ["risk", "quality", "portfolio_fit", "technical"]
    w = pd.Series(CFG["stock_weights"])[cols]
    expect = (out.loc[0, [c + "_score" for c in cols]].to_numpy() * w.to_numpy()).sum() / w.sum()
    assert out.loc[0, "total_score"] == pytest.approx(expect)  # renormalised, not zero-filled
    assert full.loc[0, "coverage"] == pytest.approx(1.0)


def test_total_withheld_below_min_coverage():
    df = stock_frame()
    df.loc[0, ["volatility", "vol_change", "price_to_sma200"]] = np.nan  # keeps 0.45 weight
    out = score_stocks(df, CFG)
    assert np.isnan(out.loc[0, "total_score"]) and not np.isnan(out.loc[0, "observed_score"])


def test_negative_equity_roe_excluded_and_leverage_ranked_worst():
    df = stock_frame()
    df.loc[0, ["roe", "debt_to_equity"]] = [0.9, -3.0]  # huge spurious ROE, negative equity
    out = score_stocks(df, CFG)
    assert bool(out.loc[0, "negative_equity"])
    base = score_stocks(df.assign(roe=df["roe"].where(df.index != 0)), CFG)
    assert out.loc[0, "quality_score"] == pytest.approx(base.loc[0, "quality_score"])
    # quality = mean(profit-margin rank, worst D/E rank = 0)
    pm_rank = out.loc[0, "quality_score"] * 2
    assert pm_rank <= 100


def test_financials_ignore_debt_and_fcf():
    df = stock_frame(12, "financial_services")
    out = score_stocks(df, CFG)
    pm = pct_rank(winsorize(df["profit_margin"])) * 100
    roe = pct_rank(winsorize(df["roe"])) * 100
    assert out["financials_special_case"].all()
    assert np.allclose(out["quality_score"], (pm + roe) / 2)
    ey = pct_rank(winsorize(1 / df["forward_pe"])) * 100
    assert np.allclose(out["valuation_score"], ey)


def test_small_sector_falls_back_to_universe():
    df = pd.concat([stock_frame(10, "technology"), stock_frame(2, "energy").assign(ticker=["E0", "E1"])])
    out = score_stocks(df, CFG)
    assert out[out.sector == "energy"]["sector_rank_fallback"].all()
    assert not out[out.sector == "technology"]["sector_rank_fallback"].any()


def test_negative_forward_pe_ranks_worst_not_missing():
    df = stock_frame()
    df.loc[3, "forward_pe"] = -15.0
    out = score_stocks(df, CFG)
    assert out.loc[3, "valuation_score"] <= out["valuation_score"].min() + 1e-9


def etf_frame():
    return pd.DataFrame(
        {
            "ticker": ["A", "B", "C"],
            "expense_ratio": [0.001, 0.002, 0.0005],
            "top10_concentration": [0.2, 0.4, 0.3],
            "volatility": [0.15, 0.2, 0.17],
            "aum": [1e10, 1e9, 5e9],
            "vol_change": [0.0, 0.01, -0.01],
            "client_alignment": [5, 1, 3],
            "maturity_years": [8.0, 1.0, 30.0],
        }
    )


def test_growth_etf_scores_and_alignment_scaling():
    out = score_etfs(etf_frame(), CFG, "growth", "2026-10-17")
    assert out["client_alignment_score"].tolist() == [100, 0, 50]
    assert out.loc[0, "cost_score"] == 50  # middle of three
    assert out["total_score"].between(0, 100).all()


def test_bond_alignment_is_maturity_match_to_window():
    m = maturity_alignment(pd.Series([8.0, 15.0, 1.0, 30.0, np.nan]), CFG, "2026-10-17")
    assert m.iloc[0] == 100  # inside 2033-2042 window (~6.2y-15.2y)
    assert m.iloc[1] == 100
    assert 0 <= m.iloc[2] < 100 and m.iloc[3] == 0 and np.isnan(m.iloc[4])
    out = score_etfs(etf_frame(), CFG, "bond", "2026-10-17")
    assert out.loc[0, "client_alignment_score"] == 100
    assert not np.allclose(
        out["total_score"], score_etfs(etf_frame(), CFG, "growth", "2026-10-17")["total_score"]
    )


def sens_scores():
    rng = np.random.default_rng(1)
    cols = list(CFG["stock_weights"])
    return pd.DataFrame(rng.uniform(0, 100, (10, 5)), index=[f"S{i}" for i in range(10)], columns=cols)


def test_dirichlet_sensitivity_deterministic_and_valid():
    s = sens_scores()
    a = weight_sensitivity(s, CFG["stock_weights"], seed=7, draws=2000)
    b = weight_sensitivity(s, CFG["stock_weights"], seed=7, draws=2000)
    pd.testing.assert_frame_equal(a, b)
    assert a["top5_frequency"].between(0, 1).all()
    assert a["top5_frequency"].sum() == pytest.approx(5.0)  # exactly 5 picks per draw
    top_base = a.sort_values("base_rank").iloc[0]
    assert top_base["top5_frequency"] > 0.5
