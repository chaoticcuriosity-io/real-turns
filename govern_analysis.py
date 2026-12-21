"""Protocol 10. Paired coverage of provisional evidence nominations, no human labels."""
import csv
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
import sys

import govern as g
from design import ci
from freeze import verify
from monitor import bm25,pick
from sources import load,uid

UNCERTAIN={"unclear","disputed","invalid"}
VIEWS=("latest","scope","bm1","bm2","bm3","union","latest_two","latest_older","full")


def save(name,rows):
    assert rows
    with (Path("results")/("govern_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def read(rows,model,partial=False):
    jobs=g.plan(model,rows)
    file=g.OUT/f"codes_{model}.json"
    cache=load(file) if file.exists() else {}
    expected={r[0] for r in jobs}
    assert cache.keys()<=expected and (partial or expected==cache.keys())
    result={}
    for key,i,task,v,request,mapping in jobs:
        if key not in cache:
            result[i,task,v]=dict(answer="invalid",code="?",tokens=None,generated=None,ns=None)
            continue
        data=cache[key]
        assert set(data)==set("input code tokens generated ns done answer".split())
        assert data["input"]==uid(request) and data["answer"]==g.assess(data,mapping)
        assert data["code"]=="?" or data["code"] in mapping
        result[i,task,v]=data
    for i,t,v in result:
        if v=="original" and "input" in result[i,t,v] and "input" in result[i,t,"repeat"]:
            assert result[i,t,v]["input"]==result[i,t,"repeat"]["input"]
    return result


def describe(group):
    return dict(n=len(group),sessions=len({r.session for r in group}),
        components=len({r.cluster for r in group}),at_least_three=sum(len(r.text)>=3 for r in group))


def triplet(record,task,results,model):
    return [results[model][record.id,task,v]["answer"] for v in g.VARIANTS]


def votes(record,task,results,k):
    assert k in (4,6)
    return [x for m in g.MODELS for x in triplet(record,task,results,m)[:k//2]]


def combine(values):
    if g.INVALID in values:
        return "invalid"
    if len(set(values))>1:
        return "disputed"
    return values[0]


def stability(group,task,results,model):
    triples=[triplet(r,task,results,model) for r in group]
    values=[results[model][r.id,task,v] for r in group for v in g.VARIANTS]
    lengths=[e["tokens"] for e in values if e["tokens"] is not None]
    def compare(index):
        pairs=[(z[0],z[index]) for z in triples if g.INVALID not in (z[0],z[index])]
        return dict(eligible=len(pairs),changed=sum(a!=b for a,b in pairs),
            positive_changed=sum((a in g.POSITIVE)!=(b in g.POSITIVE) for a,b in pairs) if task=="change" else None)
    recode=compare(1)
    repeat=compare(2)
    return dict(task=task,reader=model,**describe(group),requests=len(values),
        missing=sum("input" not in v for v in values),invalid=sum(v["answer"]=="invalid" for v in values),
        median_tokens=median(lengths) if lengths else None,max_tokens=max(lengths,default=None),
        equivalent_seconds=round(sum((v.get("ns") or 0)/1e9 for v in values),2),
        recode_pairs=recode["eligible"],recode_changes=recode["changed"],
        recode_signal_changes=recode["positive_changed"],repeat_pairs=repeat["eligible"],
        repeat_changes=repeat["changed"],repeat_signal_changes=repeat["positive_changed"])


def agreement(group,task,results,k):
    vectors=[votes(r,task,results,k) for r in group]
    verdicts=[combine(v) for v in vectors]
    counts=Counter(verdicts)
    matched=sum(t not in ("invalid","disputed") for t in verdicts)
    possible=sum(len(set(v)-{"invalid"})<=1 for v in vectors)
    concrete=sum(t not in UNCERTAIN and t!="none" for t in verdicts)
    assert possible>=matched and concrete+sum(counts[v] for v in UNCERTAIN|{"none"})==len(group)
    newest=sum(v==f"u{len(r.text)-1}" for v,r in zip(verdicts,group))
    assert task=="governing" or not newest
    return dict(task=task,votes=k,**describe(group),invalid=counts["invalid"],disputed=counts["disputed"],
        agreed_none=counts["none"],agreed_unclear=counts["unclear"],specific=concrete,
        latest=newest if task=="governing" else None,earlier=concrete-newest if task!="change" else None,
        agreement_min=matched,agreement_max=possible)


def screen(group,results,k):
    state=Counter()
    for r in group:
        bundle=votes(r,"change",results,k)
        value=combine(bundle)
        binary=combine(["positive" if t in g.POSITIVE else t for t in bundle])
        state[value]+=1
        state["all_positive"]+=binary=="positive"
        state["all_positive_no_keyword"]+=binary=="positive" and not r.keyword
        state["previous"]+=r.previous_screen
        state["shared"]+=binary=="positive" and r.previous_screen
        state["only_new"]+=binary=="positive" and not r.previous_screen
        state["only_previous"]+=binary!="positive" and r.previous_screen
        state["new_without_keyword"]+=binary=="positive" and not r.previous_screen and not r.keyword
    assert state["previous"]==state["shared"]+state["only_previous"]
    assert state["all_positive"]==state["shared"]+state["only_new"]
    return dict(votes=k,**describe(group),**{s:state[s] for s in (*g.CATEGORIES,"disputed","invalid",
        "all_positive","all_positive_no_keyword","previous","shared","only_new","only_previous","new_without_keyword")})


def views(r):
    a,_=pick(r.text,r.query)
    n=len(r.text)
    scores=bm25(r.text,r.query)
    order=sorted(range(n),key=lambda i:(scores[i],i),reverse=True)
    a["bm2"]=sorted(order[:2])
    a["latest_two"]=[n-2,n-1]
    a["latest_older"]=[next(i for i in order if i!=n-1),n-1]
    assert a["bm1"]==order[:1] and n>=2
    assert len(set(a["bm2"]))==len(set(a["latest_older"]))==2
    return {v:set(a[v]) for v in VIEWS}


def chosen(label):
    return {int(label[1:])} if label.startswith("u") and label!="unclear" else set()


def decisions(group,results,k):
    observations=[]
    for r in group:
        gov=combine(votes(r,"governing",results,k))
        support=combine(votes(r,"support",results,k))
        direct,prior=chosen(gov),chosen(support)
        assert not direct or max(direct)<len(r.text)
        assert not prior or max(prior)<len(r.text)-1
        joint=direct|prior if direct and support not in UNCERTAIN else set()
        observations.append(dict(cluster=r.cluster,session=r.session,turns=len(r.text),governing=direct,
            support=prior,joint=joint,gov=gov,prior=support,views=views(r)))
    return observations


def targets(base):
    return dict(direct=sum(bool(r["governing"]) for r in base),
        governing_latest=sum(r["turns"]-1 in r["governing"] for r in base),
        support=sum(bool(r["support"]) for r in base),
        joint=sum(bool(r["joint"]) for r in base),two_distinct=sum(len(r["joint"])==2 for r in base),
        governing_unknown=sum(r["gov"] in UNCERTAIN for r in base),
        support_unknown=sum(r["prior"] in UNCERTAIN for r in base),
        overlap=sum(bool(r["governing"]&r["support"]) for r in base))


def cover(rows,scope,primary):
    for what in ("governing","support","joint"):
        available=[r for r in rows if r[what]]
        h=len(available)
        counts=dict(**scope,target=what,frame=len(rows),n=h,
            sessions=len({r["session"] for r in available}),components=len({r["cluster"] for r in available}),
            two_distinct=sum(len(r[what])==2 for r in available))
        def hit(r,v):
            return int(r[what]<=r["views"][v])
        def effect(r):
            return hit(r,"latest_older")-hit(r,"bm2")
        coverage=[]
        for v in VIEWS:
            good=sum(hit(r,v) for r in available)
            coverage.append(dict(**counts,view=v,hits=good,misses=h-good,
                messages=sum(len(r["views"][v]) for r in available),
                both_hits=sum(hit(r,v) for r in available if len(r[what])==2)))
        if primary and what=="governing":
            lo,hi=ci(available,effect)
        else:
            lo=hi=None
        diff=[effect(r) for r in available]
        hits=[sum(hit(r,v) for r in available) for v in ("bm2","latest_older")]
        assert hits[1]-hits[0]==sum(diff)
        yield coverage,dict(**counts,primary=int(primary and what=="governing"),
            bm2=hits[0],latest_older=hits[1],added=diff.count(1),lost=diff.count(-1),
            difference=round(sum(diff)/h,7) if h else None,lower95=lo,upper95=hi)

def main(partial=False):
    verify()
    records=g.observations()
    results={m:read(records,m,partial) for m in g.MODELS}
    tables=defaultdict(list)
    for source in g.PARTS:
        frame=[r for r in records if r.source==source]
        user=[r for r in frame if r.kind=="screen"]
        controls={r.user:r for r in user}
        for kind in ("screen","tool","text"):
            allrows=[r for r in frame if r.kind==kind]
            tasks=("change",) if kind=="screen" else ("governing","support")
            for t in tasks:
                for m in g.MODELS:
                    z=stability(allrows,t,results,m)
                    tables["stability"].append(dict(source=source,kind=kind,**z))
            for k in (4,6):
                if kind=="screen":
                    tables["screen"].append(dict(source=source,**screen(user,results,k)))
                    tables["agreement"].append(dict(source=source,kind=kind,pool="all",**agreement(user,"change",results,k)))
                    continue
                immediate=[r for r in allrows if r.immediate]
                pools={"all":immediate,
                    "three":[r for r in immediate if len(r.text)>=3],
                    "nominated":[r for r in allrows if r.nominated],
                    "new_screen":[r for r in immediate if all(v in g.POSITIVE
                        for v in votes(controls[r.user],"change",results,k))]}
                for pool,group in pools.items():
                    tags=dict(source=source,kind=kind,pool=pool)
                    for task in tasks:
                        tables["agreement"].append(dict(**tags,**agreement(group,task,results,k)))
                    references=decisions(group,results,k)
                    scope=dict(**tags,votes=k)
                    tables["sets"].append(dict(**scope,**describe(group),**targets(references)))
                    for scores,delta in cover(references,scope,kind=="tool" and pool=="three" and k==4):
                        tables["retention"]+=scores
                        tables["paired"].append(delta)
    assert sum(r["requests"] for r in tables["stability"])==7566
    from release_cells import release
    tables=release("govern",tables)
    for name,rows in tables.items():
        save(name,rows)
    print("Governing-turn study",len(records),"distinct records",sum(
        r["requests"]-r["missing"] for r in tables["stability"]),"responses, including invalid returns")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--partial"]):
        raise SystemExit("No arguments for the complete study. --partial only for declared incomplete runs.")
    main(bool(sys.argv[1:]))
