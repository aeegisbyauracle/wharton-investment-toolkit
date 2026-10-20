import math


def score(metrics, config):
    parts = {}
    observed = 0.0
    coverage = 0.0
    for name, c in config.items():
        x = metrics.get(c["metric"])
        available = isinstance(x, (int, float)) and math.isfinite(x)
        value = (
            max(0.0, min(100.0, 100 * (x - c["bad"]) / (c["good"] - c["bad"])))
            if available
            else None
        )
        parts[name] = {
            **c,
            "input": x,
            "score": value,
            "weighted_points": value * c["weight"] if available else None,
            "formula": "clip(100*(input-bad)/(good-bad),0,100)",
        }
        if available:
            observed += value * c["weight"]
            coverage += c["weight"]
    return {
        "total": observed if math.isclose(coverage, 1) else None,
        "observed_score": observed / coverage if coverage else None,
        "coverage": coverage,
        "categories": parts,
        "interpretation": "Illustrative team preference; not a recommendation or validated return predictor",
    }


def rules(metrics, config):
    results = []
    for rule, limit in config.items():
        metric, op = rule.rsplit("_", 1)
        value = metrics.get(metric)
        if limit is None:
            status = "UNDEFINED"
            reason = "Team has not specified a numerical threshold"
        elif value is None:
            status = "UNKNOWN"
            reason = "Metric unavailable"
        else:
            passed = value < limit if op == "lt" else value >= limit
            status = "PASS" if passed else "FAIL"
            reason = f"{metric} must be {op} {limit}"
        results.append(
            {
                "rule": rule,
                "value": value,
                "limit": limit,
                "status": status,
                "reason": reason,
            }
        )
    return results


def verdict(results, max_failed_rules=0):
    """Count rule outcomes and reduce them to PASS / FAIL / INCOMPLETE."""
    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    unknown = len(results) - passed - failed
    if failed > max_failed_rules:
        result = "FAIL"
    elif unknown:
        result = "INCOMPLETE"
    else:
        result = "PASS" if results else "NO TESTS"
    return {
        "result": result,
        "tests_passed": passed,
        "tests_failed": failed,
        "tests_unknown": unknown,
    }
