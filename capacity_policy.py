"""Protocol 43B. Same starting alarms, rank matching and pilot-only cutoffs."""
from collections import defaultdict
import csv
from fractions import Fraction
from itertools import permutations
from pathlib import Path

import numpy as np

from alarm_volume import calculate,read,MEASURES,CYCLIC
from freeze import verify
from interface_effects import labeldata
from menu_analysis import materialize
from paired_schedule import number

ALL=list(map("".join,permutations("ABCD")))
MAP=[(a,o) for a in ALL if a not in CYCLIC for o in ALL]
POS={pair:j for j,pair in enumerate(MAP)}
assert len(POS)==480
POLICIES=("half","pilot_full","pilot_each")
VIEWS=("full","bm1")
PROJECTS={"pilot":82,"mono":29,"excel":135}


def neighboring():
    pairs=[]
    for i,(a,order) in enumerate(MAP):
        for j in range(3):
            z=list(order)
            z[j],z[j+1]=z[j+1],z[j]
            pairs.append((i,POS[a,"".join(z)]))
    assert len(set(pairs))==1440 and set(pairs)=={(j,i) for i,j in pairs}
    return np.array(pairs,dtype=np.int64).T


START,END=neighboring()


def flips(a,b):
    plus=((~a)&b).sum(axis=1)
    minus=(a&~b).sum(axis=1)
    vals=[plus,minus,abs(plus-minus),2*np.minimum(plus,minus),(a!=b).sum(axis=1)]
    assert np.array_equal(vals[2]+vals[3],vals[4])
    return dict(zip(MEASURES,vals,strict=True))


def movements(first,second):
    edges={"swap":flips(first[START],first[END]),"evidence":flips(first[START],second[START])}
    return {key+"_"+name:int(values.sum()) for key,arms in edges.items() for name,values in arms.items()}


def check_by_edge(x,y,tallies):
    seen=set()
    for r in tallies:
        if r["assignment"] in CYCLIC:
            continue
        i=POS[r["assignment"],r["meanings"]]
        j=POS[r["assignment"],r["neighbor"]]
        a,b,c=x[i],x[j],y[i]
        assert (i,j) not in seen
        seen.add((i,j))
        assert [int(r[k]) for k in ("before","after","top")]==[a.sum(),b.sum(),c.sum()]
        assert int(r["both_changed"])==((a!=b)&(a!=c)).sum()
        for prefix,v in (("",b),("evidence_",c)):
            assert int(r[prefix+"gained"])==np.count_nonzero(v&~a)
            assert int(r[prefix+"lost"])==np.count_nonzero(~v&a)
    assert seen==set(zip(START,END,strict=True))


def fixed_size(scores,k):
    assert scores.shape[0]==len(k)
    order=np.argsort(-scores,kind="stable",axis=1)
    idx=np.arange(scores.shape[1])[None,:]
    mask=np.zeros_like(scores,dtype=bool)
    np.put_along_axis(mask,order,idx<k[:,None],axis=1)
    ties=0
    for i,size in enumerate(k):
        if 0<size<scores.shape[1]:
            ties+=scores[i,order[i,size-1]]==scores[i,order[i,size]]
    assert np.array_equal(mask.sum(axis=1),k)
    return mask,int(ties)


