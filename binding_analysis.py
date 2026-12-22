"""Protocol 39. Paired governing and position changes on the same proposals."""
from collections import defaultdict
from pathlib import Path
import csv
import math

import binding as b
from design import ci
from freeze import verify
import govern as g
from govern_analysis import chosen,read
from label_effects import frame,FRAMES
from release_cells import hide,omit
from sources import P,save


PAIRS={
    "joint":("original","both"),
    "repeat":("original","repeat"),
    "turns":("original","messages"),
    "nonturns":("original","other"),
    "turns_second":("other","both"),
    "nonturns_second":("messages","both")
}


def fmt(x):
    # Force an ordinary decimal representation when publishing small effects.
    return format(x,".7f") if x is not None else None


def correct(r,question):
    if question=="governing":
        return None
    return "u"+str(len(r.text)-(1 if question=="latest" else 2))


def load_panel(records,reader):
    jobs=b.plan(reader,records)
    data=b.load_cache(reader,jobs,complete=True)
    old=read(records,reader)
    panel={}
    for j in jobs:
        d=data[j.key]
        key=(j.case,j.question,j.mode,j.assignment)
        assert key not in panel
        panel[key]=d
        if (j.question,j.mode,j.assignment)==("governing","enum","original"):
            prev=old[j.case,"governing","original"]
            from sources import uid
            assert uid(j.blob["request"])==prev["input"]
            assert prev["answer"]==g.assess(prev,j.mapping)!=g.INVALID
            panel[j.case,"governing","enum","prior"]=prev
    for r in b.inputs(records):
        for q in b.QUESTIONS:
            for mode in b.MODES:
                assert panel[r.id,q,mode,"original"]["input"]==panel[r.id,q,mode,"repeat"]["input"]
                labels={panel[r.id,q,mode,a]["input"] for a in b.ASSIGN}
                assert len(labels)==4
    return panel


def returns(rows,q,values):
    y=[v["answer"] for v in values]
    known=(q!="governing")
    wrong=0
    good=0
    near=0
    specific=sum(bool(chosen(s)) for s in y)
    for r,s in zip(rows,y,strict=True):
        if known:
            if s==correct(r,q):
                good+=1
            elif s!=g.INVALID:
                wrong+=1
                near+=s==correct(r,"latest" if q=="previous" else "previous")
    n=len(rows)
    invalid=y.count(g.INVALID)
    plain=sum(v["syntax"]=="plain" for v in values)
    json_count=sum(v["syntax"]=="json" for v in values)
    assert n==specific+y.count("none")+y.count("unclear")+invalid
    assert not known or good+wrong+invalid==n
    return dict(n=n,invalid=invalid,plain=plain,json=json_count,unparsed=n-plain-json_count,
             specific=specific,none=y.count("none"),unclear=y.count("unclear"),
             correct=good if known else None,wrong=wrong if known else None,
             other_target=near if known else None,other_message=specific-good-near if known else None)


def diff(a,c):
    x,y=a["answer"],c["answer"]
    return int(x!=y) if g.INVALID not in (x,y) else None


def pair(rows,q,x,y):
    ok=[(r,a,c) for r,a,c in zip(rows,x,y,strict=True) if diff(a,c) is not None]
    changed=[(a,c) for r,a,c in ok if diff(a,c)]
    stable_wrong=sum(a["answer"]==c["answer"]!=correct(r,q) for r,a,c in ok) if q!="governing" else None
    same=sum(a["code"]==c["code"] for r,a,c in ok)
    switched=sum(a["code"]==c["code"] for a,c in changed)
    move=sum(bool(chosen(a["answer"])) and bool(chosen(c["answer"])) for a,c in changed)
    lost=sum(bool(chosen(a["answer"]))!=bool(chosen(c["answer"])) for a,c in changed)
    rest=len(changed)-move-lost
    n=len(rows)
    return dict(n=n,invalid=n-len(ok),paired=len(ok),changes=len(changed),
        minimum=fmt(len(changed)/n),maximum=fmt((len(changed)+n-len(ok))/n),
        rate=fmt(len(changed)/len(ok)) if ok else None,
        same_raw=same,same_raw_changed=switched,other_message=move,citation_status=lost,
        noncitations=rest,stable_wrong=stable_wrong)


