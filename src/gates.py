"""ETF hard gates and the WInS order checker. Evidence only: nothing here recommends a trade."""

import json
import math
from pathlib import Path

import yaml


def load_gates(root):
    cfg = yaml.safe_load((Path(root) / "config/gates.yaml").read_text())
    if not cfg.get("as_of"):
        raise ValueError("gates.yaml requires an as_of date")
    return cfg


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _compare(value, op, limit):
    return {"lt": value < limit, "lte": value <= limit, "gte": value >= limit}[op]


def etf_gates(facts, cfg):
    """facts: ticker, asset_class (equity|bond|...), subtype, expense_ratio, aum,
    history_years, top10_concentration, as_of. Missing metrics give UNKNOWN, never PASS."""
    results = []
    for gate, rule in cfg["etf_gates"].items():
        value = facts.get(gate)
        limit, op = rule["limit"], rule["op"]
        classes = rule.get("applies_to_asset_classes")
        if classes and facts.get("asset_class") not in classes:
            status, why = "NOT_APPLICABLE", f"gate applies to {classes} only"
        elif facts.get("subtype") in rule.get("exempt_subtypes", []):
            status, why = "NOT_APPLICABLE", f"exempt subtype {facts['subtype']}"
        elif not _num(value):
            status, why = "UNKNOWN", "metric unavailable"
        else:
            ok = _compare(value, op, limit)
            status, why = ("PASS" if ok else "FAIL"), f"{gate} {op} {limit}"
        results.append(
            {
                "gate": gate,
                "value": value,
                "op": op,
                "limit": limit,
                "status": status,
                "reason": why,
            }
        )
    statuses = {r["status"] for r in results}
    overall = "FAIL" if "FAIL" in statuses else "INCOMPLETE" if "UNKNOWN" in statuses else "PASS"
    return {
        "ticker": facts.get("ticker"),
        "overall": overall,
        "gates": results,
        "data_as_of": facts.get("as_of"),
        "config_as_of": cfg["as_of"],
    }


def wins_check(order, cfg, trades_so_far=0):
    """order: ticker, shares, price, daily_volume, security_type, currency,
    foreign_weight (optional). Returns checks plus an FX flag (flag, not a block)."""
    w = cfg["wins_checker"]
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    price, shares, vol = order.get("price"), order.get("shares"), order.get("daily_volume")
    add("price_min", _num(price) and price >= w["min_price"], f"price {price} >= {w['min_price']}")
    if _num(shares) and _num(vol) and vol > 0:
        ratio = shares / vol
        add(
            "order_vs_volume",
            ratio <= w["max_order_to_daily_volume"],
            f"order/volume {ratio:.4g} <= {w['max_order_to_daily_volume']}",
        )
    else:
        checks.append(
            {
                "check": "order_vs_volume",
                "status": "UNKNOWN",
                "detail": "shares or daily_volume unavailable",
            }
        )
    stype = order.get("security_type")
    add(
        "approved_type",
        stype in w["approved_security_types"],
        f"{stype} in {w['approved_security_types']}",
    )
    after = trades_so_far + 1
    add("trade_counter", after <= w["trade_limit"], f"trade #{after} of {w['trade_limit']}")
    fx = w["fx_exposure"]
    fw = order.get("foreign_weight")
    fx_flag = order.get("currency", fx["home_currency"]) != fx["home_currency"] or (
        _num(fw) and fw >= fx["foreign_weight_flag"]
    )
    statuses = {c["status"] for c in checks}
    return {
        "ticker": order.get("ticker"),
        "overall": "FAIL"
        if "FAIL" in statuses
        else "INCOMPLETE"
        if "UNKNOWN" in statuses
        else "PASS",
        "checks": checks,
        "fx_exposure_flag": bool(fx_flag),
        "trades_used_after": after,
        "trade_limit_warning": after >= w["trade_warn_at"],
        "config_as_of": cfg["as_of"],
    }


class TradeCounter:
    """Persistent trade count; only record() mutates it."""

    def __init__(self, path):
        self.path = Path(path)
        self.count = json.loads(self.path.read_text())["count"] if self.path.exists() else 0

    def record(self, as_of):
        self.count += 1
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"count": self.count, "as_of": as_of}))
        return self.count
