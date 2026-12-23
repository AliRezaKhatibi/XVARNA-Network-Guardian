"""Read-only, Linux local collector resource/health observation; not upstream delivery proof."""
import argparse
import json
import os
import sqlite3
import time
from pathlib import Path

def proc_metrics(pid):
    # /proc stat includes a parenthesized comm with spaces; split after last ')'.
    raw=Path(f"/proc/{pid}/stat").read_text()
    fields=raw.rsplit(")",1)[1].split()
    if fields[0] in ("Z","X","x"):raise ProcessLookupError("collector exited")
    ticks=int(fields[11])+int(fields[12])
    start=int(fields[19])
    resident=max(0,int(fields[21]))*os.sysconf("SC_PAGE_SIZE")
    return start,ticks,resident

def db_metrics(db):
    if not db.is_file() or db.is_symlink():raise ValueError("invalid collector database")
    conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
    try:
        # No payloads, identifiers or path data in the qualification evidence.
        row=conn.execute("""SELECT count(*),coalesce(sum(accepted),0),coalesce(sum(errors),0),
                            coalesce(sum(rejected),0),coalesce(max(lag_bytes),0),min(last_poll),
                            coalesce(sum(CASE WHEN state!='readable' OR last_poll IS NULL OR lag_bytes IS NULL THEN 1 ELSE 0 END),0)
                            FROM sources""").fetchone()
        return dict(zip(("source_count","accepted","errors","rejected","max_lag_bytes","oldest_poll_unix","unavailable_sources"),row))
    finally:conn.close()

def qualify(pid,db,folder,duration,interval,cpu_limit,rss_limit_mib,lag_limit,stale_limit):
    if not 2<=duration<=604800 or not 1<=interval<=300 or interval>=duration:
        raise ValueError("duration 2..604800 and interval 1..300, interval shorter than duration")
    if min(cpu_limit,rss_limit_mib,stale_limit)<=0 or lag_limit<0:raise ValueError("invalid gates")
    folder.mkdir(parents=True,exist_ok=False)
    initial_start,initial_ticks,_=proc_metrics(pid);last_ticks=initial_ticks
    base=time.monotonic();last=base;first=db_metrics(db);samples=0;worst_rss=0;worst_lag=0
    worst_stale=0;unavailable=0;failure=None;cpu_s=0;elapsed_s=0;final=first
    with (folder/"samples.jsonl").open("x",encoding="utf-8") as out:
        while True:
            remaining=duration-(time.monotonic()-base)
            if remaining<=0:break
            time.sleep(min(interval,remaining))
            try:
                now=time.monotonic();start,ticks,rss=proc_metrics(pid);m=db_metrics(db)
                if start!=initial_start or ticks<last_ticks or m["accepted"]<final["accepted"] or m["errors"]<final["errors"]:
                    raise ValueError("process identity or counters changed")
                ds=now-last
                dc=(ticks-last_ticks)/os.sysconf("SC_CLK_TCK")
                if ds<=0:raise ValueError("invalid clock")
                cpu_s+=dc;elapsed_s+=ds
                stale=max(0,time.time()-m["oldest_poll_unix"]) if m["oldest_poll_unix"] is not None else stale_limit+1
                worst_rss=max(worst_rss,rss);worst_lag=max(worst_lag,m["max_lag_bytes"]);worst_stale=max(worst_stale,stale)
                unavailable=max(unavailable,m["unavailable_sources"]);final=m
                samples+=1
                out.write(json.dumps({"elapsed_seconds":now-base,"cpu_percent_one_core":100*dc/ds,"rss_bytes":rss,"oldest_poll_age_seconds":stale,**m},allow_nan=False)+"\n")
                out.flush();last=now;last_ticks=ticks
            except (OSError,ValueError,sqlite3.Error,IndexError) as e:
                failure=type(e).__name__;break
    elapsed=time.monotonic()-base
    cpu_pct=100*cpu_s/elapsed_s if elapsed_s>0 else None
    status=(failure is None and samples>0 and elapsed>=duration and final["source_count"]>0
            and final["source_count"]==first["source_count"] and final["errors"]==first["errors"]
            and unavailable==0 and cpu_pct is not None and cpu_pct<=cpu_limit
            and worst_rss<=rss_limit_mib*1024*1024 and worst_lag<=lag_limit and worst_stale<=stale_limit)
    r={"planned_seconds":duration,"elapsed_seconds":elapsed,"samples":samples,"passed_local_gates":status,"failure":failure,
       "gates":{"cpu_mean_percent_one_core":cpu_limit,"max_rss_mib":rss_limit_mib,"max_lag_bytes":lag_limit,"max_poll_age_seconds":stale_limit},
       "measured":{"cpu_mean_percent_one_core":cpu_pct,"peak_rss_mib":worst_rss/1024/1024,"max_lag_bytes":worst_lag,"max_poll_age_seconds":worst_stale,
                   "accepted_delta":final["accepted"]-first["accepted"],"read_errors_delta":final["errors"]-first["errors"],"max_unavailable_sources":unavailable},
       "boundary":"Samples local collector PID and SQLite aggregate health only. Not Warden sensor CPU, not event loss or attack efficacy. No workload specification implied."}
    (folder/"summary.json").write_text(json.dumps(r,indent=2,allow_nan=False));return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pid",type=int,required=True);p.add_argument("--db",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);p.add_argument("--duration",type=int,required=True);p.add_argument("--interval",type=int,default=5)
    p.add_argument("--cpu-limit",type=float,required=True);p.add_argument("--rss-limit-mib",type=float,required=True)
    p.add_argument("--lag-limit",type=int,required=True);p.add_argument("--stale-limit",type=float,required=True)
    a=p.parse_args(); r=qualify(a.pid,a.db,a.output,a.duration,a.interval,a.cpu_limit,a.rss_limit_mib,a.lag_limit,a.stale_limit)
    print(json.dumps(r,indent=2));return 0 if r["passed_local_gates"] else 1
if __name__=="__main__":raise SystemExit(main())
