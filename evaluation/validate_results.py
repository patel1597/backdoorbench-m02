"""Independently audit the generated evaluation CSVs against archived metrics."""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODIFIED = "Modified VGG19-BN"
STOCK = "Stock VGG19-BN"
FOLDERS = {
    (MODIFIED, "BadNets", "10%"): "rahil_vgg19_cifar_0_1",
    (MODIFIED, "BadNets", "5%"): "rahil_badnet_5pct",
    (MODIFIED, "BadNets", "1%"): "rahil_badnet_1pct",
    (MODIFIED, "Blended", "10%"): "rahil_blended_10pct",
    (MODIFIED, "Blended", "5%"): "rahil_blended_5pct",
    (MODIFIED, "Blended", "1%"): "rahil_blended_1pct",
    (STOCK, "BadNets", "10%"): "rahil_badnet_0_1_local",
}
METRICS = {"clean_accuracy": "test_acc", "asr": "test_asr", "ra": "test_ra"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def raw_metrics(path, label):
    matches = [r for r in rows(path) if r.get("", "").strip() == label]
    require(len(matches) == 1, f"Expected exactly one {label!r} row: {path}")
    values = {key: float(matches[0][column]) for key, column in METRICS.items()}
    require(all(math.isfinite(v) and 0 <= v <= 1 for v in values.values()), f"Invalid metric: {path}")
    require(values["asr"] + values["ra"] <= 1 + 1e-9, f"ASR + RA > 1: {path}")
    return values


def check_number(row, column, expected, key):
    actual = float(row[column])
    require(math.isfinite(actual) and math.isclose(actual, round(expected, 2), abs_tol=1e-8, rel_tol=0),
            f"{key}: {column} = {actual}, expected {round(expected, 2)}")


def audit(filename, configurations):
    expected = {(*key, defense) for key in configurations for defense in ("FT", "NC")}
    indexed = {}
    for row in rows(HERE / filename):
        key = tuple(row[k] for k in ("model", "attack", "poisoning_ratio", "defense"))
        require(key in expected, f"Unexpected setting: {key}")
        require(key not in indexed, f"Duplicate setting: {key}")
        folder = FOLDERS[key[:3]]
        defense = key[3].lower()
        base = f"logs/{folder}/attack_df_summary.csv"
        defended = f"logs/{folder}/defense/{defense}/{defense}_df_summary.csv"
        no_detection = folder == "rahil_blended_5pct" and defense == "nc"
        label = "0" if no_detection else "last"
        status = "not_detected_no_unlearning" if no_detection else "defense_evaluated"
        require(row["baseline_source"] == base, f"Wrong baseline: {key}")
        require(row["defense_source"] == defended, f"Wrong defense source: {key}")
        require(row["defense_row"] == label and row["status"] == status, f"Wrong row/status: {key}")
        b = raw_metrics(ROOT / base, "last")
        d = raw_metrics(ROOT / defended, label)
        for metric in METRICS:
            check_number(row, f"baseline_{metric}", b[metric] * 100, key)
            check_number(row, f"defended_{metric}", d[metric] * 100, key)
        check_number(row, "asr_reduction_pp", (b["asr"] - d["asr"]) * 100, key)
        check_number(row, "clean_accuracy_change_pp", (d["clean_accuracy"] - b["clean_accuracy"]) * 100, key)
        check_number(row, "ra_change_pp", (d["ra"] - b["ra"]) * 100, key)
        indexed[key] = row
    require(set(indexed) == expected, f"Missing settings: {expected - set(indexed)}")
    print(f"PASS {filename}: {len(indexed)} rows, {9 * len(indexed)} numeric checks; sources and statuses verified")
    return indexed


def main():
    primary = audit("results_summary.csv", [key for key in FOLDERS if key[0] == MODIFIED])
    supplementary = audit("model_comparison.csv", [(STOCK, "BadNets", "10%"), (MODIFIED, "BadNets", "10%")])
    for key in supplementary.keys() & primary.keys():
        require(supplementary[key] == primary[key], f"Overlapping results differ: {key}")
    print("PASS shared model comparison rows agree with primary results")
    print("All evaluation CSV checks passed.")


if __name__ == "__main__":
    main()