def effect(rows,contrasts,weights):
    assert len(contrasts)==len(rows) and all(len(v)==len(weights) for v in contrasts)
    lo=hi=0
    complete=[]
    for r,values in zip(rows,contrasts,strict=True):
        low=sum(min(0,w) if v is None else v*w for v,w in zip(values,weights))
        high=sum(max(0,w) if v is None else v*w for v,w in zip(values,weights))
        assert -1<=low<=high<=1
        lo+=low
        hi+=high
        if None not in values:
            assert low==high
            complete.append(dict(delta=low,cluster=r.cluster,up=values[0],ref=values[1:]))
    k=len(complete)
    n=len(rows)
    linked=len({r["cluster"] for r in complete})
    left,right=ci(complete,lambda z:z["delta"])
    assert (left is not None)==(linked>=10)
    return dict(n=n,invalid=n-k,complete=k,groups=linked,
                first=sum(r["up"] for r in complete),
                reference=sum(sum(r["ref"]) for r in complete),
                effect=fmt(sum(r["delta"] for r in complete)/k) if k else None,
                lower95=fmt(left),upper95=fmt(right),
                low_units=int(2*lo),high_units=int(2*hi),
                minimum=fmt(lo/n),maximum=fmt(hi/n),positive=int(lo>0))


def totals(items):
    n=len(items)
    tokens=[x["tokens"] or 0 for x in items]
    generated=sum(x["generated"] or 0 for x in items)
    elapsed=sum(x["ns"] or 0 for x in items)
    return dict(n=n,invalid=sum(x["answer"]==g.INVALID for x in items),missing_cost=sum(
                not x["tokens"] or not x["generated"] or not x["ns"] for x in items),
                prompt=sum(tokens),max_input=max(tokens),output=generated,service_ns=elapsed,
                requests_per_second=fmt(n*1e9/elapsed) if elapsed else None)


def project(rows,source,reader,panel,t):
    keys=dict(project=source,reader=reader)

    def values(q,mode,a):
        return [panel[r.id,q,mode,a] for r in rows]

    def compare(q,mode,name):
        left,right=PAIRS[name]
        return [diff(x,y) for x,y in zip(values(q,mode,left),values(q,mode,right),strict=True)]

    for mode in b.MODES:
        all_costs=[]
        for q in b.QUESTIONS:
            tags=dict(**keys,mode=mode,question=q)
            for a in b.ASSIGN:
                data=values(q,mode,a)
                t["returns"].append(dict(**tags,assignment=a,**returns(rows,q,data)))
                all_costs+=data
            for name,(left,right) in PAIRS.items():
                d=pair(rows,q,values(q,mode,left),values(q,mode,right))
                t["pairs"].append(dict(**tags,pair=name,**d))
            for name in ("turns","nonturns"):
                diffs=list(zip(compare(q,mode,name),compare(q,mode,"repeat"),strict=True))
                t["partial"].append(dict(**tags,pair=name,**effect(rows,diffs,(1,-1))))
        for name in PAIRS:
            diffs=list(zip(*(compare(q,mode,name) for q in b.QUESTIONS),strict=True))
            d=effect(rows,diffs,(1,-.5,-.5))
            t["primary"].append(dict(**keys,mode=mode,pair=name,**d))
        t["work"].append(dict(**keys,mode=mode,**totals(all_costs)))
    for q in b.QUESTIONS:
        d=pair(rows,q,values(q,"enum","original"),values(q,"free","original"))
        t["pairs"].append(dict(**keys,mode="cross",question=q,pair="service",**d))
    q="governing"
    d=pair(rows,q,values(q,"enum","prior"),values(q,"enum","original"))
    t["pairs"].append(dict(**keys,mode="cross",question=q,pair="prior",**d))


def protect(name,row):
    z=dict(row,withheld=0)
    n=row["n"]
    assert n>=19
    if name=="work":
        return z
    k=row["invalid"]
    if name=="returns" and n-k==1:
        omit(z,"plain")
    elif name=="pairs":
        if 1 in (k,n-k):
            omit(z,"changes")
        elif 1 in (z["changes"],n-k-z["changes"]):
            hide(z,"same_raw_changed other_message citation_status noncitations stable_wrong")
    elif name in ("primary","partial") and 1 in (k,n-k):
        # The extreme-bound sign concerns the full frame, with all invalid pairs
        # assigned their least favorable contributions. No conditional breakdown.
        omit(z,"groups",keep=("positive",))
    return z


