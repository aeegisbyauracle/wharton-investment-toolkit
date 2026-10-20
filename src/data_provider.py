import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd
import yaml


def ticker_name(ticker):
    ticker = ticker.upper().strip()
    if not re.fullmatch(r"[A-Z0-9^][A-Z0-9.^=-]{0,19}", ticker):
        raise ValueError("Invalid ticker")
    return ticker


@dataclass
class SecurityData:
    ticker: str
    prices: pd.DataFrame
    facts: dict
    provenance: dict
    warnings: list = field(default_factory=list)


class DataProvider(Protocol):
    def get(self, ticker: str, refresh: bool = False) -> SecurityData: ...


class YahooProvider:
    def __init__(self, cache, cache_hours=24, years=5):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.hours = cache_hours
        self.years = years
        self.memory = {}

    def get(self, ticker, refresh=False):
        ticker = ticker_name(ticker)
        if ticker in self.memory:
            return self.memory[ticker]
        key = hashlib.sha256(f"v2:{ticker}:{self.years}".encode()).hexdigest()[:20]
        meta_path = self.cache / (key + ".json")
        prices_path = self.cache / (key + ".csv")
        now = datetime.now(UTC)
        if not refresh and meta_path.exists() and prices_path.exists():
            meta = json.loads(meta_path.read_text())
            age = (
                now - datetime.fromisoformat(meta["provenance"]["retrieved_at"])
            ).total_seconds() / 3600
            if age <= self.hours:
                prices = pd.read_csv(prices_path, index_col=0, parse_dates=True)
                data = SecurityData(
                    ticker,
                    prices,
                    meta["facts"],
                    {**meta["provenance"], "cache_hit": True},
                    meta["warnings"],
                )
                self.memory[ticker] = data
                return data
        import yfinance as yf

        obj = yf.Ticker(ticker)
        warnings = []
        # Retrieve enough data for an actual 5-year anniversary, avoiding the period boundary.
        start = (
            (
                pd.Timestamp.now().normalize()
                - pd.DateOffset(years=self.years)
                - pd.Timedelta(days=10)
            )
            .date()
            .isoformat()
        )
        hist = obj.history(
            start=start, auto_adjust=False, actions=False, raise_errors=True, timeout=20
        )
        if hist.empty or "Adj Close" not in hist or "Close" not in hist:
            raise ValueError(f"{ticker}: adjusted/raw price history unavailable")
        prices = (
            hist[["Adj Close", "Close"]]
            .rename(columns={"Adj Close": "adjusted", "Close": "close"})
            .copy()
        )
        prices.index = pd.DatetimeIndex(prices.index).tz_localize(None).normalize()
        prices = prices[~prices.index.duplicated()].sort_index()
        if (prices.dropna() <= 0).any().any():
            raise ValueError("Nonpositive provider price")
        try:
            info = obj.get_info() or {}
        except Exception as exc:
            info = {}
            warnings.append("Fundamentals unavailable: " + str(exc))
        fields = {
            "market_cap": "marketCap",
            "pe": "trailingPE",
            "forward_pe": "forwardPE",
            "price_book": "priceToBook",
            "revenue_growth": "revenueGrowth",
            "eps_growth": "earningsGrowth",
            "profit_margin": "profitMargins",
            "return_on_equity": "returnOnEquity",
            "free_cash_flow": "freeCashflow",
            "aum": "totalAssets",
            "inception": "fundInceptionDate",
            "sector": "sector",
            "country": "country",
            "currency": "currency",
            "quote_type": "quoteType",
            "name": "longName",
        }
        facts = {k: info.get(v) for k, v in fields.items()}
        sector_map = {
            "Technology": "technology",
            "Financial Services": "financial_services",
            "Consumer Cyclical": "consumer_cyclical",
            "Consumer Defensive": "consumer_defensive",
            "Communication Services": "communication_services",
            "Healthcare": "healthcare",
            "Industrials": "industrials",
            "Basic Materials": "basic_materials",
            "Energy": "energy",
            "Utilities": "utilities",
            "Real Estate": "realestate",
        }
        if info.get("quoteType") == "EQUITY" and facts.get("sector") in sector_map:
            facts["sectors"] = {sector_map[facts["sector"]]: 1.0}
        facts["debt_equity"] = (
            info["debtToEquity"] / 100
            if isinstance(info.get("debtToEquity"), (float, int))
            else None
        )
        # Yahoo annualReportExpenseRatio and netExpenseRatio use percentage points.
        # Ambiguous provider units are never guessed; fees are verified manual inputs.
        facts["provider_expense_ratio_raw"] = info.get(
            "annualReportExpenseRatio", info.get("netExpenseRatio")
        )
        facts["expense_ratio"] = None
        warnings.append(
            "Expense ratio requires a verified decimal override; raw Yahoo field is not assumed to have reliable units."
        )
        if facts["inception"]:
            facts["inception"] = (
                pd.to_datetime(facts["inception"], unit="s", utc=True).date().isoformat()
            )
        if info.get("quoteType") == "ETF":
            try:
                fund = obj.funds_data
                top = fund.top_holdings
                if top is not None and not top.empty:
                    holdings = {
                        str(k): float(v) for k, v in top["Holding Percent"].items() if pd.notna(v)
                    }
                    facts["holdings"] = holdings
                    facts["holdings_complete"] = False
                    facts["top10_concentration"] = (
                        sum(holdings.values()) if len(holdings) == 10 else None
                    )
                facts["sectors"] = {k: float(v) for k, v in (fund.sector_weightings or {}).items()}
            except Exception as exc:
                warnings.append("ETF holdings/sector data unavailable: " + str(exc))
        provenance = {
            "source": "Yahoo Finance via yfinance",
            "retrieved_at": now.isoformat(),
            "cache_hit": False,
            "first_price_date": str(prices.index.min().date()),
            "last_price_date": str(prices.index.max().date()),
            "price_basis": "adjusted total-return proxy; Close for technicals",
            "fundamental_as_of": "Provider-specific; retrieval time is not fiscal period",
            "synthetic": False,
        }
        facts = json.loads(json.dumps(facts, default=str))
        meta = {"facts": facts, "provenance": provenance, "warnings": warnings}
        # Cache only successful data; never silently fall back to expired prices.
        prices.to_csv(prices_path)
        meta_path.write_text(json.dumps(meta, indent=2, allow_nan=False))
        data = SecurityData(ticker, prices, facts, provenance, warnings)
        self.memory[ticker] = data
        return data


