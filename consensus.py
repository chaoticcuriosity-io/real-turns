"""Study 53. Exact disagreement from fixed lists and disjoint four-call comparisons.

Uses existing public designs, exactly the observed scores and no labels.
A row represents aggregates over all proposals and displays, never a vote
count, rank, score or decision for one proposal.
"""
from collections import defaultdict
import csv
from pathlib import Path
import sys

import numpy as np

from complete_menu import PANELS,MEANINGS
from freeze import verify
from paired_schedule import DESIGN
from reader_transfer import collect
from review_readers import READERS,DISPLAY,blocks,templates

OLD=("q1","phi")
PERCENT=(10,20,30)
OUT=Path("results")
METHODS=("mean","count","rank","id","best","worst")
FOLDS=5


def folds():
    partitions=[]
    labels=tuple(DISPLAY)
    seen=[]
    for block in blocks():
        sample=np.array([labels.index(x) for x in block],int)
        seen.extend(sample.tolist())
        reference=np.setdiff1d(np.arange(480),sample)
        plan=sample[DESIGN]
        assert len(reference)==384 and len(set(sample))==96 and not set(sample)&set(reference)
        assert plan.shape==(576,4) and np.all(np.bincount(plan.ravel(),minlength=480)[sample]==24)
        for sequence in plan:
            assignments,orders=zip(*(labels[i] for i in sequence),strict=True)
            for column in (*zip(*assignments),*zip(*orders)):
                assert sorted(column)==list(MEANINGS)
        partitions.append((plan,reference))
    assert sorted(seen)==list(range(480)) and len(partitions)==FOLDS
    return partitions


def ranking(scores):
    order=np.argsort(-scores,axis=-1,kind="stable")
    return np.argsort(order,axis=-1)+1


def indices(scores,k,secondary=None):
    if secondary is None:
        return np.argsort(-scores,axis=-1,kind="stable")[...,:k]
    # lexsort is stable, leaving input column order as the final key.
    return np.lexsort((-secondary,-scores),axis=-1)[...,:k]


def existing(frame,model):
    stem="capacity" if model in OLD else "readers"
    with (OUT/(stem+"_curve.csv")).open(encoding="utf-8-sig",newline="") as file:
        return {int(r["slots"]):int(r["presentation"]) for r in csv.DictReader(file)
                if r["frame"]==frame and r["reader"]==model and r["family"]=="noncyclic"}


def bounds(data,head,tables):
    total,n=data.shape
    assert total==480 and head["n"]==n
    ranks=ranking(data)
    assert np.all(np.sort(ranks,axis=1)==np.arange(1,n+1))
    mean=data.sum(axis=0)
    byrank=-ranks.sum(axis=0)
    expected=existing(head["frame"],head["reader"]) if head["view"]=="full" else {}
    if head["view"]=="full":
        assert len(expected)==n-1
    for k in range(1,n):
        lists=ranks<=k
        counts=lists.sum(axis=0)
        assert counts.sum()==total*k
        # Sum of all ordered replacements across distinct display pairs.
        pair=int(total*total*k-counts@counts)
        assert pair==int((counts*(total-counts)).sum())
        if expected:
            assert pair==expected[k]
        denominator=k*total
        best=int(denominator-np.sort(counts)[-k:].sum())
        probability=int(denominator-counts[indices(mean,k)].sum())
        average_rank=int(denominator-counts[indices(byrank,k,mean)].sum())
        assert 0<=best<=min(probability,average_rank)<=max(probability,average_rank)<=denominator
        assert total*best<=pair<=k*total*(total-1)
        # Independent computation against every actual list including both edge budgets.
        target=indices(counts,k)
        assert int((~lists[:,target]).sum())==best
        hide=k==1 or k==n-1
        tables["curve"].append(dict(**head,slots=k,displays=total,pair_changed=pair,total=denominator,
            withheld=int(hide),minimum="" if hide else best,mean="" if hide else probability,
            rank="" if hide else average_rank))
    alarms=data>=.5
    freq=alarms.sum(axis=0)
    free=int(np.minimum(freq,total-freq).sum())
    fixed=mean>=.5*total
    actual=int((alarms!=fixed[None,:]).sum())
    assert actual==int(np.where(fixed,total-freq,freq).sum()) and free<=actual
    assert free==int((alarms!=(freq*2>=total)[None,:]).sum())
    mixed=int(((freq>0)&(freq<total)).sum())
    pair=int(2*(freq@(total-freq)))
    assert free*total<=pair<=2*free*total
    hide=mixed<3
    tables["alarm"].append(dict(**head,total=n*total,withheld=int(hide),
        minimum="" if hide else free,mean="" if hide else actual,pair_changed="" if hide else pair))


