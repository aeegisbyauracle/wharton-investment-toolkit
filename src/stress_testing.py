import pandas as pd

from .reserve_model import buckets, reserve


def stress(s):
    c, m = s["case"], s["model"]
    required = reserve(s)
    rows = []
    for name, path in s["strategies"].items():
        for scenario, shock in s["stress"]["scenarios"].items():
            if min(shock.values()) < -1:
                raise ValueError("Shock returns cannot be below -100%")
            for shock_year in s["stress"]["late_years"]:
                if shock_year not in path:
                    raise ValueError("Shock year outside growth timeline")
                value = 0.0
                for year, w in sorted(path.items()):
                    value += c["contributions"].get(year, 0)
                    returns = (
                        shock
                        if year == shock_year
                        else {"stock": m["stock_return"], "bond": m["bond_return"]}
                    )
                    value *= 1 + w * returns["stock"] + (1 - w) * returns["bond"]
                rows.append(
                    {
                        "strategy": name,
                        "scenario": scenario,
                        "shock_year": shock_year,
                        "stock_shock": shock["stock"],
                        "bond_shock": shock["bond"],
                        "value_at_2033": value,
                        "reserve_funded": value >= required,
                        "cushion_funded": value >= required + m["cushion"],
                        **{k: float(v) for k, v in buckets(value, required, m["cushion"]).items()},
                    }
                )
    frame = pd.DataFrame(rows)
    import numpy as np

    frame["worst_tested_year"] = np.isclose(
        frame.groupby(["strategy", "scenario"]).value_at_2033.transform("min"),
        frame.value_at_2033,
        rtol=0,
        atol=1e-6,
    )
    return frame
