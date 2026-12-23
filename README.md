<p align="center"><img src="docs/assets/guardian.svg" alt="XVARNA Network Guardian" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.0--dev-f4b860" alt="Development version">
  <img src="https://img.shields.io/badge/architecture-observe%20first-168777" alt="Observe first">
  <img src="https://img.shields.io/badge/local%20tests-31%20passed-168777" alt="31 local tests passed">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white" alt="Python">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--2.0-blue" alt="GPL-2.0"></a>
</p>

<h3 align="center">Observe continuously. Understand locally. Investigate with evidence.</h3>

An open, **observe-first** research platform for on-premises network and Linux endpoint security monitoring. XVARNA Network Guardian is an independent companion to [SITorch/Warden](https://github.com/SITorch/Warden), not an official fork or endorsed distribution.

[فارسی](README.fa.md) · [Local deployment](docs/DEPLOYMENT.md) · [Research](docs/RESEARCH.md) · [Training lab](docs/TRAINING.md) · [Notebooks](notebooks/README.md) · [Native dataset](docs/LOCAL_DATASET.md) · [Roadmap](docs/ROADMAP.md) · [Security](SECURITY.md)

> [!IMPORTANT]
> Development prototype, **not production-qualified**. Local file collector, documented Warden export adapter, Zeek/Suricata adapters, durable local state, site-local robust behavioral scoring and a Persian/English HTML summary are implemented. No live Warden kernel/bridge qualification, distributed telemetry, incident-response automation, or 24-hour soak yet. Experimental flow classifiers were evaluated separately and are **not deployed**.

## Architecture

```mermaid
flowchart LR
  A["Warden endpoint findings"] --> D["Local explicit file adapters"]
  B["Zeek connection JSON"] --> D
  C["Suricata EVE flow JSON"] --> D
  D --> Q["SQLite + atomic cursor"]
  Q --> H["Health / Persian-English HTML"]
  Q --> Z["Single Zeek source windows"]
  Z --> M["Site-specific robust baseline"]
  M --> H
  Q --> I["Site-minute case hints"]
  I --> R["Analyst review"]
  Q -.-> L["Independent label dataset"]
  L -.-> S["Future validated models"]
  D -.-> P["Future authenticated ingest"]
```

Solid arrows describe implemented local file processing and provisional review. The Warden adapter uses a documented record fixture; actual export interoperability remains untested. The dataset builder accepts independently reviewed labels. Dashed paths require further validation and development.

## Research results · not product accuracy

The project prioritizes rigorous evidence over inflated benchmark claims. We retrieved two pinned secondary academic datasets (raw data and fitted weights **not** redistributed):

| Experiment | Records | Outcome |
| --- | ---: | --- |
| E01 · UNSW-NB15 academic subset | 30,000 raw / 23,249 retained | RF F1 84.86% on source-internal held-out tuples |
| E02 · CICIDS2017 separate sample | 10,000 (127 positive) | Cross-source failure: reduced-feature RF F1 = 0%, FPR = 26.13% |

![Source-internal results](docs/assets/benchmark.svg)
![External generalization failure](docs/assets/transfer.svg)

The difficult transfer result motivates source-aligned features and native independently labeled data, not a production model claim. [Methods, references, confusion matrices and reproduction](docs/RESEARCH.md) · [Provenance and hashes](evidence/data_provenance.json).

## Training lab · seven trained candidates

Train classical baselines and our experimental **XNG-FusionNet**, a dual-branch gated residual network. Seven model artifacts were actually trained, saved and reloaded on the pinned UNSW academic cohort. The selected candidate is Histogram Gradient Boosting, based only on validation recall at a 1% benign-FPR budget. Its held-out F1 is **76.22%**, AP **95.67%** and observed FPR **1.43%** (not a guaranteed cap). At a 5% validation budget, its held-out accuracy is 88.52%, F1 85.48% and FPR 5.67%. The gated network reaches 71.50% F1 at the stricter budget. No model is deployed.

![XNG-FusionNet architecture](docs/assets/fusionnet.svg)
![Measured model comparison](docs/assets/training_results.svg)

| Research workflow | Open |
|---|---|
| Data acquisition, hash checks and split audit | [Notebook 00](notebooks/00_Data_Preparation.ipynb) |
| Five model baselines | [Notebook 01](notebooks/01_Benchmark_Models.ipynb) |
| Our architecture and fixed-gate ablation | [Notebook 02](notebooks/02_XNG_FusionNet.ipynb) |
| External generalization stress test | [Notebook 03](notebooks/03_External_Transfer.ipynb) |

```bash
python -m pip install -r training/requirements.txt
python -m training.fetch_data --dataset all
python -m training.run --data data/UNSW_NB15_balanced_30k.csv --out models/my_run --epochs 70
```

[Training protocol](docs/TRAINING.md) · [Dataset manifest and acquisition](datasets/README.md) · [Model card](docs/MODEL_CARD.md) · [Measured results](evidence/training_v1_results.json) · [Artifact manifest](evidence/training_v1_manifest.json). Raw research datasets and fitted weights are not publicly redistributed. Data and artifact reproduction are separate from live monitoring; external transfer remains unresolved.

## Try the local monitoring prototype

No runtime dependencies beyond Python 3.10+ and SQLite. From repository root:

```bash
python -m unittest discover -s tests -v
python -m guardian demo
mkdir -p data/local
python -m guardian.service --config examples/collector.json --db data/local/guardian.sqlite --html data/local/dashboard.html --once
```

Open the generated file locally. It shows the last poll, accepted/rejected/skipped records, rotations, lag bytes and minimized observations. Remove `--once` to poll explicitly configured local log files. Use the [deployment guide](docs/DEPLOYMENT.md) for private authorized lab operation. No network listener, active scanning or automatic blocking is implemented.

## Evidence snapshot

| Local validation | Result |
| --- | --- |
| Unit tests with research dependencies | 31 passed |
| Synthetic collector exercise | 135,000 accepted / 135,000 generated valid, 32.826 s |
| Intentional malformed / skipped | 15 rejected / 15 skipped |
| Throughput including batch interval | 4,112.55 events/s |
| Batch poll p95 | 13.15 ms |
| Controlled process kill/restart | 6,000 / 6,000 records retained |
| Kernel / bridge live sensor / long soak | Not run |

Synthetic file exercise includes the generator and collector in the measured process. No actual network performance, upstream delivery assurance, or zero-loss production claim. [Validation boundaries](docs/VALIDATION_R1.md).

## Component status

| Component | State |
| --- | --- |
| Warden legacy / documented v1 export adapters | Fixture-tested |
| Zeek JSON / Suricata EVE flow adapters | Fixture-tested |
| Bounded local collector, SQLite transaction + cursor | Short synthetic tests |
| Offline single-source windows and robust site-local score | Local tests |
| Same-site minute co-occurrence case hints | Local tests; not causal attribution |
| Persian/English local HTML summary | HTML generated; visual browser test pending |
| Native dataset manifest, label join and site-disjoint split | Fixture-tested, no local data collected |
| RF, MLP, logistic, Isolation Forest, robust model comparisons | Seven weights trained and reloaded; E02 failed |
| Remote authenticated collection and SOC case management | Planned |
| 24-hour / 7-day qualification | Not run |

## Upstream attribution

Warden is a separate GPL-2.0-only project. Reviewed upstream main commit [5c5381b](https://github.com/SITorch/Warden/commit/5c5381ba68bb69cee84f2dcf8f0225923f607204), 23 December 2026. This repository does not bundle Warden or its proprietary Cloud service; use the upstream project under its own terms. See [upstream review](docs/UPSTREAM.md).

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). We welcome defensive telemetry adapters, anonymized data-contract fixtures, reproducible benchmarks, localization and reliability engineering.

Licensed under GPL-2.0-only. No production guarantee.
