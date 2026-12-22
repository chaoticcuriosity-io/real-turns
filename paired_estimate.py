"""58A. Jointly report two levels while preserving the raw measured difference.

All arguments are paired measurements of actual proposals. This estimates
a numerical reference and cannot be applied to just the selected evidence.
"""
from collections import defaultdict
import csv
from pathlib import Path
import sys

import numpy as np

import display_adjustment as adj
from freeze import verify

EPS=1e-12
VIEWS=("full","bm1","change")


def number(z):
    assert np.isfinite(z)
    return format(float(z),'.15e')


def eq(x,y):
    assert np.max(np.abs(x-y))<=EPS


def moments(errors):
    left,right=errors
    a,b=left.ravel(),right.ravel()
    assert a.shape==b.shape and a.size>0
    d=b-a
    center=(a+b)/2
    ea,eb=float(a.mean()),float(b.mean())
    full,selected,delta=(float(np.square(z).mean()) for z in (a,b,d))
    middle=float((center**2).mean())
    cross=float((a*b).mean())
    cov=float(((a-ea)*(b-eb)).mean())
    eq((full+selected)/2,middle+delta/4)
    eq(delta,full+selected-2*cross)
    eq(cov,cross-ea*eb)
    return dict(full=full,bm1=selected,change=delta,midpoint=middle,product=cross,
                mean_product=ea*eb,covariance=cov,full_bias=ea,bm1_bias=eb)


def check_aggregates(group,method,fold,row):
    # Reconstruct the paired moments from aggregate errors, not individual rows.
    values=[z for z in group if z['method']==method and (not fold or int(z['fold'])==fold)]
    def average(view,field):
        sel=[z for z in values if z["view"]==view]
        assert len(sel)==(1 if fold else 5)
        n=sum(int(z['evaluations']) for z in sel)
        return sum(float(z[field])*int(z['evaluations']) for z in sel)/n
    f,r,d=[average(v,'mse') for v in VIEWS]
    x,y,delta=[average(v,'mean_error') for v in VIEWS]
    eq(y-x,delta)
    for name,want in dict(full=f,bm1=r,change=d,midpoint=(f+r)/2-d/4,product=(f+r-d)/2,
                          mean_product=x*y,covariance=(f+r-d)/2-x*y,full_bias=x,bm1_bias=y).items():
        eq(row[name],want)


def projected(a,b,u,v):
    # a and b are raw levels, u and v independently adjusted.
    difference=b-a
    half=np.abs(difference)/2
    c=(u+v)/2
    middle=np.clip(c,half,1-half)
    x=middle-difference/2
    y=middle+difference/2
    assert min(x.min(),y.min())>=-EPS and max(x.max(),y.max())<=1+EPS
    eq(y-x,difference)
    # Alternative coordinates. Shift the original pair by the difference
    # of midpoints, respecting the smaller slack in each direction.
    shift=np.minimum(1-np.maximum(a,b),np.maximum(-np.minimum(a,b),((u-a)+(v-b))/2))
    eq(a+shift,x)
    eq(b+shift,y)
    lower=int((c<half).sum())
    upper=int((c>1-half).sum())
    assert lower+upper==int((middle!=c).sum())
    return x,y,(lower,upper)


def contrast(raw,separate,joint):
    eq(raw["change"],joint["change"])
    f=raw["full"]-joint["full"]
    s=raw["bm1"]-joint["bm1"]
    eq((f+s)/2,raw["midpoint"]-joint["midpoint"])
    return dict(full_gain=number(f),bm1_gain=number(s),joint_gain=int(min(f,s)>EPS),
                full_vs_separate=number(separate["full"]-joint["full"]),
                bm1_vs_separate=number(separate["bm1"]-joint["bm1"]))


def record(head,calls,fold,errors,bounds,group,out):
    summary={}
    names=("raw","offset") if calls==1 else ("four","four_adjusted")
    for method,pair in errors.items():
        n=pair[0].size
        assert pair[0].shape==pair[1].shape and n==head['n']*(96 if calls==1 else 576)*(1 if fold else 5)
        row=moments(pair)
        if method!='joint':
            check_aggregates(group,names[int(method=="separate")],fold,row)
        summary[method]=row
        out["moments"].append(dict(**head,calls=calls,fold=fold,method=method,pairs=n,
                                   **{k:number(x) for k,x in row.items()}))
    out["projection"].append(dict(**head,calls=calls,fold=fold,pairs=n,lower=bounds[0],upper=bounds[1],
                                   **contrast(**summary)))


