"""55. Release counts only, with unresolved cases and storage-group draws."""
from collections import defaultdict
import csv
import random
from pathlib import Path

from freeze import verify
from list_changes import FRAMES,FIELDS_FLOW,ROOT,selected
from sources import load

STEMS=("flow","sample","comparison","selectors")
VIEWS=("full","latest","previous","bm1","bm3","scope")
DETAIL="shortfall overshoot previous neither closer tied farther substituted".split()
COMPARISON="point equal_groups lower upper worst best supported robust".split()


def score(x):
    if x is not None:
        assert -1<=x<=1
        return format(x,".10f")


def groups(rows):
    return len({r["cluster"] for r in rows})


def reportable(rows):
    return len(rows)>=5 and groups(rows)>=3


def parent_open(rows):
    return reportable(rows) and sum(r["met"] is not None for r in rows)!=1


def reader_plan(obs):
    plan={}
    for frame in FRAMES:
        parent=[r for r in obs if r["frame"]==frame]
        known=[r for r in parent if r["met"] is not None]
        plan[frame]=(known if reportable(parent) and reportable(known) and
                      len(parent)-len(known)!=1 else [])
    return plan


def interval(rows,values):
    assert len(values)==len(rows) and set(values)<={-1,0,1}
    by=defaultdict(list)
    for r,v in zip(rows,values,strict=True):
        by[(r["shard"],r["group"])].append(v)
    assert len(by)==groups(rows)
    cells=[(sum(by[g]),len(by[g])) for g in sorted(by)]
    equal=sum(t/n for t,n in cells)/len(cells)
    if len(cells)<10:
        return equal,None,None
    rng=random.Random(2106)
    boot=[]
    for _ in range(5000):
        chosen=rng.choices(cells,k=len(cells))
        boot.append(sum(t for t,n in chosen)/sum(n for t,n in chosen))
    boot.sort()
    return equal,boot[124],boot[4874]


def change(frame,parent,known):
    unknown=len(parent)-len(known)
    miss=sum(r["met"] is False for r in known)
    tag=dict(frame=frame,n=len(parent))
    values={k:None for k in DETAIL+COMPARISON}
    # Do not reveal conditional details for a singleton miss or its complement.
    disclose=reportable(parent) and reportable(known) and 1 not in (miss,len(known)-miss,unknown)
    if not disclose:
        return dict(**tag,**values,withheld=1)
    n=len(known)
    all_n=len(parent)
    if frame=="bullets":
        values["substituted"]=sum(r["met"] and r["after"]["count"] is not None for r in known)
        diff=[int(not r["met"]) for r in known]
    else:
        cs=[(r["target"],r["prior"],r["after"]["count"]) for r in known]
        values["shortfall"]=sum(c<t for t,p,c in cs)
        values["overshoot"]=sum(c>t for t,p,c in cs)
        assert values["shortfall"]+values["overshoot"]==miss
        if frame=="same":
            assert all(t==p for t,p,c in cs)
            return dict(**tag,**values,withheld=0)
        assert all(t!=p for t,p,c in cs)
        diff=[int(c==t)-int(c==p) for t,p,c in cs]
        values["previous"]=diff.count(-1)
        values["neither"]=diff.count(0)
        gaps=[abs(c-p)-abs(c-t) for t,p,c in cs]
        values["closer"]=sum(g>0 for g in gaps)
        values["tied"]=gaps.count(0)
        values["farther"]=sum(g<0 for g in gaps)
        assert diff.count(1)==n-miss and diff.count(1)<=values["closer"]
        assert values["previous"]<=values["farther"]
    total=sum(diff)
    eq,lo,hi=interval(known,diff)
    worst=(total-(unknown if frame=="changed" else 0))/all_n
    best=(total+unknown)/all_n
    values.update(point=score(total/n),equal_groups=score(eq),lower=score(lo),upper=score(hi),
                  worst=score(worst),best=score(best))
    if frame=="changed":
        values["supported"]=int(lo is not None and n>=10 and lo>0)
        values["robust"]=int(values["supported"] and worst>0)
    return dict(**tag,**values,withheld=0)


def literal(r,v):
    # This grammar defines the sample. Classification tests are self-checks.
    if r["met"] is None:
        return "C"
    for i in reversed(r["views"][v]):
        if i==r["depth"]-1:
            return "A" if r["met"] else "B"
        if i==0 and r["initial_rule"] is not None:
            x=r["initial_rule"]
            if (r["frame"]=="bullets")==(x==0):
                ok=(not r["after"]["bullet"]) if x==0 else x==r["after"]["count"]
                return "A" if ok else "B"
    return "D"


