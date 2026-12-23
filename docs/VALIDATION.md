# Prototype validation — 2026-12-23

Local environment: Python 3.12.16; no third-party dependencies. Executed `python3 -m unittest discover -s tests -v`: **9 passed, 0 failed**.

Executed `python3 -m guardian demo`: 120 fictional benign training windows; 80 fictional chronological test windows, 11 deliberately amplified anomalies, 69 benign; TP=11, FP=0, TN=69, FN=0. This verifies the synthetic example and is **not** a performance or effectiveness claim. The generated anomalies are deliberately separable, the features are synthetic, and there is no independent real-world test.

Also ran the complete example CLI chain: normalize Zeek and timestamped Warden envelope, aggregate windows, train the example model and score later example windows. All commands completed. The two example scores were flagged as behavioral departures; no true threat labels are attached to these examples.

Not run: upstream kernel build/attachment, actual Warden export interoperability, public dataset download, real-data model fit, network load, 24-hour soak, penetration or production qualification. Document future measured results here with artifacts and versions.
