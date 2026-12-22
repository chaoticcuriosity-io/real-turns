"""Study 50. Exact re-ranking under one observation per linked group."""
from collections import defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
from math import prod
from pathlib import Path
import sys

import numpy as np

import capacity
from alarm_volume import read
from capacity_policy import START,END
from events import words
from freeze import verify
from joint_ranks import Choices,check_subset
from reader_transfer import collect,templates,DISPLAY,READERS,path
from sources import uid
from supplement import structural
from transfer_sensitivity import partition,GROUPINGS

FRAMES=("mono","excel")
EDGES=tuple(capacity.neighbors("noncyclic"))
HALF=tuple((i,j) for i,j in EDGES if i<j)
EVIDENCE=tuple((i,i+480) for i in range(480))
assert len(HALF)==720 and list(EDGES)==list(zip(START,END,strict=True))
assert sorted(HALF+tuple((j,i) for i,j in HALF))==sorted(EDGES)


def plan(frame,ids,index):
    data,items=structural(frame,"transfer")
    observed={r["id"]:r for r in items if r["kind"]=="tool" and r["tier"]=="clean"}
    assert sorted(observed)==ids
    rows=[]
    for j,(sid,ref) in enumerate(zip(ids,index,strict=True)):
        r=observed[sid]
        assert all(r[k]==ref[k] for k in ("cluster","history","action"))
        rows.append(dict(cluster=r["cluster"],delta=j,
            action=uid(data[r["action"]]["text"]),request=uid(words(data[r["history"][-1]]["text"]))))
    out={}
    for mode in GROUPINGS:
        groups=sorted(tuple(sorted(g)) for g in partition(rows,mode))
        # Independent connected components by graph traversal.
        keys=["cluster"]+[k for k in ("action","request") if mode in (k,"either")]
        unseen=set(range(len(rows)))
        pieces=[]
        while unseen:
            front=[min(unseen)]
            seen=set()
            while front:
                prev=front.pop()
                if prev in seen:
                    continue
                unseen.remove(prev)
                seen.add(prev)
                front.extend(i for i in unseen if any(rows[i][k]==rows[prev][k] for k in keys))
            pieces.append(tuple(sorted(seen)))
        assert groups==pieces
        expected=[r for r in read("threshold_grouping") if r["project"]==frame and r["grouping"]==mode]
        assert len(expected)==2
        for r in expected:
            assert (len(groups),max(map(len,groups)))==(int(r["components"]),int(r["largest"]))
        assert min(map(len,groups))>0 and len(groups)>=10
        out[mode]=tuple(groups)
    return out


@lru_cache(None)
def reference(frame,reader):
    src="capacity" if reader in ("q1","phi") else "readers"
    def target(kind):
        return [r for r in read(src+"_"+kind) if r["frame"]==frame and r["reader"]==reader]
    alarms,=target("volume")
    slots,=[r for r in target("summary") if r["family"]=="noncyclic" and r["edit"]=="neighbor"]
    return tuple(int(r[k]) for r,k in ((alarms,"swap_flips"),(alarms,"evidence_flips"),
                                       (slots,"changed"),(slots,"evidence")))


def value(x):
    assert type(x) is Fraction and -1<=x<=1
    return format(round(x*1000)/1000,".3f")


def encode(steps,evidence):
    gap=steps-evidence
    return dict(swap=value(steps),evidence=value(evidence),gap=value(gap),sign=(gap>0)-(gap<0))


