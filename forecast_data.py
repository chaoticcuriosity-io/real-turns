"""Publish the two feedback-ranking experiments without any score or session key."""
import json
from pathlib import Path
from feedback_data import read, one

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"docs"/"forecastdata.js"


def build():
    data={}
    for name,table,frame in (("prior","forecast","all"),("first","first","test")):
        block={}
        for pct in ("1","5","10"):
            opts={"frame":frame,"percent":pct}
            values={}
            for r in read(table+"_rank",**opts):
                policy=r["policy" if name=="prior" else "reader"]
                values[policy]=dict(mean=float(r["mean"]),first=float(r.get("new_mean",r["mean"])),
                                    low=int(r["low"]),high=int(r["high"]),tie=int(r["tied"]),
                                    seats=int(r["open_slots"]))
            diffs={}
            for r in read(table+"_pairs",**opts):
                key=(r.get("policy","error"),r["baseline"])
                diffs["-".join(key)]=dict(low=int(r["low"]),high=int(r["high"]))
            r=read(table+"_rank",**opts)[0]
            assert len(values)==(8 if name=="prior" else 10)
            block[pct]=dict(n=int(r["total"]),m=int(r["positive"]),k=int(r["slots"]),
                            scores=values,diffs=diffs)
        data[name]=block
    return '"use strict";\nwindow.rankingData='+json.dumps(data,separators=(",",":"))+';\n'


if __name__=="__main__":
    DEST.write_text(build(),encoding="utf8",newline="\n")
