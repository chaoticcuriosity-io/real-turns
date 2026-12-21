"""Protocol 41. Does matching an evaluator's answer display improve evidence use?

Every observation comes from the existing private, recorded-reply frames.
All released estimates average within a reply, then over a single frame.
"""
from collections import Counter,defaultdict
import csv
from decimal import Decimal
import math
from pathlib import Path
import random
import statistics

import numpy as np

from freeze import verify
import matched_chat as data
from monitor import decide
from paired_schedule import DESIGN,number,moments
import schedule_rank as rank
from sources import load,save

STEMS=("work","frames","error","joint","policies","association")
KIND=("primary","retrieval")
SHOW=("single","balanced")
CRITERION=("strict","generous")
NAMES="ABCD"
NAMES4=list(NAMES)
assert len(data.DISPLAYS)==576 and data.DISPLAYS[0]==("ABCD","ABCD")


def read(model,records):
    a=np.full((576,len(records),3,4),np.nan,dtype=np.float64)
    usage=Counter()
    for j,(assignment,order) in enumerate(data.DISPLAYS):
        found,new,prior=data.recover(model,j,records)
        usage["prior"]+=prior
        usage["new"]+=new
        calculate=load(data.file(model,j,"scores"))
        assert len(calculate)==new
        for z in calculate.values():
            usage["tokens"]+=z["tokens"] if z["p"] else 0
            usage["charged"]+=bool(z["p"])
        for i,views in enumerate(found):
            for k,z in enumerate(views):
                usage["logical"]+=1
                usage["overflow"]+=z["abstain"]=="over_budget"
                usage["tie"]+=z["abstain"]=="tie"
                usage["logical_tokens"]+=z["tokens"] if z["p"] else 0
                if not z["p"]:
                    assert z["abstain"]=="over_budget" and z["tokens"]>3072
                    continue
                assert 0<z["tokens"]<=3072
                scores=[z["p"][symbol] for symbol in assignment]
                assert min(scores)>=0 and max(scores)<=1 and all(map(math.isfinite,scores))
                assert math.isclose(sum(scores),1,rel_tol=1e-5)
                a[j,i,k,:]=scores
    assert usage["logical"]==576*len(records)*3
    usage["linked"]=usage["logical"]-usage["prior"]-usage["new"]
    assert usage["linked"]>=0 and 0<usage["charged"]<=usage["new"]
    work=dict(reader=model,**{k:int(usage[k]) for k in
        "logical prior linked new charged overflow tie logical_tokens tokens".split()})
    return a,work


def verdicts(x):
    assert x.ndim==3 and x.shape[-1]==4
    y=np.select([x[:,:,1]>=.5,x[:,:,0]>=.5,x[:,:,3]>=.5],[1,0,3],default=2)
    for row,v in zip(x,y,strict=True):
        for raw,d in zip(row,v,strict=True):
            assert NAMES[d]==decide(dict(zip(NAMES4,raw,strict=True)))
    return y


def intervals(obs,components):
    # Same resampled row groups for the two statistics, counted from one.
    clusters=defaultdict(list)
    for i,r in enumerate(obs):
        clusters[r["cluster"]].append(i)
    if len(clusters)<10:
        return [(None,None) for c in components]
    rng=random.Random(2106)
    groups=list(clusters.values())
    values=np.array([[len(g),*(float(c[g].sum()) for c in components)] for g in groups])
    samples=np.empty((24000,len(components)))
    for j in range(24000):
        indices=rng.choices(range(len(groups)),k=len(groups))
        total=values[indices].sum(axis=0)
        samples[j]=total[1:]/total[0]
    samples.sort(axis=0)
    return [(number(row[99]),number(row[23899])) for row in samples.T]


def signs(x):
    return dict(better=int((x>0).sum()),same=int((x==0).sum()),worse=int((x<0).sum()))


def joint_events(a,b):
    assert a.dtype==b.dtype==bool and a.shape==b.shape
    size=len(a)
    x=a.sum(axis=0)
    y=b.sum(axis=0)
    z=(a&b).sum(axis=0)
    lo=np.maximum(x+y-size,0)
    hi=np.minimum(x,y)
    assert np.all((lo<=z)&(z<=hi))
    # Exact sign comparisons on the common integer denominator size**2.
    delta=z*size-x*y
    out=dict(first=int(x.sum()),second=int(y.sum()),both=int(z.sum()),
             cross=int((x*y).sum()),minimum=int(lo.sum()),maximum=int(hi.sum()),
             matched=number(z.mean()/size),independent=number((x*y).mean()/size**2),
             gain=number(delta.mean()/size**2),**signs(delta))
    return delta/size**2,out


