"""Offline compilation for the paired-display figure, from public tables only."""
import csv
import json
from pathlib import Path

import counterbalance as cb
import schedule_rank

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"docs"/"matchingdata.js"
READERS=("q1","phi")


def entries(stem):
    with (ROOT/"results"/("paired_"+stem+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def build(check=False):
    fit=entries("fit")
    order=[[r["order"+str(j)] for j in range(1,5)] for r in fit]
    assert [tuple(o) for o in order]==list(cb.orders())
    out=dict(orders=order,projects={})
    for prefix,frames in (("",("pilot","mono","excel")),("new_",("seven",))):
        if prefix and not (ROOT/"results/paired_new_schedules.csv").exists():
            continue
        schedule_rank.check(bool(prefix))
        moments=entries(prefix+"moments")
        schedule=entries(prefix+"schedules")
        samples=entries(prefix+"samples")
        ranks=entries(prefix+"ranks")
        for panel in frames:
            props=[s for s in samples if s["frame"]==panel]
            assert len(props)==2 and min(int(s["n"]) for s in props)>1
            choices=[r for r in schedule if r["frame"]==panel]
            data={}
            for key in (*READERS,"average"):
                rows=[r for r in ranks if r["frame"]==panel and r["reader"]==key]
                assert len(rows)==1
                r=rows[0]
                results={}
                for kind in ("single","random_four","balanced"):
                    values=[m for m in moments if m["unit"]=="proposal" and m["design"]==kind
                            and m["frame"]==panel and (key=="average" or m["reader"]==key)]
                    assert len(values)==(2 if key=="average" else 1)
                    results[kind]=[sum(float(m[k]) for m in values)/len(values) for k in ("independent","paired")]
                data[key]=dict(mse=[float(r[key]) for r in choices],moments=results,
                     rho=float(r["spearman"]) if r["spearman"] else None,overlap=int(r["overlap"]))
            assert props[0]["n"]==props[1]["n"] and props[0]["groups"]==props[1]["groups"]
            out["projects"][panel]=dict(n=int(props[0]["n"]),groups=int(props[0]["groups"]),readers=data)
    payload=json.dumps(out,ensure_ascii=True,separators=(",",":"),allow_nan=False)
    assert not any(x in payload for x in ["<","@","://","private","user_"])
    body="/* Public aggregate losses and answer orders only. Built by matching_data.py. */\nwindow.MATCHING="+payload+";\n"
    if check:
        if OUT.read_text(encoding="utf8")!=body:
            raise ValueError("Rebuild the matched comparison with matching_data.py")
    else:
        OUT.write_text(body,encoding="utf8",newline="\n")
    print("Matched display figure",len(order),"schedules,",len(out["projects"]),"panels.")


if __name__=="__main__":
    build()