def selectors(frame,rows,v):
    n=len(rows)
    result=dict(frame=frame,view=v,n=n,kept=None,omitted=None,miss_omitted=None,
                A=None,B=None,C=None,D=None,withheld=1)
    if not parent_open(rows):
        return result
    kept=[r["depth"]-1 in r["views"][v] for r in rows]
    omitted=n-sum(kept)
    miss=sum(r["met"] is False for r in rows)
    missed=sum(r["met"] is False and not k for r,k in zip(rows,kept,strict=True))
    if v in ("full","latest"):
        assert omitted==0
    if v=="previous":
        assert omitted==n
    result.update(kept=sum(kept),omitted=omitted)
    subgroup=[r["met"] for r in rows if r["met"] is not None]
    unknown=n-len(subgroup)
    if 1 in (sum(kept),omitted,miss,len(subgroup)-miss,unknown,n-unknown):
        return result
    answers=[literal(r,v) for r in rows]
    if sum(not k and z in "AB" for k,z in zip(kept,answers,strict=True))==1:
        return result
    assert answers.count("C")==unknown
    for r,keep,z in zip(rows,kept,answers,strict=True):
        if keep and r["met"] is not None:
            assert (z=="A")==r["met"] and z in "AB"
    result.update(miss_omitted=missed,**{c:answers.count(c) for c in "ABCD"},withheld=0)
    return result


def tabulate(obs,flow):
    plan=reader_plan(obs)
    tabs=dict(flow=[flow],sample=[],comparison=[],selectors=[])
    for unit in FRAMES:
        rows=[r for r in obs if r["frame"]==unit]
        known=[r for r in rows if r["met"] is not None]
        n=len(rows)
        head=dict(frame=unit,n=n)
        item=dict(groups=None,known_groups=None,met=None,missed=None,unknown=None,earlier_cue=None,
                  tied=None,zero=None,miss_low=None,miss_high=None)
        if parent_open(rows):
            miss=sum(r["met"] is False for r in rows)
            unknown=n-len(known)
            item.update(groups=groups(rows),met=len(known)-miss,missed=miss,unknown=unknown,
                earlier_cue=sum(r["earlier_cue"] for r in rows) if unit!="bullets" else None,
                tied=sum(r["tied"] for r in rows),zero=sum(r["zero"] for r in rows),
                miss_low=score(miss/n),miss_high=score((miss+unknown)/n))
            if len(known)!=1:
                item.update(known_groups=groups(known))
        tabs["sample"].append(dict(**head,**item,reader_eligible=int(bool(plan[unit])),
                                    withheld=int(not parent_open(rows))))
        tabs["comparison"].append(change(unit,rows,known))
        tabs["selectors"].extend(selectors(unit,rows,v) for v in VIEWS)
    return tabs


def guard(tabs):
    assert set(tabs)==set(STEMS)
    flow,=tabs["flow"]
    assert set(flow)==set(FIELDS_FLOW) and int(flow["rows"])==558996 and int(flow["groups"])==560
    assert sum(int(flow[k]) for k in FIELDS_FLOW[4:])==int(flow["candidate"])
    assert tuple(r["frame"] for r in tabs["sample"])==FRAMES
    assert sum(int(r["n"]) for r in tabs["sample"])==int(flow["eligible"])
    assert len(tabs["selectors"])==len(FRAMES)*len(VIEWS)
    assert len(tabs["comparison"])==len(FRAMES)
    for r in tabs["sample"]:
        x,=[z for z in tabs["comparison"] if z["frame"]==r["frame"]]
        views=[z for z in tabs["selectors"] if z["frame"]==r["frame"]]
        assert tuple(v["view"] for v in views)==VIEWS
        n=int(r["n"])
        assert int(x["n"])==n and all(int(z["n"])==n for z in views)
        def blank(row,keys):
            assert all(row[k] in (None,"") for k in keys)
        if int(r["withheld"]):
            blank(r,list(r)[2:-2])
            assert not int(r["reader_eligible"]) and int(x["withheld"])
            for v in views:
                assert int(v["withheld"])
                blank(v,("kept","omitted"))
        else:
            assert n>=5 and int(r["groups"])>=3
            good,bad,unknown=(int(r[k]) for k in ("met","missed","unknown"))
            assert n==good+bad+unknown
            if int(r["reader_eligible"]):
                assert good+bad>=5 and int(r["known_groups"])>=3 and unknown!=1
            if 1 in (good,bad,unknown):
                assert int(x["withheld"]) and all(int(v["withheld"]) for v in views)
            for v in views:
                assert int(v["kept"])+int(v["omitted"])==n
                if 1 in (int(v["kept"]),int(v["omitted"])):
                    assert int(v["withheld"])
        if int(x["withheld"]):
            blank(x,DETAIL+COMPARISON)
        for v in views:
            if int(v["withheld"]):
                blank(v,("miss_omitted","A","B","C","D"))
            else:
                assert sum(int(v[k]) for k in "ABCD")==n
                assert int(v["miss_omitted"])<=min(int(v["omitted"]),int(r["missed"]))


def write(stem,tables):
    for name,rows in tables.items():
        assert rows and all(set(x)==set(rows[0]) for x in rows)
        with Path("results",stem+name+".csv").open("w",encoding="utf8",newline="") as f:
            out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            out.writeheader()
            out.writerows(rows)


def main():
    if not __debug__:
        raise RuntimeError("Enable checks")
    verify()
    tables=tabulate(selected(),load(ROOT/"flow.json"))
    guard(tables)
    write("list_change_",tables)
    print("Verified separate list requirements, slots and bounds.")


if __name__=="__main__":
    main()