def deletion(head,groups,errors,out):
    small=[]
    for key in sorted(set(groups)):
        keep=groups!=key
        summary={k:moments((a[:,keep],b[:,keep])) for k,(a,b) in errors.items()}
        small.append(contrast(**summary))
    assert len(small)==head['groups']>=5
    out["robust"].append(dict(**head,calls=4,full_better=sum(float(x["full_gain"])>EPS for x in small),
                             bm1_better=sum(float(x["bm1_gain"])>EPS for x in small),
                             both_better=sum(x["joint_gain"] for x in small)))


def panel(model,frame,base,parts,fits,table,out):
    raw=adj.cube(frame,model,base)
    index=adj.labeldata(frame,sorted(base))
    groups=np.array([row["cluster"] for row in index])
    head=dict(frame=frame,reader=model,n=len(index),groups=len(set(groups)))
    assert head["n"]>=20 and head["groups"]>=5
    subset=[z for z in table if z['frame']==frame and z['reader']==model]
    assert len(subset)==105
    checks=[]
    saved=defaultdict(list)
    for i,((plan,ref),fit) in enumerate(zip(parts,fits,strict=True),1):
        take,local=adj.design(plan,ref)
        tested={v:adj.apply(raw[v][take],fit,local) for v in adj.VIEWS}
        targets={v:raw[v][ref,:,adj.B].mean(0) for v in adj.VIEWS}
        full,bm=tested["full"],tested["bm1"]
        origin,selected=targets["full"],targets["bm1"]
        for v in VIEWS:
            if v=="change":
                actual={k:bm[k]-full[k] for k in adj.NAMES}
                target=selected-origin
            else:
                actual=tested[v]
                target=targets[v]
            adj.errors(head,i,v,actual,target,checks)
        for calls,r,s in ((1,"raw","offset"),(4,"four","four_adjusted")):
            x,y,bounds=projected(full[r],bm[r],full[s],bm[s])
            errors=dict(raw=(full[r]-origin,bm[r]-selected),separate=(full[s]-origin,bm[s]-selected),
                        joint=(x-origin,y-selected))
            record(head,calls,i,errors,bounds,subset,out)
            saved[calls].append((errors,bounds))
    old={(int(r['fold']),r['view'],r['method']):r for r in subset}
    assert len(old)==len(checks)==105
    for r in checks:
        stored=old[r["fold"],r["view"],r["method"]]
        for k,z in r.items():
            if k in ('mean_error','mse'):
                eq(float(z),float(stored[k]))
            else:
                assert str(z)==stored[k]
    for calls in (1,4):
        joined={k:tuple(np.concatenate([e[k][j] for e,_ in saved[calls]]) for j in (0,1)) for k in errors}
        bounds=tuple(sum(x[j] for _,x in saved[calls]) for j in (0,1))
        record(head,calls,0,joined,bounds,subset,out)
        if calls==4:
            deletion(head,groups,joined,out)


def guard(out,models):
    assert set(out)=={'moments','projection','robust'}
    for key,n in dict(moments=144,projection=48,robust=4).items():
        assert len(out[key])==n
        assert {r['reader'] for r in out[key]}==set(models)
        for r in out[key]:
            assert r["n"]==adj.PANELS[r["frame"]][-1]>=20 and r['groups']>=5
            assert r['frame'] in adj.TRANSFER and r['calls'] in (1,4)
            if key=='moments':
                assert r['method'] in ('raw','separate','joint') and r['pairs']>=96*r['n']
            if key=='projection':
                assert r['lower']>=0 and r['upper']>=0 and r['lower']+r['upper']<=r['pairs']
                assert r['joint_gain'] in (0,1)
            if key=='robust':
                assert r['calls']==4 and r['both_better']<=min(r['full_better'],r['bm1_better'])
                assert max(r['full_better'],r['bm1_better'])<=r['groups']


def main(extra):
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    verify()
    adj.complete(extra)
    prefix="adjustment_extra_" if extra else "adjustment_"
    table=adj.read_csv(prefix+"scores")
    parts=adj.folds()
    base=adj.templates()
    models=adj.READERS if extra else adj.OLD
    out=defaultdict(list)
    for model in models:
        pilot=adj.cube("pilot",model,base["pilot"])["full"]
        fits=[]
        for plan,reference in parts:
            take,_=adj.design(plan,reference)
            fits.append(adj.fit(pilot[take],take))
        for frame in adj.TRANSFER:
            panel(model,frame,base[frame],parts,fits,table,out)
            print("Paired estimates verified",model,frame,flush=True)
    guard(out,models)
    for k,rows in out.items():
        with (Path("results")/(prefix+k+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


if __name__=="__main__":
    if sys.argv[1:] not in (["--earlier"],["--additional"]):
        raise SystemExit("Select --earlier or --additional")
    main(sys.argv[1:]==["--additional"])
