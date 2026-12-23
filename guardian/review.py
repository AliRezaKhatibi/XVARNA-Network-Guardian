"""Offline case hints and single-source Zeek window export from retained local data."""
import argparse
import json
import sqlite3
from pathlib import Path
from .core import windows, site_id, score, count, timestamp

def open_readonly(path):
    if not path.is_file() or path.is_symlink(): raise ValueError("invalid local database")
    conn=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    return conn

def export_windows(conn,source_id,start,end):
    site_id(source_id);count(start);count(end)
    if start>=end:raise ValueError("invalid interval")
    row=conn.execute("SELECT kind,site FROM sources WHERE id=?",(source_id,)).fetchone()
    if row is None or row["kind"]!="zeek":raise ValueError("select exactly one Zeek source")
    # Output is unlabeled. It reflects retained events, not full coverage.
    cur=conn.execute("SELECT payload FROM events WHERE source_id=? AND kind='flow' AND observed>=? AND observed<? ORDER BY observed,seq",
                     (source_id,start,end))
    return windows(json.loads(r["payload"]) for r in cur)

def case_hints(conn,start,end):
    count(start);count(end)
    if start>=end:raise ValueError("invalid interval")
    # Aggregate only high/critical Warden findings, with per-site nearby flow observations.
    # No causal attribution, no endpoint identity, no duplicate-source totals.
    rows=conn.execute("""SELECT s.site,CAST(e.observed/60 AS INTEGER) AS minute,
                       count(*) AS findings
                       FROM events e JOIN sources s ON s.id=e.source_id
                       WHERE e.kind='finding' AND e.observed>=? AND e.observed<?
                       AND json_extract(e.payload,'$.severity') IN ('high','critical')
                       GROUP BY s.site,minute ORDER BY minute DESC,s.site LIMIT 1000""",(start,end))
    for row in rows:
        flow=[dict(r) for r in conn.execute("""SELECT e.source_id,count(*) AS records FROM events e JOIN sources s
             ON s.id=e.source_id WHERE e.kind='flow' AND s.site=? AND e.observed>=? AND e.observed<?
             GROUP BY e.source_id ORDER BY e.source_id""",(row["site"],max(start,row["minute"]*60),min(end,(row["minute"]+1)*60)))]
        yield {**dict(row),"nearby_flow_observations":flow,"interpretation":"same-site time co-occurrence only; analyst review needed; coverage unknown"}

def score_recent(conn, source_id, model, now, lookback_minutes=60, settle_seconds=120):
    """Provisional, read-only snapshot of retained completed minute buckets."""
    if type(lookback_minutes) is not int or not 1<=lookback_minutes<=1440:
        raise ValueError("invalid lookback")
    if type(settle_seconds) is not int or not 0<=settle_seconds<=3600:
        raise ValueError("invalid settle delay")
    if not isinstance(model,dict):
        raise ValueError("invalid model")
    trained=count(model.get("last_training_minute"))
    end=int((timestamp(now)-settle_seconds)//60)*60
    start=max(0,end-lookback_minutes*60,(trained+1)*60)
    if start>=end: return []
    return list(score(model,row) for row in export_windows(conn,source_id,start,end))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,type=Path);parser.add_argument("--start",type=int,required=True)
    parser.add_argument("--end",type=int,required=True);parser.add_argument("--source")
    parser.add_argument("--model",type=Path);parser.add_argument("--cases",action="store_true")
    args=parser.parse_args()
    if args.cases and (args.source or args.model):parser.error("cases cannot accept a source or model")
    if not args.cases and not args.source:parser.error("--source required for windows")
    conn=open_readonly(args.db)
    try:
        # Keep a consistent retained snapshot throughout this explicit, bounded query.
        conn.execute("BEGIN")
        model=json.loads(args.model.read_text(encoding="utf-8")) if args.model else None
        if model is not None and not isinstance(model,dict):raise ValueError("invalid model")
        rows=case_hints(conn,args.start,args.end) if args.cases else export_windows(conn,args.source,args.start,args.end)
        for row in rows:print(json.dumps(score(model,row) if model is not None else row,allow_nan=False))
    finally:conn.close()

if __name__=="__main__":main()
