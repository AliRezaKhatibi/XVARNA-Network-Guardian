"""Local file monitor. No listening socket, capture, or response actions."""
import argparse
import json
import os
import signal
import sqlite3
import sys
import time
from pathlib import Path
from .collector import connect,poll,report,validate_config
from .dashboard import write_dashboard
from .review import score_recent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,required=True)
    parser.add_argument("--config",type=Path)
    parser.add_argument("--html",type=Path)
    parser.add_argument("--score-source")
    parser.add_argument("--model",type=Path)
    parser.add_argument("--lookback-minutes",type=int,default=60)
    parser.add_argument("--settle-seconds",type=int,default=120)
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--report-only",action="store_true")
    args=parser.parse_args()
    os.umask(0o077)
    conn=None
    try:
        config=None
        if bool(args.score_source)!=bool(args.model): raise ValueError("model and score source must be supplied together")
        model=json.loads(args.model.read_text(encoding="utf-8")) if args.model else None
        if args.model and not isinstance(model,dict):raise ValueError("invalid model")
        if not args.report_only:
            if args.config is None: raise ValueError("config required")
            config=json.loads(args.config.read_text(encoding="utf-8"))
            _,_,interval=validate_config(config)
        # Guard against an operator accidentally overwriting a source, model or DB with the report.
        inputs=[Path(x["path"]) for x in config["sources"]] if config else []
        inputs.extend(x for x in (args.config,args.model) if x is not None)
        def same_path(a,b):
            return a.resolve()==b.resolve() or (a.exists() and b.exists() and os.path.samefile(a,b))
        if any(same_path(args.db,p) for p in inputs):raise ValueError("database path overlaps an input")
        if args.html and any(same_path(args.html,p) for p in inputs+[args.db]):raise ValueError("report path overlaps an input")
        if args.report_only and not args.db.is_file():raise ValueError("database not found")
        conn=connect(args.db)
        stop=False
        def handler(*unused):
            nonlocal stop
            stop=True
        signal.signal(signal.SIGTERM,handler);signal.signal(signal.SIGINT,handler)
        while not stop:
            if not args.report_only: poll(conn,config)
            result=report(conn)
            if args.model:
                result["behavioral_snapshot"]={"source":args.score_source,"settle_seconds":args.settle_seconds,
                    "lookback_minutes":args.lookback_minutes,"windows":score_recent(conn,args.score_source,model,time.time(),args.lookback_minutes,args.settle_seconds),
                    "boundary":"retained single-source event-time windows; provisional because logs may arrive late; no incident assertion"}
            if args.html:write_dashboard(args.html,result)
            if args.once or args.report_only:
                print(json.dumps(result,ensure_ascii=False,allow_nan=False));return 0
            time.sleep(interval)
        return 0
    except (OSError,ValueError,TypeError,OverflowError,RecursionError,sqlite3.Error) as e:
        print(f"Collector stopped: {type(e).__name__}. Check configuration and local state.",file=sys.stderr)
        return 2
    finally:
        if conn is not None:conn.close()

if __name__=="__main__": raise SystemExit(main())