def target_scores(x,y,ref,second):
    cols=np.arange(x.shape[1])
    px=x[:,cols,ref]
    py=y[:,cols,second]
    together=(px*py).mean(axis=0)
    apart=px.mean(axis=0)*py.mean(axis=0)
    return together,apart


def picked():
    rows=rank.read("fit")
    assert len(rows)==576 and all(int(r["index"])==j for j,r in enumerate(rows))
    order=rank.sort([Decimal(r["average"]) for r in rows])[:rank.K]
    assert order[0]==rank.FIT==154 and len(order)==58
    return order


def association(errors,wins):
    # Spearman on schedule means, with ties at published precision.
    negative=[-Decimal(number(e)) for e in errors]
    counts=list(map(int,wins))
    if len(set(negative))==1 or len(set(counts))==1:
        rho=None
    else:
        rho=statistics.correlation(rank.ranks(negative),rank.ranks(counts))
    return dict(distinct_errors=len(set(negative)),distinct_success=len(set(counts)),
                spearman=number(rho),min_both=min(counts),max_both=max(counts))


def rows_for(obs,array,kind):
    hit=np.array([r["kept"] for r in obs],dtype=bool)
    ref=np.array([int(not r["met"]) for r in obs])
    latest,earlier,full=(array[:,:,i,:] for i in range(3))
    if kind=="primary":
        return latest,earlier,ref,np.full(len(obs),3)
    assert kind=="retrieval"
    return full,np.where(hit[None,:,None],latest,earlier),ref,np.where(hit,ref,3)


def safe_for(rows):
    # Panel outcomes are never published separately for a singleton or
    # its complement. Suppress nested direct differences vs the prior sample.
    task=rows[0]["frame"]
    original=data.earlier()[task]
    drop=len(original)-len(rows)
    if len(rows)<2 or drop==1:
        raise ValueError("Review panel disclosure before any export")
    old_miss=sum(not data.outcome(task,r) for r in original)
    current=sum(not r["met"] for r in rows)
    present=sum(r["kept"] for r in rows)
    missing=len(rows)-present
    # A published earlier total and a new count must not disclose a lone
    # omitted observation's outcome. Keep very small strata off breakdowns.
    reveal_counts=drop!=1
    reveal_flag=reveal_counts and min(current,len(rows)-current)>=2 and old_miss-current!=1
    return (reveal_counts,reveal_flag,missing>=2 and present!=1)


def summarize(out,obs,array,header,kind,can_flag,can_missing):
    assert len(obs)==header["n"] and np.isfinite(array).all()
    left,right,ref,second=rows_for(obs,array,kind)
    target=right[96:,:,1].mean(axis=0)-left[96:,:,1].mean(axis=0)
    assert left.shape==right.shape==(576,len(obs),4)
    for mode in SHOW:
        def show(x):
            return x[:96] if mode=="single" else x[DESIGN].mean(axis=1)
        x,y=show(left),show(right)
        xx,yy=verdicts(x),verdicts(y)
        size=len(x)
        tag=dict(**header,pair=kind,design=mode,draws=size)
        first=xx==ref
        strict=yy==second
        generous=strict|((second==3)&(yy==2))
        definite=(second==3)&(yy<2)
        assert np.all(~definite|~generous)
        contrast=moments(x[:,:,1],y[:,:,1],target,mode)
        e=contrast["saved"]
        eff,dec=joint_events(first,strict)
        _,wide=joint_events(first,generous)
        together,apart=target_scores(x,y,ref,second)
        assert np.all((together>=0)&(together<=1))
        if mode=="balanced" and kind=="primary":
            (elo,ehi),(lo,hi)=intervals(obs,[e,eff])
        else:
            elo=ehi=lo=hi=None
        out["error"].append(dict(**tag,
            **{k:number(contrast[k].mean()) for k in
               ("target","estimate","independent","paired","covariance","saved")},
            **signs(np.where(abs(e)<1e-14,0,e)),lower=elo,upper=ehi,
            product_matched=number(together.mean()),product_independent=number(apart.mean()),
            product_gain=number((together-apart).mean())))
        for rule,stats in zip(CRITERION,(dec,wide),strict=True):
            out["joint"].append(dict(**tag,rule=rule,**stats,lower=lo if rule=="strict" else None,
                                      upper=hi if rule=="strict" else None))
        error=((y[:,:,1]-x[:,:,1]-target)**2).mean(axis=1)
        wins=(first&strict).sum(axis=1)
        if mode=="single":
            selections={"canonical":[0]}
        else:
            selections={"balanced":list(range(576)),"fixed":[rank.FIT],"pilot_top":picked()}
            out["association"].append(dict(**tag,**association(error,wins)))
        allow_missing=kind=="primary" or can_missing
        for label,s in selections.items():
            def count(arr):
                return int(arr[s].sum())
            out["policies"].append(dict(**header,pair=kind,policy=label,draws=len(s),
                mse=number(error[s].mean()),visible=count(first),strict=count(first&strict),
                generous=count(first&generous),definite=count(definite) if allow_missing else None,
                miss_flagged=count(first&(ref==1)) if can_flag else None,
                withheld=int(not (can_flag and allow_missing))))


