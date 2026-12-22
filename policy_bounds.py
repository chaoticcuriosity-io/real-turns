"""56. Exact implications of two paired conflict-yield comparisons.

No labels are generated or read. Unknown outcomes enter only through
bounds on linear functions of the observed list coefficients.
"""
from collections import defaultdict
import csv
from itertools import accumulate
from math import ceil,fsum
from pathlib import Path
import sys

import numpy as np

from capacity import ranks
from complete_menu import PANELS
from freeze import verify
from reader_transfer import collect,templates
from review_overlap import filename
from review_sets import rank,lookup,PROJECTS,WORK
from sources import load


SCORES=480
OLD=("q1","phi")
NEW=("q7","m7")
OUT=Path("results")
DETAILS="lower reverse_limit threshold no_guarantee sign tie_check".split()
WIDTH="n_a n_b total_a total_b old_a old_b left_a left_b width_a width_b".split()


def rows(name):
    with (OUT/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def one(name,**fields):
    r,=[r for r in rows(name) if all(r[k]==str(s) for k,s in fields.items())]
    return r


def roster(project):
    _,cases=lookup(project)
    current=load(filename("tool"))["records"]
    links={i:r for i,r in current.items() if r["source"]==project and r["state"]=="shown"}
    join={r["action"]:k for k,r in links.items()}
    assert len(join)==len(links)
    combined=set()
    all_actions={r["action"]:i for i,r in cases.items()}
    assert len(all_actions)==len(cases) and join.keys()<=all_actions.keys()
    for a,k in join.items():
        i=all_actions[a]
        assert cases[i]["history"]==links[k]["history"]
        combined.add(i)
    fixed=load(WORK/"review_lists.json")["targets"][project]
    assert set(fixed)==set(OLD)
    priority=set.union(*(set(x) for x in fixed.values()))
    assert priority<=combined and len(priority)==(10 if project=="mono" else 41)
    return cases,combined,fixed,priority


def ready(extra):
    # No partial grid may supply either set of comparisons.
    if extra:
        from reader_transfer import SOURCES
        tables={k:rows("readers_"+k) for k in SOURCES}
        assert {k:len(v) for k,v in tables.items()}==SOURCES
        assert all(int(r["n"])>=29 for v in tables.values() for r in v)
        for frame in PANELS:
            for model in NEW:
                r=one("readers_work",frame=frame,reader=model)
                assert int(r["complete"])==int(r["n"])==PANELS[frame][-1]
                assert int(r["overflow"])==0


def memberships(ids,scores,k,rev):
    assert scores.shape==(SCORES,len(ids)) and np.isfinite(scores).all()
    mean=scores.mean(axis=0)
    accurate=np.array([fsum(col)/SCORES for col in scores.T])
    assert np.allclose(accurate,mean,atol=1e-14,rtol=1e-14)
    block=np.vstack([scores,mean,accurate])
    rank,cumulative,ties=ranks(block[:,::-1] if rev else block)
    within=(rank<=k)
    counts=cumulative[:,k-1]
    if rev:
        within=within[:,::-1]
        counts=counts[::-1]
    assert np.array_equal(within[-2],within[-1])
    exact=np.zeros(len(ids),dtype=int)
    penalty=[]
    for slot,row in enumerate(block):
        order=sorted(range(len(ids)),key=lambda j:(-row[j],-j if rev else j))
        assert sorted(order[:k])==list(np.flatnonzero(within[slot]))
        cutoff=row[order[k-1]]
        required=sum(t>cutoff for t in row)
        opt=sum(t==cutoff for t in row)
        assert 1<=k-required<=opt
        penalty.append(min(k-required,required+opt-k))
        if slot<SCORES:
            exact[order[:k]]+=1
    assert np.array_equal(counts-2*within[-1],exact)
    assert int(ties[k-1])==sum(v>0 for v in penalty)
    if not rev:
        # Reuse the original 17 tie-aware selector via a distinct path below.
        original,forced,possible=select_mean(ids,mean,k)
        assert {i for i,z in zip(ids,within[-1],strict=True) if z}==original
        assert (forced!=possible)==bool(penalty[-2])
    return within[-2].astype(int),exact,penalty[-2],sum(penalty[:-2]),within[:SCORES]


def select_mean(ids,mean,k):
    return rank(ids,mean,k)


def coefficients(ids,matrices,rev=False):
    n=len(ids)
    assert ids==sorted(set(ids))
    k=ceil(n/5)
    x,y=[memberships(ids,matrices[name],k,rev) for name in ("full","bm1")]
    a=[int(v) for v in y[0]-x[0]]
    b=[int(v) for v in y[1]-x[1]]
    assert sum(a)==sum(b)==0 and set(a)<={-1,0,1} and max(map(abs,b))<=SCORES
    assert len(a)==len(b)==n
    replacements=int(np.count_nonzero(y[4]&~x[4]))
    assert replacements==int(np.count_nonzero(x[4]&~y[4]))
    assert sum(max(0,t) for t in b)<=replacements
    return a,b,x[2],y[2],x[3]+y[3],replacements


def check_controls(frame,model,ids,vec,targets):
    a,b,t1,t2,_,replaced=vec
    total=sum(max(z,0) for z in b)
    data=one(("capacity" if model in OLD else "readers")+"_summary",
             frame=frame,reader=model,family="noncyclic",edit="neighbor")
    assert abs(float(data["bound"])-total/SCORES)<1e-10
    assert int(data["active"])==len(b)-b.count(0)
    assert replaced==int(data["evidence"]) and int(data["slots"])==ceil(len(ids)/5)
    if model in OLD:
        item=one("review_sets",project=frame,model=model,family="noncyclic")
        assert (int(item["full_tie"]),int(item["top_tie"]))==(int(bool(t1)),int(bool(t2)))
        assert int(item["full_only"])==a.count(-1)==int(item["top_only"])==a.count(1)
        signs={i:c for i,c in zip(ids,a,strict=True) if c}
        assert targets[model]==signs


def verify_dual(a,b,by_d):
    """Additional check after the original four results.

    The minimum for A=d equals the largest affine lower bound in integer
    slopes from -480 through 480. No unknown binary status is set.
    """
    pairs=list(zip(a,b,strict=True))
    lines=[(s,sum(min(0,y-s*x) for x,y in pairs)) for s in range(-SCORES,SCORES+1)]
    for d,lo in by_d.items():
        assert lo==max(s*d+t for s,t in lines)
        if d>=0:
            lower=min(value for key,value in by_d.items() if key>=d)
            assert lower==max(s*d+t for s,t in lines if s>=0)


def joint_minima(a,b):
    """Integer lower endpoints of 480B at every exact A.

    A is the change for the mean-score pair. B is the average change
    over individual displays. Optimize sums of coefficients only.
    """
    assert sum(a)==sum(b)==0 and set(a)<={-1,0,1}
    pairs=list(zip(a,b,strict=True))
    m=a.count(1)
    assert m==a.count(-1)
    cost=sorted(u*v for u,v in pairs if u)
    assert len(cost)==2*m
    free=sum(min(0,v) for u,v in pairs if not u)
    offset=free+sum(v for u,v in pairs if u<0)
    by_d={j-m:z for j,z in enumerate(accumulate(cost,initial=offset))}
    assert by_d[m]==free+sum(v for u,v in pairs if u>0)
    # Second method optimizes counts in the two exclusive sets separately.
    plus=sorted(v for u,v in pairs if u==1)
    minus=sorted(v for u,v in pairs if u==-1)
    outside=sorted(v for u,v in pairs if u==0)
    low0=sum(t for t in outside if t<0)
    high0=sum(t for t in outside if t>0)
    lo,hi={},{}
    for p in range(m+1):
        for q in range(m+1):
            d=p-q
            least=low0+sum(plus[:p])+sum(minus[:q])
            most=high0+sum(plus[m-p:])+sum(minus[m-q:])
            lo[d]=min(lo.get(d,least),least)
            hi[d]=max(hi.get(d,most),most)
    assert by_d==lo and all(hi[d]==-by_d[-d] and hi[d]>=lo[d] for d in by_d)
    assert min(by_d.values())==sum(min(0,v) for v in b)
    assert max(hi.values())==sum(max(0,v) for v in b)
    floor={h:min(val for d,val in by_d.items() if d>=h) for h in range(m+1)}
    assert floor[0]<=0 and list(floor.values())==sorted(floor.values())
    need=min((h for h in range(1,m+1) if floor[h]>0),default=None)
    assert (need is None)==(floor[m]<=0)
    assert -floor[0]==max(hi[d] for d in range(-m,1))
    verify_dual(a,b,by_d)
    return floor[m],-floor[0],need


def panel(frame,model,ids,data,targets,priority,tabs):
    n=len(ids)
    sets={}
    for rev in (False,True):
        vec=coefficients(ids,data,rev)
        a,b,f,g,penalty,switch=vec
        if not rev:
            check_controls(frame,model,ids,vec,targets)
        low,opposite,need=joint_minima(a,b)
        maxb=sum(max(z,0) for z in b)
        m=a.count(1)
        entry=dict(frame=frame,reader=model,n=n,slots=ceil(n/5),order="reverse" if rev else "original",
                 displays=SCORES,m=m,full_tie=int(f>0),bm1_tie=int(g>0),
                 allowance=penalty,max_b=maxb,replacements=switch)
        extra={c:None for c in DETAILS}
        if m>=2:
            status="negative" if low<0 else "positive" if low>0 else "zero"
            answer="mean_tie" if (f or g) else ("holds" if low+penalty<=0 else
                    "fails" if low-penalty>0 else "unresolved")
            extra.update(lower=low,reverse_limit=opposite,threshold=need,no_guarantee=int(need is None),
                         sign=status,tie_check=answer)
        tabs["bounds"].append(dict(**entry,**extra,withheld=int(m<2)))
        if rev:
            continue
        av={i:z for i,z in zip(ids,a,strict=True) if z}
        bv={i:z for i,z in zip(ids,b,strict=True) if z}
        sets=dict(a=set(av),b=set(bv),both=set(av)|set(bv))
        values={}
        for name,v in (("a",av),("b",bv)):
            old=set(v)&priority
            other=set(v)-priority
            width=sum(abs(v[i]) for i in other)
            full=sum(map(abs,v.values()))
            assert full==(2*m if name=="a" else 2*maxb)
            assert full-width==sum(abs(v[i]) for i in old)
            safe=1 not in (len(old),len(other)) and (m>=2 or name=="b")
            values["n_"+name]=len(v)
            values["total_"+name]=full
            values["old_"+name]=len(old)
            values["left_"+name]=len(other)
            values["width_"+name]=width if safe else None
        tabs["widths"].append(dict(frame=frame,reader=model,n=n,positions=len(priority),**values))
    return sets


def combined(frame,tag,cases,prior,packet,parts,tabs):
    for target in ("a","b","both"):
        merged=set.union(*(x[target] for x in parts.values()))
        assert merged<=cases.keys() and prior<=packet
        if tag=="earlier" and target=="a":
            assert merged==prior
        tabs["sets"].append(dict(frame=frame,readers=tag,n=len(cases),policy=target,required=len(merged),
            prior=len(prior),same=len(merged&prior),beyond=len(merged-prior),
            packet=len(packet),in_packet=len(merged&packet),outside=len(merged-packet)))


def guard(tabs):
    assert set(tabs)=={"bounds","widths","sets"}
    assert len(tabs["bounds"])==8 and len(tabs["widths"])==4 and len(tabs["sets"]) in (6,12)
    for r in tabs["bounds"]:
        m=int(r["m"])
        assert 0<=m<=int(r["slots"])==ceil(int(r["n"])/5)
        assert int(r["displays"])==SCORES
        assert 0<=int(r["max_b"])<=int(r["replacements"])<=SCORES*int(r["slots"])
        if int(r["withheld"]):
            assert m<2 and all(r[k] in (None,"") for k in DETAILS)
            continue
        assert m>=2
        lo=int(r["lower"])
        assert abs(lo)<=int(r["max_b"]) and 0<=int(r["reverse_limit"])<=int(r["max_b"])
        assert int(r["no_guarantee"])==int(lo<=0)
        if lo<=0:
            assert r["threshold"] in (None,"")
        else:
            assert 1<=int(r["threshold"])<=m
    for r in tabs["widths"]:
        assert int(r["positions"]) in (10,41)
        for label in ("a","b"):
            before,other=[int(r[f+"_"+label]) for f in ("old","left")]
            assert before+other==int(r["n_"+label])
            if 1 in (before,other):
                assert r["width_"+label] in (None,"")
            if r["width_"+label] not in (None,""):
                assert other<=int(r["width_"+label])<=int(r["total_"+label])
    for r in tabs["sets"]:
        assert int(r["same"])+int(r["beyond"])==int(r["required"])==int(r["in_packet"])+int(r["outside"])
        assert int(r["same"])<=int(r["in_packet"])<=int(r["packet"])<=int(r["n"])


def calculate(extra):
    verify()
    ready(extra)
    base=templates()
    tables=defaultdict(list)
    models=NEW if extra else OLD
    for frame in PROJECTS:
        cases,packet,targets,priority=roster(frame)
        allsets={}
        for m in ((*OLD,*NEW) if extra else OLD):
            data,ids,index=collect(frame,m,base[frame],defaultdict(list))
            assert ids==sorted(cases) and len(ids)==len(index)
            allsets[m]=panel(frame,m,ids,data,targets,priority,
                             tables if m in models else defaultdict(list))
        if extra:
            combined(frame,"all",cases,priority,packet,allsets,tables)
        combined(frame,"added" if extra else "earlier",cases,priority,packet,
                 {m:allsets[m] for m in models},tables)
    guard(tables)
    return tables


def main():
    if not __debug__ or sys.argv[1:] not in (["--earlier"],["--additional"]):
        raise SystemExit("Use --earlier or --additional with assertions enabled")
    extra=sys.argv[1]=="--additional"
    tables=calculate(extra)
    prefix="yield_extra_" if extra else "yield_"
    for stem,values in tables.items():
        with (OUT/(prefix+stem+".csv")).open("w",encoding="utf8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(values)
    print("Verified joint extrema and list memberships. No outcome files opened.")


if __name__=="__main__":
    main()
