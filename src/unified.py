"""One-document rendering: every analysis for a set of tickers in a single .md and .html.

Pure presentation. Numbers come from the analysis modules; nothing here scores, ranks
or recommends. Section vocabulary stays FACT / CALCULATION / ASSUMPTION / TEAM DECISION.
"""

import base64
import html
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from .reporting import clean, display, flatten

SUMMARY_COLUMNS = [
    "ticker",
    "kind",
    "result",
    "tests_passed",
    "tests_failed",
    "tests_unknown",
    "status",
    "total_score",
    "observed_score",
    "score_coverage",
    "return_1y",
    "return_3y",
    "return_5y",
    "volatility",
    "sharpe",
    "max_drawdown",
    "beta",
    "failed_rules",
]

COMMON_COLUMNS = [
    "ticker",
    "result",
    "tests_passed",
    "tests_failed",
    "tests_unknown",
    "total_score",
    "observed_score",
    "score_coverage",
    "return_1y",
    "return_3y",
    "return_5y",
    "volatility",
    "sharpe",
    "max_drawdown",
    "beta",
]
KIND_COLUMNS = {
    "stock": [
        "market_cap",
        "pe",
        "forward_pe",
        "eps_growth",
        "revenue_growth",
        "profit_margin",
        "return_on_equity",
        "fcf_yield",
        "debt_equity",
    ],
    "etf": [
        "expense_ratio",
        "yahoo_expense_ratio_raw_unverified",
        "aum",
        "inception",
        "top10_concentration",
    ],
}


def kind_frames(frame, rule_columns=False):
    """{kind: frame} of analysed rows, keeping only columns that have a value for that kind.

    Stocks and ETFs report different metrics, so one wide table is mostly blank."""
    ok = frame[frame.status == "OK"] if "status" in frame else frame
    out = {}
    for kind, extra in KIND_COLUMNS.items():
        rows = ok[ok.kind == kind]
        if rows.empty:
            continue
        if rule_columns:
            columns = ["ticker", "result"] + [c for c in rows.columns if re.search(r"_(lt|gte)$", c)]
        else:
            columns = COMMON_COLUMNS + extra + ["failed_rules"]
        columns = [c for c in columns if c in rows.columns]
        table = rows[columns].replace("", pd.NA)
        if "failed_rules" in table:
            table = table.assign(failed_rules=table.failed_rules.fillna("none"))
        counts = [c for c in table.columns if c.startswith("tests_")]
        table = table.assign(**{c: table[c].astype("Int64") for c in counts})
        out[kind] = table.dropna(axis=1, how="all")
    return out


RESULT_COLUMNS = ["analysis", "scope", "section", "metric", "value", "status", "detail", "source"]
RESULT_STATES = {"PASS", "FAIL", "UNKNOWN", "UNDEFINED", "INCOMPLETE", "NOT_APPLICABLE", "ERROR", "SKIPPED"}


def result_rows(name, sections, source, scope=None):
    """Lossless scalar calculation view. Do not infer a pass/fail from a number."""
    facts = sections.get("FACT", {})
    scope = (facts.get("ticker") if isinstance(facts, dict) else None) or scope or name
    rows = []

    def walk(value, path, section, status=None, detail="", subject=scope):
        if isinstance(value, dict):
            subject = str(value.get("ticker", value.get("strategy", subject)))
            state = value.get("status", value.get("overall"))
            if isinstance(state, str) and state in RESULT_STATES:
                status = state
            detail = str(value.get("reason", value.get("detail", detail)))
            if not value:
                add(path, "{}", section, "EMPTY", detail, subject)
            for key, item in value.items():
                walk(item, f"{path}.{key}" if path else str(key), section, status, detail, subject)
        elif isinstance(value, list):
            if not value:
                add(path, "[]", section, "EMPTY", detail, subject)
            for i, item in enumerate(value):
                walk(item, f"{path}[{i}]", section, status, detail, subject)
        else:
            state = status or (value if isinstance(value, str) and value in RESULT_STATES else None)
            state = state or ("UNAVAILABLE" if value is None else "REPORTED")
            why = detail
            if value is None and not why:
                why = "No value returned; consult DATA QUALITY, coverage and assumptions in the source report."
            add(path, value, section, state, why, subject)

    def add(metric, value, section, status, detail, subject):
        rows.append(dict(zip(RESULT_COLUMNS,
            [name, subject, section, metric, value, status, detail, source], strict=True)))

    for section in ("CALCULATION", "DATA QUALITY"):
        if section in sections:
            walk(clean(sections[section]), "", section)
    return rows


