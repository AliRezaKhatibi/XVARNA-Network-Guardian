<p align="center"><img src="docs/assets/guardian.svg" alt="XVARNA Network Guardian" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/status-research%20prototype-f4b860" alt="Research prototype">
  <img src="https://img.shields.io/badge/deployment-on--premises-168777" alt="On premises">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white" alt="Python">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--2.0-blue" alt="GPL-2.0"></a>
</p>

<h3 align="center">Observe continuously. Understand locally. Investigate with evidence.</h3>

An open, **observe-first** research platform for autonomous, on-premises network and Linux endpoint security monitoring. XVARNA Network Guardian is an independent companion project to [SITorch/Warden](https://github.com/SITorch/Warden), not an official fork or endorsed distribution.

**The direction:** combine endpoint context with passive network telemetry, build local behavioral baselines, correlate observations and present evidence to operators without requiring cloud AI.

[English](README.md) · [فارسی](README.fa.md) · [Architecture](docs/ARCHITECTURE.md) · [Datasets](docs/DATASETS.md) · [Roadmap](docs/ROADMAP.md) · [Security](SECURITY.md)

> [!IMPORTANT]
> Research prototype only. This initial version works on authorized, local JSONL files; it does not deploy sensors, inspect live network packets, automatically respond to events, or certify threats. It has not been validated on real customer data, nor qualified for 24/7 operations.

## Architecture vision

```mermaid
flowchart LR
  A["Warden endpoint findings"] --> D["Local normalization"]
  B["Zeek network flow logs"] --> D
  C["Future: authorized syslog / EVE"] -.-> D
  D --> F["Window features"]
  F --> M["Local behavioral baseline"]
  M --> R["Evidence + anomaly score"]
  R -.-> S["Future: SOC case management"]
  S -.-> H["Human review"]
  D -.-> P["Future: encrypted buffering & retention"]
```

Solid arrows describe the offline prototype's path (Warden findings normalize separately; only flow windows are scored). Dashed arrows are planned. No command execution or blocking path is implemented.

## What's in this repository

| Component | Status |
| --- | --- |
| Warden findings adapter (minimal export envelope) | Prototype |
| Zeek JSON connection log adapter | Prototype |
| Per-site minute-window flow aggregation | Prototype |
| Robust median/MAD baseline trained on benign feature rows | Prototype |
| Offline anomaly detection + evaluation metrics | Prototype |
| Deterministic synthetic demonstration and unit tests | Prototype |
| Real-data training and external test sets | Planned |
| Distributed local collector, storage and SOC console | Planned |
| 24-hour/7-day qualification | Not run |

## Try the offline prototype

Python 3.10+ and the standard library only. Run from the repository root:

```bash
python -m unittest discover -s tests -v
python -m guardian demo
```

The demo generates fictional aggregate windows, fits a robust baseline only on benign training windows, and evaluates on separate fictional test windows. Its metrics check the decision pipeline, **not real detection accuracy**.

Offline usage:
```bash
python -m guardian normalize zeek examples/zeek.jsonl --site lab-a > flows.jsonl
python -m guardian windows flows.jsonl > windows.jsonl
python -m guardian normalize warden examples/warden.jsonl --site lab-a
python -m guardian train examples/benign_windows.jsonl model.json
python -m guardian score model.json windows.jsonl
```

Use only data you are authorized to process. Input logs and trained models should stay local; do not commit organizational telemetry to GitHub. See [dataset protocol](docs/DATASETS.md) and [input contracts](docs/ARCHITECTURE.md).

## Research priorities

- Realistic chronological and site-disjoint evaluation, not random-row leaderboard scores.
- Observe-only deployment with no cloud dependency; bounded local buffering and visible sensor health.
- Explainable scores, operator-verified labels, false-alert budgets and drift monitoring.
- Persian/English console, timezone-aware reporting and locally managed data retention.
- Reproducible, measured reliability rather than claims of autonomous protection.

## Upstream attribution

Warden is a separate GPL-2.0-only project. Reviewed upstream main commit [5c5381b](https://github.com/SITorch/Warden/commit/5c5381ba68bb69cee84f2dcf8f0225923f607204), 23 December 2026. This repository does not bundle Warden or its proprietary Cloud service; use the upstream project under its own terms. See [upstream review](docs/UPSTREAM.md).

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). We welcome defensive telemetry adapters, anonymized data-contract fixtures, reproducible benchmarks, localization and reliability engineering.

Licensed under GPL-2.0-only. No production guarantee.
