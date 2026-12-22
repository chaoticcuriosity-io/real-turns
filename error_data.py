"""Build the aggregate data for the coverage and accuracy comparison."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "docs" / "errordata.js"


def rows(stem):
    with (ROOT / "results" / (stem+".csv")).open(encoding="utf-8-sig", newline="") as src:
        return [{k:int(v) if v.isdigit() else v for k, v in r.items()} for r in csv.DictReader(src)]


def values():
    out = {}
    for suffix, readers in (("", ("q1", "phi")), ("extra_", ("q7", "m7"))):
        prefix = "floor_"+suffix
        if suffix and not (ROOT / "results" / (prefix+"coverage.csv")).exists():
            continue
        coverage, shift = rows(prefix+"coverage"), rows(prefix+"shift")
        assert len(coverage)==48 and len(shift)==16
        for project, n in (("mono",29), ("excel",135)):
            for reader in readers:
                controls = {s["coverage"]:s for s in shift
                            if s["project"]==project and s["reader"]==reader}
                for view in ("full","bm1","both"):
                    key = "-".join((project, reader, view))
                    group = [r for r in coverage if (r["project"],r["reader"],r["view"])==(project,reader,view)]
                    assert [r["coverage"] for r in group]==[25,50,80,100]
                    assert all(r["n"]==n and r["disagreements"]==group[0]["disagreements"] for r in group)
                    panels = []
                    for r in group:
                        s = controls[r["coverage"]]
                        m, d = r["assessable"], r["displays"]
                        assert r["total"]==m*d and s["total"]==m*480
                        assert r["minimum"]+r["maximum"]==m*d
                        panels.append([r["coverage"],m,r["minimum"],r["lower_ppm"],
                                       r["worst_adjacent"],s["max_change"]])
                    out[key] = dict(n=n,D=d,H=group[0]["disagreements"],points=panels)
    control = []
    for r in rows("floor_chat"):
        assert r["failures"]==7 and r["n"]==26 and r["total"]==12480
        control.append([r[k] for k in ("reader","view","minimum","known_count","errors","total")])
    assert len(control)==4
    return {"panels":out,"check":control}


def build():
    return "window.errorFigure="+json.dumps(values(),sort_keys=True,separators=(",",":"))+";\n"


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Use --check to validate the figure")
    if sys.argv[1:]:
        assert DEST.read_text(encoding="utf-8-sig")==build()
    else:
        DEST.write_text(build(),encoding="utf8",newline="\n")
    print("Checked coverage points, paired shifts and recorded reply errors.")
