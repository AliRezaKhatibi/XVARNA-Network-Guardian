# Dataset and training protocol

Two different problems require different data: **network flow classification/anomaly detection** and **host/network event correlation**. A flow-only CSV cannot teach process lineage. Warden findings are detector outputs, not ground-truth labels; using their severity as an attack label would leak the detector's decisions.

## Candidate sources (not downloaded or validated)

| Source | Data | Use and limits |
| --- | --- | --- |
| [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) | PCAP, flow/CSV, normal and simulated activity | Baseline; dated lab distribution, evaluate original time and scenario groups. |
| [CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html) | PCAP and labeled flow CSV | Benchmark; audit duplicate, bad and inconsistent rows before use. |
| [CSE-CIC-IDS2018](https://www.unb.ca/cic/datasets/ids-2018.html) | Network flows and host logs | Cross-source validation; no automatic equivalence to Warden events. |
| [ToN_IoT](https://research.unsw.edu.au/projects/toniot-datasets) | Network, IoT and OS telemetry | Multi-domain research; align only genuinely equivalent features. |
| [Stratosphere IoT-23 / CTU-13](https://www.stratosphereips.org/datasets/) | Labeled benign/malicious flow captures | External generalization and drift tests; offline metadata only. |
| Local authorized lab | Warden findings + Zeek JSON + operator scenario log | Primary synchronized paired data for correlation. |
| Local production pilot | Minimized metadata, analyst-reviewed events | Independent held-out evaluation in shadow mode; no publication of raw telemetry. |

Prefer extracting common features from harmonized flow records with consistent capture policy. Pre-extracted CSV feature names/units often differ; do not simply concatenate sources. Do not mix raw packet data with a host-only dataset and claim paired supervision.

## Proposed local dataset: XNG-Lab

1. Obtain written authorization and a scoped, isolated test environment; document monitored sources and exclusions.
2. Collect normal workload across multiple shifts/days/roles: maintenance, backups, updates, web services, and idle periods. Capture network flow metadata and Linux findings with synchronized UTC and explicit lost-event counters.
3. Build safely labeled scenarios in isolated, authorized systems; use benign workload variants and reviewed historical security logs. Record scenario IDs and independent ground truth; do not rely on Warden alerts for labels.
4. Redact payloads, usernames, hostnames, secrets and command-line content at collection where feasible; use scoped pseudonyms and restricted access. Never share sensitive raw PCAP/logs with this public repository.
5. Version manifest: source URL, hashes, capture dates, environment, feature version, exclusions, label provenance, dropped sample count, split group and known limitations.
6. Assign train/validation/locked test by complete capture day, site, session/scenario or device before features/scaling; keep duplicate and correlated records together. Include a separate external source and one held-out organization/environment where possible.
7. Fit preprocessing and baseline on training data only; tune thresholds on validation; report once on locked test. Review missed and false alarms with analysts. Do not balance validation/test artificially.
8. Track drift by site, service and time-of-day. Never silently update a production model based on unreviewed traffic.

## Experiment plan

- B0: static rules / Warden statistics (for host findings; report separately).
- B1: median/MAD baseline (flow windows, implemented in this repo).
- B2: Isolation Forest and a supervised tree baseline after feature alignment.
- B3: temporal model only if independent data and labels justify complexity.
- B4: multi-source incident correlation with evidence and analyst labels.

Measure precision, recall, F1, PR-AUC and false alerts per host/site per day, with confidence intervals and subgroup reporting. Operational metrics: event loss, latency p95/p99, throughput, queue depth, CPU/RSS/disk, recovery and sensor coverage. Accuracy alone is misleading on low-base-rate data. Set acceptance thresholds before testing and record failures. Keep a locked independent test set to measure transfer.

The bundled examples are **fictional**, deliberately tiny, and not suitable for real training. Demo metrics are a software sanity check only.

## R1 collected research evidence

Two pinned secondary academic cohorts were acquired locally; see [provenance](../evidence/data_provenance.json), [experimental results](RESEARCH.md) and the [site-disjoint native dataset builder](LOCAL_DATASET.md). Neither cohort is production traffic or actual paired Warden/Zeek data. The secondary UNSW file was verified byte-for-byte against its Git blob; only fixed line ranges were retrieved from the CIC mirror. No raw dataset or model weights committed. The UNSW-to-CIC reduced-feature transfer experiment failed, so future native captures and genuinely comparable feature semantics are a hard release gate.
