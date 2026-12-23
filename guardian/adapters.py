"""Minimized local export adapters; no live capture or network requests."""
from datetime import datetime
from .core import normalize, count, timestamp, site_id, SCHEMA

SOURCES = ("zeek", "warden", "warden-v1", "suricata-flow")

def adapt(row, source, site):
    if not isinstance(row, dict):
        raise ValueError("expected object")
    if source in ("zeek", "warden"):
        return normalize(row, source, site)
    if source == "warden-v1":
        if row.get("schema_version") != "warden.host-finding.v1" or row.get("source") != "warden":
            raise ValueError("unsupported Warden schema")
        ms = count(row.get("event_time_unix_ms"))
        result = normalize({"ts": ms / 1000, "finding":row}, "warden", site)
        return {**result, "source":"warden-v1"}
    if source == "suricata-flow":
        if not isinstance(row.get("event_type"),str) or not row["event_type"]:
            raise ValueError("missing EVE event_type")
        if row.get("event_type") != "flow":
            # Other EVE record types are outside this adapter, not malformed.
            return None
        flow = row.get("flow")
        if not isinstance(flow, dict):
            raise ValueError("missing flow")
        value = row.get("timestamp")
        if not isinstance(value, str) or len(value) > 64:
            raise ValueError("missing timestamp")
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError("timestamp needs timezone")
        return {"schema":SCHEMA,"site":site_id(site),"ts":timestamp(dt.timestamp()),
                "source":"suricata-flow","kind":"flow","orig_bytes":count(flow.get("bytes_toserver")),
                "resp_bytes":count(flow.get("bytes_toclient"))}
    raise ValueError("unknown source")
