"""Re-run the fixed capacity tests on complete, unseen display grids.

--earlier replays the old noncyclic results and compares every reused
summary against the original files before new inference.
"""
from collections import defaultdict
import csv
from fractions import Fraction
from pathlib import Path
import statistics
import sys

import numpy as np

from alarm_volume import read
import capacity as top
import capacity_policy as rule
from complete_menu import PANELS,one_condition,path
from freeze import verify
from interface_effects import interval,labeldata
from paired_schedule import number
from review_readers import DISPLAY,READERS,N_WORK,templates
from sources import load

SOURCES={"alarms":6,"work":6,"curve":486,"summary":12,"limits":12,"deletion":12,
         "volume":6,"starts":6,"load":24,"rules":12}


def collect(frame,model,base,tables):
    ids=sorted(base)
    n=len(ids)
    index=labeldata(frame,ids)
    expected=PANELS[frame][-1]
    assert n==len(index)==expected
    assert list(DISPLAY)==rule.MAP
    data={v:np.full((480,n),np.nan,dtype=np.float64) for v in rule.VIEWS}
    masses=[]
    ties=0
    exact=0
    tokens=0
    charged=0
    count=0
    longest=0
    missing=0
    for j,(a,o) in enumerate(DISPLAY):
        now=one_condition(model,frame,a,o,base)
        saved=load(path(frame,model,a,o))
        assert len(saved)==N_WORK[frame] and len(now)==n*2
        count+=len(saved)
        for z in saved.values():
            charged+=z["tokens"] if z["p"] else 0
        for v in rule.VIEWS:
            for i,id_ in enumerate(ids):
                item=now[id_,v]
                longest=max(longest,item["tokens"])
                if not item["p"]:
                    missing+=1
                    continue
                assert len(item["p"])==4 and item["tokens"]<=3072
                z=item["p"]["B"]
                assert 0<=z<=1 and 0<=item["mass"]<=1.00001
                masses.append(item["mass"])
                data[v][j,i]=z
                ties+=int(item["tie"])
                exact+=int(z==.5)
                tokens+=item["tokens"]
    logical=2*480*n
    assert missing+len(masses)==logical and count==480*N_WORK[frame]
    common=np.logical_and.reduce([np.isfinite(v).all(axis=0) for v in data.values()])
    tables["work"].append(dict(frame=frame,reader=model,n=n,complete=int(common.sum()),logical=logical,
        distinct=count,overflow=missing,tied_choices=ties,half_equalities=exact,
        mass_below_half=sum(m<.5 for m in masses),median_mass=number(statistics.median(masses)),
        logical_tokens=tokens,distinct_tokens=charged,longest=longest))
    if missing or not common.all():
        raise ValueError("Stop primary inference comparison and assess overlap")
    return data,ids,index


def alarms(frame,model,data,index,tables):
    x,y=(data[v] for v in rule.VIEWS)
    a,b=x>=.5,y>=.5
    n=len(index)
    d=480
    increase=(a[rule.START]^a[rule.END]).sum(axis=0)
    evidence=(a^b).sum(axis=0)
    marg=a.sum(axis=0)
    wide=2*marg*(d-marg)
    assert len(marg)==n
    # Exact status differences at the level of a proposal.
    by_item=(increase.astype(np.int64)-3*evidence)/1440
    lo,hi=interval(index,by_item) if frame!="pilot" else (None,None)
    vol=rule.movements(a,b)
    assert vol["swap_flips"]==increase.sum() and vol["evidence_flips"]==3*evidence.sum()
    count=dict(frame=frame,reader=model,n=n,edges=1440,**vol)
    tables["volume"].append(count)
    wide_total=int(wide.sum())
    evidence_total=int(evidence.sum())
    step=int(increase.sum())
    # A second computation uses XOR and no marginal-count formula.
    ff=np.packbits(a,axis=1,bitorder="little")
    masks=[int.from_bytes(v.tobytes(),byteorder="little") for v in ff]
    exact=sum((m^other).bit_count() for i,m in enumerate(masks) for other in masks[:i])
    assert 2*exact==wide_total
    tables["alarms"].append(dict(frame=frame,reader=model,n=n,sessions=len({r["sid"] for r in index}),
        groups=len({r["cluster"] for r in index}),displays=d,wide=wide_total,
        adjacent=step,evidence=evidence_total,
        adjacent_gap=number(Fraction(step-3*evidence_total,1440*n)),lower9875=lo,upper9875=hi,
        wide_gap=number(Fraction(wide_total-479*evidence_total,d*479*n))))
    tables["starts"].append(rule.start_test(frame,model,x,y,count))


