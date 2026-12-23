# Research data

This repository ships the exact provenance manifest, deterministic acquisition/validation code and notebooks, not third-party raw datasets or fitted weights. Use the academic datasets for permitted research. UNSW's official dataset is offered free for academic research; obtain appropriate terms for commercial use. Source links and limits are in [manifest.json](manifest.json).

| Cohort | Records | Purpose |
| --- | ---: | --- |
| NYU's balanced UNSW-NB15 secondary subset | 30,000 | Source-internal supervised training |
| CICIDS2017 Friday morning fixed sample | 10,000 (127 Bot) | External transfer stress test, not training |

From the root after installing training dependencies:

```bash
python -m training.fetch_data --dataset all
# Or if you already have the exact CSVs in data/:
python -m training.fetch_data --offline
# Or copy verified CSVs from a private extracted bundle:
python -m training.fetch_data --offline --source-dir /path/to/bundle/data
```

The downloader uses pinned Git commits, verifies the UNSW CSV SHA-256, verifies the whole CIC source Git blob and extracts the same ten line ranges, then verifies the sample SHA-256. It does not silently substitute files. Internet access is needed for downloads; the offline route needs exact data already on disk. A complete CIC source fetch may be tens of MB. The network-download path has not been exercised in the restricted build environment; the offline verification was executed. These are laboratory cohorts, not customer traffic, and cannot establish local accuracy.

For independently labeled and privacy-minimized native telemetry see [LOCAL_DATASET.md](../docs/LOCAL_DATASET.md).
