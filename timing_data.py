"""Generate the local script for the alarm timing chart."""
import json
from pathlib import Path
import sys
from cutoff_data import read

FILE=Path(__file__).resolve().parent/"docs"/"timingdata.js"
POLICIES=(("full","full"),("clock","clock"),("recent","recent"),
          ("error","error"),("recent","full"),("error","full"))


def build(check=True):
    def keyed(r):
        return r["view"]+"-"+r["cutoff"]+"-"+r["pct"]
    volume={(r["view"],r["pct"]):r for r in read("timing_cutoffs")}
    other={keyed(r):r for r in read("timing_exposure")}
    chart={}
    for r in read("timing_locations"):
        key=keyed(r)
        x=other[key]
        c=volume[r["cutoff"],r["pct"]]
        if not (r["points"]==x["points"]=="15682" and r["affected"]==x["affected"]=="40"
                and x["unmarked"]=="529" and r["flagged"]==x["flagged"]
                and c["calibration"]=="15542"):
            raise ValueError("Review timing frame")
        endpoints=("by_marker","on_marker","first_on_marker","unmarked_reached")
        chart[key]=dict(used=int(c["flagged"]),limit=int(c["cap"]),flagged=int(r["flagged"]),
                        observed=[int(r[f]) if r[f] else None for f in endpoints],reference=[float(x[f]) for f in endpoints])
    if set(chart)!={f"{v}-{c}-{p}" for v,c in POLICIES for p in (1,5,10,20)}:
        raise ValueError("Timing figure inputs")
    value="window.timingRows="+json.dumps(chart,sort_keys=True,separators=(",",":"))+";\n"
    if check:
        if FILE.read_text(encoding="utf8")!=value:
            raise ValueError("Stale timing chart")
    else:
        FILE.write_text(value,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or no arguments")
    build(bool(sys.argv[1:]))
    print("Timing chart prepared from 24 measured comparisons.")