def alarms(x,y,groups,prior):
    flips=((x[START]>=.5)!=(x[END]>=.5)).sum(axis=0).tolist()
    retrieval=((x[START]>=.5)!=(y[START]>=.5)).sum(axis=0).tolist()
    assert (sum(flips),sum(retrieval))==prior[:2]
    n=len(groups)
    size=prod(map(len,groups))
    def mean(values):
        a=sum(Fraction(sum(values[i] for i in group),len(group)) for group in groups)
        b=sum(sum(values[i] for i in group)*(size//len(group)) for group in groups)
        assert a*size==b
        return a/(1440*n)
    delta=[a-b for a,b in zip(flips,retrieval,strict=True)]
    low=Fraction(sum(min(delta[i] for i in group) for group in groups),1440*n)
    high=Fraction(sum(max(delta[i] for i in group) for group in groups),1440*n)
    assert low<=mean(delta)==mean(flips)-mean(retrieval)<=high
    return dict(**encode(mean(flips),mean(retrieval)),low=value(low),high=value(high),
                strictly_positive=int(low>0),strictly_negative=int(high<0))


def orders(x,y,reverse):
    scores=np.vstack([x,y])
    n=scores.shape[1]
    a=np.arange(n)
    indices=np.lexsort((np.broadcast_to(-a if reverse else a,scores.shape),-scores),axis=1)
    alt=(n-1-np.argsort(-scores[:,::-1],kind="stable")) if reverse else np.argsort(-scores,kind="stable")
    assert np.array_equal(indices,alt)
    return list(map(tuple,indices.tolist()))


def all_small(groups,first,other,k,counts):
    """Every representative set and display comparison, independently.

    Project the full-data ranks onto each representative set. Smallest
    k ranks win. This check uses no polynomial or shared bitset routine.
    """
    if prod(map(len,groups))>500:
        return
    from itertools import product
    for rankings,(left,right) in zip((first,other),counts,strict=True):
        masses=[0,0]
        ranks=np.argsort(np.array(rankings),axis=1)
        for choice in product(*groups):
            subrank=ranks[:,choice]
            chosen=subrank<=np.partition(subrank,k-1,axis=1)[:,k-1,None]
            assert (chosen.sum(axis=1)==k).all()
            masses[0]+=int((chosen[START]&~chosen[END]).sum())
            masses[1]+=int((chosen[:480]&~chosen[480:]).sum())
        assert masses==[left,right]


def rank_totals(groups,first,other,prior,check=False):
    quota=capacity.quota(len(groups))
    core=Choices(groups,quota)
    if check:
        assert all(len(g)==1 for g in groups)
    else:
        # Brute force on a real subpanel. Never print or export its results.
        for orders_ in (first,other):
            check_subset(groups,orders_,HALF[:6]+EVIDENCE[:6])
    @lru_cache(None)
    def state(order):
        return core.order(order)
    @lru_cache(None)
    def count(r,s):
        return core.replacements(state(r),state(s))
    results=[]
    both=[]
    for j,arr in enumerate((first,other)):
        same=0
        for a,b in HALF:
            m=count(arr[a],arr[b])
            assert m==count(arr[b],arr[a])
            same+=2*m
        diff=sum(count(arr[a],arr[b]) for a,b in EVIDENCE)
        if check and not j:
            assert (same,diff)==prior[2:]
        both.append((same,diff))
        results.append(dict(tie=("asc","desc")[j],**encode(
            Fraction(same,core.count*1440*quota),Fraction(diff,core.count*480*quota))))
    all_small(groups,first,other,quota,both)
    return results


def calculate(frame,model,data,index,ids):
    prior=reference(frame,model)
    grid=plan(frame,ids,index)
    x,y=(data[k] for k in ("full","bm1"))
    assert x.shape==y.shape==(480,len(ids))
    assert np.isfinite(x).all() and np.isfinite(y).all()
    first,other=[orders(x,y,v) for v in (False,True)]
    baseline=tuple((j,) for j in range(len(ids)))
    rank_totals(baseline,first,other,prior,True)
    @lru_cache(None)
    def result(groups):
        return alarms(x,y,groups,prior),rank_totals(groups,first,other,prior)
    answer=defaultdict(list)
    for mode,groups in grid.items():
        meta=dict(frame=frame,reader=model,grouping=mode,n=len(ids),groups=len(groups),
            largest=max(map(len,groups)),choices=prod(map(len,groups)),slots=capacity.quota(len(groups)))
        direct,rank=result(groups)
        answer["alarms"].append(dict(**meta,**direct))
        answer["lists"].extend(dict(**meta,**r) for r in rank)
        print("Representative ranks checked",frame,model,mode,flush=True)
    return answer


def guard(tables):
    assert set(tables)=={"alarms","lists"}
    for key,rows in tables.items():
        assert len(rows)==(16 if key=="alarms" else 32)
        assert len({(r["reader"],r["frame"],r["grouping"],r.get("tie")) for r in rows})==len(rows)
        for r in rows:
            assert int(r["groups"])>=10 and int(r["slots"])>1
            assert int(r["choices"])>1 and int(r["n"])>=29
            assert abs(float(r["swap"])-float(r["evidence"])-float(r["gap"]))<.0011
            assert 0<=float(r["swap"])<=1 and 0<=float(r["evidence"])<=1
            assert int(r["sign"]) in (-1,0,1)


def main(later):
    verify()
    models=READERS if later else ("q1","phi")
    full=templates()
    if later and not all(Path("results","readers_"+key+".csv").is_file()
                         for key in ("work","summary","volume","rules")):
        raise ValueError("Require completed study 44")
    if not all(path(f,m,a,o).is_file() for m in models for f in full for a,o in DISPLAY):
        raise ValueError("Require two complete paired reader grids")
    tables=defaultdict(list)
    for model in models:
        for frame in FRAMES:
            data,ids,meta=collect(frame,model,full[frame],defaultdict(list))
            for name,rows in calculate(frame,model,data,meta,ids).items():
                tables[name].extend(rows)
    guard(tables)
    for name,rows in tables.items():
        source="representatives_"+("extra_" if later else "")+name
        with Path("results",source+".csv").open("w",encoding="utf8",newline="") as fh:
            w=csv.DictWriter(fh,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("One representative per group checked.",flush=True)


if __name__=="__main__":
    assert sys.argv[1:] in (["--earlier"],["--additional"])
    main(sys.argv[1]=="--additional")
