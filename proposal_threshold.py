"""62. Pre-action cutoffs for structural scores on recorded first markers.

Uses information from Trajector-SWE-20K open sample, PublicAI Foundation.
Inherit all pinned metadata, removal, file and prefix checks from study 28.
Requires no model service. Never retain individual scores or replay actions.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import random
import sys

import first_signal as original
from error_expiry import verify_data
from outside_panel import save_csv
from sources import P,load,save


STORE=P/"phase2"/"proposal_threshold.json"
VIEWS=("clock","full","recent","error")
POLICIES=(("clock","clock"),("full","full"),("recent","full"),("error","full"),
          ("recent","recent"),("error","error"))
GOALS=(40,39,38,36,32,20)
STEMS=("split","fit","operating","paired","frontier")
METRICS="gained lost mark_gained mark_lost flag_low flag_high mark_low mark_high".split()


def rate(x):
    if x is not None:
        assert -1<=x<=1
        return format(x,".10f")


def reproduce(train,test,groups):
    assert original.split_summary("fit",groups,train)==dict(frame="fit",groups=732,sessions=864,
        points=25379,positive=45,affected_groups=44,most_sessions=19,most_points=817,most_positive=2)
    assert original.split_summary("test",groups,test)==dict(frame="test",groups=529,sessions=569,
        points=15682,positive=40,affected_groups=40,most_sessions=8,most_points=366,most_positive=1)
    for name,features,levels,loss in (("clock",15,175,.016669105),("full",36,2414,.016319121)):
        w,_=original.fit(train,name)
        _,stats=original.predict(w,test,name)
        assert stats["features"]==features and stats["levels"]==levels and stats["log_loss"]==loss


def parts(data,sessions):
    development=[r for r in data if original.fit_side(r.group)]
    test=[r for r in data if not original.fit_side(r.group)]
    reproduce(development,test,sessions)
    positive={r.group for r in development if r.observed}
    negative={r.group for r in development}-positive
    assert (len(positive),len(negative))==(44,688)
    def rank(key):
        assert len(key)==32
        return sha256(b"rt62|2106|"+key).digest()
    assert len({rank(g) for g in positive|negative})==732
    chosen=set(sorted(positive,key=rank)[:29]+sorted(negative,key=rank)[:688*29//44])
    assert len(chosen)==482
    fit=[r for r in development if r.group not in chosen]
    cal=[r for r in development if r.group in chosen]
    cells=[original.split_summary(tag,sessions,batch) for tag,batch in
           (("train",fit),("calibration",cal),("test",test))]
    assert sum(c["groups"] for c in cells)==len({r.group for r in data})==1261
    assert [c["affected_groups"] for c in cells]==[15,29,40]
    assert sum(c["sessions"] for c in cells)==1433
    return fit,cal,test,cells


def learn(train):
    weights={}
    fits=[]
    for name in ("clock","full"):
        w,summary=original.fit(train,name)
        fits.append(summary)
        weights[name]=tuple(w)
    return weights,fits


def read(weights,rows):
    out={}
    for view in VIEWS:
        w=weights["clock" if view=="clock" else "full"]
        # The scoring function receives only current and earlier features.
        scores=[round(original.score(w,r.features(view)),8) for r in rows]
        ref,_=original.predict(w,rows,view)
        assert scores==ref
        out[view]=scores
    return out


def cutoffs(cal,values):
    cuts={}
    for name,array in values.items():
        minima={}
        for r,z in zip(cal,array,strict=True):
            if r.observed:
                minima[r.group]=min(minima.get(r.group,z),z)
        assert len(minima)==29
        cuts[name]=min(minima.values())
        assert cuts[name]==min(z for r,z in zip(cal,array) if r.observed)
    return cuts


def status(phase,rows,values,cuts):
    flags={}
    results=[]
    positive=sum(r.observed for r in rows)
    groups={r.group for r in rows if r.observed}
    for name,control in POLICIES:
        vector=[int(s>=cuts[control]) for s in values[name]]
        assert len(vector)==len(rows)
        missed=[r for r,v in zip(rows,vector) if r.observed and not v]
        affected=len({r.group for r in missed})
        captured=positive-len(missed)
        total=sum(vector)
        assert sum(v for r,v in zip(rows,vector) if r.observed)==captured
        if name==control and phase=="calibration":
            assert not missed
        if phase=="test":
            assert affected==len(missed)
        flags[name,control]=vector
        results.append(dict(frame=phase,view=name,cut=control,n=len(rows),marked=positive,
                    affected=len(groups),flags=total,captured=captured,unmarked_flags=total-captured,
                    missed=len(missed),groups_missed=affected,bypassed=len(rows)-total))
    return flags,results


def frontier(rows,values):
    result=[]
    for name,z in values.items():
        ranked=sorted((v for r,v in zip(rows,z,strict=True) if r.observed),reverse=True)
        assert len(ranked)==40
        strata=defaultdict(Counter)
        for r,v in zip(rows,z):
            strata[v]["flags"]+=1
            strata[v]["hits"]+=r.observed
        ladder=[]
        t=h=0
        for s in sorted(strata,reverse=True):
            t+=strata[s]["flags"]
            h+=strata[s]["hits"]
            ladder.append((t,h))
        assert (t,h)==(len(rows),len(ranked))
        for target in GOALS:
            cut=ranked[target-1]
            held=sum(v>=cut for v in z)
            found=sum(v>=cut for v in ranked)
            assert sum(v>cut for v in ranked)<target<=found
            assert (held,found)==next((t,h) for t,h in ladder if h>=target)
            result.append(dict(view=name,target=target,n=len(rows),marked=40,
                        flags=held,captured=found,bypassed=len(rows)-held,missed=40-found))
    return result


def delta(rows,left,right):
    bins=defaultdict(lambda:[0,0,0,0])
    for r,a,b in zip(rows,left,right,strict=True):
        v=bins[r.group]
        v[0]+=1
        v[1]+=r.observed
        v[2]+=b-a
        v[3]+=(b-a)*r.observed
    assert len(bins)==529
    cells=[bins[k] for k in sorted(bins)]
    rng=random.Random(2106)
    flags=[]
    hits=[]
    for _ in range(5000):
        n,m,f,h=map(sum,zip(*rng.choices(cells,k=len(cells))))
        flags.append(f/n)
        if m:
            hits.append(h/m)
    def ci(data):
        if len(data)<5000:
            return None,None
        data.sort()
        return rate(data[124]),rate(data[4874])
    return *ci(flags),*ci(hits)


def protect(n,a,b,x):
    return 1 in (a,n-a,b,n-b,x,n-x)


def compare(rows,flags):
    out=[]
    for base,target in ([(("full","full"),z) for z in POLICIES[2:]]+[(("clock","clock"),("full","full"))]):
        u,v=flags[base],flags[target]
        summary={}
        hidden=False
        for key,status_y in (("all",None),("mark",1),("other",0)):
            part=[(a,b) for r,a,b in zip(rows,u,v,strict=True)
                  if status_y is None or r.observed==status_y]
            plus,minus=part.count((0,1)),part.count((1,0))
            p,q=sum(a for a,b in part),sum(b for a,b in part)
            assert p+plus==q+minus
            hidden|=protect(len(part),p,q,plus+minus)
            summary[key]=plus,minus,p,q
        assert all(s==t+w for s,t,w in zip(*summary.values()))
        gains,loss,pre,post=summary["all"]
        gain_m,loss_m,m0,m1=summary["mark"]
        pass_all=int(m0>=36 and m1>=36 and m1>=m0 and post<=pre and max(pre,post)<len(rows))
        detail=[None]*len(METRICS) if hidden else [gains,loss,gain_m,loss_m,*delta(rows,u,v)]
        out.append(dict(baseline=base[0],view=target[0],cut=target[1],n=len(rows),marked=40,
                        flag_change=post-pre,hit_change=m1-m0,criterion=pass_all,
                        **dict(zip(METRICS,detail,strict=True)),withheld=int(hidden)))
    return out


def check(tables):
    assert set(tables)==set(STEMS)
    assert [len(tables[s]) for s in STEMS]==[3,2,12,5,24]
    combined=tables["split"]
    for field,total in (("points",41061),("sessions",1433),("groups",1261),("positive",85),("affected_groups",84)):
        assert sum(int(r[field]) for r in combined)==total
    assert [int(r["affected_groups"]) for r in combined]==[15,29,40]
    assert .9**29<.05<.9**28
    assert [r["reader"] for r in tables["fit"]]==["clock","full"]
    for row in tables["fit"]:
        assert float(row["gradient_billionths"])<1000 and int(row["train"])==int(combined[0]["points"])
    points={}
    for r in tables["operating"]:
        n,m,h,v=map(int,(r["n"],r["marked"],r["flags"],r["captured"]))
        assert (r["view"],r["cut"]) in POLICIES
        assert n>=h>=v>=0 and n-h==int(r["bypassed"])
        assert h-v==int(r["unmarked_flags"]) and m-v==int(r["missed"])>=int(r["groups_missed"])>=0
        if r["frame"]=="test":
            assert n==15682 and m==40 and m-v==int(r["groups_missed"])
            points[r["view"],r["cut"]]=(h,v)
        elif r["view"]==r["cut"]:
            assert r["frame"]=="calibration" and v==m
    assert set(points)==set(POLICIES)
    for r in tables["paired"]:
        x,g=points[r["baseline"],r["baseline"]]
        y,h=points[r["view"],r["cut"]]
        assert int(r["flag_change"])==y-x and int(r["hit_change"])==h-g
        assert int(r["criterion"])==int(36<=g<=h and y<=x<15682)
        if int(r["withheld"]):
            assert all(r[k] in ("",None) for k in METRICS)
        else:
            a,b,c,d=[int(r[k]) for k in METRICS[:4]]
            assert a-b==y-x and c-d==h-g
            assert 0<=c<=a and 0<=d<=b
            assert not protect(15682,x,y,a+b) and not protect(40,g,h,c+d)
            assert not protect(15642,x-g,y-h,a+b-c-d)
            assert -1<=float(r["flag_low"])<=float(r["flag_high"])<=1
            if r["mark_low"] not in (None,""):
                assert -1<=float(r["mark_low"])<=float(r["mark_high"])<=1
    for name in VIEWS:
        t=[x for x in tables["frontier"] if x["view"]==name]
        assert tuple(int(x["target"]) for x in t)==GOALS
        n=m=15682
        for x in t:
            v,h,target=map(int,(x["flags"],x["captured"],x["target"]))
            assert n>=v>=h>=target and v+int(x["bypassed"])==15682
            assert m>=h and h+int(x["missed"])==40
            n,m=v,h
            for (view,_),(held,found) in points.items():
                if view==name and found>=target:
                    assert held>=v


def scan():
    data,sessions=original.source()
    train,cal,test,split=parts(data,sessions)
    weights,fits=learn(train)
    values=read(weights,cal)
    cuts=cutoffs(cal,values)
    _,t1=status("calibration",cal,values,cuts)
    # No score from a test proposal contributes to any deployed cutoff.
    test_values=read(weights,test)
    flags,t2=status("test",test,test_values,cuts)
    return dict(split=split,fit=fits,operating=t1+t2,paired=compare(test,flags),
                frontier=frontier(test,test_values))


if __name__=="__main__":
    opts=sys.argv[1:]
    if not __debug__ or opts not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute for first pass, --verify-source to compare, no flag to rebuild.")
    tables=scan() if opts else load(STORE)
    check(tables)
    if opts==["--compute"]:
        STORE.parent.mkdir(exist_ok=True,parents=True)
        if STORE.exists():
            assert load(STORE)==tables
        save(STORE,tables)
    for name,rows in tables.items():
        if opts==["--verify-source"]:
            verify_data("cutoff_"+name,rows)
        else:
            save_csv("cutoff_"+name,rows)
    print("Verified first-marker splits, inclusive cutoffs, hindsight thresholds and paired masks.")
