"""Reproduce the deterministic 10-block external evaluation cohort from a local CSV."""
import argparse
import hashlib
from pathlib import Path

RANGES=[(1,1001)]+[(i*20000+2,i*20000+1001) for i in range(1,10)]
EXPECTED="2d76409b1a416b8f5a1af9428c02a7664376ffdb09309b557623a7c709e30384"

def extract(source,dest):
    h=hashlib.sha256();n=0
    with source.open("rb") as f,dest.open("xb") as out:
        for i,line in enumerate(f,1):
            if i>RANGES[-1][1]:break
            if any(lo<=i<=hi for lo,hi in RANGES):
                line=line.rstrip(b"\r\n")+b"\n";out.write(line);h.update(line);n+=1
    if n!=10001 or h.hexdigest()!=EXPECTED:
        raise ValueError(f"sample mismatch: {n} lines, SHA256={h.hexdigest()}; do not compare this result with the pinned cohort")
    return h.hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("dest",type=Path);a=p.parse_args()
    print(extract(a.source,a.dest))
if __name__=="__main__":main()
