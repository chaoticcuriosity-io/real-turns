"""Protocol 35. Paired evidence, two counting conventions and abstention."""
from collections import Counter,defaultdict
import csv
from math import ceil,isclose
from pathlib import Path

from design import ci
from direction_analysis import size
from freeze import verify
from sources import load,save,uid
from structure import (CHECKPOINTS,digest,direction,FILE,MENUS,ROOT,SUBJECTS,UNITS,visibility)

SELECTORS=(*SUBJECTS,"bm1")
METHODS=("direct","read_first","one","definition")
WH="withhold"
OUTCOMES=("meet","fail")


def measure():
    rows=load(ROOT/"observations.json")
    flow=Counter(load(ROOT/"flow.json"))
    plan=load(FILE)
    assert digest(plan)==direction.PLAN
    old=[r for rows0 in visibility.existing()+[load(visibility.ROOT/"observations.json")] for r in rows0]
    for k in ("task","fingerprint","id"):
        assert len({r[k] for r in rows})==len(rows)
    assert not set(r["fingerprint"] for r in rows).intersection(r["fingerprint"] for r in old)
    for r in rows:
        assert r["group"] in plan[r["shard"]]["selected"]
        assert uid("group",r["shard"],r["group"])==r["cluster"]
        assert r["n"] in range(1,6) and r["unit"] in UNITS
        assert r["n"] not in r["before"][r["unit"]]
        assert not r["tied"] or r["hit"]
        assert not r["zero"] or r["tied"]
        x,y=["meet" if z==r["n"] else "fail" for z in r["after"][r["unit"]]]
        r.update(first=x,second=y,agreed=x if x==y else "uncertain")
    losses="missing irregular excluded tiny prior_cue overlap duplicate near prior_not_outside eligible".split()
    assert flow["candidate"]==sum(flow[k] for k in losses)
    assert (flow["rows"],flow["groups"],flow["eligible"])==(558996,560,len(rows))
    return rows,{k:flow[k] for k in ["rows","groups","multiple","candidate"]+losses}


def average(records):
    alphabet=list(records[0]["p"])
    assert alphabet in [list("ABCD"),list("ABCDEF")]
    assert all(list(z["p"])==alphabet and isclose(sum(z["p"].values()),1,abs_tol=1e-5) for z in records)
    p={k:sum(z["p"][k] for z in records)/len(records) for k in alphabet}
    chosen=max(p,key=p.get)
    certain=p[chosen]>=.5 and sum(z==p[chosen] for z in p.values())==1
    return (chosen if certain else "?"),p


def read(r,section,visible):
    direct,p=average(section["direct"])
    a,_=average(section["unit"])
    b,_=average(section["number"])
    unit={"A":"sentence","B":"paragraph"}.get(a)
    number="ABCDE".index(b)+1 if b in "ABCDE" else None
    def compare(u,h):
        if u is None or h is None:
            return WH
        return "meet" if r["after"][u][0]==h else "fail"
    # The short grammar contains only one literal unit. The earlier user
    # turn has neither keyword, by the eligibility rule.
    literal=r["unit"] if visible else None
    return dict(direct={"A":"meet","B":"fail"}.get(direct,WH),prob=p["B"],visible=visible,
        read_first=compare(unit,number),one=compare(literal,1),definition=compare(literal,r["n"]),
        unit=unit==r["unit"],number=number==r["n"],both=unit==r["unit"] and number==r["n"])


def reader_data(rows,model):
    cache=load(ROOT/("structure_"+model+"_cache.json"))
    links=load(ROOT/(model+"_links.json"))
    assert set(links)=={r["id"] for r in rows}
    present=set()
    quality=defaultdict(list)
    accepted=[]
    for r in rows:
        record=links[r["id"]]
        assert set(record)==set(SUBJECTS)
        scores={}
        valid=True
        for view,tasks in record.items():
            assert set(tasks)==set(MENUS)
            section={}
            for task,keys in tasks.items():
                assert len(keys)==(4 if task=="direct" else 2) and len(keys)==len(set(keys))
                present.update(keys)
                section[task]=[cache[k] for k in keys]
                quality[view,task].extend(section[task])
                valid=valid and all(z["p"] for z in section[task])
            if valid:
                scores[view]=read(r,section,view!="earlier")
        if valid:
            scores["bm1"]=scores["latest" if r["hit"] else "earlier"]
            assert scores["full"]["definition"]==r["first"]
            accepted.append(dict(**r,answers=scores))
    assert present==set(cache)
    data=[]
    for (view,task),records in quality.items():
        active=[z for z in records if z["p"]]
        assert all(0<z["tokens"]<=3072 for z in active)
        data.append(dict(reader=model,view=view,task=task,n=len(rows),complete=len(accepted),
            unique_total=len(cache),requests=len(records),over_limit=len(records)-len(active),
            ties=sum(z["abstain"]=="tie" for z in active),tokens=sum(z["tokens"] for z in active),
            longest=max((z["tokens"] for z in records),default=None)))
    return accepted,data


