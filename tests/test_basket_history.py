from argparse import Namespace
from pathlib import Path

import pandas as pd

from src import cli
from src.data_provider import DemoProvider, SecurityData
from src.reporting import Reporter

ROOT = Path(__file__).resolve().parents[1]


class FakeResearch:
    args = Namespace(root=ROOT, demo=True)

    def get(self, ticker):
        data = DemoProvider().get(ticker)
        if ticker == "NEWETF":
            return SecurityData(ticker, data.prices.iloc[-100:], data.facts, data.provenance)
        return data


def test_basket_excludes_short_history_tickers_and_names_them(tmp_path):
    report = Reporter(tmp_path, ROOT, "test", {})
    _title, _body, warnings = cli.basket_analytics(
        FakeResearch(), report, ["AAPL", "MSFT", "NEWETF"], True
    )
    assert any("Excluded" in w and "NEWETF (100d)" in w for w in warnings)
    assert not any("Risk contribution unavailable" in w for w in warnings)
    contributions = pd.read_csv(tmp_path / "unified_basket_risk_contributions.csv")
    assert set(contributions.ticker) == {"AAPL", "MSFT"}


def test_basket_keeps_everything_when_exclusion_would_leave_under_two(tmp_path):
    report = Reporter(tmp_path, ROOT, "test", {})
    _title, _body, warnings = cli.basket_analytics(FakeResearch(), report, ["AAPL", "NEWETF"], True)
    assert not any("Excluded" in w for w in warnings)
