import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest

from src import config
from src.cli import main
from src.data_provider import (
    DemoProvider,
    YahooProvider,
    read_overrides,
    ticker_name,
    with_overrides,
)
from src.scoring import rules, score
from src.stress_testing import stress

ROOT = Path(__file__).resolve().parents[1]


def test_scoring_missing_is_not_zero_or_full_score():
    c = {
        "cost": {"metric": "expense_ratio", "weight": 0.5, "good": 0, "bad": 0.01},
        "risk": {"metric": "volatility", "weight": 0.5, "good": 0.05, "bad": 0.4},
    }
    r = score({"expense_ratio": 0}, c)
    assert r["coverage"] == 0.5 and r["observed_score"] == 100 and r["total"] is None
    assert r["categories"]["risk"]["score"] is None


def test_strict_fee_rule_and_unknown():
    r = rules(
        {"expense_ratio": 0.0025},
        {"expense_ratio_lt": 0.0025, "aum_gte": None, "history_years_gte": 5},
    )
    assert [x["status"] for x in r] == ["FAIL", "UNDEFINED", "UNKNOWN"]


def test_override_provenance(tmp_path):
    path = tmp_path / "overrides.yaml"
    path.write_text(
        'EWT: {expense_ratio: {value: 0.006, source: "verified test source", as_of: "2026-10-01"}}'
    )
    data = with_overrides(DemoProvider().get("EWT"), read_overrides(path))
    assert data.facts["expense_ratio"] == 0.006
    assert data.provenance["manual_values"]["expense_ratio"]["source"] == "verified test source"
    path.write_text("EWT: {expense_ratio: 0.006}")
    with pytest.raises(ValueError):
        read_overrides(path)


def test_csv_override(tmp_path):
    path = tmp_path / "override.csv"
    path.write_text(
        "ticker,metric,value,source,as_of\nEWT,expense_ratio,0.0059,Provider,2026-10-01\n"
    )
    assert read_overrides(path)["EWT"]["expense_ratio"]["value"] == 0.0059


def test_cached_provider_offline(tmp_path):
    key = hashlib.sha256(b"v2:VT:5").hexdigest()[:20]
    data = DemoProvider().get("VT")
    data.prices.to_csv(tmp_path / (key + ".csv"))
    (tmp_path / (key + ".json")).write_text(
        json.dumps(
            {
                "facts": data.facts,
                "warnings": [],
                "provenance": {
                    "retrieved_at": datetime.now(UTC).isoformat(),
                    "source": "test cache",
                },
            }
        )
    )
    provider = YahooProvider(tmp_path)
    got = provider.get("VT")
    assert got.provenance["cache_hit"] is True
    assert got.provenance["source"] == "test cache"
    assert provider.get("VT") is got


def test_invalid_weights_and_tickers(tmp_path):
    f = tmp_path / "portfolio.csv"
    f.write_text("ticker,weight,kind,role\nVT,0.8,etf,core\nGOVT,0.8,etf,bond\n")
    with pytest.raises(ValueError):
        config.portfolio(f)
    with pytest.raises(ValueError):
        ticker_name("../../secret")


def test_stress_worst_and_floor():
    s, _ = config.load(ROOT)
    rows = stress(s)
    assert len(rows) == 18
    assert (rows.facility >= 0).all()
    assert rows.groupby(["strategy", "scenario"]).worst_tested_year.sum().min() >= 1


@pytest.mark.parametrize(
    "command",
    [
        ["model"],
        ["monte-carlo", "--simulations", "200"],
        ["stress"],
        ["frontier"],
        ["pledge", "--value", "560000", "--simulations", "200"],
        ["stock", "AAPL", "--demo"],
        ["etf", "EWT", "--role", "satellite", "--demo"],
        ["portfolio", "--candidate", "VT", "--demo"],
        ["compare", "VT", "ACWI", "--demo"],
        ["correlations", "--demo"],
        ["screen", "config/tickers.csv", "--demo"],
        ["walk-forward", "--demo", "--rebalance", "Q", "--start-value", "5000"],
        [
            "walk-forward",
            "--demo",
            "--refit",
            "--formation-years",
            "2",
            "--test-months",
            "6",
            "--start-value",
            "5000",
        ],
    ],
)
def test_cli_reports(command, tmp_path):
    assert main(command + ["--root", str(ROOT), "--output", str(tmp_path)]) == 0
    manifests = list(tmp_path.glob("manifest_*.json"))
    assert len(manifests) == 1
    manifest = json.loads(manifests[0].read_text())
    assert manifest["configs"] and manifest["outputs"]
    for file, digest in manifest["outputs"].items():
        assert hashlib.sha256((tmp_path / file).read_bytes()).hexdigest() == digest
    if command[0] == "screen":
        df = pd.read_csv(tmp_path / "screening_results.csv")
        assert (df.status == "OK").all()
        assert df.loc[df.ticker == "EWT", "expense_ratio_lt"].iloc[0] == "FAIL"
        assert df.loc[df.kind == "etf", "total_score"].isna().all()
        assert df.loc[df.kind == "stock", "total_score"].notna().all()


def test_wins_analytics_cli_report(tmp_path):
    holdings = tmp_path / "holdings.csv"
    holdings.write_text(
        "ticker,quantity,price\n"
        "VT,300,100\n"
        "VOO,60,100\n"
        "ACWI,30,100\n"
        "AAXJ,20,100\n"
        "XLC,15,100\n"
        "ESGV,12,100\n"
        "EWT,10,100\n"
    )
    out = tmp_path / "out"
    assert (
        main(
            [
                "wins-analytics",
                "--demo",
                "--skip-factors",
                "--holdings",
                str(holdings),
                "--root",
                str(ROOT),
                "--output",
                str(out),
            ]
        )
        == 0
    )
    manifests = list(out.glob("manifest_*.json"))
    assert len(manifests) == 1
    trades = pd.read_csv(out / "wins_trades.csv")
    assert {"ticker", "current_weight", "target_weight", "drift", "action"}.issubset(trades.columns)
    notes = pd.read_csv(out / "wins_strategic_notes.csv")
    if len(notes):
        assert notes.note.str.contains("DRAFT").all()