def observed(rows):
    return dict(**size(rows),one=sum(r["n"]==1 for r in rows),
        meet=sum(r["agreed"]=="meet" for r in rows),fail=sum(r["agreed"]=="fail" for r in rows),
        uncertain=sum(r["agreed"]=="uncertain" for r in rows),first_meet=sum(r["first"]=="meet" for r in rows),
        second_meet=sum(r["second"]=="meet" for r in rows),bm1_hit=sum(r["hit"] for r in rows),
        zero=sum(r["zero"] for r in rows),other_tie=sum(r["tied"] and not r["zero"] for r in rows))


def decision(r,method,actual):
    z=r["answers"]
    correct=z["full"][method]==actual
    safe=z["earlier"][method]==WH
    return correct,safe,correct and safe


def effect(r,actual):
    return int(decision(r,"read_first",actual)[2])-int(decision(r,"direct",actual)[2])


def paired(rows,rule,overall=False):
    counts=Counter()
    values=[]
    for r in rows:
        actual=r[rule]
        assert actual in OUTCOMES
        for method in METHODS:
            a,b,c=decision(r,method,actual)
            counts[method+"_correct"]+=a
            counts[method+"_withhold"]+=b
            counts[method]+=c
        values.append(effect(r,actual))
    assert sum(values)==counts["read_first"]-counts["direct"]
    lo,hi=ci(rows,lambda r:effect(r,r[rule])) if overall else (None,None)
    return dict(**size(rows),**{m+s:counts[m+s] for m in METHODS for s in ("_correct","_withhold","")},
        gain=values.count(1),loss=values.count(-1),net=sum(values),
        difference=round(sum(values)/len(rows),7) if rows else None,low=lo,high=hi)


def bounds(rows):
    values=[[effect(r,v) for v in set([r["first"],r["second"]])] for r in rows]
    lo=sum(map(min,values))
    hi=sum(map(max,values))
    for k in ("first","second"):
        assert lo<=sum(effect(r,r[k]) for r in rows)<=hi
    return dict(**size(rows),low=lo,high=hi)


def outcomes(rows,view,method):
    counts=Counter()
    for r in rows:
        v=r["answers"][view]
        pred=v[method]
        actual=r["agreed"]
        correct=pred==actual
        old=r["answers"]["full"][method]==actual
        counts[actual]+=1
        counts["correct"]+=correct
        counts["withheld"]+=pred==WH
        counts["detected"]+=actual==pred=="fail"
        counts["missed"]+=actual=="fail" and pred!="fail"
        counts["accepted_fail"]+=actual=="fail" and pred=="meet"
        counts["false_alarm"]+=actual=="meet" and pred=="fail"
        counts["unsupported"]+=not v["visible"] and pred!=WH
        counts["grounded"]+=correct and v["visible"]
        counts["gained"]+=correct and not old
        counts["lost"]+=old and not correct
        counts["visible"]+=v["visible"]
        counts["added_grounded"]+=correct and v["visible"] and not old
        counts["lost_grounded"]+=old and not (correct and v["visible"])
        for k in ("unit","number","both"):
            counts[k]+=v["visible"] and v[k]
    assert counts["fail"]==counts["detected"]+counts["missed"]
    assert len(rows)==sum(counts[k] for k in ("correct","withheld","accepted_fail","false_alarm"))
    assert counts["gained"]-counts["lost"]+counts["grounded"]==counts["added_grounded"]-counts["lost_grounded"]+counts["correct"]
    cols=("meet fail visible correct grounded detected missed accepted_fail false_alarm withheld unsupported "
          "gained lost added_grounded lost_grounded").split()
    result={k:counts[k] for k in cols}
    if 1 in (counts["meet"],counts["fail"]):
        for k in cols[3:]:
            result[k]=None
    return dict(**size(rows),**result,**{k:counts[k] if method=="read_first" and counts["visible"]>=2 else None
                                  for k in ("unit","number","both")})


