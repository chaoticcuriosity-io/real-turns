"""Rebuild the interactive advance, rotation and hindsight comparison."""
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"docs"/"cutoffdata.js"
POLICY=(("clock","clock"),("full","full"),("recent","full"),("error","full"),
        ("recent","recent"),("error","error"))


def read(table):
    with (ROOT/"results"/(table+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def where(rows,**keys):
    r,=[r for r in rows if all(r[k]==str(v) for k,v in keys.items())]
    if (r["n"],r["marked"])!=("15682","40"):
        raise ValueError("Review changed analysis frame")
    return r


def subset(row,names):
    return {k:int(row[k]) for k in names.split()}


def build(check=True):
    op=read("cutoff_operating")
    rotations=read("rotation_policy")
    frontier=read("cutoff_frontier")
    change=read("rotation_pairs")
    data=dict(total=15682,marked=40,runs=44,policies={},hindsight={},differences={})
    for v,c in POLICY:
        r=where(op,frame="test",view=v,cut=c)
        a=where(rotations,view=v,cut=c)
        counts=subset(r,"flags captured bypassed missed")
        for name in ("flags","hits"):
            counts[name+"_min"]=int(a[name+"_min"])
            counts[name+"_median"]=float(a[name+"_median"])
            counts[name+"_max"]=int(a[name+"_max"])
        counts.update(subset(a,"all_points ninety_nine target complete"))
        data["policies"][v+"_"+c]=counts
        if v in ("recent","error"):
            x,=[z for z in change if z["baseline"]=="full" and z["view"]==v and z["cut"]==c]
            summary=subset(x,"flags_less flags_more reduction criterion high_more hits_less hits_more")
            summary["flags_median"]=float(x["flags_median"])
            data["differences"][v+"_"+c]=summary
    for goal in (20,32,36,38,39,40):
        data["hindsight"][str(goal)]={v:subset(where(frontier,view=v,target=goal),
                                      "flags captured missed bypassed") for v,c in POLICY[:4]}
    payload="window.thresholdFigure="+json.dumps(data,separators=(",",":"))+";\n"
    if check:
        if DATA.read_text(encoding="utf8")!=payload:
            raise ValueError("Refresh the cutoff figure")
    else:
        DATA.write_text(payload,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or omit it to rebuild")
    build(bool(sys.argv[1:]))
