# Team M02: Backdoor defenses on BackdoorBench (ECE 424)

**Team:** Shruthi Shankar (ss4592), Rahil Patel (rnp83), Ahmed Abouelkhir (aa2899)
**Paper:** *BackdoorBench* (Wu et al., NeurIPS 2022)
**Question:** how well do the FT and NC defenses remove BadNets and Blended backdoors on CIFAR-10 as the poisoning ratio drops (10%, 5%, 1%)?

## Preliminary results (BadNets, 10% poisoning, seed 0, one run each)

Model: `vgg19_bn_cifar` (Ahmed's modified VGG19-BN).

| Stage | Clean accuracy | ASR |
|---|---|---|
| Undefended attack | 0.8762 | 0.9671 |
| After NC | 0.9061 | 0.0108 |
| After FT (30 epochs) | 0.9041 | 0.9169 |

- **NC** flagged label 0, the true target (mask norm 5.09 vs 38.0 to 93.9 for the others, anomaly index 2.627; above about 2 counts as flagged).
- **FT** barely removed the backdoor on this model. On stock `vgg19_bn` it cut ASR from 0.929 to 0.142. We don't know why and have not tested an explanation.
- **Cross-check:** Ahmed's laptop run reached clean 0.8737 / ASR 0.9510. Rahil's Colab re-run of the same code and config reached 0.8762 / 0.9671.

Training curves for the Colab attack run (`vgg19_bn_cifar`):

![Accuracy-like metrics: clean accuracy, ASR, robust accuracy](logs/rahil_vgg19_cifar_0_1/acc_like_metric_plots.png)
![Loss metrics](logs/rahil_vgg19_cifar_0_1/loss_metric_plots.png)

More detail and the other runs: [`logs/README.md`](logs/README.md).

### Defense results across attacks and ratios (single seed, `vgg19_bn_cifar`, default defense settings)

| Attack | Poison | Undefended CA / ASR | After NC CA / ASR | After FT CA / ASR |
|---|---|---|---|---|
| BadNets | 10% | 0.8762 / 0.9671 | 0.9061 / 0.0108 | 0.9041 / 0.9169 |
| BadNets | 5% | 0.8818 / 0.9481 | 0.9124 / 0.0110 | 0.9069 / 0.8897 |
| BadNets | 1% | 0.8759 / 0.8299 | 0.9118 / 0.0112 | 0.9067 / 0.6936 |
| Blended | 10% | 0.8697 / 0.9982 | 0.9030 / 0.1408 | 0.9034 / 0.9808 |
| Blended | 5% | 0.8723 / 0.9931 | 0.8722 / 0.9931 (nothing flagged) | 0.9090 / 0.9748 |
| Blended | 1% | 0.8758 / 0.9319 | 0.9048 / 0.8781 (wrong label flagged) | 0.9075 / 0.8189 |

- **BadNets:** NC flagged the true target (label 0) at all three ratios and removed the backdoor. FT removed little (most at 1%, which also started from the weakest backdoor).
- **Blended:** NC flagged the target only at 10%, and that is borderline (anomaly index 2.11). At 5% it flagged nothing (index 1.48), so the model was unchanged. At 1% it flagged label 2, not the target (index 3.55). FT left most of the backdoor at 10% and 5% and reduced it somewhat at 1%.
- One seed per cell, so we make no claim about trends across ratios or why Blended was harder. The Blended attack models were trained by Ahmed; all NC and FT runs by Rahil. Per-run logs and NC detection details: [`logs/README.md`](logs/README.md).

### Evaluation: cross-attack comparison and poisoning-ratio stress test

The expanded December evaluation processes the archived November experimental evidence across the full six-setting matrix. It extracts clean accuracy, attack success rate and robust accuracy, computes changes in percentage points, checks the results against source CSVs, parses Neural Cleanse detection logs, and generates six figures. The original presentation snapshot is retained at `m02-final-snapshot`.

- `evaluation/results_summary.csv`: 12 primary comparisons (modified VGG19-BN).
- `evaluation/model_comparison.csv`: 4 supplementary comparisons of stock and modified VGG19-BN at BadNets 10%; 2 rows overlap with the primary matrix.
- `evaluation/nc_detection_summary.csv`: 6 NC detection outcomes and source provenance.
- `evaluation/figures/`: overall defense, cross-attack, poisoning-ratio, clean accuracy, robust accuracy and supplementary model comparison figures.

![Overall defense comparison](evaluation/figures/defense_comparison.png)

The two assigned evaluation experiments and failure diagnostics are documented in [`evaluation/README.md`](evaluation/README.md). The expanded analysis does not represent new model training. All findings are limited to the observed single-seed runs.

## Repo map

| Folder | Owner | Contents |
|---|---|---|
| `BadNets_Modified_VGG19BN + Results/` | Ahmed | Modified-model code, attack config, laptop run, and Ahmed's README with the attack steps |
| `BadNets_GitHub/` | Ahmed | First run, PreAct-ResNet18 (supplementary) |
| `logs/` | Rahil | Defense runs; see `logs/README.md` |
| `evaluation/` | Shruthi | Evaluation scripts, CA/ASR/RA comparisons, independent CSV validation, NC detection diagnostics, generated results and figures, and methodology. See `evaluation/README.md`. |

## How to reproduce

Environment used: Google Colab free T4, Python 3.13, PyTorch 2.11. Do not use `install.sh` (it pins PyTorch 1.11).

**1. Setup**
```
git clone https://github.com/SCLBD/BackdoorBench.git
cd BackdoorBench
git checkout f02e3534645f0ee63d6848653062cd6c0d6c400d
sh ./sh/init_folders.sh
pip install kornia pyyaml scikit-learn scikit-image tqdm matplotlib pandas pytorch-wavelets
python -c "import torchvision; [torchvision.datasets.CIFAR10('./data/cifar10', train=t, download=True) for t in (True, False)]"
```

**2. Three one-line patches** for PyTorch 2.11 (failures explained below)
```
utils/save_load_attack.py : torch.load(save_path)  ->  torch.load(save_path, weights_only=False)
defense/nc.py             : "--num_workers", type=float  ->  type=int
defense/ft.py             : "--num_workers", type=float  ->  type=int
```

**3. Attack.** Follow Ahmed's README in `BadNets_Modified_VGG19BN + Results/`. Copy his `utils/aggregate_block/model_trainer_generate.py` and `config/attack/prototype/cifar10_vgg19_cifar.yaml` into BackdoorBench first. We ran his command with `--num_workers 2` added and `--save_folder_name badnet_vgg19_cifar_0_1`. About 30 min on a T4.

**4. Defenses**
```
python ./defense/nc.py --result_file badnet_vgg19_cifar_0_1 --yaml_path ./config/defense/nc/cifar10.yaml --dataset cifar10 --model vgg19_bn_cifar --num_workers 2
python ./defense/ft.py --result_file badnet_vgg19_cifar_0_1 --yaml_path ./config/defense/ft/cifar10.yaml --dataset cifar10 --model vgg19_bn_cifar --num_workers 2 --epochs 30
```
On the Colab T4, NC took about 16 to 20 min and FT about 10 min in the final runs (NC took about 40 min in the midpoint run).

For Blended, use the same commands with `--result_file blended_vgg19_cifar_0_1` (also `_0_05` and `_0_01`). Folder suffix `_0_1` is 10%, `_0_05` is 5%, `_0_01` is 1%.

**Check it worked:** the attack ends near clean 0.87 / ASR 0.95 to 0.97; NC prints `Flagged label list: 0: ...` and "This is a backdoor model". Clean accuracy of exactly 0.1 means the model collapsed; check the model name and yaml.

**5. Evaluation**

From the root of the team repository, run:

```bash
python -m pip install matplotlib
python evaluation/compare_results.py
python evaluation/validate_results.py
python evaluation/analyze_nc.py
python evaluation/plot_results.py
```

The evaluation requires Python 3.8 or newer and Matplotlib (use a version compatible with your Python environment). No GPU, model checkpoints, dataset download, or PyTorch installation is needed for this log-based evaluation. The scripts resolve paths relative to their own location. To record the local environment, run `python --version` and `python -m pip show matplotlib`.

Expected outputs: 12 primary comparisons, 4 supplementary comparisons, 144 numeric validation checks, 6 NC detection outcomes, and 6 PNG figures in `evaluation/figures/`.

## Failures we hit
1. `Weights only load failed`: PyTorch 2.6+ defaults `torch.load` to `weights_only=True`. Fixed by patch 1.
2. `'float' object cannot be interpreted as an integer` in NC and FT: `--num_workers` is declared as float. Fixed by patches 2 and 3 (or omit the flag).
3. `Missing key(s)` when loading: the defense ran without `--model`. Always pass the same `--model` as the attack.
4. A 2-epoch attack has no backdoor (ASR 8%). Check ASR before defending.

## Protocol
- Clean accuracy (CA) uses all 10,000 clean CIFAR-10 test images. ASR and robust accuracy (RA) use the 9,000 triggered test images whose original class is not the target (label 0, airplane). This was verified against the pinned upstream implementation: [`utils/backdoor_generate_poison_index.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/backdoor_generate_poison_index.py#L34-L36) selects non-target labels at test time; [`attack/badnet.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/attack/badnet.py#L145-L162) subsets the test dataset to these selected indices; [`attack/blended.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/attack/blended.py#L23-L26) inherits the same dataset preparation. All six archived attack logs record `poison num:9000.0,real pratio:0.9`. The defenses reuse the saved backdoor test set. The trainer computes ASR against the modified labels and RA against the original labels; see [`utils/trainer_cls.py`](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/trainer_cls.py#L1597-L1626) and its [`all_acc` function](https://github.com/SCLBD/BackdoorBench/blob/f02e3534645f0ee63d6848653062cd6c0d6c400d/utils/trainer_cls.py#L545-L550).
- Matrix: 2 attacks × 2 defenses × 3 poisoning ratios. All 12 primary defense outcomes are recorded, including the NC no-detection case. The supplementary stock model comparison is separate.
- The recorded experiments used largely default defense settings (FT at 30 epochs instead of 100). The proposed validation-split tuning has not been performed; the reported results are fixed-setting, single-seed observations. Test metrics are recorded during the original training procedures; the evaluation uses final recorded values, not a newly held-out evaluation.
- The evaluation compares residual ASR, CA and RA and their changes. ASR reduction = baseline ASR − defended ASR; CA and RA changes = defended − baseline. Changes are in percentage points.
- The full post-processing procedure is implemented in `evaluation/compare_results.py`, `evaluation/validate_results.py`, `evaluation/analyze_nc.py` and `evaluation/plot_results.py`. See the evaluation README for source mapping, results and limitations.
- Limitations: no repeated-seed analysis or validation tuning; no established causal explanation for the stock-versus-modified FT difference; no independent model inference in the evaluation harness.

## Deviations from the proposal
- **Model:** the proposal specified VGG19. We use a modified VGG19-BN (`vgg19_bn_cifar`) as the main model, and also report stock `vgg19_bn`. **Why:** Ahmed's first run with stock `vgg19_bn` on his laptop setup collapsed. The model predicted class 0 for all 10,000 clean test images (about 10% clean accuracy, 100% ASR). His clean-only tests showed that replacing the pooling layer with `AdaptiveAvgPool2d((1, 1))` and the classifier with a single `Linear(512, 10)` let the model learn CIFAR-10 (83.12% clean accuracy after 8 epochs). The stock `vgg19_bn` did not collapse in Rahil's Colab run, so the cause appears to be setup-specific; we did not isolate it. We kept one architecture per comparison and do not mix the two in one table. The BackdoorBench paper describes its VGG-19 as without batch norm, so our numbers are not directly comparable to the paper's. We were told that switching models is acceptable provided the reason is documented in the README, which this bullet does.
- **Compute:** Colab free T4 instead of personal devices (approved by the instructor). Sessions reset and wiped the disk, so results were backed up to Drive and pushed here.
- **FT epochs:** 30 instead of 100.
- **Provenance:** Ahmed designed the model and ran it first; Rahil re-ran it on Colab so the defenses could run on it.

## Midpoint checklist
| Item | Where |
|---|---|
| 1. Runnable baseline | How to reproduce, above |
| 2. Trace and sanity check | **Fallback trace:** `logs/rahil_badnet_0_1_local/`. A 2-epoch model had no backdoor; the 30-epoch models reach ASR 0.93 to 0.97 and NC flags the true target. |
| 3. Bounded contribution | Failure analysis of FT and NC as poisoning drops, with per-case results beside totals. First finding: FT's residual ASR at 10% was 0.14 on stock `vgg19_bn` but 0.92 on `vgg19_bn_cifar`. The preliminary comparison was subsequently expanded to all six primary settings; scripts and results are in `evaluation/`. |
| 4. Member evidence | Commits by `aa2899` (attack), `patel1597` (defenses), `ShruthiS114` (evaluation) |
| 5. Protocol and logs | Experimental protocol above, attack and defense logs in `logs/`, and evaluation methodology, scripts, and generated results in `evaluation/`. |