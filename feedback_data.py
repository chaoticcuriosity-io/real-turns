"""Build the interactive two-message figure from the audited counts."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"docs"/"feedbackdata.js"


def read(name,**criteria):
    with (ROOT/"results"/(name+".csv")).open(encoding="utf-8-sig",newline="") as src:
        return [r for r in csv.DictReader(src) if all(r[k]==v for k,v in criteria.items())]


def one(name,**criteria):
    rows=read(name,**criteria)
    assert len(rows)==1
    return rows[0]


def build():
    data={}
    for frame in ("alternating","excluded"):
        for fallback in ("recency","text"):
            cfg=dict(frame=frame,fallback=fallback)
            key=frame+"-"+fallback
            out={}
            for r in read("expiry_cost",**cfg):
                h=r["horizon"]
                a=one("expiry_later",**cfg,horizon=h,age="later")
                out[h]=dict(outside=int(r["outside"]),later=int(a["both"]),texts=int(r["both_text"]),
                            results=int(r["latest_result"]),first=int(r["both_primary"]))
            b=one("boundary_cost",**cfg)
            out["boundary"]=dict(outside=int(b["after_firsts"]),later=int(b["later_preserved"]),
                                 texts=int(b["both_text"]),results=int(b["latest_result"]),first=int(b["pure_preserved"]))
            ref=one("expiry_cost",**cfg,horizon="all")
            late=one("expiry_later",**cfg,horizon="all",age="later")
            other=read("boundary_challenge",**cfg)
            assert len(out)==7 and len(other)==2
            data[key]=dict(n=int(b["n"]),sessions=int(b["sessions"]),prior=int(ref["two_available"]),
                           target=int(b["pure_first"]),eligible=int(b["later_pairs"]),away=int(ref["no_target"]),
                           contributing=int(late["sessions"]),challenge=sum(int(r["n"]) for r in other),
                           lost=sum(int(r["lost"]) for r in other),points=out)
    return '"use strict";\nwindow.feedbackCounts='+json.dumps(data,separators=(",",":"))+';\n'


if __name__=="__main__":
    DEST.write_text(build(),encoding="utf8",newline="\n")
