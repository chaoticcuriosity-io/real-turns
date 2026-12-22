"""Projection for the paired error figure. Uses only the released aggregate tables."""
import csv
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"docs"/"paireddata.js"


def read(stem):
    with (ROOT/"results"/(stem+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def build(check=False):
    panels=[]
    files=[("adjustment_",("q1","phi"))]
    if (ROOT/"results"/"adjustment_extra_moments.csv").exists():
        files.append(("adjustment_extra_",("q7","m7")))
    for prefix,models in files:
        moments=read(prefix+"moments")
        limits=read(prefix+"projection")
        for r in limits:
            m=r["reader"]
            f=r["frame"]
            assert m in models and f in ("mono","excel")
            tag=[f,m,int(r["calls"]),int(r["fold"])]
            same=[x for x in moments if [x["frame"],x["reader"],int(x["calls"]),int(x["fold"])]==tag]
            assert len(same)==3
            data={}
            for row in same:
                assert int(row["pairs"])==int(r["pairs"]) and row["n"]==r["n"]
                a,b,d,c=[1e4*float(row[x]) for x in ("full","bm1","change","product")]
                assert abs(a+b-2*c-d)<1e-7 and min(a,b,d)>=0
                assert all(math.isfinite(y) for y in (a,b,d,c))
                data[row["method"]]=[a,b,d,2*c]
            assert set(data)=={"raw","separate","joint"}
            assert abs(data["raw"][2]-data["joint"][2])<1e-7
            panels.append(dict(key="-".join(map(str,tag)),frame=f,reader=m,fold=int(r["fold"]),
                               calls=int(r["calls"]),n=int(r["n"]),pairs=int(r["pairs"]),
                               bounded=int(r["lower"])+int(r["upper"]),error=data))
    assert len(panels)==len(files)*48==len({x["key"] for x in panels})
    text="window.PAIRED_MEASURES="+json.dumps(panels,allow_nan=False,separators=(",",":"))+";\n"
    if check:
        assert OUT.read_text(encoding="utf8")==text
    else:
        OUT.write_text(text,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Expected no arguments or --check")
    build(bool(sys.argv[1:]))
