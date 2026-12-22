"""Protocol 43. Capacity-matched review on all original presentations."""
from collections import defaultdict
import csv
from fractions import Fraction
from pathlib import Path

import numpy as np

import adjacent
from balance import selected
from complete_menu import PANELS
from freeze import verify
from interface_effects import labeldata
from list_geometry import analyze as by_lists
from menu_analysis import materialize
from paired_schedule import DESIGN,number,READERS


FAMILIES={"noncyclic":480,"cyclic":96,"balanced":576}
TABLES=("curve","summary","limits","deletion")


def views(arrays,family):
    def take(scores):
        if family=="noncyclic":
            return scores[96:]
        if family=="cyclic":
            return scores[:96]
        assert family=="balanced"
        return scores[DESIGN].mean(axis=1)
    x=take(arrays["full"])
    y=take(arrays["bm1"])
    assert x.shape==y.shape and x.shape[0]==FAMILIES[family]
    assert all(a.dtype==np.float64 and np.isfinite(a).all() and 0<=a.min()<=a.max()<=1 for a in (x,y))
    return x,y


def neighbors(family):
    if family=="balanced":
        return None
    n=FAMILIES[family]
    start=96 if family=="noncyclic" else 0
    pairs=[(i-start,j-start) for i,j,_,_ in adjacent.edges() if start<=i<start+n]
    assert len(pairs)==3*n and set(pairs)=={(b,a) for a,b in pairs}
    assert all(0<=a<n and 0<=b<n and a!=b for a,b in pairs)
    return pairs


def quota(n):
    return (n+4)//5


def ranks(scores):
    d,n=scores.shape
    idx=np.argsort(-scores,kind="stable",axis=1)
    rank=np.empty_like(idx)
    np.put_along_axis(rank,idx,1+np.arange(n)[None,:],axis=1)
    ordered=np.take_along_axis(scores,idx,axis=1)
    assert (ordered[:,:-1]>=ordered[:,1:]).all()
    ties=(ordered[:,:-1]==ordered[:,1:]).sum(axis=0)
    # Frequency of selection up to each quota for each proposal.
    counts=np.zeros((n,n),np.int64)
    np.add.at(counts,(idx,np.arange(n)[None,:]),1)
    cumulative=np.cumsum(counts,axis=1)
    assert np.array_equal(cumulative.sum(axis=0),d*np.arange(1,n+1))
    assert np.all(cumulative[:,-1]==d)
    return rank,cumulative,ties


def fixed(x,y,pairs):
    d,n=x.shape
    slots=quota(n)
    left,tied=selected(x,slots)
    right,other=selected(y,slots)
    m=left.sum(axis=0)
    broad=int((m*(d-m)).sum())
    evidence=int((left&~right).sum())
    step=None
    if pairs:
        start,end=map(np.array,zip(*pairs,strict=True))
        step=int((left[start]&~left[end]).sum())
    return broad,evidence,step,int(tied.sum()),int(other.sum())


def difference(display,evidence,d,length,k):
    # display includes length outgoing comparisons for each of d starts.
    return Fraction(display-length*evidence,d*length*k)


def all_budgets(x,y,pairs,header):
    d,n=x.shape
    a,ca,tie_a=ranks(x)
    b,cb,tie_b=ranks(y)
    p=(ca*(d-ca)).sum(axis=0)
    k=np.arange(1,n+1)
    e=d*k-np.bincount(np.maximum(a,b).ravel(),minlength=n+1)[1:].cumsum()
    pos=(cb-ca).clip(min=0).sum(axis=0)
    neg=(ca-cb).clip(min=0).sum(axis=0)
    active=(ca!=cb).sum(axis=0)
    assert (pos==neg).all() and (pos<=e).all()
    assert np.all((active==0)==(pos==0))
    # Marginal sign counts are for disclosure control only. Do not
    # report a single changed proposal's inclusion change by itself.
    suppress=((ca>cb).sum(axis=0)==1)|((ca<cb).sum(axis=0)==1)
    assert not p[-1] and not e[-1]
    side=None
    if pairs:
        left,right=map(np.array,zip(*pairs,strict=True))
        hist=np.bincount(np.maximum(a[left],a[right]).ravel(),minlength=n+1)
        side=3*d*k-hist[1:].cumsum()
        assert not side[-1]
    # Recalculate the sums over all budgets via absolute rank distance.
    # Each unordered display pair contributes twice to the directed sum.
    foot_all=sum(int(np.abs(a[:i]-a[i]).sum()) for i in range(1,d))
    foot_evidence=int(np.abs(a-b).sum())
    assert foot_all==int(p.sum()) and foot_evidence==int(2*e.sum())
    if pairs:
        assert int(np.abs(a[left]-a[right]).sum())==int(2*side.sum())
    for i in range(n-1):
        slot=i+1
        display,evidence=int(p[i]),int(e[i])
        neighbor=int(side[i]) if pairs else None
        if slot==quota(n):
            assert (display,evidence,neighbor,int(tie_a[i]),int(tie_b[i]))==fixed(x,y,pairs)
        yield dict(**header,slots=slot,main=int(slot==quota(n)),
            presentation=display,evidence=evidence,neighbor=neighbor,
            full_ties=int(tie_a[i]),retrieved_ties=int(tie_b[i]),active=int(active[i]),
            positive_mass=int(pos[i]) if not suppress[i] else None,withheld=int(suppress[i]))


