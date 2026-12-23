# XNG research training v1

The training suite is separate from the live Guardian collector. It is an exploratory supervised binary flow-classification experiment; do not insert these weights into production.

## Run locally

```bash
python -m pip install -r training/requirements.txt
python -m training.fetch_data --dataset all
# Or verify exact CSVs already present:
python -m training.fetch_data --offline
python -m training.run --data data/UNSW_NB15_balanced_30k.csv --out models/my_run --epochs 70
```

CPU is sufficient. The recorded run used Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, joblib 1.5.3, seed 42, width 48, maximum 70 epochs, and 2 BLAS/OMP threads. Artifacts include weights for five baselines and two FusionNet variants, preprocessing JSON, metrics, and a SHA-256 manifest. The program refuses to overwrite output directories. A private research owner may retain the artifact files; public Git contains code/metrics/hashes, not raw data/weights. See [dataset provenance](../datasets/README.md) and [notebooks](../notebooks/README.md).

## Data contract and protocol

- Pinned 30,000-row/45-column NYU-balanced UNSW-NB15 subset; see provenance. 23 numeric flow features: ten volume/rate and thirteen behavior/timing. No IDs, attack categories, or label-like context fields in the extended features.
- Remove invalid values (0), conflicting exact feature groups (1,195 rows), and exact duplicates (4,297 rows). Retain 24,508.
- Hash exact (duration, source packet count, destination packet count) group into training / validation / test. No cross-partition overlap of that key. The approximate 60/20/20 target yields 14,733 / 4,941 / 4,834 rows. Capture IDs and timestamps are missing; not a true capture-, time- or site-disjoint experiment. Coarse grouping and removal can alter class distribution.
- Fit log1p standardization on **training only**; clip to [-10, 10]. The validation split controls early stopping and threshold selection. All candidates use the same partition.
- Tune decision thresholds at validation benign false-positive budgets 0.5%, 1%, 5%. Select the candidate with highest validation recall under the **1%** budget; break ties by validation AP then name. No test tuning. Held-out FPR may exceed the cap, and actual network FPR can be much higher.
- Metrics: accuracy, balanced accuracy, precision, recall, F1, false-positive rate, AP, ROC AUC, confusion counts. Report all candidates. Data is balanced laboratory data, not a deployment prevalence estimate. Since the source has been used in prior research milestones, the source-internal test is exploratory rather than a final independent confirmatory study.

## Original experimental architecture: XNG-FusionNet

![FusionNet architecture](assets/fusionnet.svg)

Let v and b be the ReLU embeddings of volume (10) and behavior (13) inputs, each of width 48. A gate g = sigmoid(Wg [v,b] + bg) blends them elementwise: f = g*v + (1-g)*b. Residual refinement h = ReLU(f + Wr2 ReLU(Wr1*f + br1) + br2) and the concatenation [h,v,b] feed a sigmoid head. The reference NumPy implementation contains explicit backward propagation, binary cross entropy on logits, L2 penalty, clipped gradients, Adam, and validation-AP early stopping (patience 12). The 10,705-parameter gated model has a 6,049-parameter fixed-half-gate comparison; their parameter counts differ, so this is not a controlled parameter-matched causal ablation. The architecture is a project-specific design, not a claim of unprecedented academic novelty.

## Measured results

The table uses the **1% validation FPR budget**, not a guaranteed 1% test FPR. The 4,834 held-out rows contain 2,029 positives. 

| Model | Validation recall | Test accuracy | Test recall | Test F1 | Test FPR | Test AP |
|---|---:|---:|---:|---:|---:|---:|
| rf5 | 60.73% | 83.35% | 61.85% | 75.72% | 1.11% | 95.60% |
| random_forest | 59.29% | 83.00% | 61.46% | 75.21% | 1.43% | 95.59% |
| extra_trees | 54.97% | 81.63% | 58.26% | 72.69% | 1.46% | 94.97% |
| hist_gradient_boosting | 62.12% | 83.55% | 62.79% | 76.22% | 1.43% | 95.67% |
| mlp | 48.34% | 78.30% | 50.07% | 65.95% | 1.28% | 93.02% |
| fusionnet | 56.02% | 81.07% | 56.58% | 71.50% | 1.21% | 94.52% |
| fusionnet_no_gate | 52.62% | 80.47% | 54.90% | 70.24% | 1.03% | 94.36% |

![Comparison of benchmarks](assets/training_results.svg)

Histogram Gradient Boosting was selected by validation (62.12% recall, 0.98% FPR), not the neural architecture. On the held-out split it yielded 62.79% recall, 96.96% precision, 76.22% F1, 1.43% FPR and 95.67% AP. At the alternative 5% validation operating point it yielded 88.52% accuracy, 80.48% recall, 85.48% F1 and 5.67% FPR. This is a trade-off, not a second selection. The gated model improved F1 by 1.26 percentage points versus its smaller fixed-gate counterpart at their independently validation-calibrated 1% budgets. It did not beat the tree baseline. Its best validation-AP checkpoint was epoch 64; the fixed gate's was epoch 37.

[Complete machine-readable results](../evidence/training_v1_results.json) · [Artifact manifest](../evidence/training_v1_manifest.json) · [Model card](MODEL_CARD.md).

## Next work

1. Obtain permitted original UNSW splits with capture identifiers and substantially more correctly documented independent data.
2. Collect minimized, authorized site-local telemetry with independent reviewer labels; validate aligned feature semantics.
3. Run capture/site-disjoint outer evaluation with nested tuning, repeated seeds and uncertainty intervals. Compare calibrated ensembles and parameter-matched architectural ablations; keep a never-touched test set.
4. Quantify alert burden per hour, failure by site and traffic family, drift, resource cost, and operational safety in shadow mode. Existing three-feature CIC transfer failed; neither current extended model is validated on CIC, Warden or live traffic.