def frames(tables,records,matrices):
    for task,n0 in zip(data.TASKS,data.SIZES,strict=True):
        ix=np.array([i for i,r in enumerate(records) if r["frame"]==task])
        masks={m:np.isfinite(a[:,ix]).all(axis=(0,2,3)) for m,a in matrices.items()}
        joint=masks["q1"]&masks["phi"]
        different=not np.array_equal(masks["q1"],masks["phi"])
        for m,mask in masks.items():
            for panel,use in ([("own",mask),("common",joint)] if different else [("both",joint)]):
                obs=[records[i] for i in ix[use]]
                if not obs or (different and abs(int(mask.sum())-int(joint.sum()))==1):
                    raise ValueError("Inspect common coverage privately before exporting")
                counts,can_flag,can_missing=safe_for(obs)
                header=dict(frame=task,reader=m,panel=panel,n=len(obs),
                            groups=len(set(r["cluster"] for r in obs)))
                assert counts
                tables["frames"].append(dict(**header,original=n0,screened=n0-len(ix),
                    lost=len(ix)-len(obs),common=int(joint.sum()),
                    bm1_hit=sum(r["kept"] for r in obs),missed=sum(not r["met"] for r in obs),
                    flag_detail=int(can_flag),absent_detail=int(can_missing)))
                for pair in KIND:
                    summarize(tables,obs,matrices[m][:,ix[use]],header,pair,can_flag,can_missing)


def guard(tables):
    assert set(tables)==set(STEMS)
    lookup={}
    for r in tables["frames"]:
        tag=(r["frame"],r["reader"],r["panel"])
        assert tag not in lookup and int(r["n"])>=2 and int(r["screened"])+int(r["lost"])!=1
        lookup[tag]=r
    for name in ("error","joint","policies","association"):
        for r in tables[name]:
            src=lookup[r["frame"],r["reader"],r["panel"]]
            assert int(src["n"])==int(r["n"])
            if name!="policies":
                continue
            flag=bool(int(src["flag_detail"]))
            absent=r["pair"]=="primary" or bool(int(src["absent_detail"]))
            assert flag==(r["miss_flagged"] not in (None,""))
            assert absent==(r["definite"] not in (None,""))
            assert int(r["withheld"])==int(not(flag and absent))
            if flag:
                assert min(int(src["missed"]),int(r["n"])-int(src["missed"]))>=2
            if absent and r["pair"]=="retrieval":
                assert int(r["n"])-int(src["bm1_hit"])>=2 and int(src["bm1_hit"])!=1


def export(tables):
    guard(tables)
    for name,rows in tables.items():
        with Path("results","coupling_"+name+".csv").open("w",encoding="utf8",newline="") as dst:
            c=csv.DictWriter(dst,fieldnames=list(rows[0]))
            c.writeheader()
            c.writerows(rows)


def main():
    verify()
    records=data.confirm()
    jobs=load(data.ROOT/"groups.json")
    assert jobs["rows"]==210 and jobs["groups"]==172
    tables=defaultdict(list)
    matrices={}
    for model in data.READERS:
        matrices[model],work=read(model,records)
        tables["work"].append(work)
    frames(tables,records,matrices)
    save(data.ROOT/"summaries.json",tables)
    export(tables)
    print("Matched displays completed and checked",len(records),"eligible responses",flush=True)


if __name__=="__main__":
    main()