def summaries(curve):
    x=next(r for r in curve if r["main"])
    d=x["displays"]
    k=x["slots"]
    for col,length in (("presentation",d-1),("neighbor",3)):
        if x[col] is None:
            continue
        delta=[difference(r[col],r["evidence"],d,length,r["slots"]) for r in curve]
        bound=x["positive_mass"]
        yield dict(edit=col,comparisons=d*length,changed=x[col],evidence=x["evidence"],
            share=number(Fraction(x[col],d*length*k)),evidence_share=number(Fraction(x["evidence"],d*k)),
            gap=number(delta[k-1]),bound=number(Fraction(bound,d)) if bound is not None else None,
            active=x["active"],positive=sum(z>0 for z in delta),same=sum(z==0 for z in delta),
            negative=sum(z<0 for z in delta),footrule=2*sum(r[col] for r in curve),
            evidence_footrule=2*sum(r["evidence"] for r in curve))


def limits(x,y,pairs,chosen):
    d,n=x.shape
    k=quota(n)
    # Independent bitset path, including boundary resolution.
    exact=by_lists(x,y,k,pairs)
    ev=exact["evidence"]
    assert ev["replaced"]==chosen["evidence"] and ev["pairs"]==d
    assert exact["active"]==chosen["active"]
    assert chosen["withheld"] or exact["positive_mass"]==chosen["positive_mass"]
    for name in ("presentation","neighbor"):
        if name not in exact:
            continue
        alt=exact[name]
        count=alt["pairs"]
        assert alt["replaced"]==chosen[name] and count==(d-1 if name=="presentation" else 3)*d
        lo=Fraction(alt["low"],count*k)-Fraction(ev["high"],d*k)
        hi=Fraction(alt["high"],count*k)-Fraction(ev["low"],d*k)
        assert lo<=difference(alt["replaced"],ev["replaced"],d,count//d,k)<=hi
        yield dict(edit=name,lower_replaced=alt["low"],upper_replaced=alt["high"],
            lower_evidence=ev["low"],upper_evidence=ev["high"],lower_gap=number(lo),upper_gap=number(hi))


def delete_each(x,y,pairs,index):
    d,n=x.shape
    groups=sorted({r["cluster"] for r in index})
    assert len(groups)>=10 and len(index)==n
    first=[]
    third=[]
    sizes=[]
    for g in groups:
        mask=np.array([r["cluster"]!=g for r in index])
        slots=quota(int(mask.sum()))
        sizes.append(slots)
        p,e,t,_,_=fixed(x[:,mask],y[:,mask],pairs)
        first.append(difference(p,e,d,d-1,slots))
        if pairs:
            third.append(difference(t,e,d,3,slots))
    for edit,values in (("presentation",first),("neighbor",third)):
        if not values:
            continue
        assert len(values)==len(groups)
        yield dict(edit=edit,min_slots=min(sizes),max_slots=max(sizes),
            minimum=number(min(values)),maximum=number(max(values)),
            positive=sum(v>0 for v in values),same=sum(v==0 for v in values),
            negative=sum(v<0 for v in values))


def panel(frame,reader,arrays,index,tables):
    n=len(index)
    assert n==PANELS[frame][2]
    groups=len({r["cluster"] for r in index})
    for family,d in FAMILIES.items():
        tag=dict(frame=frame,reader=reader,family=family,n=n,groups=groups,displays=d)
        x,y=views(arrays,family)
        assert x.shape==(d,n)
        pairs=neighbors(family)
        curve=list(all_budgets(x,y,pairs,tag))
        tables["curve"]+=curve
        base=dict(**tag,slots=quota(n))
        main=next(r for r in curve if r["main"])
        for source,rows in (("summary",summaries(curve)),("limits",limits(x,y,pairs,main)),
                            ("deletion",delete_each(x,y,pairs,index))):
            tables[source].extend(dict(**base,**r) for r in rows)


def release(tables):
    assert set(tables)==set(TABLES)
    for key in TABLES:
        rows=tables[key]
        assert len(rows)==(1458 if key=="curve" else 30)
        assert all(r["n"]>=29 and r["groups"]>=10 for r in rows)
        if key=="curve":
            for r in rows:
                assert (r["positive_mass"] is None)==bool(r["withheld"])
                assert r["active"]!=1 and (r["active"]!=2 or r["withheld"])
        with Path("results","capacity_"+key+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def main():
    verify()
    result=defaultdict(list)
    for frame in PANELS:
        for model in READERS:
            _,arrays,ids=materialize(frame,model,with_ids=True)
            assert ids==sorted(set(ids)) and len(ids)==PANELS[frame][2]
            index=labeldata(frame,ids)
            panel(frame,model,arrays,index,result)
            print("Verified panel",frame,model,flush=True)
    release(result)
    print("Checked capacity totals and exact tie ranges.",flush=True)


if __name__=="__main__":
    main()
