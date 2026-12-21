"""Protocol 07 paired free-vs-enum ablation. Only tabulate locally decoded codes."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import csv

from analysis03 import read_checked_cache
from constraint import CODES, MODES, plan
from design import ci
from factorial import MEANINGS, WORK
from freeze import verify
from larger import INTERFACES, MODELS
from sources import load, uid
from supplement import structural
from transfer import PROJECTS


def checked(model):
    cache=load(WORK/f"constraint_{model}.json")
    cells={}
    for key,k,i,interface,mode,repeat,body in plan(model):
        r=cache[key]
        assert r["input"]==uid(body)
        assert [r[a] for a in ("project","case","interface","mode","repeat")]==[k,i,interface,mode,repeat]
        assert r["answer"] in CODES
        if r["answer"]!="?":
            assert 0<r["tokens"]<4084 and r["done"] and r["syntax"] in ("plain","json")
        cells[k,i,interface,mode,repeat]=r
    assert len(cells)==len(cache)==1312
    for k,i,w,m,t in cells:
        assert cells[k,i,w,m,t]["input"]==cells[k,i,w,m,1-t]["input"]
    return cells


def transitions(a,b):
    pairs=[(x,y) for x,y in zip(a,b) if x!="?" and y!="?"]
    counts=Counter(pairs)
    return dict(n=len(a),paired=len(pairs),invalid=len(a)-len(pairs),
                changes=sum(x!=y for x,y in pairs),first_C=sum(x=="C" for x,y in pairs),
                second_C=sum(y=="C" for x,y in pairs),enter_C=sum(x!="C" and y=="C" for x,y in pairs),
                leave_C=sum(x=="C" and y!="C" for x,y in pairs),first_AB=sum(x in "AB" for x,y in pairs),
                second_AB=sum(y in "AB" for x,y in pairs),
                **{x+y:counts[x,y] for x,y in product(MEANINGS,repeat=2)})


def compare(cases,a,b):
    eligible=[dict(cluster=c["cluster"],delta=int(y=="C")-int(x=="C"))
              for c,x,y in zip(cases,a,b) if x!="?" and y!="?"]
    lo,hi=ci(eligible,lambda r:r["delta"])
    # Worst and best missingness bounds preserve observed members of incomplete pairs.
    lower=(b.count("C")-a.count("C")-a.count("?"))/len(a)
    upper=(b.count("C")+b.count("?")-a.count("C"))/len(a)
    return dict(**transitions(a,b),components=len({r["cluster"] for r in eligible}),
        delta=round(sum(r["delta"] for r in eligible)/len(eligible),7) if eligible else None,
        lower_95=lo,upper_95=hi,bound_low=round(lower,7),bound_high=round(upper,7))


def main():
    verify()
    out=defaultdict(list)
    for model in MODELS:
        old=read_checked_cache(model)
        scores=checked(model)
        for k in PROJECTS:
            _,g=structural(k,"transfer")
            cases=[c for c in g if c["kind"]=="tool"]
            for interface in INTERFACES:
                tags=dict(project=k,reader=model,interface=interface)
                responses={}
                for mode,repeat in product(MODES,(0,1)):
                    group=[scores[k,c["id"],interface,mode,repeat] for c in cases]
                    vals=responses[mode,repeat]=[r["answer"] for r in group]
                    out["returns"].append(dict(**tags,mode=mode,repeat=repeat,n=len(vals),
                        **{x:vals.count(x) for x in MEANINGS},invalid=vals.count("?"),
                        incomplete=sum(not r["done"] for r in group),
                        length_invalid=sum(not r["tokens"] or r["tokens"]>=4084 for r in group),
                        plain=sum(r["syntax"]=="plain" for r in group),
                        json=sum(r["syntax"]=="json" for r in group),
                        unparsed=sum(r["syntax"]=="invalid" for r in group)))
                for mode in MODES:
                    out["repeat"].append(dict(**tags,comparison=mode+"_repeat",
                        **transitions(responses[mode,0],responses[mode,1])))
                prior=[old[k,c["id"],interface,"ABCD"]["answer"] for c in cases]
                out["repeat"].append(dict(**tags,comparison="old_to_new_enum",
                    **transitions(prior,responses["enum",0])))
                out["paired"].append(dict(**tags,**compare(cases,responses["enum",0],responses["free",0])))
    for name,rows in out.items():
        with Path("results",f"constraint_{name}.csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Constraint results",{k:len(v) for k,v in out.items()})


if __name__=="__main__":
    main()
