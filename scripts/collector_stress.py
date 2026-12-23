"""Short synthetic local exercise, no network, not a 24h soak."""
import argparse
import json
import os
import resource
import statistics
import tempfile
import time
from pathlib import Path
from guardian.collector import connect,poll,report

def run(cycles=300,records=150,interval=.1):
    if not 1<=cycles<=3600 or not 1<=records<=500 or not .01<=interval<=3:raise ValueError("bounded lab inputs")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); paths=[root/"zeek",root/"warden",root/"eve"]
        for p in paths:p.touch()
        db=root/"state.sqlite"
        c=connect(db)
        conf={"max_events":10000,"batch_chunks":600,"sources":[
            {"id":"z","site":"lab","kind":"zeek","path":str(paths[0])},
            {"id":"w","site":"lab","kind":"warden-v1","path":str(paths[1])},
            {"id":"e","site":"lab","kind":"suricata-flow","path":str(paths[2])}]}
        expected=0;rejected=0;skipped=0;restarts=0;rotations=0;latencies=[]
        begin=time.perf_counter();cpu=time.process_time()
        for i in range(cycles):
            ts=1760000000+i
            templates=[{"ts":ts,"orig_bytes":410,"resp_bytes":1000},
                {"schema_version":"warden.host-finding.v1","source":"warden","event_time_unix_ms":ts*1000,"event_type":"endpoint:network_connect","severity":"low"},
                {"event_type":"flow","timestamp":"2026-12-23T12:00:00+00:00","flow":{"bytes_toserver":200,"bytes_toclient":310}}]
            for p,item in zip(paths,templates):
                with p.open("ab") as f:f.write((json.dumps(item)+"\n").encode()*records)
                expected+=records
            if i%20==0:
                with paths[0].open("ab") as f:f.write(b"invalid\n")
                with paths[2].open("ab") as f:f.write(b'{"event_type":"stats"}\n')
                rejected+=1;skipped+=1
            start=time.perf_counter();poll(c,conf);latencies.append(time.perf_counter()-start)
            if i%50==49:
                c.close();c=connect(db);restarts+=1
            if cycles>2 and i==cycles//2:
                paths[0].rename(root/"zeek.old");paths[0].touch();rotations+=1
            time.sleep(interval)
        poll(c,conf);r=report(c);c.close()
        elapsed=time.perf_counter()-begin
        source=r["sources"]
        accepted=sum(x["accepted"] for x in source);actual_reject=sum(x["rejected"] for x in source)
        actual_skip=sum(x["skipped"] for x in source)
        actual_rotation=sum(x["rotations"] for x in source)
        read_errors=sum(x["errors"] for x in source)
        latencies.sort()
        result={"status":"synthetic short-duration local collector exercise","seconds":elapsed,"generated_valid":expected,"accepted":accepted,
            "expected_rejected":rejected,"actual_rejected":actual_reject,"expected_skipped":skipped,"actual_skipped":actual_skip,
            "retained":r["retained"],"retention_removed":r["retention_removed"],"reopens":restarts,
            "rotations":actual_rotation,"expected_rotation":rotations,"read_errors":read_errors,
            "remaining_file_lag_bytes":sum(x["lag_bytes"] or 0 for x in source),
            "average_events_per_second_including_sleep":accepted/elapsed,
            "batch_poll_p95_ms":latencies[min(len(latencies)-1,int(.95*len(latencies)))]*1000,
            "batch_poll_max_ms":max(latencies)*1000,
            "process_cpu_percent_of_one_core":100*(time.process_time()-cpu)/elapsed,
            "peak_rss_kib_linux":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "limitations":["fictional file records; writer and collector measured together in same process","no actual sensor, packet capture, forced kill, or kernel load",
                           "only 1 controlled rotation after drain; no proof of losslessness when logs rotate under backlog","not 24h qualification"]}
        result["accounting_pass"]=(accepted==expected and actual_reject==rejected and actual_skip==skipped
                        and r["retained"]+r["retention_removed"]==expected and actual_rotation==rotations and read_errors==0
                        and result["remaining_file_lag_bytes"]==0)
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--cycles",type=int,default=300)
    p.add_argument("--records",type=int,default=150);p.add_argument("--interval",type=float,default=.1);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();r=run(a.cycles,a.records,a.interval)
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(r,indent=2))
    if not r["accounting_pass"]:raise SystemExit(1)
if __name__=="__main__":main()
