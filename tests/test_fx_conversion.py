import hashlib
import json

import pandas as pd
import yfinance

from src.data_provider import YahooProvider


def fake_yahoo(monkeypatch, info, local, fx, pair, calls=None):
    class FakeTicker:
        def __init__(self, ticker):
            self.ticker = ticker

        def history(self, **kwargs):
            if calls is not None:
                calls.append(self.ticker)
            return fx if self.ticker == pair else local

        def get_info(self):
            return info

    monkeypatch.setattr(yfinance, "Ticker", FakeTicker)


def test_non_usd_prices_are_converted_to_usd(tmp_path, monkeypatch):
    dates = pd.bdate_range("2021-01-04", periods=5)
    local = pd.DataFrame({"Adj Close": [100.0] * 5, "Close": [100.0] * 5}, index=dates)
    fx = pd.DataFrame({"Close": [0.010, 0.011, 0.012, 0.012, 0.013]}, index=dates)
    info = {
        "quoteType": "EQUITY",
        "currency": "JPY",
        "financialCurrency": "JPY",
        "marketCap": 1_000_000,
        "freeCashflow": 500,
    }
    fake_yahoo(monkeypatch, info, local, fx, "JPYUSD=X")
    data = YahooProvider(tmp_path).get("7203.T")
    assert [round(x, 6) for x in data.prices["adjusted"]] == [1.0, 1.1, 1.2, 1.2, 1.3]
    assert data.facts["currency"] == "USD" and data.facts["native_currency"] == "JPY"
    assert round(data.facts["market_cap"], 6) == 13_000.0
    assert round(data.facts["free_cash_flow"], 6) == 6.5
    assert data.provenance["fx"]["pair"] == "JPYUSD=X"
    assert any("JPY->USD" in w for w in data.warnings)
    cached = YahooProvider(tmp_path).get("7203.T")
    assert cached.provenance["cache_hit"]
    assert round(cached.prices["adjusted"].iloc[-1], 6) == 1.3


def test_fx_holiday_gaps_are_forward_filled(tmp_path, monkeypatch):
    dates = pd.bdate_range("2021-01-04", periods=4)
    local = pd.DataFrame({"Adj Close": [100.0] * 4, "Close": [100.0] * 4}, index=dates)
    fx = pd.DataFrame({"Close": [0.01, 0.02]}, index=[dates[0], dates[2]])
    fake_yahoo(monkeypatch, {"quoteType": "EQUITY", "currency": "JPY"}, local, fx, "JPYUSD=X")
    prices = YahooProvider(tmp_path).get("7203.T").prices
    assert [round(x, 6) for x in prices["adjusted"]] == [1.0, 1.0, 2.0, 2.0]


def test_pence_quotes_scale_to_pounds(tmp_path, monkeypatch):
    dates = pd.bdate_range("2021-01-04", periods=3)
    local = pd.DataFrame({"Adj Close": [1000.0] * 3, "Close": [1000.0] * 3}, index=dates)
    fx = pd.DataFrame({"Close": [1.25] * 3}, index=dates)
    fake_yahoo(monkeypatch, {"quoteType": "EQUITY", "currency": "GBp"}, local, fx, "GBPUSD=X")
    assert YahooProvider(tmp_path).get("SHEL.L").prices["adjusted"].iloc[0] == 12.5


def test_usd_ticker_makes_no_fx_call(tmp_path, monkeypatch):
    dates = pd.bdate_range("2021-01-04", periods=3)
    local = pd.DataFrame({"Adj Close": [10.0] * 3, "Close": [10.0] * 3}, index=dates)
    calls = []
    fake_yahoo(monkeypatch, {"quoteType": "EQUITY", "currency": "USD"}, local, None, "", calls)
    data = YahooProvider(tmp_path).get("AAPL")
    assert calls == ["AAPL"] and "fx" not in data.provenance


def test_stale_unconverted_non_usd_cache_is_refetched(tmp_path, monkeypatch):
    key = hashlib.sha256(b"v2:7203.T:5").hexdigest()[:20]
    pd.DataFrame(
        {"adjusted": [100.0], "close": [100.0]}, index=pd.DatetimeIndex(["2021-01-04"])
    ).to_csv(tmp_path / (key + ".csv"))
    (tmp_path / (key + ".json")).write_text(
        json.dumps(
            {
                "facts": {"currency": "JPY"},
                "provenance": {"retrieved_at": pd.Timestamp.now(tz="UTC").isoformat()},
                "warnings": [],
            }
        )
    )
    dates = pd.bdate_range("2021-01-04", periods=3)
    local = pd.DataFrame({"Adj Close": [100.0] * 3, "Close": [100.0] * 3}, index=dates)
    fx = pd.DataFrame({"Close": [0.01] * 3}, index=dates)
    calls = []
    fake_yahoo(monkeypatch, {"quoteType": "EQUITY", "currency": "JPY"}, local, fx, "JPYUSD=X", calls)
    data = YahooProvider(tmp_path).get("7203.T")
    assert calls and data.facts["currency"] == "USD"
