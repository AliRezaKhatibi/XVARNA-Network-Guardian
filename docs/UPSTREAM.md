# Upstream evidence review — 2026-12-23

Pinned review: [SITorch/Warden main 5c5381b](https://github.com/SITorch/Warden/commit/5c5381ba68bb69cee84f2dcf8f0225923f607204). This is a source review, not an independent build or kernel test.

| Topic | Evidence and design implication |
|---|---|
| Sensor | Rust and CO-RE eBPF, 51 logical programs plus 3 ABI variants, attach coverage depends on host features. |
| Scope | Linux host/endpoint detection, not all network traffic across uninstrumented hosts. Add passive flow telemetry. |
| Anomaly engine | [anomaly.rs](https://github.com/SITorch/Warden/blob/5c5381ba68bb69cee84f2dcf8f0225923f607204/src/anomaly.rs): streaming statistics plus novel executable tracking. Not a pretrained neural model. Keep as baseline, don't replace before comparison. |
| Export | [README](https://github.com/SITorch/Warden/blob/5c5381ba68bb69cee84f2dcf8f0225923f607204/README.md) and SIEM formatter describe findings and integration paths. The actual live export contract remains to be verified. |
| Qualification | README reports 119 harness checks: 115 PASS, 0 FAIL, 4 SKIP. Upstream documents **failed 24 h CPU gate**, 18.45% of one vCPU vs 15% budget. No production qualification; verify exact artifacts and host configuration independently. |
| Response | Optional controls default off. This companion has no response path. |
| Upstream cloud | Proprietary service not part of this source; develop a distinct local backend. |

Canonical [limitations](https://github.com/SITorch/Warden/blob/5c5381ba68bb69cee84f2dcf8f0225923f607204/docs/release/WARDEN_FINAL_KNOWN_LIMITATIONS.md). [Technical reference](https://github.com/SITorch/Warden/blob/5c5381ba68bb69cee84f2dcf8f0225923f607204/README_TECHNICAL_REFERENCE.md).

## Integration strategy

Pin a verified upstream RC/commit and artifacts in lab, run observe-only in a disposable Linux VM, verify actual supported exports and loss counters, compare events to independently captured ground truth, then implement an adapter for that exact export. Warden remains separate; no upstream code or binaries are included. Preserve upstream copyright and license in any future redistribution.
