# XNG-Lab independently labeled dataset builder

This is the foundation of the native dataset pipeline, not a collected dataset. For authorized labs, export complete event-time windows with an explicit Zeek source using `guardian.review`. Keep inputs inside private storage. A separate analyst supplies labels from independent scenario evidence, not from Warden severity, the model's score or automatic rules. Unknown windows remain unlabeled.

Prepare a JSON manifest with one entry per capture, each containing exactly:
```json
{
  "captures": [
    {
      "capture_id":"lab-train-001",
      "site":"site-a",
      "partition":"train",
      "windows":"site-a-windows.jsonl",
      "labels":"site-a-analyst-labels.jsonl",
      "label_provenance":"restricted analyst record reference",
      "sensor_version":"pinned sensor artifact and export config",
      "start_minute":100000,
      "end_minute":100100
    }
  ]
}
```

Provide separate captures for **training, validation and test**; site IDs must not cross partitions. Labels contain only independent reviewed values:
```json
{"site":"site-a","minute":100000,"label":"benign"}
{"site":"site-a","minute":100001,"label":"anomaly"}
```

Use chronological source-local training separately for the existing per-site window baseline; this site-disjoint corpus is intended for future transferable models.

```bash
python -m research.local_dataset data/private/manifest.json data/private/prepared-v1
```

The builder requires all three partitions, rejects overlapping site/minutes and reused capture IDs, rejects pre-labeled windows and labels for nonexistent windows, hashes inputs and rechecks source bytes, excludes unlabeled rows, saves per-partition counts/hashes and label provenance. It does **not** certify analyst labels, upstream completeness, capture time correctness, near-duplicate leakage or cross-site comparability. Do not publish the private manifest, labels or windows. Never treat missing data as benign.