def test_refresh_and_expired_cache_fetch_new_data(tmp_path, monkeypatch):
    import yfinance

    calls = []
    sample = DemoProvider().get("AAPL")

    class FakeTicker:
        def __init__(self, ticker):
            self.ticker = ticker

        def history(self, **kwargs):
            calls.append(kwargs)
            return sample.prices.rename(columns={"adjusted": "Adj Close", "close": "Close"})

        def get_info(self):
            return {"quoteType": "EQUITY", "currency": "USD", "marketCap": 1000}

    monkeypatch.setattr(yfinance, "Ticker", FakeTicker)
    first = YahooProvider(tmp_path).get("AAPL")
    assert len(calls) == 1
    cached = YahooProvider(tmp_path).get("AAPL")
    assert len(calls) == 1 and cached.provenance["cache_hit"]
    fresh = YahooProvider(tmp_path).get("AAPL", refresh=True)
    assert len(calls) == 2 and not fresh.provenance["cache_hit"]
    key = hashlib.sha256(b"v2:AAPL:5").hexdigest()[:20]
    path = tmp_path / (key + ".json")
    meta = json.loads(path.read_text())
    meta["provenance"]["retrieved_at"] = "2000-01-01T00:00:00+00:00"
    path.write_text(json.dumps(meta))
    YahooProvider(tmp_path).get("AAPL")
    assert len(calls) == 3
    assert first.facts["expense_ratio"] is None


def test_verified_live_overrides_are_excluded_in_demo(tmp_path):
    from argparse import Namespace
    from src.cli import Research
    from src.reporting import Reporter

    s, sc = config.load(ROOT)
    args = Namespace(root=ROOT, demo=True, overrides=None, refresh=False)
    research = Research(args, s, sc, Reporter(tmp_path, ROOT, "test", {}))
    assert research.overrides == {}
    args.demo = False
    research = Research(args, s, sc, Reporter(tmp_path, ROOT, "test", {}))
    assert research.overrides["EWT"]["expense_ratio"]["value"] == 0.0059


def test_unified_report_from_tickers(tmp_path):
    (tmp_path / "list.txt").write_text("NVDA, VT\n")
    code = main(
        ["report", "MSFT", "BAD!!", "--file", str(tmp_path / "list.txt"), "--demo"]
        + ["--root", str(ROOT), "--output", str(tmp_path / "out")]
    )
    out = tmp_path / "out"
    assert code == 1  # one invalid ticker is reported, not fatal
    text = (out / "unified_report.md").read_text()
    assert "SYNTHETIC DEMO" in text and "no buy/sell recommendation" in text
    assert "## 2. Correlation and overlap" in text
    for ticker in ("MSFT", "NVDA", "VT"):
        assert f"### {ticker}" in text
    assert "BAD!!" in text and "Invalid ticker" in text
    html = (out / "unified_report.html").read_text()
    assert "data:image/png;base64," in html and "<table>" in html
    manifest = json.loads(next(out.glob("manifest_*.json")).read_text())
    for name in ("unified_report.md", "unified_report.html"):
        digest = hashlib.sha256((out / name).read_bytes()).hexdigest()
        assert manifest["outputs"][name] == digest


def test_unified_report_full_includes_portfolio_components(tmp_path):
    code = main(
        ["report", "AAPL", "--full", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]
    )
    assert code == 0
    text = (tmp_path / "unified_report.md").read_text()
    for title in ("Stress scenarios", "Monte Carlo", "Walk-forward: rolling re-fit"):
        assert title in text


def test_unified_html_only_embeds_own_png(tmp_path):
    from src.unified import to_html

    (tmp_path / "out").mkdir()
    (tmp_path / "secret.png").write_bytes(b"outside")
    (tmp_path / "out" / "ok.png").write_bytes(b"inside")
    page = to_html("# t\n\n![a](../secret.png)\n\n![b](ok.png)\n", tmp_path / "out")
    assert "data:image/png;base64," in page and page.count("<img") == 1


def test_unified_report_includes_basket_risk(tmp_path):
    assert main(["report", "AAPL", "MSFT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]) == 0
    text = (tmp_path / "unified_report.md").read_text()
    assert "Basket risk and factor analytics" in text and "ledoit_wolf_shrinkage_delta" in text


def test_unified_pass_fail_column_and_red_row(tmp_path):
    main(["report", "AAPL", "EWT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)])
    df = pd.read_csv(tmp_path / "unified_summary.csv").set_index("ticker")
    assert list(df.columns[:3]) == ["kind", "result", "tests_passed"]
    assert df.loc["AAPL", "result"] == "PASS" and df.loc["EWT", "result"] == "FAIL"
    page = (tmp_path / "unified_report.html").read_text()
    assert "<tr class=failrow>" in page and "<td class=fail>FAIL</td>" in page


def test_unified_summary_split_by_kind_without_empty_columns(tmp_path):
    main(["report", "AAPL", "VT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)])
    stocks = pd.read_csv(tmp_path / "unified_summary_stocks.csv")
    etfs = pd.read_csv(tmp_path / "unified_summary_etfs.csv")
    assert "pe" in stocks and "expense_ratio" not in stocks
    assert "expense_ratio" in etfs and "pe" not in etfs
    assert stocks.tests_passed.dtype.kind == "i"