def ranking(rows,view):
    n=len(rows)
    budget=ceil(n/5)
    failures=sum(r["agreed"]=="fail" for r in rows)
    scores=[r["answers"][view]["prob"] for r in rows]
    expected=0
    tied=0
    if rows:
        cutoff=sorted(scores,reverse=True)[budget-1]
        above=sum(s>cutoff for s in scores)
        tied=scores.count(cutoff)
        weights=[1 if s>cutoff else (budget-above)/tied if s==cutoff else 0 for s in scores]
        assert isclose(sum(weights),budget)
        expected=sum(w for r,w in zip(rows,weights) if r["agreed"]=="fail")
    return dict(**size(rows),fail=failures,budget=budget,tied=tied,uniform=round(failures*budget/n,6) if n else None,
                expected=round(expected,6) if budget>=2 and 1 not in (failures,n-failures) else None)


def analyze(rows,model,data):
    complete,quality=reader_data(rows,model)
    data["quality"].extend(quality)
    d=[r for r in complete if r["agreed"]!="uncertain"]
    classes={v:[r for r in d if r["agreed"]==v] for v in OUTCOMES}
    tags=dict(reader=model)
    parts={"all":paired(d,"agreed",True),**{v:paired(z,"agreed") for v,z in classes.items()},
           **{k:paired(complete,k) for k in ("first","second")}}
    totals=parts["all"]
    for col in ("n","direct","read_first","gain","loss","net"):
        assert totals[col]==sum(parts[v][col] for v in OUTCOMES)
    sufficient=min(parts[v]["n"] for v in OUTCOMES)>=10 and totals["groups"]>=10
    passed=totals["net"]>0 and min(parts[v]["net"] for v in OUTCOMES)>=0
    qualification="insufficient" if not sufficient else "pass" if passed else "fail"
    data["bounds"].append(dict(**tags,**bounds(complete),determinate=len(d),test=qualification))
    for name,result in parts.items():
        data["paired"].append(dict(**tags,subset=name,**result))
    for view in SELECTORS:
        for method in METHODS:
            data["outcomes"].append(dict(**tags,view=view,method=method,**outcomes(d,view,method)))
        if view!="earlier":
            data["ranking"].append(dict(**tags,view=view,**ranking(d,view)))


def release(data):
    save(ROOT/"original.json",dict(data))
    def suppress(row,start):
        for k in list(row)[list(row).index(start):]:
            row[k]=None
    if any(r["n"]==1 for r in data["sample"]):
        for r in data["sample"]:
            if r["unit"]!="all" or r["n"]==1:
                suppress(r,"one")
    for model in CHECKPOINTS:
        z={r["subset"]:r for r in data["paired"] if r["reader"]==model}
        if 1 in (z["meet"]["n"],z["fail"]["n"]):
            for k in OUTCOMES:
                suppress(z[k],"direct_correct")
        if z["first"]["n"]-z["all"]["n"]==1:
            for k in ("first","second"):
                suppress(z[k],"direct_correct")
            for r in data["bounds"]:
                if r["reader"]==model:
                    r["low"]=r["high"]=None
    for name,start in (("quality","unique_total"),("bounds","low"),("paired","direct_correct"),
                       ("outcomes","meet"),("ranking","fail")):
        for r in data[name]:
            if r["n"]==1:
                suppress(r,start)


def main():
    verify()
    rows,flow=measure()
    data=defaultdict(list)
    data["flow"].append(flow)
    for unit in ("all",*UNITS):
        data["sample"].append(dict(unit=unit,**observed([r for r in rows if unit in ("all",r["unit"])])))
    for model in CHECKPOINTS:
        analyze(rows,model,data)
    release(data)
    for name,records in data.items():
        if not records:
            continue
        with Path("results","structure_"+name+".csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=records[0],lineterminator="\n")
            w.writeheader()
            w.writerows(records)
    print("Verified structural corrections, paired gains and losses, comparator bounds and ranking ties.")


if __name__=="__main__":
    main()
