"""Join independent analyst labels with local window exports using explicit capture splits."""
import argparse
import hashlib
import json
from pathlib import Path
from guardian.core import vector,site_id,count,read_rows

PARTITIONS=("train","validation","test")

def sha(path):
    d=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):d.update(chunk)
    return d.hexdigest()

def assemble(manifest_path,output_dir):
    base=manifest_path.parent
    m=json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(m,dict) or not isinstance(m.get("captures"),list) or not m["captures"]:
        raise ValueError("manifest must name captures")
    captures=m["captures"];ids=set();sites={};seen=set();pending={p:[] for p in PARTITIONS};audit=[]
    for cap in captures:
        required={"capture_id","site","partition","windows","labels","label_provenance","sensor_version","start_minute","end_minute"}
        if not isinstance(cap,dict) or set(cap)!=required:raise ValueError("invalid capture keys")
        cid=site_id(cap["capture_id"]);site=site_id(cap["site"]);part=cap["partition"]
        if cid in ids or part not in PARTITIONS:raise ValueError("duplicate or unknown capture")
        ids.add(cid)
        if site in sites and sites[site]!=part:raise ValueError("site appears across independent partitions")
        sites[site]=part
        lo,hi=count(cap["start_minute"]),count(cap["end_minute"])
        if lo>=hi or any(not isinstance(cap[k],str) or not cap[k].strip() for k in ("label_provenance","sensor_version","windows","labels")):raise ValueError("invalid capture metadata")
        wp,lp=base/cap["windows"],base/cap["labels"]
        w_hash,l_hash=sha(wp),sha(lp)
        labels={}
        with lp.open(encoding="utf-8") as f:
            for label in read_rows(f):
                minute=count(label.get("minute"))
                if set(label)!={"site","minute","label"} or label.get("site")!=site or label.get("label") not in ("benign","anomaly") or not lo<=minute<hi or minute in labels:raise ValueError("invalid/duplicate independent label")
                labels[minute]=label["label"]
        total=matched=0;window_minutes=set()
        with wp.open(encoding="utf-8") as f:
            for row in read_rows(f):
                vector(row);minute=row["minute"];total+=1
                if row["site"]!=site or not lo<=minute<hi or (site,minute) in seen or "label" in row:
                    raise ValueError("window overlaps, already labeled, or outside capture")
                seen.add((site,minute));window_minutes.add(minute)
                if minute not in labels:continue
                pending[part].append({k:row[k] for k in ("schema","site","minute","flows","orig_bytes","resp_bytes")} | {"label":labels[minute]})
                matched+=1
        if set(labels)-window_minutes:raise ValueError("label refers to an absent window")
        if sha(wp)!=w_hash or sha(lp)!=l_hash:raise ValueError("input changed during assembly")
        audit.append({"capture_id":cid,"site":site,"partition":part,"windows":total,"labeled":matched,"unlabeled_excluded":total-matched,
                      "windows_sha256":w_hash,"labels_sha256":l_hash,"sensor_version":cap["sensor_version"],"label_provenance":cap["label_provenance"]})
    if any(not pending[p] for p in PARTITIONS):raise ValueError("each partition needs independently labeled rows")
    output_dir.mkdir(parents=True,exist_ok=False)
    summary={}
    for part,rows in pending.items():
        path=output_dir/(part+".jsonl")
        with path.open("x",encoding="utf-8") as f:
            for row in rows:f.write(json.dumps(row,separators=(",",":"))+"\n")
        summary[part]={"rows":len(rows),"benign":sum(r["label"]=="benign" for r in rows),"anomaly":sum(r["label"]=="anomaly" for r in rows),"sha256":sha(path)}
    result={"schema":1,"split":"site disjoint; no overlapping site-minute","captures":audit,"partitions":summary,
            "limitations":["label provenance is an analyst assertion; verify independently","raw sensor coverage and causal incident attribution not inferred",
                           "per-site Guardian baseline requires separate chronological local training; this site-disjoint corpus is for future transferable models"]}
    (output_dir/"audit.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("output_dir",type=Path)
    a=p.parse_args();print(json.dumps(assemble(a.manifest,a.output_dir),indent=2))
if __name__=="__main__":main()