def status_row(analysis, status, detail, scope="run"):
    return dict(zip(RESULT_COLUMNS,
        [analysis, scope, "DATA QUALITY", "execution", None, status, detail, "run"], strict=True))


def results_frame(reports, executions=()):
    rows = []
    for name, sections, source, scope in reports:
        rows.extend(result_rows(name, sections, source, scope))
    rows.extend(executions)
    return pd.DataFrame(rows, columns=RESULT_COLUMNS)


DISCLAIMER = (
    "Evidence only. This document contains no buy/sell recommendation; scores are an "
    "illustrative team preference, not a validated return predictor. Every decision "
    "section is left for the team."
)


def one_line(value):
    """Collapse whitespace so user-supplied strings cannot start new markdown lines."""
    return re.sub(r"\s+", " ", str(value)).strip()


def md_table(frame, columns=None):
    columns = [c for c in (columns or frame.columns) if c in frame.columns]
    out = "| " + " | ".join(columns) + " |\n| " + " | ".join("---" for _ in columns) + " |\n"
    for row in frame[columns].itertuples(index=False):
        out += "| " + " | ".join(one_line(display(None if pd.isna(v) else v)) for v in row) + " |\n"
    return out + "\n"


def section_table(content):
    out = "| Field | Value |\n| --- | --- |\n"
    for field, value in flatten(content).items():
        out += f"| {field} | {display(value)} |\n"
    return out + "\n"


def build_markdown(rows, sections, correlation, components, meta, results=None):
    """rows: list of per-ticker dicts; sections: {ticker: FACT/... dict}; correlation:
    dict from cli.correlation_outputs or None; components: [(title, markdown)]."""
    frame = pd.DataFrame(rows)
    ok = frame[frame.status == "OK"] if "status" in frame else frame
    text = f"# {meta['title']}\n\n"
    text += (
        f"Generated {datetime.now(UTC).isoformat()} · data: {meta['source']} · "
        f"tickers: {one_line(', '.join(meta['tickers']))}\n\n"
    )
    if meta["demo"]:
        text += "> **SYNTHETIC DEMO DATA — not market data, never evidence.**\n\n"
    text += f"> {DISCLAIMER}\n\n"

    if results is not None:
        text += "## All tests and results\n\n"
        text += ("One row per calculated value or check; no all-empty metrics are hidden. "
                 "UNAVAILABLE, UNKNOWN, SKIPPED and ERROR are not zero or PASS. "
                 "Scopes distinguish individual tickers, the equal-weight basket, configured portfolio "
                 "and funding models. Original and Gao scores/gates use different configuration; "
                 "do not combine them into one rating. Source JSON contains provenance, units and assumptions. "
                 "Rates remain decimal fractions and dollar amounts remain USD.\n\n")
        text += md_table(results)
    text += "## 1. Summary\n\n"
    text += (
        "Stocks and ETFs report different metrics, so they have separate tables. Columns with "
        "no value for any ticker of that type are left out. A blank (UNAVAILABLE) cell means "
        "a value could not be computed or verified (including incomplete score coverage); see DATA QUALITY under each ticker. ETF fees are "
        "UNAVAILABLE unless verified in config/verified_fund_data.yaml; the Yahoo raw value is "
        "shown for reference only (units unverified).\n\n"
    )
    for kind, table in kind_frames(frame).items():
        text += f"**{'Stocks' if kind == 'stock' else 'ETFs'}** ({len(table)})\n\n" + md_table(table)
    errors = frame[frame.status == "ERROR"] if "status" in frame else frame.iloc[0:0]
    if len(errors):
        text += "**Tickers that could not be analysed**\n\n"
        text += md_table(errors, ["ticker", "kind", "error"])

    test_tables = kind_frames(frame, rule_columns=True)
    if test_tables:
        text += (
            f"**Pass/fail by test** — result is FAIL when more than "
            f"{meta['max_failed_rules']} test(s) fail; INCOMPLETE when none fail but a test "
            "could not be evaluated.\n\n"
        )
        for kind, table in test_tables.items():
            text += f"*{'Stocks' if kind == 'stock' else 'ETFs'}*\n\n" + md_table(table)
        text += "**Test thresholds** (config/scoring.yaml; placeholders unless the team set them)\n\n"
        text += md_table(pd.DataFrame(meta["thresholds"], columns=["group", "rule", "limit"]))

    if meta.get("notes"):
        text += "**Run notes**\n\n" + "".join(f"- {one_line(n)}\n" for n in meta["notes"]) + "\n"

    n = 2
    if correlation:
        text += f"## {n}. Correlation and overlap\n\n"
        text += (
            f"{correlation['observations']} common daily observations, "
            f"{correlation['start'][:10]} to {correlation['end'][:10]}.\n\n"
        )
        text += md_table(correlation["matrix"].rename_axis("ticker").reset_index())
        text += md_table(pd.DataFrame(correlation["pairs"]))
        text += f"![Correlation heatmap]({meta['heatmap']})\n\n"
        n += 1

    text += f"## {n}. Security detail\n\n"
    for ticker in ok.ticker:
        text += f"### {ticker}\n\n"
        for name, content in clean(sections[ticker]).items():
            text += f"#### {name}\n\n" + section_table(content)
    n += 1

    for title, body in components:
        # Demote the component's own headings beneath this document's hierarchy.
        body = re.sub(r"^(#+) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", body, flags=re.M)
        text += f"## {n}. {title}\n\n{body}\n"
        n += 1
    return text


