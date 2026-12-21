"""Build the offline role-window panel exclusively from published aggregates."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"docs"/"roledata.js"


def build():
    data={}
    with (ROOT/"results"/"role_budget.csv").open(encoding="utf-8-sig",newline="") as src:
        for row in csv.DictReader(src):
            name=row.pop("frame")+"-"+row.pop("anchor")
            key=row.pop("slots")
            group=data.setdefault(name,{})
            assert key not in group and (key=="all" or key.isdecimal())
            group[key]={k:float(v) if "." in v else int(v) for k,v in row.items()}
    assert len(data)==4 and all(len(g)==9 for g in data.values())
    return '"use strict";\nwindow.roleCounts='+json.dumps(data,separators=(",",":"))+';\n'


if __name__=="__main__":
    DEST.write_text(build(),encoding="utf8",newline="\n")