def direct(x,ranks,lsts,selected,ref,plan,k,hit):
    # Python sets and tuple keys only, independent of numpy sort and hit counting.
    n=x.shape[1]
    options=range(n)
    expected=[]
    seen=[]
    for j in [*ref,*plan[0]]:
        order=sorted(options,key=lambda i:(-x[j,i],i))
        included=set(order[:k])
        expected.append(included)
        if len(expected)>len(ref):
            seen.append({i:r+1 for r,i in enumerate(order)})
            assert all(ranks[j,i]==seen[-1][i] for i in options)
        assert included==set(np.flatnonzero(lsts[j]))
    train=expected[-4:]
    target=expected[:-4]
    score=[sum(float(x[j,i]) for j in plan[0]) for i in options]
    cnt=[sum(i in a for a in train) for i in options]
    held=[sum(i in a for a in target) for i in options]
    sr=[sum(d[i] for d in seen) for i in options]
    keys={"mean":lambda i:(-score[i],i),"count":lambda i:(-cnt[i],-score[i],i),
          "rank":lambda i:(sr[i],-score[i],i),"id":lambda i:(-cnt[i],i),
          "best":lambda i:(-cnt[i],-held[i],i),"worst":lambda i:(-cnt[i],held[i],i)}
    for name,key in keys.items():
        choice=set(sorted(options,key=key)[:k])
        assert choice==set(selected[name][0])
        assert sum(len(choice-other) for other in target)==len(ref)*k-int(hit[name][0])


def rotation(head,x,ranks,plan,target,k,fold,rate,reverse):
    lists=ranks<=k
    d=len(target)
    assert d==384
    held=lists[target].sum(axis=0)
    optimum=int(k*d-np.sort(held)[-k:].sum())
    counts=lists[plan].sum(axis=1)
    total_rank=ranks[plan].sum(axis=1)
    # Four binary32 probabilities accumulated in binary64 in schedule order.
    mean=sum((x[plan[:,j]] for j in range(4)),start=np.zeros_like(counts,dtype=np.float64))
    selected=dict(mean=indices(mean,k),count=indices(counts,k,mean),
                  rank=indices(-total_rank,k,mean),id=indices(counts,k))
    broadcast=np.broadcast_to(held,mean.shape)
    selected.update(best=indices(counts,k,broadcast),worst=indices(counts,k,-broadcast))
    hit={key:held[p].sum(axis=1) for key,p in selected.items()}
    direct(x,ranks,lists,selected,target,plan,k,hit)
    allowed=np.sort(counts,axis=1)[:,-k:].sum(axis=1)
    for key in ("count","id","best","worst"):
        assert (np.take_along_axis(counts,selected[key],axis=1).sum(axis=1)==allowed).all()
        assert (hit["worst"]<=hit[key]).all() and (hit["best"]>=hit[key]).all()
    for key in ("mean","rank"):
        assert (np.take_along_axis(counts,selected[key],axis=1).sum(axis=1)<=allowed).all()
    border=np.sort(counts,axis=1)
    split=border[:,-k]==border[:,-k-1]
    assert np.all(split|(hit["best"]==hit["worst"]))
    loss={name:int((k*d-hit[name]).sum()) for name in METHODS}
    assert optimum*576<=min(loss.values()) and max(loss.values())<=k*d*576
    gap=hit["count"]-hit["mean"]
    better,equal,worse=[int(np.sum(test)) for test in (gap>0,gap==0,gap<0)]
    assert better+equal+worse==576
    assert int(gap.sum())==loss["mean"]-loss["count"]
    return dict(**head,percent=rate,slots=k,reverse=int(reverse),fold=fold,schedules=576,
                reference=d,total=k*d*576,minimum=optimum*576,
                split=int(split.sum()),better=better,equal=equal,worse=worse,**loss)


