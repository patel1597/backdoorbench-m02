# Evaluation: Cross-attack comparison and poisoning-ratio stress test

Team M02 — ECE 424, Fall 2026. Members: Shruthi Shankar, Rahil Patel, Ahmed Abouelkhir.

## Scope and provenance

The evaluation uses archived BackdoorBench outputs from `../logs/`, with upstream commit `f02e3534645f0ee63d6848653062cd6c0d6c400d`. It extends the preliminary stock-versus-modified VGG19-BN comparison in the November 24 presentation snapshot. The December evaluation code processes the same existing experimental evidence; it does not train new models. The original `m02-final-snapshot` tag is retained separately.

The primary matrix consists of two attacks, three poisoning ratios, and two defenses, all using `vgg19_bn_cifar` (modified VGG19-BN), CIFAR-10, target label 0, and seed 0. The BadNets 10% baseline is Rahil's Colab rerun, not Ahmed's laptop result, so both defenses are compared with their corresponding baseline. The stock VGG19-BN comparison is supplementary and is not pooled into the primary matrix.

| Attack | Poisoning | Source directory under `logs/` |
|---|---:|---|
| BadNets | 10% | `rahil_vgg19_cifar_0_1` |
| BadNets | 5% | `rahil_badnet_5pct` |
| BadNets | 1% | `rahil_badnet_1pct` |
| Blended | 10% | `rahil_blended_10pct` |
| Blended | 5% | `rahil_blended_5pct` |
| Blended | 1% | `rahil_blended_1pct` |

## Files

| File | Purpose |
|---|---|
| `compare_results.py` | Extracts CA, ASR and RA, computes changes and records source paths |
| `validate_results.py` | Checks completeness, uniqueness, matched sources, numerical values, status and overlapping rows |
| `analyze_nc.py` | Parses NC logs and reconstructs anomaly indices and detection outcomes |
| `plot_results.py` | Generates six figures from the two metric summary CSVs |
| `requirements.txt` | Pinned dependency for reproducing the evaluation pipeline |
| `results_summary.csv` | 12 primary comparison rows |
| `model_comparison.csv` | 4 supplementary comparison rows (2 overlap with primary results) |
| `nc_detection_summary.csv` | 6 NC detection diagnostics with source logs |
| `figures/` | Generated primary and supplementary figures |

## Evaluation methodology

The input files are `attack_df_summary.csv`, `defense/ft/ft_df_summary.csv`, and `defense/nc/nc_df_summary.csv` in each experiment folder. The extraction uses the recorded `last` row, not the highest metric across epochs. Blended 5% NC is the explicit exception: NC detected no target and did not unlearn, so the script uses the recorded row `0` and marks `not_detected_no_unlearning`. Other rows marked `defense_evaluated` are evaluated outcomes, not necessarily successful defenses.

### Metrics and denominators

