"""62B. Rotation check on a fixed proposal panel and exact linear score accounting.

Uses the PublicAI Foundation Trajector-SWE-20K open sample. All metadata,
checks, first-marker units and score features are inherited from 28 and 62.
No release of individual predictions, memberships or feature vectors.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from math import fsum
from statistics import median
import sys

import proposal_threshold as base
from first_signal import source,fit_side,score
from sources import P,load,save
from error_expiry import verify_data
from outside_panel import save_csv


DEST=P/"phase2"/"development_rotation.json"
VIEWS=base.POLICIES
PAIRS=tuple((VIEWS[1],v) for v in VIEWS[2:])+((VIEWS[0],VIEWS[1]),)
STEMS=("design","policy","pairs","support","blocks")
SECTIONS=(("kinds",15,19),("latest",19,23),("multiple",23,24),("text",24,30),("error",30,36))
HITS=("always_marked","sometimes_marked","never_marked")
TOL=1e-10


def rotations(data,groups):
    dev=[r for r in data if fit_side(r.group)]
    pos={r.group for r in dev if r.observed}
    neg={r.group for r in dev}-pos
    def order(k):
        return sha256(b"rt62|2106|"+k).digest()
    assert len({order(g) for g in pos|neg})==732
    positive=sorted(pos,key=order)
    negative=sorted(neg,key=order)
    assert len(positive)==44 and len(negative)==688
    visits=Counter()
    for j in range(44):
        start=j*688//44
        calibration=set((positive*2)[j:j+29]+(negative*2)[start:start+453])
        assert len(calibration&pos)==29 and len(calibration&neg)==453
        visits.update(calibration)
        train=[r for r in dev if r.group not in calibration]
        cal=[r for r in dev if r.group in calibration]
        assert {r.group for r in train}==(pos|neg)-calibration
        assert {r.group for r in cal}==calibration
        assert len(train)+len(cal)==25379 and sum(r.observed for r in train+cal)==45
        assert sum(groups[g] for g in {r.group for r in train+cal})==864
        yield j,train,cal
    assert set(visits)==pos|neg and {visits[g] for g in pos}=={29}
    assert {visits[g] for g in neg}=={28,29}
    assert Counter(visits[g] for g in neg)=={29:668,28:20}


def values(label,items):
    assert len(items)==44
    return {label+"_min":min(items),label+"_median":median(items),label+"_max":max(items)}


def overview(policy,flags,frequencies,test):
    n=len(test)
    totals=[p[0] for p in flags]
    marks=[p[1] for p in flags]
    assert sum(totals)==sum(frequencies)
    assert sum(marks)==sum(f for f,r in zip(frequencies,test,strict=True) if r.observed)
    total=Counter()
    types=Counter()
    for f,r in zip(frequencies,test,strict=True):
        assert 0<=f<=44
        status="never" if not f else "always" if f==44 else "sometimes"
        total[status]+=1
        types[status]+=r.observed
    # Avoid outcome breakdowns when the membership category itself is a singleton.
    suppress=any(1 in (k,n-k) for k in total.values())
    v={key:None if suppress else types[key.removesuffix("_marked")] for key in HITS}
    return dict(view=policy[0],cut=policy[1],n=n,marked=40,runs=44,
                **values("flags",totals),**values("hits",marks),
                ninety_nine=sum(100*k>=99*n for k in totals),all_points=totals.count(n),
                target=sum(m>=36 for m in marks),complete=marks.count(40),
                always=total["always"],sometimes=total["sometimes"],never=total["never"],
                **v,withheld=int(suppress))


def comparison(a,b,collection):
    rows=[(f,m,g,h) for (f,m),(g,h) in zip(collection[a],collection[b],strict=True)]
    flag=[g-f for f,m,g,h in rows]
    hit=[h-m for f,m,g,h in rows]
    def counts(k,v):
        return {k+"_less":sum(x<0 for x in v),k+"_same":v.count(0),k+"_more":sum(x>0 for x in v)}
    def criterion(f,m,g,h):
        return 36<=m<=h and g<=f<15682
    large=[100*g>=99*15682 and g>f for f,m,g,h in rows]
    ok=[criterion(*t) for t in rows]
    return dict(baseline=a[0],view=b[0],cut=b[1],runs=len(rows),
                **values("flags",flag),**values("hits",hit),**counts("flags",flag),**counts("hits",hit),
                reduction=sum(g<f and h>=m for f,m,g,h in rows),
                criterion=sum(ok),later_criterion=sum(ok[1:]),
                high_more=sum(large),later_high_more=sum(large[1:]),
                later_everything=sum(g==15682 for f,m,g,h in rows[1:]))


def components(r,w,view):
    x,y=r.features("full"),r.features(view)
    assert x[:15]==y[:15] and len(x)==len(y)==36 and len(w)==37
    diff=score(w,y)-score(w,x)
    vec=[w[j+1]*(y[j]-x[j]) for j in range(15,36)]
    assert abs(fsum(vec)-diff)<TOL
    out={}
    for name,i,j in SECTIONS:
        delta=fsum(w[k+1]*(y[k]-x[k]) for k in range(i,j))
        out[name]=(x[i:j]!=y[i:j],delta)
    assert abs(fsum(z[1] for z in out.values())-diff)<TOL
    out["total"]=(x!=y,diff)
    return out


def diagnose(train,test,w,flagged):
    seen={r.features("full") for r in train}
    panels={"all":test,"omitted":[r for v,r in zip(flagged,test,strict=True) if not v]}
    assert len(panels["omitted"])==994
    complement=[r for v,r in zip(flagged,test) if v]
    def ample(choices):
        return len(choices)>=20 and len({r.group for r in choices})>=10
    publish=all(ample(batch) for batch in (*panels.values(),complement))
    overlap=[]
    rows=[]
    for panel,batch in panels.items():
        for view in ("recent","error"):
            n=len(batch)
            tag=dict(panel=panel,view=view,n=n,groups=len({r.group for r in batch}),withheld=int(not publish))
            summary=dict.fromkeys("identical full_seen window_seen both neither".split())
            changes=defaultdict(list)
            if publish:
                comp=[(r.features("full"),r.features(view)) for r in batch]
                summary=dict(identical=sum(x==y for x,y in comp),full_seen=sum(x in seen for x,y in comp),
                         window_seen=sum(y in seen for x,y in comp),both=sum(x in seen and y in seen for x,y in comp),
                         neither=sum(x not in seen and y not in seen for x,y in comp))
                for r in batch:
                    for name,pair in components(r,w,view).items():
                        changes[name].append(pair)
            overlap.append(dict(**tag,**summary))
            for k in [s for s,i,j in SECTIONS]+["total"]:
                details=dict.fromkeys("different up zero down mean mean_absolute".split())
                if publish:
                    changed,deltas=zip(*changes[k])
                    assert len(changed)==n
                    details=dict(different=sum(changed),up=sum(v>TOL for v in deltas),
                             zero=sum(abs(v)<=TOL for v in deltas),down=sum(v< -TOL for v in deltas),
                             mean=format(fsum(deltas)/n,".10f"),
                             mean_absolute=format(fsum(map(abs,deltas))/n,".10f"))
                rows.append(dict(**tag,block=k,**details))
    return overlap,rows


def guard(tables):
    assert set(tables)==set(STEMS)
    assert [len(tables[k]) for k in STEMS]==[1,6,5,4,24]
    d,=tables["design"]
    assert int(d["runs"])==44 and int(d["affected_visits"])==29
    assert int(d["other_28"])+int(d["other_29"])==688
    assert 28*int(d["other_28"])+29*int(d["other_29"])==44*453
    for k in ("training","markers"):
        assert 0<int(d[k+"_min"])<=float(d[k+"_median"])<=int(d[k+"_max"])
    assert 0<=float(d["max_gradient_billionths"])<1000
    assert [(p["view"],p["cut"]) for p in tables["policy"]]==list(VIEWS)
    for r in tables["policy"]:
        n=int(r["n"])
        assert n==15682 and int(r["marked"])==40 and int(r["runs"])==44
        a,s,v=(int(r[k]) for k in ("always","sometimes","never"))
        assert a+s+v==n and min(a,s,v)>=0
        assert a<=int(r["flags_min"])<=float(r["flags_median"])<=int(r["flags_max"])<=n-v
        assert 0<=int(r["hits_min"])<=float(r["hits_median"])<=int(r["hits_max"])<=40
        assert 0<=int(r["all_points"])<=int(r["ninety_nine"])<=44
        assert 0<=int(r["complete"])<=int(r["target"])<=44
        if int(r["withheld"]):
            assert all(r[k] in ("",None) for k in HITS)
        else:
            assert 1 not in (a,s,v,n-a,n-s,n-v)
            x,y,z=map(int,(r[k] for k in HITS))
            assert (0<=x<=a and 0<=y<=s and 0<=z<=v and x+y+z==40 and
                    x<=int(r["hits_min"]) and z<=40-int(r["hits_max"]))
    for row,(b,t) in zip(tables["pairs"],PAIRS,strict=True):
        assert (row["baseline"],row["view"],row["cut"])==(b[0],*t)
        for name in ("flags","hits"):
            assert sum(int(row[name+"_"+k]) for k in ("less","same","more"))==44
            assert int(row[name+"_min"])<=float(row[name+"_median"])<=int(row[name+"_max"])
        assert int(row["high_more"])<=int(row["flags_more"])
        assert int(row["criterion"])<=44-int(row["flags_more"])
        assert int(row["reduction"])<=int(row["flags_less"])
        for s in ("criterion","high_more"):
            assert int(row[s])-int(row["later_"+s]) in (0,1)
    for r in tables["support"]:
        b=[z for z in tables["blocks"] if z["panel"]==r["panel"] and z["view"]==r["view"]]
        assert [z["block"] for z in b]==[s for s,i,j in SECTIONS]+["total"]
        n=int(r["n"])
        assert int(r["withheld"]) in (0,1)
        assert all(z["n"]==r["n"] and z["withheld"]==r["withheld"] for z in b)
        if int(r["withheld"]):
            assert all(v in ("",None) for v in list(r.values())[5:])
            assert all(v in ("",None) for z in b for v in list(z.values())[6:])
            continue
        assert n>=20 and int(r["groups"])>=10
        identical,a,c,common,none=(int(r[k]) for k in "identical full_seen window_seen both neither".split())
        assert a+c-common+none==n and 0<=common<=min(a,c) and 0<=identical<=common+none
        assert identical+int(b[-1]["different"])==n
        for z in b:
            assert sum(int(z[k]) for k in ("up","down","zero"))==n
            assert int(z["up"])+int(z["down"])<=int(z["different"])<=n
            assert abs(float(z["mean"]))<=float(z["mean_absolute"])+1e-9
        assert abs(fsum(float(z["mean"]) for z in b[:-1])-float(b[-1]["mean"]))<1e-8


def scan():
    data,groups=source()
    first_train,first_cal,test,_=base.parts(data,groups)
    collection={key:[] for key in VIEWS}
    selections={key:[0]*len(test) for key in VIEWS}
    sizes=[]
    positive=[]
    gradients=[]
    visits=Counter()
    original=[(14452,40),(14688,40),(15682,40),(15528,40),(14996,38),(14397,40)]
    for j,train,cal in rotations(data,groups):
        sizes.append(len(train))
        positive.append(sum(r.observed for r in train))
        visits.update(set(r.group for r in cal))
        weights,details=base.learn(train)
        gradients.extend(float(f["gradient_billionths"]) for f in details)
        calibration_scores=base.read(weights,cal)
        cuts=base.cutoffs(cal,calibration_scores)
        scores=base.read(weights,test)
        flags,pts=base.status("test",test,scores,cuts)
        if j==0:
            assert train==first_train and cal==first_cal
            assert [(p["flags"],p["captured"]) for p in pts]==original
            support,blocks=diagnose(train,test,weights["full"],flags["full","full"])
        for p in pts:
            key=p["view"],p["cut"]
            collection[key].append((p["flags"],p["captured"]))
            selections[key]=[i+k for i,k in zip(selections[key],flags[key],strict=True)]
        print("Checked threshold rotation",j+1,"of",44,flush=True)
    policy=[overview(v,collection[v],selections[v],test) for v in VIEWS]
    pairs=[comparison(a,b,collection) for a,b in PAIRS]
    hit={r.group for r in data if fit_side(r.group) and r.observed}
    assert len(gradients)==88 and max(gradients)<1000
    design=dict(runs=44,affected_visits=min(visits[g] for g in hit),
                other_28=sum(i==28 for g,i in visits.items() if g not in hit),
                other_29=sum(i==29 for g,i in visits.items() if g not in hit),
                **values("training",sizes),**values("markers",positive),
                max_gradient_billionths=max(gradients))
    return dict(design=[design],policy=policy,pairs=pairs,support=support,blocks=blocks)


if __name__=="__main__":
    opts=sys.argv[1:]
    if not __debug__ or opts not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source or no arguments with assertions enabled.")
    tables=scan() if opts else load(DEST)
    guard(tables)
    if opts==["--compute"]:
        DEST.parent.mkdir(exist_ok=True,parents=True)
        if DEST.exists():
            assert load(DEST)==tables
        save(DEST,tables)
    for name,rows in tables.items():
        if opts==["--verify-source"]:
            verify_data("rotation_"+name,rows)
        else:
            save_csv("rotation_"+name,rows)
    print("Verified overlapping rotations, sharp cutoffs, support and score accounting.")
