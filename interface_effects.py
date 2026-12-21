"""Protocol 11. Compare changes on the same observation, with no conflict labels."""
from collections import defaultdict
import csv
from itertools import product
import math
from pathlib import Path
import random

import numpy as np

from complete_menu import OTHER,ALL,PANELS
from freeze import verify
from menu_analysis import materialize
from sources import P,load,uid

FORMATS=tuple(product(OTHER,ALL))
assert len(FORMATS)==480 and len(set(FORMATS))==480


def number(x):
    return format(float(x),".9f")


def interval(index,delta):
    clustered=defaultdict(list)
    for row,change in zip(index,delta):
        clustered[row["cluster"]].append(float(change))
    if len(clustered)<10:
        return None,None
    groups=[(sum(items),len(items)) for items in clustered.values()]
    draws=[]
    engine=random.Random(2106)
    for _ in range(5000):
        pairs=engine.choices(groups,k=len(groups))
        draws.append(sum(x for x,n in pairs)/sum(n for x,n in pairs))
    draws.sort()
    return number(draws[31]),number(draws[4968])


def labeldata(frame,ids):
    source,split,total=PANELS[frame]
    obs=load(P/f"{source}_{split}_neighbors.json")
    lookup={uid("neighbor",r["id"],r["action"]):r for r in obs if r["tier"]=="clean" and r["kind"]=="tool"}
    assert len(lookup)==total and len(ids)==len(set(ids)) and set(ids)<=lookup.keys()
    return [lookup[k] for k in ids]


def flips(x,axis):
    m=x.shape[axis]
    f=x.sum(axis=axis,dtype=np.int64)
    return 2*f*(m-f)/(m*(m-1))


def statistics(frame,model,family,view,index,a,b):
    n=len(index)
    m=len(a)
    assert a.shape==b.shape==(m,n) and m in (480,576)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    assert 0<=a.min()<=a.max()<=1
    baseline=a>=.5
    change=(baseline!=(b>=.5))
    num=baseline.sum(axis=0,dtype=np.int64)
    discord=change.sum(axis=0,dtype=np.int64)
    interface_numerators=2*num*(m-num)
    evidence_numerators=(m-1)*discord
    diff=interface_numerators-evidence_numerators
    delta=diff.astype(float)/(m*(m-1))
    assert np.allclose(delta,flips(baseline,0)-change.mean(axis=0))
    by_session=defaultdict(list)
    for item,v in zip(index,delta):
        by_session[item["sid"]].append(v)
    primary=family=="new" and view=="full" and frame!="pilot"
    lo,hi=interval(index,delta) if primary else (None,None)
    panel=baseline.reshape(m//24,24,n)
    fixed_codes=flips(panel,1).mean()
    fixed_order=flips(panel,0).mean()
    group=dict(project=frame,reader=model,family=family,view=view,n=n,
        sessions=len(by_session),components=len({v["cluster"] for v in index}),displays=m)
    left=int(interface_numerators.sum())
    right=int(discord.sum())
    fractions=dict(**group,primary=int(primary),display_pairs=n*m*(m-1),
        display_changes=left,evidence_pairs=n*m,evidence_changes=right,
        display_fraction=number(left/(n*m*(m-1))),evidence_fraction=number(right/(n*m)),
        difference=number(delta.mean()),lower9875=lo,upper9875=hi,
        display_higher=int((diff>0).sum()),same=int((diff==0).sum()),evidence_higher=int((diff<0).sum()),
        session_difference=number(np.mean([np.mean(z) for z in by_session.values()])),
        order_only=number(fixed_codes),assignment_only=number(fixed_order))
    avg=a.mean()
    v_menu=a.mean(axis=1).var()
    v_proposal=a.mean(axis=0).var()
    residual=np.mean((a-a.mean(axis=0,keepdims=True)-a.mean(axis=1,keepdims=True)+avg)**2)
    total=a.var()
    assert math.isclose(total,v_menu+v_proposal+residual,abs_tol=1e-12)
    variance=dict(**group,mean=number(avg),total=number(total),display=number(v_menu),proposal=number(v_proposal),
        residual=number(residual),display_share=number(v_menu/total) if total else None,
        proposal_share=number(v_proposal/total) if total else None,residual_share=number(residual/total) if total else None)
    return fractions,variance


def midranks(values):
    _,ids,counts=np.unique(values,return_inverse=True,return_counts=True)
    # Mean ordinal rank of all items sharing each value. Shift by one to start at one.
    r=(np.cumsum(counts)-(counts-1)/2)[ids]
    assert math.isclose(sum(r),len(r)*(len(r)+1)/2)
    return r


def rho(x,y):
    a=midranks(x)
    b=midranks(y)
    if not a.std() or not b.std():
        return None
    return number(np.corrcoef(a,b)[0,1])


def transport(model,panels):
    pilot=panels["pilot"]["full"][96:]
    rates=(pilot>=.5).sum(axis=1)
    order=sorted(range(len(FORMATS)),key=lambda j:(int(rates[j]),*FORMATS[j]))
    low,high=order[:48],order[-48:]
    assert len(set(low)|set(high))==96
    assignments=[]
    for j,(mapping,meaning) in enumerate(FORMATS):
        assignments.append(dict(reader=model,assignment=mapping,meanings=meaning,pilot_count=int(rates[j]),
            rank=order.index(j)+1,band="low" if j in low else "high" if j in high else "middle"))
    transport=[]
    for project,arrays in panels.items():
        a,b=arrays["full"][96:],arrays["bm1"][96:]
        f=(a>=.5).sum(axis=1)
        t=(b>=.5).sum(axis=1)
        n=a.shape[1]
        assert len(f)==len(t)==480
        def avg_count(w,tier):
            return float(w[tier].mean())
        lf,hf,lt,ht=avg_count(f,low),avg_count(f,high),avg_count(t,low),avg_count(t,high)
        transport.append(dict(project=project,reader=model,n=n,displays=480,tail=48,
            alarm_rank_rho=rho(rates,f),score_rank_rho=rho(pilot.mean(axis=1),a.mean(axis=1)),
            low_count=number(lf),high_count=number(hf),mean_count_gain=number(hf-lf),
            low_fraction=number(lf/n),high_fraction=number(hf/n),fraction_gain=number((hf-lf)/n),
            bm1_low_count=number(lt),bm1_high_count=number(ht),
            bm1_contrast=number((ht-lt)/n),low_bm1_minus_full=number((lt-lf)/n),
            high_bm1_minus_full=number((ht-hf)/n)))
    return assignments,transport


def write(name,records):
    with (Path("results")/("variation_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=records[0])
        w.writeheader()
        w.writerows(records)


def main():
    verify()
    work=defaultdict(list)
    for model in ("q1","phi"):
        panels={}
        for frame in PANELS:
            _,arrays,ids=materialize(frame,model,with_ids=True)
            indexed=labeldata(frame,ids)
            panels[frame]=arrays
            for family,start in (("new",96),("all",0)):
                for v,other in (("full","bm1"),("bm1","full")):
                    f,z=statistics(frame,model,family,v,indexed,arrays[v][start:],arrays[other][start:])
                    work["fractions"].append(f)
                    work["variance"].append(z)
            print("Matched perturbations",model,frame,len(ids),flush=True)
        ordering,values=transport(model,panels)
        work["ordering"].extend(ordering)
        work["transfer"].extend(values)
    for name,rows in work.items():
        write(name,rows)


if __name__=="__main__":
    main()