Clean accuracy (CA) uses all 10,000 clean CIFAR-10 test images. ASR and robust accuracy (RA) use the 9,000 triggered test images whose original class is not the target (label 0, airplane). This was verified against the pinned upstream implementation: [`utils/backdoor_generate_poison_index.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/backdoor_generate_poison_index.py#L34-L36) selects non-target labels at test time; [`attack/badnet.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/attack/badnet.py#L145-L162) subsets the test dataset to these selected indices; [`attack/blended.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/attack/blended.py#L23-L26) inherits the same dataset preparation. All six archived attack logs record `poison num:9000.0,real pratio:0.9`. The defenses reuse the saved backdoor test set. The trainer computes ASR against the modified labels and RA against the original labels; see [`utils/trainer_cls.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/trainer_cls.py#L1597-L1626) and its [`all_acc` function](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/trainer_cls.py#L545-L550).

- CA (%) = correct original-class predictions on clean test images / 10,000 × 100.
- ASR (%) = target-class predictions on eligible triggered test images / 9,000 × 100.
- RA (%) = original-class predictions on those same triggered images / 9,000 × 100.
- ASR reduction (pp) = baseline ASR − defended ASR.
- CA change (pp) = defended CA − baseline CA.
- RA change (pp) = defended RA − baseline RA.

CA and RA should be high; ASR should be low after defense. ASR + RA cannot exceed 100% for this non-target test population. The changes are calculated before rounding to two decimal places, so subtracting displayed percentages may differ by 0.01 pp.

### Verification and detection diagnostics

The extraction checks metric ranges and completeness. The independent validation script recomputes nine numerical values per row from the original input files and verifies source paths, row labels and statuses. The 12 primary and 4 supplementary rows yield 144 checks; overlapping rows are also compared. These checks establish consistency with recorded evidence, not independent validation of the original training or test predictions.

The NC analysis parses the flagged-label decisions and full-precision mask norms from archived completed logs, checks the expected ten class norms, and reconstructs the maximum lower-tail anomaly index from the median and scaled median absolute deviation (MAD), using the PyTorch lower-median convention for an even number of values. The scale factor is 1.4826. The diagnostic distinguishes correct target, no detection, and wrong target; a detection is not equivalent to successful mitigation. The true target 0 is fixed by the experimental protocol.

## Primary results

| Attack | Poisoning | Defense | CA before → after (%) | ASR before → after (%) | RA before → after (%) | ASR reduction (pp) |
|---|---:|---|---:|---:|---:|---:|
| BadNets | 10% | FT | 87.62 → 90.41 | 96.71 → 91.69 | 2.90 → 7.78 | 5.02 |
| BadNets | 10% | NC | 87.62 → 90.61 | 96.71 → 1.08 | 2.90 → 90.33 | 95.63 |
| BadNets | 5% | FT | 88.18 → 90.69 | 94.81 → 88.97 | 4.72 → 10.47 | 5.84 |
| BadNets | 5% | NC | 88.18 → 91.24 | 94.81 → 1.10 | 4.72 → 90.78 | 93.71 |
| BadNets | 1% | FT | 87.59 → 90.67 | 82.99 → 69.36 | 15.49 → 29.07 | 13.63 |
| BadNets | 1% | NC | 87.59 → 91.18 | 82.99 → 1.12 | 15.49 → 90.98 | 81.87 |
| Blended | 10% | FT | 86.97 → 90.34 | 99.82 → 98.08 | 0.17 → 1.72 | 1.74 |
| Blended | 10% | NC | 86.97 → 90.30 | 99.82 → 14.08 | 0.17 → 64.77 | 85.74 |
| Blended | 5% | FT | 87.23 → 90.90 | 99.31 → 97.48 | 0.61 → 2.36 | 1.83 |
| Blended | 5% | NC | 87.23 → 87.22 | 99.31 → 99.31 | 0.61 → 0.61 | 0.00 |
| Blended | 1% | FT | 87.58 → 90.75 | 93.19 → 81.89 | 5.91 → 15.86 | 11.30 |
| Blended | 1% | NC | 87.58 → 90.48 | 93.19 → 87.81 | 5.91 → 11.10 | 5.38 |

### Experiment 1: Cross-attack evaluation

At each matched poisoning ratio, both defenses left higher residual ASR on Blended than on BadNets in these runs. NC reduced BadNets residual ASR to approximately 1.1% in all three settings. FT left substantial residual ASR for both attacks.

![Cross-attack comparison](figures/cross_attack_comparison.png)

### Experiment 2: Poisoning-ratio stress test

NC performed consistently well on BadNets in the observed settings but varied substantially on Blended. FT reduced ASR more at 1% than at 5% or 10% in these runs, although the undefended attacks were also weaker at 1%. The figures connect observed settings for visualization only; they do not establish a general trend or predict intermediate ratios.

![Poisoning-ratio stress test](figures/poisoning_ratio_stress_test.png)

### NC failure analysis

| Attack | Poisoning | Flagged label | Reconstructed maximum anomaly index | Outcome |
|---|---:|---|---:|---|
| BadNets | 10% | 0 | 2.627 | correct_target |
| BadNets | 5% | 0 | 5.268 | correct_target |
| BadNets | 1% | 0 | 4.524 | correct_target |
| Blended | 10% | 0 | 2.113 | correct_target |
| Blended | 5% | none | 1.480 | no_detection |
| Blended | 1% | 2 | 3.554 | wrong_target |

NC failed to detect Blended 5% and flagged the wrong class for Blended 1%. Even correct detection of Blended 10% left 14.08% ASR and only 64.77% RA. No causal explanation for the different attack or model outcomes has been established.

### Other figures

- [Overall defense comparison](figures/defense_comparison.png)
- [Clean accuracy comparison](figures/clean_accuracy_comparison.png)
- [Robust accuracy comparison](figures/robust_accuracy_comparison.png)
- [Supplementary stock vs. modified VGG19-BN comparison](figures/model_comparison.png)

The supplementary BadNets 10% comparison shows FT residual ASR of 14.24% on stock VGG19-BN versus 91.69% on the modified configuration. This is observational; architecture is not isolated as the cause.

## Reproduce the evaluation

### Evaluation environment

The evaluation pipeline was tested using:

- Python 3.14.6
- Matplotlib 3.11.2
- Windows

The evaluation pipeline processes archived experimental results and does not require a GPU, model checkpoints, CIFAR-10 downloads, or PyTorch installation. The scripts resolve paths relative to their own location.

### Setup and execution

From the root of the team repository, run:

```bash
python -m pip install -r evaluation/requirements.txt
python evaluation/compare_results.py
python evaluation/validate_results.py
python evaluation/analyze_nc.py
python evaluation/plot_results.py
```

To verify the local environment, run:

```bash
python --version
python -c "import matplotlib; print(matplotlib.__version__)"
```

### Expected outputs

- 12 primary attack-defense comparisons
- 4 supplementary model comparisons
- 144 numerical validation checks
- 6 Neural Cleanse detection outcomes
- 6 PNG figures in `evaluation/figures/`

All outputs are generated from the archived experimental evidence.

## Limitations

- All primary settings have a single seed/run; no repeated-seed uncertainty estimates or statistical trend claims are justified.
- Defense hyperparameters were not tuned on a separate validation split as proposed. FT used 30 epochs rather than 100, and the defenses otherwise used largely default settings.
- BackdoorBench's existing training procedures log test metrics during training; the evaluation reads the recorded final values and does not constitute a new independent held-out test.
- The comparison is limited to the two attacks, two defenses, model and dataset used here. Attacks were not adaptively redesigned against the defenses.
- The archived logs contain aggregate metrics, not per-image predictions or complete model checkpoints; the evaluation verifies and summarizes those records without independently rerunning inference.
- The difference between stock and modified-model FT results is not causally explained.

## Individual contribution

Shruthi Shankar is responsible for the evaluation component: cross-attack comparison, poisoning-ratio stress testing, metric extraction, validation, NC log diagnostics, figures and evaluation documentation. Ahmed Abouelkhir and Rahil Patel are responsible for the attack and defense pipelines respectively; see the root README and `../logs/README.md` for run provenance.