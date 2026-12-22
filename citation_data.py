"""Study 39. Build the public position figure from released counts."""
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"docs"/"citationdata.js"
FRAMES=("pi","mono","excel")
READERS=("q32","ll70")


def index(name,key):
    with (ROOT/"results"/("binding_"+name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        selected=[r for r in csv.DictReader(f) if r["mode"]=="enum"]
    keys={(r["project"],r["reader"],r["question"],r[key]):r for r in selected}
    if len(keys)!=len(selected) or any(int(r["invalid"]) for r in selected):
        raise ValueError("Review duplicate assignments or incomplete responses.")
    return keys


def row(k,m,a,b):
    p=b[k,m,"previous","joint"]
    q=b[k,m,"governing","joint"]
    if any(r["withheld"]!="0" for r in (p,q)):
        raise ValueError("Do not infer suppressed cells")
    n=int(p["n"])
    changes=int(p["changes"])
    wrong=int(p["stable_wrong"])
    stable=n-wrong-changes
    first=[int(a[k,m,item,"original"]["correct"]) for item in ("latest","previous")]
    second=int(a[k,m,"previous","both"]["correct"])
    if not 0<=stable<=min(first[1],second)<=max(first[1],second)<=stable+changes<=n or n<10:
        raise ValueError("Unexpected pattern of correct positions")
    outcome=[int(q[f]) for f in ("other_message","citation_status","noncitations")]
    if sum(outcome)!=int(q["changes"]) or int(q["paired"])!=int(p["paired"]) or n!=int(p["paired"]):
        raise ValueError("Different base for the change counts")
    return [n,*first,second,stable,changes,wrong,int(b[k,m,"previous","repeat"]["changes"]),*outcome]


def build(check=False):
    a=index("returns","assignment")
    b=index("pairs","pair")
    info={k:[row(k,m,a,b) for m in READERS] for k in FRAMES}
    overall=[[sum(info[k][m][j] for k in FRAMES) for j in range(11)] for m in range(2)]
    expected=[[187,183,73,73,44,62,81,4,13,29,31],[187,181,90,87,56,74,57,3,7,23,48]]
    if overall!=expected:
        raise ValueError("Recheck position totals and narrative")
    script="window.citationCounts="+json.dumps({"all":overall,**info},separators=(",",":"))+";\n"
    if check:
        if DATA.read_text(encoding="utf8")!=script:
            raise ValueError("Refresh the citation figure")
    else:
        DATA.write_text(script,encoding="utf8",newline="\n")
    print("Verified the paired citation figure on the three projects and pooled proposals.")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or no arguments")
    build(bool(sys.argv[1:]))