def protect_tables(t):
    """39A. Propagate a suppressed change count to paired effect estimates."""
    release={k:[protect(k,r) for r in rows] for k,rows in t.items()}
    def base(r):
        return r["project"],r["reader"],r["mode"]
    def endpoint(r):
        return (*base(r),r["question"])
    available={}
    for r in release["returns"]:
        n=r["n"]-r["invalid"]
        available[(*endpoint(r),r["assignment"])]=n
        if n!=1 and n-r["specific"]==1:
            hide(r,"none unclear")
        if n!=1 and r["correct"] is not None and r["specific"]-r["correct"]==1:
            hide(r,"other_target other_message")
    pairs={}
    for r in release["pairs"]:
        p,m,mode=base(r)
        q,edge=r["question"],r["pair"]
        if edge=="prior":
            # All earlier governing endpoints were valid. Check again in load_panel.
            sides=(r["n"],available[p,m,"enum",q,"original"])
        elif edge=="service":
            sides=tuple(available[p,m,v,q,"original"] for v in b.MODES)
        else:
            sides=tuple(available[p,m,mode,q,name] for name in PAIRS[edge])
        assert max(0,sum(sides)-r["n"])<=r["paired"]<=min(sides)
        if any(total-r["paired"]==1 for total in sides):
            omit(r,"changes")
        elif r["changes"] is not None and 1 in (r["changes"],r["paired"]-r["changes"]):
            omit(r,"same_raw")
        pairs[(*endpoint(r),edge)]=r
    for name in ("primary","partial"):
        for r in release[name]:
            if name=="primary":
                items=[pairs[(*base(r),q,r["pair"])] for q in b.QUESTIONS]
            else:
                items=[pairs[(*endpoint(r),e)] for e in (r["pair"],"repeat")]
            assert r["complete"]<=min(x["paired"] for x in items)
            if any(x["paired"]-r["complete"]==1 or x["changes"] is None for x in items):
                omit(r,"groups",keep=("positive",))
    return release


def check_visible(name,r):
    n,k=int(r["n"]),int(r["invalid"])
    assert n>=19 and 0<=k<=n
    def expect(fields):
        if int(r["withheld"])!=1 or any(r[x] not in (None,"") for x in fields):
            raise ValueError("Review the output rule for "+name)
    if name=="work":
        return
    if name=="returns" and n-k==1:
        expect(list(r)[list(r).index("plain"):-1])
    if name=="returns" and n-k!=1:
        if n-k-int(r["specific"])==1:
            expect(["none","unclear"])
        if r["question"]!="governing" and int(r["specific"])-int(r["correct"])==1:
            expect(["other_target","other_message"])
    if name=="pairs":
        if 1 in (k,n-k) or r["changes"] in (None,""):
            expect(list(r)[list(r).index("changes"):-1])
        elif 1 in (int(r["changes"]),n-k-int(r["changes"])):
            expect(list(r)[list(r).index("same_raw"):-1])
    if name in ("primary","partial") and (1 in (k,n-k) or int(r["withheld"])):
        expect(list(r)[list(r).index("groups"):-2])


def main():
    verify()
    rows=g.observations()
    t=defaultdict(list)
    for reader in g.MODELS:
        panel=load_panel(rows,reader)
        for source in FRAMES:
            project(frame(rows,source),source,reader,panel,t)
    assert {k:len(v) for k,v in t.items()}==dict(returns=180,pairs=240,primary=72,partial=72,work=12)
    assert sum(r["n"] for r in t["returns"])==sum(r["n"] for r in t["work"])==11220
    save(P/"phase2"/"binding_original.json",dict(t))
    for key,public in protect_tables(t).items():
        for r in public:
            check_visible(key,r)
        with (Path("results")/("binding_"+key+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=public[0])
            w.writeheader()
            w.writerows(public)
    print("Completed matched controls and citation pairs.")


if __name__=="__main__":
    main()