class DemoProvider:
    """Synthetic shared factors; deliberately incomplete metrics, fixed dates and seed."""

    def get(self, ticker, refresh=False):
        ticker = ticker_name(ticker)
        seed = int(hashlib.sha256(ticker.encode()).hexdigest()[:8], 16)
        dates = pd.bdate_range("2020-01-02", "2026-10-09")
        market = np.random.default_rng(10).normal(0.00025, 0.009, len(dates))
        rng = np.random.default_rng(seed)
        r = (
            0.2 * market + rng.normal(0.00008, 0.003, len(dates))
            if ticker == "GOVT"
            else market + rng.normal(0, 0.003, len(dates))
        )
        p = 100 * np.cumprod(1 + r)
        facts = {
            "currency": "USD",
            "expense_ratio": 0.006 if ticker in ("EWT", "AAXJ", "ACWI") else 0.001,
            "aum": 5e9,
            "inception": "2010-01-01",
            "top10_concentration": 0.3,
            "holdings": {"EXAMPLE_A": 0.2, "EXAMPLE_B": 0.1},
            "holdings_complete": False,
            "sectors": {"Example sector": 0.3},
            "geography": {"Example region": 0.7},
            "market_cap": 1e11,
            "pe": 22,
            "forward_pe": 20,
            "price_book": 4,
            "revenue_growth": 0.06,
            "eps_growth": 0.07,
            "profit_margin": 0.15,
            "return_on_equity": 0.17,
            "debt_equity": 0.5,
            "free_cash_flow": 5e9,
        }
        return SecurityData(
            ticker,
            pd.DataFrame({"adjusted": p, "close": p}, index=dates),
            facts,
            {
                "source": "SYNTHETIC demonstration, not market data",
                "retrieved_at": "2026-10-10T00:00:00+00:00",
                "synthetic": True,
                "last_price_date": "2026-10-09",
            },
            [
                "Every demo price, fee and fundamental is invented test data; do not cite as investment evidence."
            ],
        )


def read_overrides(path):
    path = Path(path)
    if not path.exists():
        return {}
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, keep_default_na=False)
        result = {}
        for row in df.to_dict("records"):
            try:
                value = json.loads(str(row["value"]))
            except json.JSONDecodeError:
                value = row["value"]
            result.setdefault(ticker_name(row["ticker"]), {})[row["metric"]] = {
                "value": value,
                "source": row["source"],
                "as_of": row["as_of"],
            }
    else:
        result = yaml.safe_load(path.read_text()) or {}
    for ticker, fields in result.items():
        ticker_name(ticker)
        for key, item in fields.items():
            if (
                not isinstance(item, dict)
                or not all(k in item for k in ("value", "source", "as_of"))
                or not item["source"]
            ):
                raise ValueError(f"{ticker}.{key}: override requires value, source, as_of")
            pd.Timestamp(item["as_of"])
            if key in ("expense_ratio", "top10_concentration") and not 0 <= item["value"] <= 1:
                raise ValueError(f"{key} must be a decimal fraction")
            if key in ("holdings", "sectors", "geography"):
                vals = list(item["value"].values())
                if any(not 0 <= v <= 1 for v in vals) or sum(vals) > 1.001:
                    raise ValueError("Invalid exposure weights")
    return result


def with_overrides(data, overrides):
    fields = overrides.get(data.ticker, {})
    return SecurityData(
        data.ticker,
        data.prices,
        {**data.facts, **{k: v["value"] for k, v in fields.items()}},
        {**data.provenance, "manual_values": fields},
        [
            w
            for w in data.warnings
            if not ("Expense ratio requires" in w and "expense_ratio" in fields)
        ]
        + (
            [
                "Manual/provider-reference overrides are dated observations and do not refresh with --refresh."
            ]
            if fields
            else []
        ),
    )
