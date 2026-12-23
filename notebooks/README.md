# Training notebooks

Use Python 3.11–3.13 (the recorded run used 3.12), install `training/requirements.txt`, and launch Jupyter from the clone root:

```bash
python -m pip install -r training/requirements.txt
python -m jupyter notebook
```

Open notebooks in this order; the numbered entries are executable research workflows, not saved screenshots.

| Notebook | Workflow |
| --- | --- |
| [00 · Data preparation](00_Data_Preparation.ipynb) | Verify both pinned CSVs, plot split and class balance |
| [01 · Baseline benchmark](01_Benchmark_Models.ipynb) | Five baselines, held-out metrics, save trusted local models |
| [02 · XNG-FusionNet](02_XNG_FusionNet.ipynb) | Train gated residual network and ablation, plot history, reload numeric tensors |
| [03 · External transfer](03_External_Transfer.ipynb) | Evaluate restricted transfer to the independent CIC cohort |

In Colab, clone the repository and change into its root before running the first cell, then install dependencies. Use CPU runtime; no GPU requirement. Copy the private CSVs into `data/` or turn on the explicit download option in notebook 00. Every training run creates its own timestamped output folder. Do not load unknown joblib files.

The notebooks contain no fabricated outputs. All four notebooks were parsed and every code cell executed sequentially in a headless Python process (including retraining and plotting with the Agg backend); the Jupyter browser UI was not tested. See [training protocol](../docs/TRAINING.md).
