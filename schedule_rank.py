"""Protocol 40C. Exact ranks from public twelve-place schedule losses."""
import csv
from decimal import Decimal
from pathlib import Path
import statistics
import sys

BASE=Path(__file__).resolve().parent/"results"
FIT=154
K=58
READERS=("q1","phi")
FIELDS=("q1","phi","average")


def read(stem):
    with (BASE/("paired_"+stem+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def write(stem,rows):
    with (BASE/("paired_"+stem+".csv")).open("w",encoding="utf8",newline="") as f:
        c=csv.DictWriter(f,fieldnames=list(rows[0]))
        c.writeheader()
        c.writerows(rows)


def sort(values):
    return sorted(range(len(values)),key=lambda i:(values[i],i))


def ranks(values):
    ordered=sort(values)
    positions={}
    for j,i in enumerate(ordered):
        positions.setdefault(values[i],[]).append(j+1)
    return [statistics.mean(positions[x]) for x in values]


def rank_summary(scores):
    assert len(scores)==576 and all(int(x["index"])==j for j,x in enumerate(scores))
    pilot=read("fit")
    selected=sort([Decimal(x["average"]) for x in pilot])[:K]
    assert len(pilot)==576 and selected[0]==FIT
    result=[]
    for key in FIELDS:
        losses=[Decimal(x[key]) for x in scores]
        prior=[Decimal(x[key]) for x in pilot]
        own=sort(losses)[:K]
        good=losses[FIT]
        smaller=sum(x<good for x in losses)
        equal=losses.count(good)
        larger=len(losses)-smaller-equal
        rho=statistics.correlation(ranks(losses),ranks(prior)) if max(losses)>min(losses) else None
        result.append(dict(frame=scores[0]["frame"],reader=key,lower=smaller,equal=equal,higher=larger,
            minimum=format(min(losses),".12f"),maximum=format(max(losses),".12f"),chosen=format(good,".12f"),
            spearman=(format(rho,".9f") if rho is not None else ""),
            average_all=format(statistics.mean(losses),".12f"),
            average_top=format(statistics.mean([losses[j] for j in selected]),".12f"),
            overlap=len(set(own).intersection(selected)),k=K))
    return result


def check(new=False):
    pre="new_" if new else ""
    frames=["seven"] if new else ["pilot","mono","excel"]
    table=read(pre+"schedules")
    assert len(table)==576*len(frames)
    stats=[]
    for frame in frames:
        part=[r for r in table if r["frame"]==frame]
        for r in part:
            assert abs(Decimal(r["q1"])+Decimal(r["phi"])-2*Decimal(r["average"]))<=Decimal("0.000000000002")
        if frame=="pilot":
            assert [[r[k] for k in FIELDS] for r in part]==[[r[k] for k in FIELDS] for r in read("fit")]
        moments=read(pre+"moments")
        fixed=read(pre+"fixed")
        for k in READERS:
            m=next(x for x in moments if x["frame"]==frame and x["reader"]==k and
                   x["design"]=="balanced" and x["unit"]=="proposal")
            assert abs(float(m["paired"])-statistics.mean(float(x[k]) for x in part))<2e-12
            f=[x for x in fixed if x["frame"]==frame and x["reader"]==k and x["schedule"]!="canonical"]
            assert len(f)==2
            assert all(x["mse"]==part[int(x["index"])][k] for x in f)
        stats.extend(rank_summary(part))
    expected=[{k:str(v) for k,v in r.items()} for r in stats]
    assert expected==read(pre+"ranks")
    print("Every schedule consistent with pilot fit, fixed schedule scores, average and ranks.",flush=True)


def rebuild(new):
    from freeze import verify
    from paired_schedule import resolve,previous,number
    verify()
    if new:
        from small_transfer import read_arrays
    schedules=[]
    estimates=[]
    for frame in (("seven",) if new else ("pilot","mono","excel")):
        losses=[]
        for k in READERS:
            rows,arrays,_=read_arrays(k) if new else previous(frame,k)
            assert len(rows)>=2
            target,plans=resolve(arrays)
            x,y=plans["balanced"]
            losses.append(((y-x-target)**2).mean(axis=1))
        scores=[dict(frame=frame,index=j,q1=number(a),phi=number(b),average=number((a+b)/2))
                for j,(a,b) in enumerate(zip(*losses,strict=True))]
        schedules+=scores
        estimates+=rank_summary(scores)
    pre="new_" if new else ""
    write(pre+"schedules",schedules)
    write(pre+"ranks",estimates)
    check(new)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    if len(sys.argv)==1:
        check()
        if (BASE/"paired_new_schedules.csv").exists():
            check(True)
    elif sys.argv[1:] in (["--previous"],["--new"]):
        rebuild(sys.argv[1:]==["--new"])
    else:
        raise SystemExit("Use --previous, --new or no flag to verify published tables.")
