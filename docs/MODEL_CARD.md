# Model card · XNG research v1

**Intended use:** reproducible academic research on authorized network-flow telemetry. Binary label 0=benign, 1=source dataset attack label. No automatic blocking, exploitation, identity attribution or production decision use.

**Candidate models:** five-feature RF; extended RF; Extra Trees; Histogram Gradient Boosting; MLP; XNG-FusionNet; XNG-FusionNet fixed-half gate. The selected candidate is Histogram Gradient Boosting, based solely on validation recall subject to the 1% validation FPR constraint. See [training protocol](TRAINING.md) and [metrics](../evidence/training_v1_results.json).

**Input:** numeric flow-level source contract `xng.extended-flow-v1` in exact order of `training.data.FEATURES`; all values finite and nonnegative. Fitted preprocessor is required. This is not the native Guardian window schema, and no mapping is asserted. Five-feature RF uses the first five transformed columns.

**Weights:** locally produced model archives, no public distribution of the third-party-data-derived weights in this release. FusionNet NPZ archives contain only float32 arrays; load with `allow_pickle=False` via `FusionNet.load`. Baseline joblib is executable serialization: never load unknown files. Validate manifest hashes and obtain trusted artifacts; a hash does not establish authenticity. Baseline reload tolerance is 1e-12 because parallel floating-point reduction can differ in the last bits. The numeric NPZ predictions were compared exactly. Do not copy artifact files into a public repo.

**Known limitations:** subset from a secondary academic source, duplicate and label-conflict filtering changes distribution; one seed; no independent capture/time/site identifiers; rates/TTL can proxy lab conditions; selected model does not detect all attacks, and observed source-internal FPR exceeds target. Existing external three-feature experiment failed. Extended models have not been independently evaluated across environments. No live collector accuracy, per-attack generalization or 24h safety/performance evidence. Research terms of underlying data must be respected before commercial use.

**Verification:** all seven weights saved and reloaded locally during the actual run; full metrics and artifact SHA-256/byte counts are recorded in evidence. The code can regenerate equivalent experiment artifacts, but numerical determinism across different BLAS builds, sklearn versions and CPU platforms is not guaranteed. 
