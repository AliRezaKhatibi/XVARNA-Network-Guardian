# R2-Web: offline HTTP telemetry foundation

The new standalone module aggregates normalized JSON access logs by UTC minute and HTTP status class. Configure authorized web servers or an offline converter to emit timestamp (ISO 8601 with timezone) and integer status. Raw Apache/Nginx combined formats are not supported yet.

```python
from guardian.web_telemetry import summarize
with open("access.jsonl", encoding="utf-8") as source:
    result = summarize(source)
```

No IP, URL, headers or cookies are retained in the output. Use bounded capture files; memory grows with distinct minute windows. Oversized records are rejected after reading. Counts are not attack labels or detection results. No live collector integration, server configuration validation or production qualification yet.

Four isolated unit tests passed locally on the module and test logic; repository-wide integration has not been executed in that environment. Next gates: real authorized log fixtures, bounded streaming integration, independent labels, external evaluation and 24-hour soak.
