# Architecture and data boundaries

## Target architecture (planned)

- Linux Warden sensors (observe-only) for host context and process attribution; passive Zeek flow records for network visibility; later, authorized firewall/SIEM/syslog metadata.
- Local collector with authenticated enrollment, bounded queues, backpressure, deduplication, event-time windows and explicit health.
- Versioned common schema inspired by [OCSF](https://ocsf.io/) (not presently OCSF compliant); preserve distinctions between observations, findings and verified incidents.
- Local time-series/event store with retention, scoped access, encryption and audit; no raw traffic/payload persistence by default.
- Rule/behavior/model engines; explainability, confidence and event evidence.
- Local bilingual SOC console (planned); operator acknowledges, investigates and labels, does not execute automatic network changes.
- Independent health plane, signed update plan, rollback, offline dependencies and service supervision.

## Implemented offline contracts (schema 1)

The only input formats currently supported are local JSON Lines. Each must be an object. Input data must already have been authorized and minimized.

- Zeek conn log JSON: numeric epoch seconds `ts`, `orig_bytes`, `resp_bytes`. These count application payload bytes according to Zeek semantics, not wire bytes. Missing counts are rejected rather than fabricated. Output contains site, source, kind, event time and byte counts (no endpoints retained).
- Warden envelope: `{"ts":1760000000,"finding":{"event_type":"endpoint:network_connect","severity":"medium"}}`. Envelope timestamp is the observed event/collection timestamp supplied by the operator's export adapter, not invented by Guardian. This envelope is a project convention, not a verified native Warden export. Only event type and severity are retained to support a separate review pipeline; Warden records do not become flow rows.
- Window rows: `schema:1, site, minute` (epoch minute), `flows, orig_bytes, resp_bytes` nonnegative integer counts. Each row represents observed connections reported within a minute. Empty minutes are absent, **not evidence of no traffic**. `label` optional for evaluation; only independently labeled benign rows are accepted for training. Windows currently represent aggregate site traffic; they do not track individual hosts or services.
- Model: JSON median and scaled MAD for three `log1p` transformed window features, fixed threshold (default 6). Scores are differences in units of robust spread, not probabilities. This baseline does not classify attacks; a large score means departure from the baseline. Training enforces one site; scoring rejects mismatched sites to prevent silent cross-site application.

Offline aggregation holds distinct windows in memory and requires a bounded input file; it is not streaming infrastructure. No privileges or network access required.

## Privacy and safety

No shell/tool calls from input records, no arbitrary execution, no capture, no active probing, no enforcement. Real-time collector and deployment are separate future gates. Maintain a human review step, least-privilege service identities, explicit loss metrics, and local secret handling before any live pilot.

## R1 extension — local continuous file monitoring

See [DEPLOYMENT.md](DEPLOYMENT.md) for four supported adapter inputs, exact local file poller, bounded SQLite retention/cursor, generated bilingual HTML and an optional single-source provisional scoring snapshot. These are local services and offline review tools, not distributed authenticated ingestion. Suricata byte semantics are deliberately not mixed with Zeek's. Case hints describe same-site/minute co-occurrence only. Research flow-level classifiers are evaluated separately from the deployed-style robust minute-window baseline.
