"""Summarize recorded Neural Cleanse detection outcomes from archived logs."""
import csv
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TRUE_TARGET = 0  # Documented all-to-one target for these experiments.


def parse_log(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    flags = re.findall(r"Flagged label list:[ \t]*([^\r\n]*)", text)
    if not flags:
        return None  # Skip incomplete runs with no recorded decision.
    if len(flags) != 1:
        raise ValueError(f"Multiple detection decisions: {path}")
    labels = [int(label) for label in re.findall(r"(\d+)\s*:", flags[0])]
    if len(set(labels)) != len(labels) or any(not 0 <= n < 10 for n in labels):
        raise ValueError(f"Invalid flagged labels: {path}")
    if flags[0].strip() and not labels:
        raise ValueError(f"Could not parse flagged labels: {path}")
    no_backdoor = "This is not a backdoor model" in text
    if bool(labels) == no_backdoor:
        raise ValueError(f"Inconsistent detection decision: {path}")
    # Use full-precision per-class mask norms, not rounded tensor display.
    pairs = re.findall(r"The regularization of mask for target label (\d+) is ([\d.eE+-]+)", text)
    norms = {int(label): float(value) for label, value in pairs}
    if len(pairs) != 10 or set(norms) != set(range(10)) or any(not math.isfinite(v) or v < 0 for v in norms.values()):
        raise ValueError(f"Missing or invalid class norms: {path}")
    # Reconstruct the README's lower-median/MAD diagnostic (PyTorch median convention).
    med = sorted(norms.values())[4]
    mad = 1.4826 * sorted(abs(v - med) for v in norms.values())[4]
    if mad <= 0:
        raise ValueError(f"Zero MAD: {path}")
    lowest = min(norms, key=norms.get)
    index = (med - norms[lowest]) / mad
    outcome = ("no_detection" if not labels else "correct_target" if labels == [TRUE_TARGET]
               else "target_and_other_labels" if TRUE_TARGET in labels else "wrong_target")
    return {"flagged_labels": ";".join(map(str, labels)) if labels else "none",
            "outcome": outcome, "lowest_norm_label": lowest,
            "lowest_mask_norm": round(norms[lowest], 4), "median_norm": round(med, 4),
            "scaled_mad": round(mad, 4), "reconstructed_max_anomaly_index": round(index, 3),
            "nc_log_source": path.relative_to(ROOT).as_posix()}


def main():
    with (HERE / "results_summary.csv").open(newline="", encoding="utf-8-sig") as f:
        nc_rows = [r for r in csv.DictReader(f) if r["defense"] == "NC"]
    expected = {(a, r) for a in ("BadNets", "Blended") for r in ("1%", "5%", "10%")}
    if len(nc_rows) != 6 or {(r["attack"], r["poisoning_ratio"]) for r in nc_rows} != expected:
        raise ValueError("Expected exactly six primary NC comparisons")
    output = []
    for row in nc_rows:
        directory = (ROOT / row["defense_source"]).parent / "log"
        candidates = [result for path in sorted(directory.glob("*.log")) if (result := parse_log(path)) is not None]
        if len(candidates) != 1:
            raise ValueError(f"Expected exactly one completed detection log: {directory}")
        diagnostic = candidates[0]
        if (diagnostic["outcome"] == "no_detection") != (row["status"] == "not_detected_no_unlearning"):
            raise ValueError(f"Detection status disagrees with summary: {directory}")
        output.append({"attack": row["attack"], "poisoning_ratio": row["poisoning_ratio"],
                       "true_target": TRUE_TARGET, **diagnostic,
                       "baseline_asr": row["baseline_asr"], "defended_asr": row["defended_asr"],
                       "asr_reduction_pp": row["asr_reduction_pp"], "defended_ra": row["defended_ra"]})
    path = HERE / "nc_detection_summary.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)
    for row in output:
        print(f"{row['attack']:8} {row['poisoning_ratio']:>3} | flagged: {row['flagged_labels']:4} | "
              f"index: {row['reconstructed_max_anomaly_index']:.3f} | {row['outcome']}")
    print(f"Saved {len(output)} detection outcomes to {path.name}")


if __name__ == "__main__":
    main()
