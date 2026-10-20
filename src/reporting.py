import hashlib
import importlib.metadata
import json
import math
import platform
from datetime import UTC, datetime
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update(
    {
        "figure.figsize": (10, 6),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "font.size": 10,
        "savefig.dpi": 160,
    }
)


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(v) for v in value]
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    return value


def flatten(value, prefix=""):
    result = {}
    if isinstance(value, dict):
        for k, v in value.items():
            result.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            result.update(flatten(v, f"{prefix}.{i}"))
    else:
        result[prefix] = value
    return result


def display(value):
    if value is None:
        return "UNAVAILABLE"
    if isinstance(value, float):
        return f"{value:,.8g}"
    return str(value).replace("|", "/").replace("\n", " ")


class Reporter:
    def __init__(self, out, root, command, settings):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.root = Path(root)
        self.command = command
        self.settings = settings
        self.files = []
        self.sources = []
        self.sections = {}

    def table(self, name, frame):
        path = self.out / (name + ".csv")
        frame.to_csv(path, index=False)
        self.files.append(path)

    def report(self, name, title, sections):
        sections = clean(sections)
        self.sections[name] = sections
        path = self.out / (name + ".json")
        path.write_text(json.dumps(sections, indent=2, allow_nan=False))
        self.files.append(path)
        text = f"# {title}\n\nGenerated {datetime.now(UTC).isoformat()}. Rates are decimals; dollar amounts are USD.\n\n"
        rows = []
        for section, content in sections.items():
            text += f"## {section}\n\n| Field | Value |\n| --- | --- |\n"
            for field, value in flatten(content).items():
                text += f"| {field} | {display(value)} |\n"
                rows.append({"section": section, "metric": field, "value": value})
            text += "\n"
        path = self.out / (name + ".md")
        path.write_text(text)
        self.files.append(path)
        self.table(name, pd.DataFrame(rows))

    def document(self, name, text, html=None):
        """Write a pre-rendered document and register it so the manifest hashes it."""
        for ext, body in (("md", text), ("html", html)):
            if body is not None:
                path = self.out / f"{name}.{ext}"
                path.write_text(body)
                self.files.append(path)

    def savefig(self, name, fig):
        path = self.out / (name + ".png")
        fig.tight_layout()
        fig.savefig(path)
        plt.close(fig)
        self.files.append(path)

    def finish(self):
        configs = {}
        for path in sorted((self.root / "config").glob("*")):
            if path.is_file():
                configs[path.name] = {
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "content": path.read_text(),
                }
        versions = {
            k: importlib.metadata.version(k)
            for k in ("numpy", "pandas", "scipy", "matplotlib", "yfinance", "PyYAML")
        }
        payload = clean(
            {
                "created_at": datetime.now(UTC).isoformat(),
                "command": self.command,
                "python": platform.python_version(),
                "versions": versions,
                "settings": self.settings,
                "configs": configs,
                "sources": self.sources,
                "outputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.files},
            }
        )
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        # Preserve exact outputs, inputs and code for later reproduction even after reruns.
        import shutil

        archive = self.out / "runs" / stamp
        archive.mkdir(parents=True)
        for p in set(self.files):
            shutil.copy2(p, archive / p.name)
        (archive / "manifest.json").write_text(json.dumps(payload, indent=2, allow_nan=False))
        for folder in ("src", "config"):
            shutil.copytree(
                self.root / folder,
                archive / folder,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        for filename in ("pyproject.toml", "requirements-lock.txt", "assumptions.md"):
            if (self.root / filename).exists():
                shutil.copy2(self.root / filename, archive / filename)
        payload["immutable_run_archive"] = str(archive.resolve())
        (self.out / f"manifest_{stamp}.json").write_text(
            json.dumps(payload, indent=2, allow_nan=False)
        )


def distribution_chart(paths, required, cushion):
    fig, ax = plt.subplots()
    for name, df in paths.items():
        ax.hist(
            df.portfolio / 1000,
            bins=75,
            density=True,
            histtype="step",
            linewidth=1.6,
            label=name,
        )
    ax.axvline(required / 1000, color="#a43139", linestyle="--", label="Operating reserve")
    ax.axvline(
        (required + cushion) / 1000,
        color="#475569",
        linestyle=":",
        label="Reserve + flexibility",
    )
    ax.set(
        xlabel="Beginning-2033 portfolio ($ thousands)",
        ylabel="Density",
        title="Funding outcomes under stated assumptions",
    )
    ax.legend()
    return fig


def equity_curve_chart(equity, rebalance_dates):
    fig, ax = plt.subplots()
    for col in equity.columns:
        ax.plot(equity.index, equity[col], linewidth=1.6, label=col.replace("_", " "))
    for d in rebalance_dates:
        ax.axvline(pd.Timestamp(d), color="#94a3b8", linestyle=":", linewidth=0.6, zorder=0)
    ax.set(xlabel="Date", ylabel="Portfolio value", title="Walk-forward equity curve")
    ax.legend()
    return fig


def heatmap(matrix):
    fig, ax = plt.subplots(figsize=(9, 8))
    im = ax.imshow(matrix, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(matrix)), matrix.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(matrix)), matrix.index)
    for i in range(len(matrix)):
        for j in range(len(matrix)):
            ax.text(
                j,
                i,
                f"{matrix.iloc[i, j]:.2f}",
                ha="center",
                va="center",
                color="white" if abs(matrix.iloc[i, j]) > 0.6 else "black",
                fontsize=8,
            )
    ax.set_title("Daily return correlation • common observations")
    fig.colorbar(im, ax=ax, shrink=0.75)
    return fig
