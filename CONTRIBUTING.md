# Contributing

1. Open a focused issue with motivation and evidence; never include private organizational logs.
2. Add or modify a small test using synthetic or shareable sanitized metadata.
3. Run `python -m unittest discover -s tests -v` and `python -m guardian demo`.
4. Document any changes to schema, feature version, model fit or data handling. Distinguish simulated, test, measured and planned results.
5. Submit a pull request with test results, limitations, and attribution. Do not claim real-world accuracy from the demo. No live probing or automatic enforcement is accepted as part of this prototype.
