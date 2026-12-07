"""Generate reproducible evaluation figures from the two summary CSVs."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Save figures without requiring a GUI.
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "figures"
ATTACKS = ("BadNets", "Blended")
RATIOS = ("1%", "5%", "10%")
DEFENSES = ("FT", "NC")
MODELS = ("Stock VGG19-BN", "Modified VGG19-BN")
COLORS = {"Undefended": "#999999", "FT": "#E76F35", "NC": "#176B87"}
LABELS = {"Undefended": "Undefended", "FT": "Fine-Tuning", "NC": "Neural Cleanse"}


def load_rows(filename):
    with (HERE / filename).open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def index_rows(rows, keys, expected):
    """Require exactly one row per expected comparison; never silently average duplicates."""
    indexed = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in indexed:
            raise ValueError(f"Duplicate comparison: {key}")
        indexed[key] = row
    if set(indexed) != expected:
        raise ValueError(f"Missing: {expected - set(indexed)}; unexpected: {set(indexed) - expected}")
    return indexed


def value(row, column):
    return float(row[column])


def baseline(index, attack, ratio, metric):
    ft = value(index[attack, ratio, "FT"], f"baseline_{metric}")
    nc = value(index[attack, ratio, "NC"], f"baseline_{metric}")
    if ft != nc:
        raise ValueError(f"Baseline mismatch: {attack}, {ratio}, {metric}")
    return ft


def finish(fig, filename):
    fig.savefig(OUTPUT / filename, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figures/{filename}")


def style_axis(ax, ylabel):
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def grouped_bars(ax, labels, series, colors, ylabel, annotate=True):
    """Draw one bar per series for each category."""
    width = 0.78 / len(series)
    x = list(range(len(labels)))
    for i, (name, values) in enumerate(series.items()):
        positions = [p + (i - (len(series) - 1) / 2) * width for p in x]
        bars = ax.bar(positions, values, width, label=name, color=colors[name])
        if annotate:
            ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8)
    ax.set_xticks(x, labels)
    style_axis(ax, ylabel)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=len(series), frameon=False)


def primary_metric(index, metric, ylabel, title, filename):
    settings = [(a, r) for a in ATTACKS for r in reversed(RATIOS)]
    labels = [f"{a}\n{r}" + ("*" if (a, r) == ("BadNets", "10%") else "") for a, r in settings]
    series = {LABELS["Undefended"]: [baseline(index, a, r, metric) for a, r in settings]}
    for defense in ("NC", "FT"):
        series[LABELS[defense]] = [value(index[a, r, defense], f"defended_{metric}") for a, r in settings]
    fig, ax = plt.subplots(figsize=(11, 5.5), layout="constrained")
    grouped_bars(ax, labels, series, {LABELS[k]: c for k, c in COLORS.items()}, ylabel)
    ax.set_title(title, pad=12, weight="bold")
    ax.text(0.5, -0.30, "* BadNets 10% uses matched Colab rerun. One seed per setting.\nBlended 5% NC: no detection or unlearning; Blended 1% NC: wrong target.",
            transform=ax.transAxes, ha="center", va="top", fontsize=9)
    finish(fig, filename)


def cross_attack(index):
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True, layout="constrained")
    colors = {"BadNets": "#176B87", "Blended": "#E76F35"}
    for ax, defense in zip(axes, ("NC", "FT")):
        series = {a: [value(index[a, r, defense], "defended_asr") for r in RATIOS] for a in ATTACKS}
        grouped_bars(ax, RATIOS, series, colors, "Residual ASR (%)" if defense == "NC" else "")
        ax.set_xlabel("Training-data poisoning ratio")
        ax.set_title(LABELS[defense])
        if defense == "NC":
            ax.text(0.5, -0.32, "Blended 5%: no detection; 1%: wrong target.", transform=ax.transAxes, ha="center", fontsize=8)
    fig.suptitle("Experiment 1: Cross-attack evaluation (lower ASR is better)", weight="bold")
    finish(fig, "cross_attack_comparison.png")


def poisoning_stress(index):
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True, layout="constrained")
    x = [1, 5, 10]
    for ax, attack in zip(axes, ATTACKS):
        series = {"Undefended": [baseline(index, attack, r, "asr") for r in RATIOS]}
        for defense in ("NC", "FT"):
            series[defense] = [value(index[attack, r, defense], "defended_asr") for r in RATIOS]
        for key, values in series.items():
            ax.plot(x, values, marker="o", linewidth=2, color=COLORS[key], label=LABELS[key])
        ax.set_xticks(x, RATIOS)
        ax.set_xlabel("Training-data poisoning ratio")
        style_axis(ax, "Attack success rate (%)" if attack == "BadNets" else "")
        ax.set_title(attack)
    axes[0].legend(loc="center left", bbox_to_anchor=(0.0, 0.48), frameon=False)
    axes[0].text(0.5, -0.20, "BadNets 10%: matched Colab baseline.", transform=axes[0].transAxes, ha="center", fontsize=8)
    axes[1].text(0.5, -0.20, "Blended 5% NC: no detection; 1% NC: wrong target.", transform=axes[1].transAxes, ha="center", fontsize=8)
    fig.suptitle("Experiment 2: Poisoning-ratio stress test\nSingle-seed observations; lines guide the eye only", weight="bold")
    finish(fig, "poisoning_ratio_stress_test.png")


def model_comparison(rows):
    index = index_rows(rows, ("model", "defense"), {(m, d) for m in MODELS for d in DEFENSES})
    for row in rows:
        if row["attack"] != "BadNets" or row["poisoning_ratio"] != "10%":
            raise ValueError("Unexpected supplementary experiment setting")
    series = {LABELS["Undefended"]: [value(index[m, "FT"], "baseline_asr") for m in MODELS]}
    for m in MODELS:
        if value(index[m, "FT"], "baseline_asr") != value(index[m, "NC"], "baseline_asr"):
            raise ValueError(f"Supplementary baseline mismatch: {m}")
    for defense in ("NC", "FT"):
        series[LABELS[defense]] = [value(index[m, defense], "defended_asr") for m in MODELS]
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    grouped_bars(ax, MODELS, series, {LABELS[k]: c for k, c in COLORS.items()}, "Attack success rate (%)")
    ax.set_title("Supplementary comparison: BadNets, 10% poisoning", weight="bold")
    ax.text(0.5, -0.30, "Configuration differences are not controlled; this is not a causal architecture ablation.",
            transform=ax.transAxes, ha="center", fontsize=9)
    finish(fig, "model_comparison.png")


def main():
    rows = load_rows("results_summary.csv")
    if {r["model"] for r in rows} != {"Modified VGG19-BN"}:
        raise ValueError("Primary results must contain only modified VGG19-BN")
    index = index_rows(rows, ("attack", "poisoning_ratio", "defense"),
                       {(a, r, d) for a in ATTACKS for r in RATIOS for d in DEFENSES})
    OUTPUT.mkdir(exist_ok=True)
    primary_metric(index, "asr", "Attack success rate (%)", "Attack success rate before and after defense (lower is better)", "defense_comparison.png")
    cross_attack(index)
    poisoning_stress(index)
    primary_metric(index, "clean_accuracy", "Clean accuracy (%)", "Clean accuracy before and after defense (higher is better)", "clean_accuracy_comparison.png")
    primary_metric(index, "ra", "Robust accuracy (%)", "Robust accuracy before and after defense (higher is better)", "robust_accuracy_comparison.png")
    model_comparison(load_rows("model_comparison.csv"))
    print("Generated 6 evaluation figures.")


if __name__ == "__main__":
    main()
