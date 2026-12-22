"""58. Out-of-project display adjustment. No new model calls or observed answers.

Weights use one 96-display block of full pilot probabilities. The inference
functions apply a frozen array to each observation independently. Membership
in other projects enters the analysis only after these fits are complete.
"""
from collections import defaultdict
import csv
import math
from pathlib import Path
import sys

import numpy as np

from complete_menu import MEANINGS,PANELS,one_condition
from consensus import OLD,PERCENT,folds,indices
from freeze import verify
from interface_effects import labeldata
from review_readers import READERS,DISPLAY,templates

R=Path("results")
FLOOR=1e-30
VIEWS=("full","bm1")
NAMES=("raw","scalar","letter","position","offset","four","four_adjusted")
SINGLE=NAMES[:5]
TRANSFER=("mono","excel")
B=list(MEANINGS).index("B")


def read_csv(name):
    with (R/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def complete(additional):
    # A complete comparison and all of the unadjusted fold summaries must
    # exist before this script may open any 7B display measurement.
    if additional:
        work=read_csv("readers_work")
        assert len(work)==6 and {(r["frame"],r["reader"]) for r in work}=={
            (f,m) for f in PANELS for m in READERS}
        for row in work:
            assert int(row["n"])==int(row["complete"])==PANELS[row["frame"]][-1]
            assert int(row["overflow"])==0
    stem="consensus_extra_" if additional else "consensus_"
    models=READERS if additional else OLD
    old=read_csv(stem+"folds")
    mapped={(r["reader"],r["frame"],r["view"],int(r["percent"]),int(r["reverse"]),int(r["fold"])):r for r in old}
    assert len(mapped)==len(old)==360
    assert set(mapped)=={(m,f,v,p,b,j) for m in models for f in PANELS for v in VIEWS
                         for p in PERCENT for b in (0,1) for j in range(1,6)}
    return mapped


def cube(frame,model,base):
    ids=sorted(base)
    n=PANELS[frame][-1]
    assert n==len(ids) and model in OLD+READERS
    wanted=("full",) if frame=="pilot" else VIEWS
    data={v:np.full((480,n,4),np.nan) for v in wanted}
    for t,(assignment,order) in enumerate(DISPLAY):
        # one_condition verifies every prompt key and the complete unmapping of semantic labels.
        values=one_condition(model,frame,assignment,order,base)
        assert len(values)==n*2
        for view in wanted:
            for i,key in enumerate(ids):
                item=values[key,view]
                assert 0<item["tokens"]<=3072 and set(item["p"])==set(MEANINGS)
                data[view][t,i]=[item["p"][letter] for letter in MEANINGS]
                assert data[view][t,i,B]==item["p"]["B"]
    for x in data.values():
        assert np.isfinite(x).all() and x.min()>=0 and x.max()<=1
        assert np.max(np.abs(x.sum(-1)-1))<1e-5
        x.setflags(write=False)
    return data


def clr(x):
    z=np.log(np.maximum(FLOOR,x))
    return z-z.mean(axis=-1,keepdims=True)


def scalar(x):
    assert x.min()>=0 and x.max()<=1
    return np.log(np.maximum(FLOOR,x))-np.log(np.maximum(FLOOR,1-x))


def probability(z):
    a=np.exp(z-z.max(axis=-1,keepdims=True))
    return a[...,B]/a.sum(axis=-1)


def design(plan,reference):
    take=np.unique(plan.ravel())
    assert len(take)==96 and all(np.bincount(plan.ravel(),minlength=480)[take]==24)
    assert sorted(take.tolist()+reference.tolist())==list(range(480))
    assert plan.shape==(576,4) and reference.shape==(384,)
    local=np.searchsorted(take,plan)
    assert (take[local]==plan).all()
    return take,local


def fit(pilot,take):
    """Input is a 96 x 82 x 4 array, with no project-level covariates or transfer summaries."""
    assert pilot.shape==(96,82,4)
    logs=clr(pilot)
    offsets=logs.mean(axis=1)
    offsets-=offsets.mean(axis=0,keepdims=True)
    # Recompute after subtracting each observed proposal's own cross-display mean.
    assert np.max(np.abs(offsets-(logs-logs.mean(axis=0,keepdims=True)).mean(axis=1)))<1e-11
    assert np.max(np.abs(offsets.sum(-1)))<1e-10
    one=scalar(pilot[...,B]).mean(axis=1)
    one-=one.mean()
    letter=np.full_like(offsets,np.nan)
    position=np.full_like(offsets,np.nan)
    for j,meaning in enumerate(MEANINGS):
        code=np.array([DISPLAY[i][0][j] for i in take])
        slot=np.array([DISPLAY[i][1].index(meaning) for i in take])
        for c in MEANINGS:
            cm=(code==c)
            assert cm.sum()==24
            letter[cm,j]=offsets[cm,j].mean()
            for k in range(4):
                sm=(slot==k)
                assert np.sum(sm&cm)==6 and sm.sum()==24
                position[sm&cm,j]=letter[sm&cm,j]+offsets[sm,j].mean()
        residual=offsets[:,j]-position[:,j]
        for flag in [code==c for c in MEANINGS]+[slot==k for k in range(4)]:
            assert abs(residual[flag].mean())<1e-11
    weights=dict(letter=letter,position=position,offset=offsets,scalar=one)
    for key,w in weights.items():
        assert np.isfinite(w).all() and np.max(np.abs(w.mean(axis=0)))<1e-11
        w.setflags(write=False)
    return weights


def four(x,local):
    # Accumulate in schedule order, exactly as the 53 comparison.
    return sum((x[local[:,j]] for j in range(4)),
               start=np.zeros((len(local),x.shape[-1]),dtype=np.float64))*0.25


def apply(x,weights,local):
    assert x.shape[0]==96 and x.shape[-1]==4 and x.shape[1] in (29,135)
    raw=x[...,B]
    logs=clr(x)
    assert np.max(np.abs(probability(logs)-raw/x.sum(-1)))<1e-12
    score=dict(raw=raw)
    logit=scalar(raw)-weights["scalar"][:,None]
    score["scalar"]=np.exp(-np.logaddexp(0,-logit))
    ordered=np.take_along_axis(score["scalar"],np.argsort(raw,axis=-1),axis=-1)
    assert np.all(np.diff(ordered,axis=-1)>=-1e-14)
    for name in ("letter","position","offset"):
        score[name]=probability(logs-weights[name][:,None,:])
        # Equivalent multiplicative form, no centering or log normalization.
        divided=np.maximum(x,FLOOR)/np.exp(weights[name])[:,None,:]
        assert np.max(np.abs(score[name]-divided[...,B]/divided.sum(-1)))<1e-12
    score["four"]=four(raw,local)
    score["four_adjusted"]=four(score["offset"],local)
    assert tuple(score)==NAMES
    assert all(np.isfinite(z).all() and z.min()>=0 and z.max()<=1 for z in score.values())
    return score


def loss(score,ref,k,direct=False):
    """Average unshared positions against individual reference lists, via column counts."""
    n=ref.shape[1]
    assert ref.shape==(384,n) and 1<=k<n
    target=indices(ref,k)
    counts=np.bincount(target.ravel(),minlength=n)
    assert counts.sum()==384*k
    totals={}
    lists={}
    if direct:
        sets=[set(ids) for ids in target]
    for name,z in score.items():
        calls=96 if name in SINGLE else 576
        assert z.shape==(calls,n)
        # A common scalar log-odds shift preserves the original order, including raw ties.
        selected=indices(score["raw"] if name=="scalar" else z,k)
        lists[name]=selected
        missed=k*384-counts[selected].sum(axis=1)
        if direct:
            for j in (0,calls//2,calls-1):
                assert int(missed[j])==sum(len(set(selected[j])-old) for old in sets)
        totals[name]=int(missed.sum())
        assert 0<=totals[name]<=384*k*calls
    assert totals["raw"]==totals["scalar"] and (lists["raw"]==lists["scalar"]).all()
    same=sum(len(set(a).intersection(b)) for a,b in zip(lists["raw"],lists["offset"],strict=True))
    swaps=96*k-same
    assert abs(totals["raw"]-totals["offset"])<=384*swaps
    return totals,swaps

def compare(row):
    den=row["total_single"]
    four=row["total_four"]
    assert four==6*den
    gain=row["raw"]-row["offset"]
    gap=6*row["offset"]-row["four"]
    return dict(gain=gain,gap=gap,gain_margin=int(100*gain>=den),cost_margin=int(100*gap<=four))


def errors(head,fold,v,scores,reference,out):
    for name,z in scores.items():
        err=z-reference[None,:]
        bias=float(np.mean(err))
        mse=float(np.mean(err**2))
        assert mse>=bias**2-1e-14 and np.isfinite(mse)
        out.append(dict(**head,fold=fold,view=v,method=name,evaluations=int(err.size),
                        mean_error=format(bias,'.16g'),mse=format(mse,'.16g')))


def margins(rows):
    result={k:sum(r[k] for r in rows) for k in
            ("total_single","total_four","swaps",*NAMES)}
    result.update(compare(result))
    return result


def apply_panel(key,frame,original,index,parts,weights,known,out):
    n=len(index)
    groups=np.array([r['cluster'] for r in index])
    blocks=sorted(set(groups))
    assert n>=20 and len(blocks)>=5 and n==PANELS[frame][-1]
    head=dict(frame=frame,reader=key,n=n,groups=len(blocks))
    held={}
    summaries=defaultdict(list)
    for fold,((plan,target),(w,pilot_floor,ends)) in enumerate(zip(parts,weights,strict=True),1):
        take,local=design(plan,target)
        scores={v:apply(original[v][take],w,local) for v in VIEWS}
        reference={v:original[v][target,:,B] for v in VIEWS}
        means={v:x.mean(axis=0) for v,x in reference.items()}
        delta=means["bm1"]-means["full"]
        assert np.max(np.abs(delta-(reference["bm1"]-reference["full"]).mean(axis=0)))<1e-12
        gap={name:scores["bm1"][name]-scores["full"][name] for name in NAMES}
        errors(head,fold,"change",gap,delta,out["scores"])
        for v in VIEWS:
            x=original[v][take]
            out["work"].append(dict(**head,fold=fold,view=v,display_count=len(x),pilot_fit=82*96,
                pilot_levels=4*82*96,pilot_floor=pilot_floor,pilot_endpoint=ends,
                transfer_readings=96*n,transfer_levels=384*n,transfer_floor=int((x<FLOOR).sum()),
                scalar_endpoint=int(((x[...,B]<=0)|(x[...,B]>=1)).sum()),reference=384*n))
            errors(head,fold,v,scores[v],means[v],out["scores"])
            held[v,fold]=(scores[v],reference[v])
            for reverse in (0,1):
                a={name:(z[:,::-1] if reverse else z) for name,z in scores[v].items()}
                ref=reference[v][:,::-1] if reverse else reference[v]
                for rate in PERCENT:
                    k=(rate*n+99)//100
                    losses,swaps=loss(a,ref,k,direct=True)
                    control=known[key,frame,v,rate,reverse,fold]
                    assert int(control["mean"])==losses["four"] and int(control["total"])==576*384*k
                    assert int(control["slots"])==k and int(control["groups"])==len(blocks)
                    row=dict(**head,view=v,fold=fold,percent=rate,slots=k,reverse=reverse,
                             total_single=k*96*384,total_four=k*576*384,swaps=swaps,**losses)
                    row.update(compare(row))
                    out["blocks"].append(row)
                    summaries[v,rate,k,reverse].append(row)
    for (v,rate,k,reverse),rows in summaries.items():
        assert len(rows)==5
        out["lists"].append(dict(**head,view=v,percent=rate,slots=k,reverse=reverse,folds=5,
             **margins(rows),gain_folds=sum(r["gain_margin"] for r in rows),
             cost_folds=sum(r["cost_margin"] for r in rows)))
    for v in VIEWS:
        checks=[]
        for g in blocks:
            retain=groups!=g
            size=int(retain.sum())
            slots=(size+4)//5
            runs=[]
            for fold in range(1,6):
                values,ref=held[v,fold]
                small={name:values[name][:,retain] for name in ("raw","scalar","offset","four")}
                totals,_=loss(small,ref[:,retain],slots)
                runs.append(dict(**totals,total_single=96*384*slots,total_four=576*384*slots))
            joined={k:sum(a[k] for a in runs) for k in runs[0]}
            checks.append(compare(joined))
        out["deletion"].append(dict(**head,view=v,percent=20,reverse=0,
            improved=sum(z["gain"]>0 for z in checks),worse=sum(z["gain"]<0 for z in checks),
            gain_margin=sum(z["gain_margin"] for z in checks),
            cost_margin=sum(z["cost_margin"] for z in checks),
            both=sum(int(z["gain_margin"] and z["cost_margin"]) for z in checks)))


def guard(tables,models):
    for stem,expected in dict(blocks=240,lists=48,scores=420,work=40,deletion=8).items():
        rows=tables[stem]
        assert len(rows)==expected
        assert {r["reader"] for r in rows}==set(models) and {r["frame"] for r in rows}==set(TRANSFER)
        for r in rows:
            assert r["n"]==PANELS[r["frame"]][-1]>=20 and r["groups"]>=5
            assert r["view"] in (VIEWS+("change",) if stem=="scores" else VIEWS)
            assert not (set(r)&{"id","cluster","group","case","order","history","weights","deployment"})
            if stem in ("blocks","lists"):
                assert r["slots"]==(r["n"]*r["percent"]+99)//100 and 1<r["slots"]<r["n"]-1
                assert all(r[k]==v for k,v in compare(r).items())
                assert r["scalar"]==r["raw"] and abs(r["gain"])<=384*r["swaps"]
                assert 0<=r["swaps"]<=r["total_single"]//384
                assert all(0<=r[m]<=r["total_single" if m in SINGLE else "total_four"] for m in NAMES)
            if stem=="scores":
                assert r["method"] in NAMES and r["evaluations"]==r["n"]*(96 if r["method"] in SINGLE else 576)
            if stem=="deletion":
                assert r["improved"]+r["worse"]<=r["groups"]
                assert r["both"]<=min(r["gain_margin"],r["cost_margin"])<=r["groups"]
        assert all(tuple(r)==tuple(rows[0]) for r in rows)
    assert set(tables)=={"blocks","lists","scores","work","deletion"}


def main(additional):
    if not __debug__:
        raise ValueError("Do not disable assertions")
    verify()
    known=complete(additional)
    parts=folds()
    packets=templates()
    out=defaultdict(list)
    models=READERS if additional else OLD
    for key in models:
        train=cube("pilot",key,packets["pilot"])["full"]
        weights=[]
        for plan,ref in parts:
            take,_=design(plan,ref)
            x=train[take]
            weights.append((fit(x,take),int((x<FLOOR).sum()),int(((x[...,B]<=0)|(x[...,B]>=1)).sum())))
        for frame in TRANSFER:
            data=cube(frame,key,packets[frame])
            index=labeldata(frame,sorted(packets[frame]))
            apply_panel(key,frame,data,index,parts,weights,known,out)
            print("Verified offset checks",key,frame,flush=True)
    guard(out,models)
    prefix="adjustment_extra_" if additional else "adjustment_"
    for name,rows in out.items():
        path=R/(prefix+name+".csv")
        with path.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)


if __name__=="__main__":
    if sys.argv[1:] not in (["--earlier"],["--additional"]):
        raise SystemExit("Select --earlier or --additional")
    main(sys.argv[1:]==["--additional"])
