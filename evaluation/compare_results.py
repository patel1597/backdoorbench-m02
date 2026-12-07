import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOGS = ROOT / "logs"

MAIN_MODEL = "Modified VGG19-BN"
PRIMARY = [
    (MAIN_MODEL, "BadNets", "10%", "rahil_vgg19_cifar_0_1"),
    (MAIN_MODEL, "BadNets", "5%", "rahil_badnet_5pct"),
    (MAIN_MODEL, "BadNets", "1%", "rahil_badnet_1pct"),
    (MAIN_MODEL, "Blended", "10%", "rahil_blended_10pct"),
    (MAIN_MODEL, "Blended", "5%", "rahil_blended_5pct"),
    (MAIN_MODEL, "Blended", "1%", "rahil_blended_1pct"),
]

SUPPLEMENTARY = [
    ("Stock VGG19-BN", "BadNets", "10%", "rahil_badnet_0_1_local"),
    PRIMARY[0],
]


def read_metrics(path, expected_row="last"):
    """Read a specific recorded evaluation row; metrics are fractions."""
    with path.open(newline="", encoding="utf-8-sig") as file:
        matches = [
            row for row in csv.DictReader(file)
            if row.get("", "").strip() == expected_row
        ]

    if len(matches) != 1:
        raise ValueError(f"Expected one '{expected_row}' row in {path}")

    metrics = {
        key: float(matches[0][key])
        for key in ("test_acc", "test_asr", "test_ra")
    }

    for key, value in metrics.items():
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"Invalid {key} in {path}: {value}")

    if metrics["test_asr"] + metrics["test_ra"] > 1 + 1e-9:
        raise ValueError(f"ASR + RA exceeds 1 in {path}")

    return metrics


def evaluate_experiment(model, attack, ratio, folder_name):
    folder = LOGS / folder_name
    baseline_path = folder / "attack_df_summary.csv"
    baseline = read_metrics(baseline_path)
    results = []

    for defense in ("FT", "NC"):
        name = defense.lower()
        path = folder / "defense" / name / f"{name}_df_summary.csv"
        row_label = "last"
        status = "defense_evaluated"

        # NC detected no backdoor in this run; no unlearning occurred.
        if folder_name == "rahil_blended_5pct" and defense == "NC":
            row_label = "0"
            status = "not_detected_no_unlearning"

        defended = read_metrics(path, row_label)

        results.append({
            "model": model,
            "attack": attack,
            "poisoning_ratio": ratio,
            "defense": defense,
            "baseline_clean_accuracy": round(baseline["test_acc"] * 100, 2),
            "baseline_asr": round(baseline["test_asr"] * 100, 2),
            "baseline_ra": round(baseline["test_ra"] * 100, 2),
            "defended_clean_accuracy": round(defended["test_acc"] * 100, 2),
            "defended_asr": round(defended["test_asr"] * 100, 2),
            "defended_ra": round(defended["test_ra"] * 100, 2),
            "asr_reduction_pp": round(
                (baseline["test_asr"] - defended["test_asr"]) * 100, 2
            ),
            "clean_accuracy_change_pp": round(
                (defended["test_acc"] - baseline["test_acc"]) * 100, 2
            ),
            "ra_change_pp": round(
                (defended["test_ra"] - baseline["test_ra"]) * 100, 2
            ),
            "status": status,
            "baseline_source": baseline_path.relative_to(ROOT).as_posix(),
            "defense_source": path.relative_to(ROOT).as_posix(),
            "defense_row": row_label,
        })

    return results


def write_results(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} comparisons to {path.name}")


def main():
    primary = [
        row for experiment in PRIMARY
        for row in evaluate_experiment(*experiment)
    ]
    supplementary = [
        row for experiment in SUPPLEMENTARY
        for row in evaluate_experiment(*experiment)
    ]

    expected = {
        (attack, ratio, defense)
        for attack in ("BadNets", "Blended")
        for ratio in ("1%", "5%", "10%")
        for defense in ("FT", "NC")
    }
    actual = {
        (row["attack"], row["poisoning_ratio"], row["defense"])
        for row in primary
    }

    if len(primary) != 12 or actual != expected:
        raise ValueError("Primary experiment matrix is incomplete or duplicated")

    write_results(HERE / "results_summary.csv", primary)
    write_results(HERE / "model_comparison.csv", supplementary)

    print("\nPrimary results (ASR):")
    for row in primary:
        print(
            f"{row['attack']:8} {row['poisoning_ratio']:>3} "
            f"{row['defense']:2} | "
            f"{row['baseline_asr']:6.2f}% -> "
            f"{row['defended_asr']:6.2f}% | "
            f"reduction: {row['asr_reduction_pp']:6.2f} pp"
        )


if __name__ == "__main__":
    main()