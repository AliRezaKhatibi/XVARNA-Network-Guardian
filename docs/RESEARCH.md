# Research evidence — 2026-12-23

## Decision R-01: data-driven but observe-first

The Warden base remains a Linux endpoint telemetry producer, not a model that can simply be fine-tuned. A network flow classifier and an endpoint finding correlator require different data and independent labels. The deployed-style local prototype currently uses a *site-specific minute-window* robust baseline, whereas the following experiments fit *individual flow* features with laboratory data. **Do not substitute these experimental classifiers for an operational model.**

### Experiment E01 — five-feature source-internal comparison

Source: complete 30,000-row secondary academic UNSW-NB15 subset from NYU, exactly matched to its Git blob. Dataset raw bytes are not committed. See [provenance](../evidence/data_provenance.json).

- Input features: duration, source/destination packet counts, source/destination byte counts. Label and attack category are not features.
- Log1p transformation; deduplicate exact feature tuples and discard contradictory labels. This removes 1,203 contradictory rows and 5,548 duplicates, leaving 23,249 rows.
- Deterministic feature-tuple hash split, 13,863 train / 4,705 validation / 4,681 test. Because no original session/site/time metadata are present, this does not establish chronological or scenario independence.
- Supervised candidates use train only; robust baseline and Isolation Forest use only benign training data. Threshold frozen using empirical validation FPR at or below 5%; no external tuning.
- Fixed seed 42. The dataset prevalence is artificially balanced before dedup. Precision/F1 here cannot be transported into low-base-rate production traffic.

| Model | AP | ROC-AUC | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Median/MAD | .5503 | .5813 | .6110 | .1002 | .1722 | .0526 |
| Isolation Forest | .5112 | .5318 | .5657 | .0875 | .1515 | .0553 |
| Logistic regression | .6245 | .7310 | .6516 | .1291 | .2155 | .0569 |
| Random Forest | .9559 | .9650 | .9281 | .7816 | .8486 | .0499 |
| MLP | .9197 | .9368 | .9167 | .6090 | .7318 | .0456 |

![Experimental test comparison](assets/benchmark.svg)

[Machine-readable results, confusion matrices and timings](../evidence/unsw_30k_benchmark.json). The MLP is a small two-hidden-layer neural baseline, not a novel deep architecture. No hyperparameter search, calibrated probability or confidence interval was claimed.

### Experiment E02 — cross-source transfer stress test

UNSW source data + a fixed 10,000-row cohort from a separate published CICIDS2017 Friday morning CSV mirror. Only duration in seconds and forward/backward packet counts are used, because cross-source byte definitions are uncertain. The CIC duration field is converted from microseconds; packet direction, termination and flow extraction may still differ. The external sample contains 9,873 benign records and 127 Bot-labeled records. It preserves duplicates and labels as published, including 2,643 repeated three-feature tuples and 165 rows with ambiguous three-feature tuples.

Models were fit and thresholds selected solely on the UNSW reduced-feature training/validation split (21,790 retained after the reduced-feature conflict and duplicate audit). The external cohort was not used for fit, threshold tuning or model selection.

| Model | UNSW internal F1 | External CIC F1 | External recall | External FPR |
|---|---:|---:|---:|---:|
| Median/MAD | .1652 | .00087 | .0079 | .2211 |
| Isolation Forest | .0802 | .00074 | .0079 | .2610 |
| Logistic regression | .1815 | .02766 | .2677 | .2327 |
| Random Forest | .6904 | 0 | 0 | .2613 |

![Cross-source test comparison](assets/transfer.svg)

[Machine-readable transfer results](../evidence/unsw_to_cic_transfer.json).

**Decision: FAILED transfer.** The 3-feature Random Forest did not detect any of the 127 positives in the external cohort, with 2,580 benign rows flagged. This is a failure of this restricted transfer experiment, not evidence that all Random Forests fail. It motivates source-specific feature definitions, a synchronized local dataset, validation of labels, and external evaluation. Never silently trade away recall to claim a low FPR.

Neither experiment is a production model qualification. The external source is an uncorrected secondary mirror cohort from one file, not a representative external organization or the full CIC dataset; published CICIDS2017 data-quality issues matter. E02 is distinct from E01: fewer features, different exact-feature dedup and splits.

## Reproduce privately

Retrieve the pinned source CSVs yourself from the mirrors in [data provenance](../evidence/data_provenance.json) (original official sources also linked). Verify the UNSW SHA-256 and complete Git blob SHA-1; the CIC prototype uses only row ranges and verifies the extracted sample hash. Do not upload raw data or fitted checkpoints.

```bash
python -m venv .venv
# Activate environment for your shell
pip install -r research/requirements.txt
python research/extract_cic_sample.py data/Friday-WorkingHours-Morning.pcap_ISCX.csv data/cic_friday_morning_sample.csv
python -m research.benchmark data/UNSW_NB15_balanced_30k.csv data/benchmark.json
python -m research.transfer data/UNSW_NB15_balanced_30k.csv data/cic_friday_morning_sample.csv data/transfer.json
```

All dependencies for these research scripts are separate from the monitoring runtime. The official UNSW publisher describes academic research use and a distinct commercial-use arrangement; these academic experiments do not authorize commercial data/weight distribution.

## Selected references and engineering decisions

- Moustafa & Slay (2015), [UNSW-NB15: a comprehensive data set for network intrusion detection systems](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Source dataset identity and scope.
- Sharafaldin, Lashkari & Ghorbani (2018), [Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization](https://www.unb.ca/cic/datasets/ids-2017.html). Dataset and source capture context.
- Engelen, Rimmer & Joosen (2021), [Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study](https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html). Corrected flow extraction and label quality make original-mirror results provisional.
- Arp et al. (2022), [Dos and Don'ts of Machine Learning in Computer Security](https://www.usenix.org/conference/usenixsecurity22/presentation/arp). Avoid leakage, biased datasets, inflated metrics and misleading validation.
- [COMIDDS NF-UQ-NIDS](https://fkie-cad.github.io/COMIDDS/content/datasets/nf_uq_nids/): standardized NetFlow research for future truly harmonized cross-source evaluation.
- [Zeek conn log documentation](https://docs.zeek.org/en/current/tutorial/logs.html) and [Suricata EVE flow documentation](https://docs.suricata.io/en/suricata-6.0.20/output/eve/eve-json-format.html). Source contracts are distinct.
