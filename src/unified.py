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


def build_markdown(rows, sections, correlation, components, meta):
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

    text += "## 1. Summary\n\n"
    text += md_table(frame, SUMMARY_COLUMNS)
    errors = frame[frame.status == "ERROR"] if "status" in frame else frame.iloc[0:0]
    if len(errors):
        text += "**Tickers that could not be analysed**\n\n"
        text += md_table(errors, ["ticker", "kind", "error"])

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
        cells = lambda r, tag: "".join(  # noqa: E731
            f"<{tag}>{inline(c.strip())}</{tag}>" for c in r.strip().strip("|").split(" | ")
        )
        out.append(
            "<div class=t><table><thead><tr>"
            + cells(head, "th")
            + "</tr></thead><tbody>"
            + "".join(f"<tr>{cells(r, 'td')}</tr>" for r in body)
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
        "img{max-width:100%}@media(prefers-color-scheme:dark){body{background:#18181b;color:#e4e4e7}"
        "th{background:#27272a}th,td{border-color:#3f3f46}blockquote{background:#27272a}}"
        "</style></head><body>" + "\n".join(out) + "</body></html>"
    )
