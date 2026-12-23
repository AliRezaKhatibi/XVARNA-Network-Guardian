"""Synthetic local process kill/restart test. No network or sensor access."""
import argparse
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

def read_count(db):
    try:
        c=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=.1)
        try:
            row=c.execute("SELECT accepted FROM sources WHERE id='zeek'").fetchone()
            return row[0] if row else 0
        finally:c.close()
    except sqlite3.Error:return 0

def wait_count(db,target,child,timeout=10):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if child.poll() is not None:raise RuntimeError("child exited")
        if read_count(db)>=target:return
        time.sleep(.025)
    raise RuntimeError("timed out")

def run():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); log=root/"input.jsonl"; db=root/"store.sqlite"; config=root/"config.json"; html=root/"report.html"
        log.write_text('{"ts":1760000000,"orig_bytes":100,"resp_bytes":200}\n'*6000)
        config.write_text(json.dumps({"max_events":10000,"batch_chunks":250,"interval_seconds":.1,
                  "sources":[{"id":"zeek","site":"lab","kind":"zeek","path":str(log)}]}))
        cmd=[sys.executable,"-m","guardian.service","--db",str(db),"--config",str(config),"--html",str(html)]
        a=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            wait_count(db,250,a)
            accepted_before=read_count(db);a.kill();a.wait(timeout=5)
        finally:
            if a.poll() is None:a.kill();a.wait()
        b=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            wait_count(db,6000,b)
            b.terminate();b.wait(timeout=5)
        finally:
            if b.poll() is None:b.kill();b.wait()
        result=json.loads(subprocess.check_output([sys.executable,"-m","guardian.service","--db",str(db),"--report-only"],text=True))
        accepted=result["sources"][0]["accepted"];retained=result["retained"]
        return {"status":"synthetic process recovery exercise","records":6000,"checkpoint_count_observed_before_sigkill":accepted_before,
                "accepted_after_restart":accepted,"retained":retained,"remaining_lag_bytes":result["sources"][0]["lag_bytes"],
                "graceful_stop_exit_code":b.returncode,"forced_stop_exit_code":a.returncode,
                "html_generated":html.is_file(),"accounting_pass":accepted==retained==6000 and result["sources"][0]["lag_bytes"]==0 and b.returncode==0,
                "boundary":"one controlled process interruption; not proof of arbitrary crash/power-loss safety or upstream sensor delivery"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    r=run();a.output.open("x",encoding="utf-8").write(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
    if not r["accounting_pass"]:raise SystemExit(1)
if __name__=="__main__":main()
