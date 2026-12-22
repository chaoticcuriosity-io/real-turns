"""Prepare the interactive review-policy figure from public aggregates only."""
import csv
import json
from pathlib import Path
import sys


ROOT=Path(__file__).resolve().parent
OUT=ROOT/"docs"/"reviewdata.js"


def read(name):
    with (ROOT/"results"/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def subset(row,cols):
    return {k:int(row[k]) if row[k] else None for k in cols.split()}


def build(check=False):
    files=[("yield_",("q1","phi"))]
    if (ROOT/"results"/"yield_extra_bounds.csv").is_file():
        files.append(("yield_extra_",("q7","m7")))
    panels=[]
    for stem,readers in files:
        for r in read(stem+"bounds"):
            if r["order"]!="original" or r["withheld"]!="0":
                continue
            frame=r["frame"]
            m=r["reader"]
            assert m in readers and frame in ("mono","excel")
            code=frame+"-"+m
            w,=[x for x in read(stem+"widths") if x["frame"]==frame and x["reader"]==m]
            bounds=subset(r,"n slots displays m full_tie bm1_tie allowance max_b lower reverse_limit threshold")
            unresolved=subset(w,"n_a n_b left_a left_b total_a total_b width_a width_b")
            assert unresolved["total_b"]==bounds["max_b"]*2 and bounds["displays"]==480
            panels.append(dict(code=code,**bounds,**unresolved))
    assert len({p["code"] for p in panels})==len(panels)
    assert any(p["code"]=="excel-q1" for p in panels)
    sets={}
    for r in read("complete_audit_requires"):
        assert r["target"] in ("fixed","averaged","transfer")
        item=subset(r,"n gated extra closure shown censored absent")
        assert item["n"]+item["extra"]==item["closure"]==item["shown"]+item["censored"]+item["absent"]
        sets[r["target"]]=item
    assert len(sets)==3 and sets["transfer"]["n"]==164
    data=dict(sets=sets,panels=panels)
    body="window.reviewBounds="+json.dumps(data,separators=(",",":"),allow_nan=False)+";\n"
    if check:
        if OUT.read_text(encoding="utf-8-sig")!=body:
            raise ValueError("Rebuild the public review figure with bounds_data.py")
    else:
        OUT.write_text(body,encoding="utf-8",newline="\n")
    return len(panels)


if __name__=="__main__":
    print("Public review bounds",build("--check" in sys.argv))