def start_test(frame,model,x,y,public):
    n=x.shape[1]
    original=x>=.50
    sizes=original.sum(axis=1)
    assert np.array_equal(fixed_size(x,sizes)[0],original)
    base=original[START]
    k=sizes[START]
    empty=int((sizes==0).sum())
    full=int((sizes==n).sum())
    ordinary=(k>0)&(k<n)
    fields=dict(frame=frame,reader=model,n=n,edges=len(k),empty_starts=empty,full_starts=full,
                eligible_starts=int(ordinary.sum()//3),selected_slots=int(k.sum()))
    assert ordinary.sum()==3*(480-empty-full)
    for name,score in (("swap",x[END]),("evidence",y[START])):
        changed,ties=fixed_size(score,k)
        unadjusted=score>=.50
        difference=abs(unadjusted.sum(axis=1)-k)
        raw=(base!=unadjusted).sum(axis=1)
        adjusted=(base!=changed).sum(axis=1)
        assert (abs(adjusted-raw)<=difference).all()
        assert np.all(adjusted%2==0)
        assert adjusted[~ordinary].sum()==0
        assert int(difference.sum())==public[name+"_movement"]
        assert int(raw.sum())==public[name+"_flips"]
        fields[name+"_flips"]=int(adjusted.sum())
        fields[name+"_ties"]=ties
        fields[name+"_fraction"]=number(Fraction(int(adjusted.sum()),len(k)*n))
        fields[name+"_eligible"]=number(Fraction(int(adjusted.sum()),int(ordinary.sum())*n)) if ordinary.any() else None
    return fields


def cutoff(pilot,ids):
    assert pilot.shape==(480,82) and ids==sorted(set(ids)) and len(ids)==82
    order=np.argsort(-pilot,kind="stable",axis=1)
    pos=order[:,16]
    threshold=pilot[np.arange(480),pos]
    boundary=np.asarray(ids)[pos]
    tied=threshold==pilot[np.arange(480),order[:,17]]
    selected=(pilot>threshold[:,None])|((pilot==threshold[:,None])&(np.array(ids)[None,:]<=boundary[:,None]))
    assert np.all(selected.sum(axis=1)==17)
    return threshold,boundary,int(tied.sum())


def apply_policy(scores,ids,policy,which,source,development):
    if policy=="half":
        return scores>=.5,None,int((scores==.5).sum())
    view="full" if policy=="pilot_full" else which
    threshold,boundary,nties=source[view]
    equal=scores==threshold[:,None]
    flags=(scores>threshold[:,None])|(equal&(np.array(ids)[None,:]<=boundary[:,None]))
    # Second calculation requiring fewer than 17 original scores ahead.
    raw,old=development
    past=raw[view][:,None,:]
    order=np.asarray(old)[None,None,:]<np.asarray(ids)[None,:,None]
    rank=((past>scores[:,:,None])|((past==scores[:,:,None])&order)).sum(axis=2)
    assert np.array_equal(flags,rank<17)
    return flags,nties,int(equal.sum())


def deletion(x,y,idx):
    # Fixed thresholds and observation membership allow a direct sum over
    # remaining rows, with no data-driven refit on the transfer projects.
    groups=sorted(set(r["cluster"] for r in idx))
    n=len(idx)
    delta=(x[START]^x[END]).sum(axis=0)-(x[START]^y[START]).sum(axis=0)
    results=[]
    for cluster in groups:
        keep=np.array([r["cluster"]!=cluster for r in idx])
        assert 0<int(keep.sum())<n
        value=int(delta[keep].sum())
        remasked=movements(x[:,keep],y[:,keep])
        assert value==remasked["swap_flips"]-remasked["evidence_flips"]
        results.append(Fraction(value,1440*int(keep.sum())))
    return dict(groups=len(groups),minimum=number(min(results)),maximum=number(max(results)),
                higher=sum(v>0 for v in results),equal=sum(v==0 for v in results),lower=sum(v<0 for v in results))


def run(model,public,edges,out):
    for frame,n in PROJECTS.items():
        _,a,ids=materialize(frame,model,with_ids=True)
        idx=labeldata(frame,ids)
        assert len(idx)==len(ids)==n and ids==sorted(set(ids))
        x,y=a["full"][96:],a["bm1"][96:]
        data=dict(full=x,bm1=y)
        assert all(np.isfinite(v).all() and v.shape==(480,n) for v in data.values())
        check_by_edge(x>=.5,y>=.5,edges[frame,model])
        existing=public[frame,model]
        base=movements(x>=.5,y>=.5)
        assert all(base[k]==existing[k] for k in base)
        out["starts"].append(start_test(frame,model,x,y,existing))
        if frame=="pilot":
            development=(data,ids)
            source={v:cutoff(data[v],ids) for v in VIEWS}
            continue
        assert not set(ids)&set(development[1])
        for policy in POLICIES:
            k=(n+4)//5
            tag=dict(frame=frame,reader=model,n=n,slots=k,policy=policy)
            flags={}
            for view,z in data.items():
                f,left,right=apply_policy(z,ids,policy,view,source,development)
                flags[view]=f
                counts=f.sum(axis=1)
                out["load"].append(dict(**tag,view=view,minimum=int(counts.min()),maximum=int(counts.max()),
                    total=int(counts.sum()),absolute_error=int(abs(counts-k).sum()),
                    under=int((counts<k).sum()),at_quota=int((counts==k).sum()),over=int((counts>k).sum()),
                    pilot_tied_displays=left,threshold_equalities=right))
            m=movements(flags["full"],flags["bm1"])
            if policy=="half":
                assert m==base
            else:
                assert policy!="pilot_each" or np.array_equal(flags["full"],prior)
            prior=flags["full"]
            out["rules"].append(dict(**tag,edges=len(START),**m,**deletion(flags["full"],flags["bm1"],idx)))
        print("Verified prior boundary check",frame,model,flush=True)


def main():
    verify()
    base={(r["frame"],r["reader"]):r for r in calculate()}
    edges=defaultdict(list)
    for r in read("adjacent_edges"):
        edges[r["project"],r["reader"]].append(r)
    out=defaultdict(list)
    for reader in ("q1","phi"):
        run(reader,base,edges,out)
    assert {k:len(v) for k,v in out.items()}==dict(starts=6,rules=12,load=24)
    for name,rows in out.items():
        assert min(r["n"] for r in rows)>=29
        with Path("results","capacity_"+name+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__=="__main__":
    main()
