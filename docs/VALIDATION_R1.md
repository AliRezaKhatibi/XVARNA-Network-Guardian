# R1 validation record — 2026-12-23

| Gate | Result | Boundary |
|---|---|---|
| Local unit tests | PASS (25) | Python 3.12.16; optional research dependencies present |
| Source-normalization + SQLite local demo | PASS | Fictional Warden native contract, Zeek and Suricata fixtures; repeated poll retained five without duplicating |
| CLI output collision check | PASS | Rejected report destination equal to an input log |
| E01 real research dataset experiment | EXECUTED | Secondary 30k UNSW-NB15 subset, not field data |
| E02 cross-source experiment | FAILED TRANSFER | Independent 10k CIC sample; no retuning; external F1 was extremely low |
| Short collector stress | PASS ACCOUNTING | 135,000 fictional valid events, 32.826 s, 15 rejected + 15 intentionally skipped, 125,000 retention removals, six SQLite reopens, one drained rotation, no residual lag |
| Controlled process recovery | PASS ACCOUNTING | See JSON artifact, single forced termination and restart in a temporary directory |
| Browser render test | NOT RUN | HTML generated and escaping tested, but browser binary unavailable in executor |
| Actual Warden kernel / live bridge | NOT RUN | No privileged sensor deployment; documented JSON fixture only |
| Local systemd deployment | NOT RUN | Example file only |
| 24-hour / seven-day soak | NOT RUN | No production claim |

Short collector exercise measured 4,112.55 accepted events/s including sleep, batch p95 13.15 ms, 8.51% of one core (process CPU including generator), 16,568 KiB Linux peak RSS. These are local synthetic **batch** numbers, not actual network throughput, endpoint Warden CPU, end-to-end event latency or production capacity.

Commands:
```bash
python -m unittest discover -s tests -v
PYTHONPATH=. python scripts/collector_stress.py --cycles 300 --records 150 --output data/stress.json
python scripts/service_recovery.py --output data/recovery.json
```

See [short exercise](../evidence/collector_short_exercise.json), [process recovery](../evidence/collector_process_recovery.json), [benchmark](RESEARCH.md). Raw real datasets and fitted weights are not in the repository. No production deployment or network traffic was accessed.

A Linux read-only local resource qualifier is now implemented and its 3-second idle fixture smoke test passed ([summary](../evidence/qualifier_smoke.json)). The smoke used permissive CPU/RSS gates and proves script execution only. The real 24-hour/168-hour workload, resource thresholds and upstream coverage gates remain unexecuted.