def to_html(markdown, base_dir):
    """Tiny renderer for exactly the markdown subset build_markdown emits."""

    def inline(s):
        return re.sub(
            r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(s, quote=False)
        )

    out, table = [], []

    def flush():
        if not table:
            return
        head, *body = [r for r in table if not set(r.replace("|", "").strip()) <= {"-", " "}]
        split = lambda r: [c.strip() for c in r.strip().strip("|").split(" | ")]  # noqa: E731
        names = split(head)
        marks = {"FAIL": "fail", "ERROR": "fail", **{k: "warn" for k in ("INCOMPLETE", "UNKNOWN", "UNAVAILABLE", "SKIPPED", "UNDEFINED")}}

        def cell(value, tag="td"):
            css = f" class={marks[value]}" if tag == "td" and value in marks else ""
            return f"<{tag}{css}>{inline(value)}</{tag}>"

        def row(r):
            values = split(r)
            # Highlight the whole ticker row when its overall result is FAIL.
            failed = "result" in names and len(values) == len(names) and (
                values[names.index("result")] == "FAIL"
            )
            return f"<tr{' class=failrow' if failed else ''}>" + "".join(map(cell, values)) + "</tr>"

        out.append(
            "<div class=t><table><thead><tr>"
            + "".join(cell(c, "th") for c in names)
            + "</tr></thead><tbody>"
            + "".join(row(r) for r in body)
            + "</tbody></table></div>"
        )
        table.clear()

    for line in markdown.splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        flush()
        if m := re.match(r"(#{1,6}) (.*)", line):
            level = min(len(m.group(1)), 6)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif m := re.match(r"!\[(.*)\]\((.*)\)", line):
            root = Path(base_dir).resolve()
            path = (root / m.group(2)).resolve()
            # Only embed PNGs this run wrote inside its own output folder.
            if path.is_relative_to(root) and path.suffix == ".png" and path.is_file():
                uri = base64.b64encode(path.read_bytes()).decode()
                out.append(f'<img alt="{html.escape(m.group(1))}" src="data:image/png;base64,{uri}">')
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    flush()
    title = next((re.sub("<.*?>", "", o) for o in out if o.startswith("<h1>")), "Report")
    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>{title}</title><style>"
        "body{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 16px;color:#1a1a1a;background:#fff}"
        "h2{border-bottom:1px solid #ccc;padding-bottom:.2rem;margin-top:2.5rem}"
        ".t{overflow-x:auto;margin:.5rem 0 1rem}table{border-collapse:collapse;font-size:13px}"
        "th,td{border:1px solid #d4d4d8;padding:3px 8px;text-align:left;white-space:nowrap}"
        "th{background:#f4f4f5}blockquote{margin:.5rem 0;padding:.4rem .9rem;border-left:4px solid #a43139;background:#faf5f5}"
        "tr.failrow td{background:#fecaca;color:#7f1d1d}td.fail{background:#dc2626!important;color:#fff!important;font-weight:600}"
        "td.warn{background:#fef3c7;color:#78350f}"
        "img{max-width:100%}@media(prefers-color-scheme:dark){body{background:#18181b;color:#e4e4e7}"
        "th{background:#27272a}th,td{border-color:#3f3f46}blockquote{background:#27272a}"
        "tr.failrow td{background:#450a0a;color:#fecaca}td.warn{background:#451a03;color:#fde68a}}"
        "</style></head><body><label>Filter tables: <input id=table-filter type=search placeholder='Ticker, metric, analysis or status' aria-label='Filter result tables'></label>"
        + "\n".join(out)
        + "<script>document.getElementById('table-filter').addEventListener('input',function(){const q=this.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(q);});});</script></body></html>"
    )
