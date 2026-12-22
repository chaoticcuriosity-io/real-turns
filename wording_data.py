"""Build the aggregate interaction chart without reading any protected output."""
from itertools import product
from pathlib import Path
import csv
import json
import sys

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"docs"/"wordingdata.js"
FRAMES={"pilot":82,"mono":29,"excel":135}
READERS=("q32","ll70")
VIEWS=("bm1","latest","scope")


def read(name):
    with (ROOT/"results"/("wording_"+name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def select(rows,fields,**tags):
    r,=[r for r in rows if all(r[k]==v for k,v in tags.items())]
    if int(r["n"])!=FRAMES[r["frame"]]:
        raise ValueError("Unexpected project size")
    return [int(r[k]) if r[k]!="" else None for k in fields.split()]


def build(check=True):
    responses=read("answers")
    effects=read("effect")
    directions=read("sensitivity")
    result={}
    for frame,reader,view in product(FRAMES,READERS,VIEWS):
        tag=dict(frame=frame,reader=reader,view=view)
        nums={"n":FRAMES[frame]}
        result["-".join((frame,reader,view))]=nums
        for mode in ("enum","free","interaction"):
            effect=select(effects,"complete least most",**tag,mode=mode)
            row={"limits":effect}
            nums[mode]=row
            if mode=="interaction":
                continue
            for label in ("original","explicit"):
                part=select(directions,"valid confirmed possible",**tag,mode=mode,request=label)
                # Only show broad first-copy totals on the same project.
                for evidence in ("full",view):
                    part+=select(responses,"C0 invalid0",frame=frame,reader=reader,view=evidence,
                                 mode=mode,request=label)
                row[label]=part
    body="window.wordingResults="+json.dumps(result,sort_keys=True,separators=(",",":"))+";\n"
    if check:
        if DEST.read_text(encoding="utf8")!=body:
            raise ValueError("Stale wording figure")
    else:
        DEST.write_text(body,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or no options")
    build(bool(sys.argv[1:]))
    print("Prepared all 18 question, reader and evidence comparisons.")
