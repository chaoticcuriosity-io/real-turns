"""Shared, local acquisition and descriptive intervals for 75 and 76.

Job keys distinguish repeats. The request for each repeat is identical.
All generated strings outside the choice set are discarded by the worker.
"""
from collections import defaultdict
from dataclasses import dataclass
import csv
from pathlib import Path
import random

import binding
import govern as g
import position_codes
from sources import uid
import larger
import word_service as service

PLACEMENTS=("hidden","after","before")
REPEATS=(1,2)


@dataclass
class Job:
    key:str
    blob:dict
    cell:tuple
    mapping:dict


def check_grid(jobs,expected):
    repeated={}
    signals=defaultdict(set)
    assert len(jobs)==len({j.key for j in jobs})==len({j.cell for j in jobs})==expected
    for j in jobs:
        case,view,form,pos,copy=j.cell
        assert pos in PLACEMENTS and copy in REPEATS
        req=j.blob["request"]
        assert set(j.blob)=={"request","choices"} and set(j.mapping)==set(j.blob["choices"])
        assert req["format"]==dict(type="string",enum=j.blob["choices"])
        assert req["options"]==dict(temperature=0,seed=2106,num_ctx=4096,num_predict=12)
        assert (req["model"],req["digest"]) in larger.MODELS.values()
        assert len(req["messages"])==1 and req["messages"][0]["role"]=="user"
        h=uid(j.blob)
        b=repeated.setdefault(j.cell[:-1],(h,j.mapping))
        assert b==(h,j.mapping)
        signals[case].add(h)
    assert len(repeated)*2==len(jobs)
    assert sum(map(len,signals.values()))==len(repeated)


def run(name,target,jobs,m):
    target.parent.mkdir(exist_ok=True)
    service.run(name,target,jobs,m,worker=position_codes.WORKER,
                make=position_codes.new_record,check=binding.verify_one)


def work(model,cache,expected):
    assert len(cache)==expected
    rows=list(cache.values())
    counts=[r["tokens"] for r in rows if r["tokens"] is not None]
    assert counts and all(type(x)==int and x>=0 for x in counts)
    return dict(reader=model,calls=expected,invalid=sum(r["answer"]==g.INVALID for r in rows),
                prompts_counted=len(counts),prompt_tokens=sum(counts),longest=max(counts),
                output_tokens=sum(r["generated"] or 0 for r in rows),
                outputs_counted=sum(r["generated"] is not None for r in rows),
                duration_ms=sum(r["ns"] or 0 for r in rows)//10**6,
                durations_counted=sum(r["ns"] is not None for r in rows))


def band(count,n):
    assert 0<=count<=n and n>=9
    low=5*(count//5)
    end=low+4
    if end>n:
        low-=5
    if end+5>n:
        end=n
    assert low<=count<=end and 4<=end-low<=8
    return low,end


def protect(values,n):
    summary={}
    for name,x in values.items():
        low,high=band(x,n)
        summary[name+"_lo"]=low
        summary[name+"_hi"]=high
    return summary


def points(x,n):
    return f"{100*x/n:.6f}"


def intervals(pairs,ranks):
    """Percentile ranks count from one. Each group retains all its proposals."""
    assert ranks in ((32,4969),(63,4938))
    n=len(pairs)
    active=sum(d!=0 for _,d in pairs)
    groups=defaultdict(list)
    for k,d in pairs:
        assert d in (-1,0,1)
        groups[k].append(d)
    s=sorted(groups)
    block=[(sum(groups[k]),len(groups[k])) for k in s]
    assert n==sum(x for _,x in block)
    raw=sum(x for x,_ in block)
    assert raw==sum(d for _,d in pairs)
    hidden=active in (1,n-1)
    fields=dict(boot_lo="",boot_hi="",drop_lo="",drop_hi="")
    if hidden or len(s)<10:
        return fields
    omitted=[(raw-a)/(n-b) for a,b in block]
    rng=random.Random(2106)
    draws=[]
    for _ in range(5000):
        num=den=0
        for j in range(len(s)):
            a,b=rng.choice(block)
            num+=a
            den+=b
        draws.append(num/den)
    draws.sort()
    for label,v in zip(fields,(draws[ranks[0]-1],draws[ranks[1]-1],min(omitted),max(omitted)),strict=True):
        fields[label]=points(v,1)
    assert min(omitted)<=raw/n<=max(omitted)
    return fields


def export(out):
    folder=Path("results")
    folder.mkdir(exist_ok=True)
    for name,seq in out.items():
        assert seq and name.startswith(("proposal_","cue_"))
        assert all(tuple(r)==tuple(seq[0]) for r in seq)
        p=folder/(name+".csv")
        with p.open("w",encoding="utf8",newline="") as f:
            writer=csv.DictWriter(f,list(seq[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(seq)
        with p.open(encoding="utf8",newline="") as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in seq]
    print("Verified",len(out),"released tables and",sum(map(len,out.values())),"aggregate rows.")
