# Local observe-only collector — lab instructions

No cloud and no listening network socket. The collector reads only explicit local regular files supplied by the administrator. It does not configure sensors, capture, probe or control traffic. It can normalize timestamped Warden records and Zeek/Suricata outputs, but the upstream Warden bridge must still be validated with a real isolated sensor configuration.

## Quick demonstration

From repository root, Python 3.10+ (Linux recommended):

```bash
mkdir -p data/local
python -m guardian.service --config examples/collector.json --db data/local/guardian.sqlite --html data/local/dashboard.html --once
python -m guardian.service --db data/local/guardian.sqlite --report-only
```

Open the generated HTML file locally, not on a public server. It is a bilingual, static snapshot (refresh the file to see new output), not an authenticated SOC portal. The sample logs are fictional. To follow growing authorized logs, copy the example config into your own private directory and specify explicit absolute input paths. Remove `--once` to poll continuously; use Ctrl+C to stop.

## Input schemas

- `zeek`: JSON lines with numeric epoch `ts`, `orig_bytes`, `resp_bytes`. These count application-level bytes; Zeek connection timestamp typically represents connection start, not arrival. Only Zeek is accepted for the legacy window model.
- `warden`: project-specific timestamped envelope (legacy).
- `warden-v1`: a local JSON Lines export of single upstream `warden.host-finding.v1` records, matching [the documented contract](https://github.com/SITorch/Warden/blob/5c5381ba68bb69cee84f2dcf8f0225923f607204/docs/CLOUD_INGEST_CONTRACT.md). Requires `source=warden`, `event_time_unix_ms`, event type, severity. Ignores summary, process, host and other details. No HTTP bridge or batching implemented. Contract fixture tested; no live integration.
- `suricata-flow`: EVE flow records with timezone-aware ISO timestamp and flow byte counts. Non-flow EVE records are skipped; raw packet payloads/IPs/evidence details are not persisted. Source byte counts and timestamps are not equivalent to Zeek's; no mixing into Zeek baseline.

## Offline review / source-local baseline

Export only a chosen Zeek source over an explicit start/end (UTC epoch seconds; use whole-minute boundaries for complete buckets):

```bash
python -m guardian.review --db data/local/guardian.sqlite --source zeek-lab --start 0 --end 10000
python -m guardian.review --db data/local/guardian.sqlite --cases --start 0 --end 2000000000
```

Case hints are high/critical Warden findings plus counts of same-site, same-minute flow observations. This is not host attribution or proof of a correlated incident. The query is limited to 1,000 candidate site/minute groups.

Train a *site-local* baseline with independently confirmed normal windows predating the scoring interval (not Warden alert severity). Supply your model and exact Zeek source:

```bash
python -m guardian train examples/benign_windows.jsonl data/local/model.json
python -m guardian.service --config examples/collector.json --db data/local/guardian.sqlite --html data/local/dashboard.html --score-source zeek-lab --model data/local/model.json
```

The example model is fictional, and current example timestamps are intentionally historical; the recent snapshot may be empty. For a real pilot train only from authorized current local benign windows. The runtime snapshot scores retained event-time windows from the previous 60 minutes after a 120-second settlement delay; configurable within bounds. This is provisional because late-arriving logs and retention can change a window. No alerts are stored as confirmed incidents; no action is taken.

## Linux service example (not installed or validated with systemd)

Review `deploy/xng-observe.service.example`, provision a dedicated unprivileged user/group, private state directory and read-only access to the authorized log export files. Adapt `WorkingDirectory`, paths and config; have an administrator review the policy before installation. It has no capabilities and no external network address family, and starts only the collector. Keep Warden observe-only in an isolated VM. Test the service against disposable logs and inspect failures before enabling any continuous pilot.

## Durability and safety boundaries

- Local SQLite WAL + FULL synchronous; events and byte-offset checkpoints committed in one transaction. One service process recommended. Rotations/truncations detectable by inode/size are counted and restart reading the new file from offset zero. An old file can be lost when it rotates with unread backlog, and copy-truncate/rewrite reaching the same size before the next poll may be invisible. Do not claim exactly-once across sources or lossless upstream delivery.
- Bounded per-poll work (1–2,000 chunks, each up to 64 KiB); oversized lines are rejected once, incomplete final lines retried. Malformed, skipped and inaccessible records are counted.
- Logical retention caps retained rows, not disk bytes; WAL growth, filesystem quota and log rotation remain operator responsibilities. Private state and directory ownership are required, even when source symlinks are refused on supporting Linux. Do not point inputs or outputs at untrusted directories. No RBAC, TLS, distributed enrollment, encrypted retention or remote ingestion yet.
- State `readable` means the last local read succeeded, not that a sensor is online. Inspect poll timestamps, lag and upstream-specific counters; true upstream loss/coverage are not known.
- Short synthetic throughput and process recovery tests are evidence only for the exercised local collector paths. The 24-hour and 7-day tests are not run; see [validation](VALIDATION_R1.md).

## Preparation for 24-hour/168-hour monitoring

Start an authorized local collector with an agreed workload and note the PID. The qualifier reads only that PID's Linux resource counters and aggregate local SQLite health. Specify acceptance thresholds *before* a run. Example initial lab targets (adapt with the operator; no Warden CPU implication):

```bash
python scripts/qualify.py --pid COLLECTOR_PID --db data/local/guardian.sqlite --output data/qualification-24h --duration 86400 --interval 10 --cpu-limit 15 --rss-limit-mib 256 --lag-limit 1048576 --stale-limit 60
```

For 168 hours use duration 604800. Each run writes private JSONL samples and a gate summary with no payloads/identifying source names. It fails the measured local gate on missing or changed PID, unreadable sources, stale polling, new read failures, CPU/RSS/lag over budget, or short duration. It does not measure source loss, sensor CPU, or network efficacy; pair it with upstream instrumentation, independently generated ground truth and a written workload protocol. A 3-second idle fixture smoke passed; 24h/168h were not performed.
