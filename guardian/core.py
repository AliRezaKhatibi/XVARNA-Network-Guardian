"""Strict, minimal telemetry transformations and offline robust baseline."""
import json
import math
import statistics
from collections import defaultdict

FEATURES = ("flows", "orig_bytes", "resp_bytes")
SEVERITIES = {"info", "low", "medium", "high", "critical"}
SCHEMA = 1

def site_id(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or not all(c.isascii() and (c.isalnum() or c in "-_.") for c in value):
        raise ValueError("invalid pseudonymous site id")
    return value

def count(value):
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise ValueError("expected nonnegative integer count")
    return value

def timestamp(value):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 253402300799:
        raise ValueError("expected finite epoch seconds")
    return value

def read_rows(stream):
    for line_no, line in enumerate(stream, 1):
        if not line.strip():
            continue
        if len(line) > 1024 * 1024:
            raise ValueError(f"line {line_no}: exceeds size limit")
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("expected JSON object")
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"line {line_no}: malformed record") from exc
        yield row

def normalize(row, source, site):
    base = {"schema": SCHEMA, "site": site_id(site), "ts": timestamp(row.get("ts")), "source": source}
    if source == "zeek":
        return {**base, "kind": "flow", "orig_bytes": count(row.get("orig_bytes")),
                "resp_bytes": count(row.get("resp_bytes"))}
    if source == "warden":
        f = row.get("finding")
        if not isinstance(f, dict):
            raise ValueError("expected timestamped Warden finding envelope")
        event = f.get("event_type")
        if not isinstance(event, str) or len(event) > 128 or not event.startswith("endpoint:") or not all(c.isascii() and (c.isalnum() or c in ":_-") for c in event):
            raise ValueError("invalid Warden event_type")
        severity = f.get("severity")
        if not isinstance(severity, str) or severity not in SEVERITIES:
            raise ValueError("unknown severity")
        return {**base, "kind": "finding", "event_type": event, "severity": severity}
    raise ValueError("unsupported source")

def windows(events):
    buckets = defaultdict(lambda: [0, 0, 0])
    for event in events:
        if event.get("schema") != SCHEMA or event.get("kind") != "flow" or event.get("source") != "zeek":
            raise ValueError("window input must be normalized Zeek flows")
        key = (site_id(event.get("site")), int(timestamp(event.get("ts")) // 60))
        if key not in buckets and len(buckets) >= 100000:
            raise ValueError("window limit exceeded; partition the offline input")
        bucket = buckets[key]
        for i, v in enumerate((1, count(event.get("orig_bytes")), count(event.get("resp_bytes")))):
            bucket[i] = count(bucket[i] + v)
    for (site, minute), values in sorted(buckets.items()):
        yield {"schema": SCHEMA, "site": site, "minute": minute, **dict(zip(FEATURES, values))}

def vector(row):
    if row.get("schema") != SCHEMA:
        raise ValueError("unsupported schema")
    site_id(row.get("site"))
    count(row.get("minute"))
    return [math.log1p(count(row.get(key))) for key in FEATURES]

def train(rows, threshold=6.0):
    if type(threshold) not in (int, float) or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be positive and finite")
    vals, site, seen = [], None, set()
    for row in rows:
        if row.get("label") != "benign":
            raise ValueError("training requires independently labeled benign rows")
        v = vector(row)
        s = row["site"]
        if site is not None and site != s:
            raise ValueError("train one model per site")
        site = s
        if row["minute"] in seen:
            raise ValueError("duplicate training minute")
        seen.add(row["minute"])
        vals.append(v)
        if len(vals) > 100000:
            raise ValueError("training window limit exceeded")
    if len(vals) < 10:
        raise ValueError("at least 10 benign windows required; not a production sufficiency criterion")
    center, spread = [], []
    for col in zip(*vals):
        med = statistics.median(col)
        mad = statistics.median(abs(x-med) for x in col)
        center.append(med)
        spread.append(max(0.1, 1.4826 * mad))
    return {"schema": SCHEMA, "algorithm": "log1p_median_mad_v1", "site": site,
            "features": list(FEATURES), "center": center, "spread": spread,
            "threshold": threshold, "training_windows": len(vals), "last_training_minute": max(seen)}

def score(model, row):
    vals = vector(row)
    if (model.get("schema") != SCHEMA or model.get("algorithm") != "log1p_median_mad_v1"
            or model.get("features") != list(FEATURES) or model.get("site") != row["site"]):
        raise ValueError("incompatible model or site")
    if row["minute"] <= count(model.get("last_training_minute")):
        raise ValueError("scoring requires windows later than training")
    center, spread, threshold = model.get("center"), model.get("spread"), model.get("threshold")
    if not isinstance(center, list) or not isinstance(spread, list) or len(center) != len(FEATURES) or len(spread) != len(FEATURES):
        raise ValueError("invalid model dimensions")
    if any(type(x) not in (float, int) or not math.isfinite(x) or abs(x) > 100 for x in center + spread):
        raise ValueError("invalid model values")
    if any(x < 0.1 for x in spread) or type(threshold) not in (float, int) or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("invalid spread or threshold")
    parts = {k: abs(x-c)/s for k,x,c,s in zip(FEATURES,vals,center,spread)}
    maximum = max(parts.values())
    return {"schema":SCHEMA, "site":row["site"], "minute":row["minute"],
            "score":maximum, "alert":maximum >= threshold,
            "feature_scores":parts, "interpretation":"behavioral departure, not a verified threat"}

def evaluate(model, rows):
    tp=fp=tn=fn=0
    seen=set()
    for row in rows:
        if row.get("label") not in {"benign", "anomaly"}:
            raise ValueError("evaluation needs explicit benign/anomaly labels")
        if row.get("minute") in seen:
            raise ValueError("duplicate evaluation minute")
        seen.add(row.get("minute"))
        alert = score(model,row)["alert"]
        actual = row["label"] == "anomaly"
        if actual and alert: tp+=1
        elif actual: fn+=1
        elif alert: fp+=1
        else: tn+=1
    if not seen:
        raise ValueError("empty evaluation")
    div=lambda a,b: a/b if b else None
    return {"n": len(seen), "tp":tp, "fp":fp, "tn":tn, "fn":fn,
            "precision":div(tp,tp+fp), "recall":div(tp,tp+fn),
            "f1":div(2*tp,2*tp+fp+fn), "false_positive_rate":div(fp,fp+tn)}