def panel(frame,model,view,scores,index,parts,tables):
    n=len(index)
    assert scores.shape==(480,n) and n==PANELS[frame][-1]
    assert np.isfinite(scores).all() and scores.dtype==np.float64 and scores.min()>=0 and scores.max()<=1
    head=dict(frame=frame,reader=model,view=view,n=n,groups=len({r["cluster"] for r in index}))
    bounds(scores,head,tables)
    for reverse in (False,True):
        x=scores[:,::-1] if reverse else scores
        ranks=ranking(x)
        for rate in PERCENT:
            k=(n*rate+99)//100
            assert 1<k<n-1
            cells=[rotation(head,x,ranks,plan,target,k,f+1,rate,reverse)
                   for f,(plan,target) in enumerate(parts)]
            tables["folds"].extend(cells)
            summary=dict(**head,percent=rate,slots=k,reverse=int(reverse),folds=FOLDS)
            for key in ("schedules","total","minimum","split","better","equal","worse",*METHODS):
                summary[key]=sum(z[key] for z in cells)
            for name in ("count","rank","id"):
                difference=summary[name]-summary["mean"]
                summary[name+"_minus_mean"]=difference
                summary[name+"_gap"]=format(difference/summary["total"],".12f")
                summary[name+"_wins"]=sum(z[name]<z["mean"] for z in cells)
            if not reverse:
                optimum=tables["curve"][-n+k]["minimum"]
                assert tables["curve"][-n+k]["slots"]==k
                # The minimum averaged over rotating references cannot be larger
                # than the loss of a single list shared over all five references.
                assert summary["minimum"]<=int(optimum)*FOLDS*576*384//480
            tables["summary"].append(summary)


def guard(tabs):
    assert set(tabs)=={"curve","alarm","folds","summary"}
    assert len(tabs["curve"])==4*sum(d[-1]-1 for d in PANELS.values())
    assert len(tabs["alarm"])==12 and len(tabs["summary"])==72 and len(tabs["folds"])==360
    for name,rows in tabs.items():
        for r in rows:
            assert r["frame"] in PANELS and int(r["n"])==PANELS[r["frame"]][-1] and int(r["groups"])>=10
            assert not set(r)&{"id_key","action","sid","hash","prompt","probability","cluster","label"}
            if name=="curve":
                assert int(r["withheld"])==int(int(r["slots"]) in (1,int(r["n"])-1))
            if name in ("curve","alarm") and int(r["withheld"]):
                assert all(r[key]=="" for key in ("minimum","mean","rank" if name=="curve" else "pair_changed"))
            if name in ("folds","summary"):
                assert 1<int(r["slots"])<int(r["n"])-1


def main(additional):
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    verify()
    parts=folds()
    packets=templates()
    tables=defaultdict(list)
    models=READERS if additional else OLD
    for frame in PANELS:
        for model in models:
            data,ids,index=collect(frame,model,packets[frame],defaultdict(list))
            assert ids==sorted(set(ids)) and len(ids)==len(index)
            for view in ("full","bm1"):
                panel(frame,model,view,data[view],index,parts,tables)
            print("Verified comparison",frame,model,flush=True)
    guard(tables)
    prefix="consensus_extra_" if additional else "consensus_"
    for k,rows in tables.items():
        with (OUT/(prefix+k+".csv")).open("w",encoding="utf-8",newline="") as output:
            fields=list(rows[0])
            assert all(list(row)==fields for row in rows)
            writer=csv.DictWriter(output,fieldnames=fields,lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("All fixed-list checks passed.",flush=True)


if __name__=="__main__":
    if sys.argv[1:] not in (["--earlier"],["--additional"]):
        raise SystemExit("Choose --earlier or --additional")
    main(sys.argv[1]=="--additional")
