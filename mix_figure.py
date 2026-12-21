"""Build the public first-signal figure directly from the verified counts."""
import csv
import json
from pathlib import Path
import sys

from mix_controls import layout, chosen

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"docs"/"mixdata.js"
METHODS=("constant","operation","clock","error","ask")


def rows(key):
    with (ROOT/"results"/("mix_"+key+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def build():
    rank=rows("rank")
    cells={}
    for pct in (1,5,10):
        result={}
        for m in METHODS:
            records={r["channel"]:r for r in rank if r["percent"]==str(pct) and
                     r["frame"]=="test" and r["reader"]==m}
            result[m]={key:[float(z["mean"]),int(z["low"]),int(z["high"])]
                       for key,z in records.items() if key in ("any","action","remainder")}
        cells[pct]=result
    fixed={m:{key:layout(m,key) for key in ("remainder","action")} for m in ("error","ask")}
    cross=chosen("mix_weights",case="crossing")
    ratio=[int(cross[k]) for k in ("ratio_num","ratio_den")]
    controls={r["policy"]:[float(r["mean"]),float(r["equal"])+float(r["more"])]
              for r in rows("controls") if r["channel"]=="action"}
    obj=dict(cells=cells,fixed=fixed,ratio=ratio,controls=controls)
    return "window.signalMix = "+json.dumps(obj,separators=(",",":"),allow_nan=False)+";\n"


def check():
    if DEST.read_text(encoding="utf8")!=build():
        raise ValueError("Outdated first-signal figure data.")


if __name__=="__main__":
    if sys.argv[1:]==["--check"]:
        check()
    elif len(sys.argv)==1:
        DEST.write_text(build(),encoding="utf8",newline="\n")
    else:
        raise SystemExit("Use --check or no argument.")
