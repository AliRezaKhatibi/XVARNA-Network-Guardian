"""Command-line entrypoint. Local files only; no network access."""
import argparse
import json
import sys
from pathlib import Path
from .core import windows, train, score, evaluate, read_rows
from .adapters import adapt, SOURCES
from .demo import demo

def emit(item):
    print(json.dumps(item, ensure_ascii=False, allow_nan=False))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    pn = sub.add_parser("normalize")
    pn.add_argument("source", choices=SOURCES)
    pn.add_argument("input", type=Path)
    pn.add_argument("--site", required=True)
    pw = sub.add_parser("windows")
    pw.add_argument("input", type=Path)
    pt = sub.add_parser("train")
    pt.add_argument("input", type=Path)
    pt.add_argument("model", type=Path)
    pt.add_argument("--threshold", type=float, default=6)
    for name in ("score","evaluate"):
        p = sub.add_parser(name); p.add_argument("model",type=Path); p.add_argument("input",type=Path)
    sub.add_parser("demo")
    a=parser.parse_args()
    try:
        if a.cmd=="demo":
            emit(demo()); return 0
        with a.input.open(encoding="utf-8") as file:
            rows=read_rows(file)
            if a.cmd=="normalize":
                for row in rows:
                    item=adapt(row,a.source,a.site)
                    if item is not None:emit(item)
            elif a.cmd=="windows":
                for row in windows(rows): emit(row)
            elif a.cmd=="train":
                model=train(rows,a.threshold)
                with a.model.open("x", encoding="utf-8") as out:
                    json.dump(model,out,indent=2,allow_nan=False)
            else:
                model=json.loads(a.model.read_text(encoding="utf-8"))
                if not isinstance(model,dict): raise ValueError("model must be a JSON object")
                if a.cmd=="score":
                    for row in rows: emit(score(model,row))
                else: emit(evaluate(model,rows))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError) as exc:
        # Never echo arbitrary log fields or secrets.
        print(f"Input or model rejected ({type(exc).__name__}); check the documented schema.",file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
