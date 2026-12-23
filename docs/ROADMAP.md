# Research roadmap and release gates

The project uses evidence-based release stages rather than an invented completion percentage.

| Stage | Outputs | Exit criterion |
| --- | --- | --- |
| R0 Foundation | Source audit, architecture, synthetic fixtures, offline adapters and robust baseline | Local tests pass; explicit limitations |
| R1 Sensor pilot | Pinned upstream artifact, isolated observe-only Linux test, actual export adapter, Zeek capture contract | Measured event attribution and coverage; no automatic response |
| R2 Data engineering | Manifest, lab data, public benchmark adapters, de-identification, chronological/group split | Data quality and leakage audit; locked external test |
| R3 Models | Rules, robust baseline, Isolation Forest, supervised trees, temporal candidates | Pre-registered PR-AUC, per-class recall, alert load, reproducible comparison |
| R4 Local backend | Authenticated ingest, bounded durable buffering, storage, alert grouping, operator feedback | Load, loss, RBAC, backup and recovery tests |
| R5 SOC console | Persian/English UI, local reports, case timeline, audit and export | Operator usability and accessibility tests |
| R6 Qualification | Linux kernel matrix, 24-hour then 7-day observation tests, crash/restart, resource gates | Measured CPU, memory, lag, loss, availability; no silent drop; independent test evidence |
| R7 Pilot and release | Authorized limited deployment, signed builds, update/rollback, model/dataset cards, security review | Independent operator review and acceptance; document remaining limitations |

Suggested planning estimate for a small experienced team: R1–R3 4–8 weeks, R4–R5 6–10 weeks, R6–R7 4–8 weeks; revise after lab capacity and data access are known. Not a commitment.

### Initial target gates for a small pilot (proposed, unmeasured)

- 24 h then 168 h observe-only soak under a documented workload.
- CPU measured as fraction of one vCPU (initial target mean ≤15% for endpoint sensor; backend separate).
- No unreported loss; report the actual end-to-end loss rate and p95/p99 processing latency against agreed budgets; never infer zero loss solely from a kernel counter.
- Failed or skipped checks remain distinct; freeze model and thresholds before locked test.
- No high-severity automatic enforcement in this research release.

## R1 update, 2026-12-23

| Workstream | Latest state |
|---|---|
| R0 / initial prototype | Local tests passed |
| R1 | Documented native Warden fixture, Zeek and Suricata adapters implemented; real sensor/export validation open |
| R2 | Two published academic cohorts retrieved locally, manifests and split audit; native label joining builder fixture-tested; actual native captures open |
| R3 | E01 comparison executed, E02 transfer **failed**; no production model selected |
| R4–R5 | Local file monitor, SQLite, provisional evidence review, bilingual static HTML implemented; authenticated fleet ingest and full interactive SOC open |
| R6 | Short synthetic stress + one controlled process recovery exercised; actual 24-hour/168-hour qualification open |
| R7 | Not started |

Next engineering gate: isolated Warden observe-only VM and independently authorized synchronized Zeek/Warden capture. Pair labels with verified events, measure source loss, align flow feature units and repeat external evaluation before bringing classification into a live application.
