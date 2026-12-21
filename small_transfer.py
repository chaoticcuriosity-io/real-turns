"""Protocol 40B. Compare evidence using one pilot schedule and all disjoint displays."""
from collections import defaultdict
import csv
import itertools
from pathlib import Path
import sys
import numpy as np

from complete_menu import ALL,MAPPINGS,VIEWS,MEANINGS,mapped,relabel
from completed import verify_weights
from factorial import reader
from freeze import verify
from models import MODELS
from paired_schedule import ORDER,READERS,summarize_frame,save
from small_sources import OUT,checked
from sources import uid,load

FITTED=154
assert ORDER[FITTED]==("BACD","CDAB","ABDC","DCBA")
SEQUENCE=list(itertools.product(MAPPINGS,ALL))
assert len(set(SEQUENCE))==576


def verify_fit():
    with Path("results/paired_fit.csv").open(encoding="utf8",newline="") as f:
        fit=list(csv.DictReader(f))
    assert [int(x["index"]) for x in fit if x["selected"]=="1"]==[FITTED]
    assert len(fit)==len(ORDER)
    assert min(range(576),key=lambda j:float(fit[j]["average"]))==FITTED
    assert tuple(fit[FITTED]["order"+str(j+1)] for j in range(4))==ORDER[FITTED]


def path(model,j):
    return OUT/(model+"_"+str(j)+".json")


def condition(model,j,records,engine=None):
    assignment,order=SEQUENCE[j]
    jobs,keys={},{}
    for r,templates in records:
        for v in VIEWS:
            base=templates[v]
            prompt=relabel(base,order,assignment)
            assert prompt.rsplit("\n",2)[1:]==base.rsplit("\n",2)[1:]
            label=uid("seven",model,prompt)
            if label in jobs:
                assert jobs[label]==prompt
            keys[r["id"],v]=label
            jobs[label]=prompt
    f=path(model,j)
    if engine is not None:
        engine.run([(k,p,MEANINGS) for k,p in jobs.items()],f)
    data=load(f)
    assert set(data)==set(jobs)
    for key,p in jobs.items():
        assert data[key]["hash"]==uid("v1",MODELS[model],p,MEANINGS,3072)
    return {key:mapped(data[z],assignment) for key,z in keys.items()},len(jobs)


def compute(model):
    verify_fit()
    records=checked()
    if len(records)<2:
        print("Fewer than two distinct eligible proposals. No score table.")
        return
    verify_weights(model)
    engine=reader(model)
    for j in range(len(SEQUENCE)):
        condition(model,j,records,engine)
        if j%24==23:
            print("Matched displays",model,j+1,"of",len(SEQUENCE),flush=True)


def read_arrays(model):
    verify_fit()
    records=checked()
    rows=[r for r,p in records]
    if len(rows)<2:
        return [],{},[]
    arrays={v:np.full((576,len(rows)),np.nan) for v in VIEWS}
    cost=[]
    tokens=[]
    calls=ties=0
    minima=[]
    for j,(assignment,order) in enumerate(SEQUENCE):
        data,unique=condition(model,j,records)
        calls+=unique
        for i,r in enumerate(rows):
            for v in VIEWS:
                s=data[r["id"],v]
                tokens.append(s["tokens"])
                if s["p"]:
                    ties+=int(s["tie"])
                    minima.append(s["mass"])
                    arrays[v][j,i]=s["p"]["B"]
    both=np.logical_and.reduce([np.isfinite(z).all(axis=0) for z in arrays.values()])
    n=int(both.sum())
    suppressed=n<2 or len(rows)-n==1
    cost.append(dict(reader=model,frame=len(rows),n=n,incomplete=len(rows)-n,
          presentations=len(tokens),prompts=calls,invalid=len(tokens)-len(minima),
          shortest=min(tokens),longest=max(tokens),
          min_mass=None if suppressed else format(min(minima),".9f"),
          ties=None if suppressed else ties,withheld=int(suppressed)))
    return [r for r,ok in zip(rows,both) if ok],{v:X[:,both] for v,X in arrays.items()},cost


def analyze():
    t=defaultdict(list)
    for model in READERS:
        rows,arrays,work=read_arrays(model)
        t["cost"]+=work
        if len(rows)>=2:
            summarize_frame(t,"seven",model,rows,arrays,FITTED)
    for key,items in t.items():
        if items:
            save("new_"+key,items)
    print("Matched-design summaries complete.")


if __name__=="__main__":
    verify()
    if len(sys.argv)==2 and sys.argv[1] in READERS:
        compute(sys.argv[1])
    elif sys.argv[1:]==["--analyze"]:
        analyze()
    else:
        raise SystemExit("Choose q1, phi or --analyze.")