def slots(frame,model,data,index,tables):
    x,y=(data[v] for v in rule.VIEWS)
    n=len(index)
    pairs=top.neighbors("noncyclic")
    assert pairs==list(zip(rule.START,rule.END,strict=True))
    tag=dict(frame=frame,reader=model,family="noncyclic",n=n,
             groups=len({r["cluster"] for r in index}),displays=480)
    curve=list(top.all_budgets(x,y,pairs,tag))
    assert len(curve)==n-1
    tables["curve"].extend(curve)
    chosen,=[r for r in curve if int(r["main"])]
    identity=dict(**tag,slots=top.quota(n))
    for key,vals in (("summary",top.summaries(curve)),("limits",top.limits(x,y,pairs,chosen)),
                     ("deletion",top.delete_each(x,y,pairs,index))):
        tables[key].extend(dict(**identity,**r) for r in vals)


def advance(frame,model,data,ids,index,development,tables):
    sources={v:rule.cutoff(development[0][v],development[1]) for v in rule.VIEWS}
    assert not set(ids)&set(development[1])
    n=len(index)
    k=top.quota(n)
    for name in rule.POLICIES:
        tag=dict(frame=frame,reader=model,n=n,slots=k,policy=name)
        flags={}
        for v in rule.VIEWS:
            f,left,right=rule.apply_policy(data[v],ids,name,v,sources,development)
            flags[v]=f
            counts=f.sum(axis=1)
            tables["load"].append(dict(**tag,view=v,minimum=int(counts.min()),maximum=int(counts.max()),
                total=int(counts.sum()),absolute_error=int(abs(counts-k).sum()),
                under=int((counts<k).sum()),at_quota=int((counts==k).sum()),over=int((counts>k).sum()),
                pilot_tied_displays=left,threshold_equalities=right))
        a,b=flags["full"],flags["bm1"]
        changes=rule.movements(a,b)
        tables["rules"].append(dict(**tag,edges=1440,**changes,**rule.deletion(a,b,index)))


def compare(data):
    prior=read("adjacent_effects")
    broad=read("variation_fractions")
    for r in data["alarms"]:
        def find(rows,key,val):
            hit,=[z for z in rows if z["project"]==r["frame"] and z["reader"]==r["reader"] and
                   z["family"]=="new" and z[key]==val]
            return hit
        a=find(prior,"part","any")
        b=find(broad,"view","full")
        assert (int(a["swap_changes"]),int(a["evidence_changes"]))==(r["adjacent"],3*r["evidence"])
        assert (int(b["display_changes"]),int(b["evidence_changes"]))==(r["wide"],r["evidence"])
        assert abs(float(a["difference"])-float(r["adjacent_gap"]))<1e-8
        if r["frame"]!="pilot":
            for key in ("lower9875","upper9875"):
                assert float(a[key])==float(r[key])
    for stem in set(SOURCES)-{"alarms","work"}:
        earlier=[r for r in read("capacity_"+stem) if r.get("family","noncyclic")=="noncyclic"]
        def contents(rows):
            return sorted(tuple(sorted((k,str(v) if v is not None else "") for k,v in r.items())) for r in rows)
        assert contents(earlier)==contents(data[stem])
    print("Reproduced all eight earlier noncyclic tables before the new comparison.",flush=True)


def release(tables):
    assert all(r["complete"]==r["n"] and not r["overflow"] for r in tables["work"])
    assert all(r["active"]!=1 and (r["active"]!=2 or r["withheld"]) for r in tables["curve"])
    assert all(min(r["n"] for r in rows)>=29 for rows in tables.values())
    for name,rows in tables.items():
        with Path("results","readers_"+name+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def run(previous=False):
    verify()
    tables=defaultdict(list)
    full=templates()
    models=("q1","phi") if previous else READERS
    if not all(path(f,m,a,o).is_file() for m in models for f in full for a,o in DISPLAY):
        raise ValueError("Require both complete reader grids before analysis")
    for model in models:
        for frame in ("pilot","mono","excel"):
            a,ids,index=collect(frame,model,full[frame],tables)
            alarms(frame,model,a,index,tables)
            slots(frame,model,a,index,tables)
            if frame=="pilot":
                development=(a,ids)
            else:
                advance(frame,model,a,ids,index,development,tables)
            print("Confirmed reader grid",frame,model,flush=True)
    assert {k:len(v) for k,v in tables.items()}==SOURCES
    if previous:
        compare(tables)
    else:
        release(tables)
        print("Verified complete additional reader grids and aggregate counts.",flush=True)


if __name__=="__main__":
    assert sys.argv[1:] in ([],["--earlier"])
    run(bool(sys.argv[1:]))
