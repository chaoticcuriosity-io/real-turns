"""Generate the study 47 chart strictly from the released aggregate counts."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def read(stem):
    with (ROOT/"results"/("requests_"+stem+".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build(check=True):
    out = {}
    pairs = read("joint")
    for r in read("effects"):
        if r["mode"] == "interaction":
            continue
        key = "-".join(r[k] for k in ("frame","reader","mode"))
        if key in out:
            raise ValueError("Duplicate comparison")
        data = {k:int(r[k]) if r[k] else None for k in "n groups gains losses low_net high_net".split()}
        for k in ("lower","upper"):
            data[k] = float(r[k]) if r[k] else None
        for label in ("original","explicit"):
            z, = [v for v in pairs if v["subset"]=="all" and v["request"]==label and
                  all(v[k]==r[k] for k in ("frame","reader","mode","n"))]
            data[label] = {k:int(z[k]) if z[k] else None for k in ("strict","generous","unsupported")}
        for k in data["original"]:
            a,b = (data[s][k] for s in ("original","explicit"))
            if (a is None) != (b is None) or (k=="strict" and a is None):
                raise ValueError("Incomplete original or edited request")
            if a is not None and (min(a,b)<0 or max(a,b)>data["n"]):
                raise ValueError("Count outside its sample")
        out[key] = data
    if len(out) != 12:
        raise ValueError("Need all 12 comparisons")
    body = "window.corrections="+json.dumps(out,sort_keys=True,separators=(",",":"))+";\n"
    file = ROOT/"docs"/"correctionsdata.js"
    if check:
        if body != file.read_text(encoding="utf8"):
            raise ValueError("Stale correction figure")
    else:
        file.write_text(body,encoding="utf8",newline="\n")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Run without arguments or use --check")
    build(bool(sys.argv[1:]))
    print("Checked all paired chat comparisons.")
