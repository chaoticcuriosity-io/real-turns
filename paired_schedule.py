"""Protocol 40. Exact finite paired-display errors on historical proposal panels."""
from collections import defaultdict
import csv
import math
from pathlib import Path
import random
import sys

import numpy as np

import counterbalance as cb
from complete_menu import ALL,MAPPINGS,CYCLIC,OTHER
from freeze import verify
from interface_effects import labeldata
from menu_analysis import materialize

READERS=("q1","phi")
ORDER=tuple(cb.orders())
assert tuple(ALL)==cb.ALL and tuple(CYCLIC)==cb.CYCLIC and not set(OTHER)&set(CYCLIC)
assert len(MAPPINGS)==24 and len(ORDER)==len(set(ORDER))==576
DESIGN=np.array([[24*j+cb.ALL.index(o) for j,o in enumerate(plan)] for plan in ORDER])
assert DESIGN.shape==(576,4) and np.all(np.bincount(DESIGN.ravel())==24)


def number(x):
    if x is not None:
        assert math.isfinite(float(x))
        return format(float(x),".12f")


def save(name,rows):
    assert rows
    with Path("results","paired_"+name+".csv").open("w",encoding="utf-8",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def display(n):
    return dict(index=n,**{"order"+str(j+1):o for j,o in enumerate(ORDER[n])})


def resolve(arrays):
    x=arrays["full"]
    y=arrays["bm1"]
    assert x.shape==y.shape and x.shape[0]==576 and x.dtype==y.dtype==np.float64
    for a in (x,y):
        assert np.isfinite(a).all() and 0<=np.min(a)<=np.max(a)<=1
    target=np.mean(y[96:],axis=0)-np.mean(x[96:],axis=0)
    a,b=(z[:96] for z in (x,y))
    full,top=(z[DESIGN].mean(axis=1) for z in (a,b))
    assert np.allclose(full.mean(axis=0),a.mean(axis=0),atol=1e-13,rtol=0)
    assert np.allclose(top.mean(axis=0),b.mean(axis=0),atol=1e-13,rtol=0)
    return target,dict(single=(a,b),balanced=(full,top))


def fit(panels):
    losses=[]
    for reader in READERS:
        target,plans=panels[reader]
        full,top=plans["balanced"]
        losses.append(((top-full-target)**2).mean(axis=1))
    total=(losses[0]+losses[1])/2
    fit_index=int(np.argmin(total))
    rows=[dict(**display(j),q1=number(losses[0][j]),phi=number(losses[1][j]),
               average=number(total[j]),selected=int(j==fit_index)) for j in range(len(ORDER))]
    assert len({x["average"] for x in rows if x["selected"]})==1
    assert min(rows,key=lambda r:(float(r["average"]),r["index"]))["index"]==fit_index
    save("fit",rows)
    return fit_index


def mean_delta(x):
    return x-np.mean(x,axis=0)


def moments(x,y,target,kind):
    # Across schedules. The factor for sampling four of 96 is for population
    # variance defined with the population size in the denominator.
    factor=(96-4)/(4*95) if kind=="random_four" else 1.
    diff=y-x
    mx=mean_delta(x)
    my=mean_delta(y)
    gap=np.mean(diff,axis=0)-target
    bias_sq=gap**2
    vx=np.mean(mx**2,axis=0)*factor
    vy=np.mean(my**2,axis=0)*factor
    covariance=np.mean(mx*my,axis=0)*factor
    independent=vx+vy+bias_sq
    paired=np.mean(mean_delta(diff)**2,axis=0)*factor+bias_sq
    if factor==1:
        explicit=np.mean((diff-target)**2,axis=0)
        assert np.max(np.abs(explicit-paired))<1e-12
        paired=explicit
    assert np.max(np.abs(independent-paired-2*covariance))<1e-12
    return dict(target=target,estimate=np.mean(diff,axis=0),bias_sq=bias_sq,
                var_full=vx,var_bm1=vy,covariance=covariance,
                independent=independent,paired=paired,saved=independent-paired)


def summarize(stats):
    means={k:float(np.mean(v)) for k,v in stats.items()}
    a=means["paired"]
    b=means["independent"]
    # Zero differences within 1e-14 are treated as numerical ties for the
    # descriptive per-proposal count only. Decisions use unrounded means.
    x=stats["saved"]
    return {**{k:number(v) for k,v in means.items()},
            "root_paired":number(math.sqrt(a)),"root_independent":number(math.sqrt(b)),
            "relative":number((b-a)/b) if b>0 else None,
            "better":int((x>1e-14).sum()),"same":int((abs(x)<=1e-14).sum()),
            "worse":int((x< -1e-14).sum())}


def compare_signs(x,y,target,matching):
    pos=np.nonzero(abs(target)>=.05)[0]
    n=len(pos)
    draws=len(x) if matching else len(x)**2
    counts=np.zeros(3,dtype=np.int64)
    for i in pos:
        a=x[:,i]
        b=y[:,i]
        if target[i]<0:
            a,b=b,a
        if matching:
            win=(b>a).sum()
            wrong=(b<a).sum()
        else:
            ordered=np.sort(a)
            win=np.searchsorted(ordered,b,side="left").sum()
            wrong=draws-np.searchsorted(ordered,b,side="right").sum()
        counts+=(win,draws-win-wrong,wrong)
    assert counts.sum()==n*draws and np.min(counts)>=0
    suppress=(n<2 or len(target)-n==1)
    return dict(n=n,schedules=draws,**{key:(None if suppress else int(z)) for key,z in zip(
        ("correct","tie","opposite"),counts)},withheld=int(suppress))


def interval(rows,values):
    groups=defaultdict(list)
    for row,v in zip(rows,values,strict=True):
        groups[row["cluster"]].append(float(v))
    if len(groups)<10:
        return None,None
    obs=[(len(v),sum(v)) for v in groups.values()]
    rng=random.Random(2106)
    draws=[]
    for _ in range(20000):
        sample=rng.choices(obs,k=len(obs))
        draws.append(sum(s for n,s in sample)/sum(n for n,s in sample))
    draws.sort()
    return number(draws[249]),number(draws[19749])


def sensitivity(rows,values):
    def by(field):
        parts=defaultdict(list)
        for r,x in zip(rows,values,strict=True):
            parts[r[field]].append(x)
        return parts
    projects=by("project")
    sessions=by("sid")
    lo=hi=None
    if len(projects)>=3 and min(map(len,projects.values()))>=2:
        loo=[np.mean([v for r,v in zip(rows,values) if r["project"]!=p]) for p in projects]
        lo,hi=min(loo),max(loo)
    def safe_mean(groups):
        # If exactly one group has size one and every other group has the
        # same size, two different weightings would solve for that outcome.
        sizes=list(map(len,groups.values()))
        if sizes.count(1)==1 and len(set(sizes))==2:
            return None
        return number(np.mean([np.mean(s) for s in groups.values()]))
    return dict(average=number(np.mean(values)),equal_session=safe_mean(sessions),
         equal_project=safe_mean(projects),leave_low=number(lo),leave_high=number(hi))


def summarize_frame(t,frame,reader,rows,arrays,winner):
    target,plans=resolve(arrays)
    n=len(target)
    assert n==len(rows) and n>=2
    keys=dict(frame=frame,reader=reader,n=n)
    projects={r["project"] for r in rows}
    groups=len({r["cluster"] for r in rows})
    t["samples"].append(dict(**keys,sessions=len({r["sid"] for r in rows}),groups=groups,
        projects=len(projects),largest=max(sum(r["project"]==p for r in rows) for p in projects),
        threshold=int(n>=20 and groups>=10)))
    losses={}
    for name in ("single","random_four","balanced"):
        x,y=plans["single" if name=="random_four" else name]
        if name!="random_four":
            for matched in (False,True):
                t["signs"].append(dict(frame=frame,reader=reader,design=name,
                    matched=int(matched),frame_n=n,**compare_signs(x,y,target,matched)))
        m=moments(x,y,target,name)
        losses[name]=m
        t["moments"].append(dict(**keys,unit="proposal",design=name,**summarize(m)))
        batch=moments(x.mean(axis=1,keepdims=True),y.mean(axis=1,keepdims=True),
                      target.mean(keepdims=True),name)
        t["moments"].append(dict(**keys,unit="frame",design=name,**summarize(batch)))
    pilots={}
    for name,k,design in (("pilot",winner,"balanced"),("first",0,"balanced"),("canonical",0,"single")):
        x,y=plans[design]
        change=y[k]-x[k]
        scores=(change-target)**2
        pilots[name]=scores
        t["fixed"].append(dict(**keys,schedule=name,index=k,change=number(np.mean(change)),
            target=number(np.mean(target)),mse=number(np.mean(scores)),root=number(math.sqrt(np.mean(scores))),
            frame_mse=number(np.mean(change-target)**2)))
    matched=losses["balanced"]["paired"]
    contrasts=dict(pairing=losses["balanced"]["saved"],selection=matched-pilots["pilot"],
                   budget=losses["single"]["paired"]-matched,
                   balancing=losses["random_four"]["paired"]-matched,
                   vs_canonical=pilots["canonical"]-pilots["pilot"],
                   vs_first=pilots["first"]-pilots["pilot"])
    for label,effect in contrasts.items():
        lo,hi=interval(rows,effect) if label in ("pairing","selection") else (None,None)
        t["effects"].append(dict(**keys,contrast=label,**sensitivity(rows,effect),
             low975=lo,high975=hi,positive=int(np.mean(effect)>0),
             better=int((effect>1e-14).sum()),same=int((abs(effect)<=1e-14).sum()),
             worse=int((effect< -1e-14).sum())))
    # For each proposal, compare every particular four-display schedule
    # against every single matched display. Both views always use the same display.
    full,top=plans["balanced"]
    fs,ts=plans["single"]
    four=(top-full-target)**2
    one=(ts-fs-target)**2
    win=total=equal=0
    for j in range(n):
        ordered=np.sort(one[:,j])
        left=np.searchsorted(ordered,four[:,j],side="left")
        right=np.searchsorted(ordered,four[:,j],side="right")
        win+=int((96-right).sum())
        equal+=int((right-left).sum())
        total+=96*576
    assert total==96*576*n
    t["budget"].append(dict(**keys,comparisons=total,better=win,same=equal,worse=total-win-equal))


def previous(frame,reader):
    _,arrays,ids=materialize(frame,reader,with_ids=True)
    rows=[dict(r,project=frame) for r in labeldata(frame,ids)]
    return rows,arrays,ids


def old():
    pilot={m:previous("pilot",m) for m in READERS}
    assert pilot["q1"][2]==pilot["phi"][2] and len(pilot["q1"][2])==82
    winner=fit({m:resolve(pilot[m][1]) for m in READERS})
    t=defaultdict(list)
    for frame in ("pilot","mono","excel"):
        for reader in READERS:
            rows,arrays,ids=pilot[reader] if frame=="pilot" else previous(frame,reader)
            summarize_frame(t,frame,reader,rows,arrays,winner)
    for name,rows in t.items():
        save(name,rows)
    print("Completed six historical panels and one shared pilot choice.")
    return winner

if __name__=="__main__":
    verify()
    if sys.argv[1:]==["--previous"]:
        old()
    else:
        raise SystemExit("Choose --previous.")
