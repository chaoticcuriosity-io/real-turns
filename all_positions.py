"""48. Measure all original single-turn views without changing the proposal.

Prepare the same screened private records as 22. The run never executes tools.
Only the aggregate analysis modules write release files.
"""
from dataclasses import replace
import math
import sys

import fidelity as base
import models
import phi  # registers the fourth model's existing pin
from sources import P, load, uid

ROOT=P/"all_positions"
PREVIOUS=("full","bm1","latest","scope")
READERS=base.CHECKPOINTS
DISPLAYS=base.DISPLAYS
COUNTS=dict(pi=539,mono=95,excel=613)
assert DISPLAYS[0]==(0,"ABCD") and DISPLAYS[-1]==(0,"DCBA") and len(DISPLAYS)==17


def prepare():
    original=base.prepare()
    for f,n in COUNTS.items():
        assert sum(len(r.text) for r in original if r.project==f)==n
    rows=[]
    for r in original:
        all_views={"full":tuple(range(len(r.text))),**{i:(i,) for i in range(len(r.text))}}
        assert r.views["full"]==all_views["full"]
        assert all(len(r.views[key])==1 for key in PREVIOUS[1:])
        assert all(isinstance(t,str) and t for t in r.text)
        rows.append(replace(r,views=all_views))
    assert len(rows)==187 and sum(len(z.views) for z in rows)==1434
    return original,rows


def path(m,j):
    assert m in READERS and 0<=j<len(DISPLAYS)
    return ROOT/f"{m}_{j}.json"


def packets(original,rows,m,j):
    jobs,links=base.messages(rows,m,j)
    before,bmap=base.messages(original,m,j)
    old=load(base.path(m,j))
    assert set(old)==set(before)
    assert len(links)==1434 and 187<len(jobs)<=len(links)
    for r in original:
        for v,indices in r.views.items():
            if v=="full" or len(indices)==1:
                k=bmap[r.id,v]
                assert k==links[r.id,"full" if v=="full" else indices[0]]
                assert jobs[k]==before[k]
    fingerprints={k:uid("v1",models.MODELS[m],p,base.MEANINGS,3072) for k,p in jobs.items()}
    for k in set(jobs)&set(old):
        assert old[k]["hash"]==fingerprints[k]
    return jobs,links,old,fingerprints


def condition(original,rows,m,j,engine=None):
    jobs,links,old,fingerprints=packets(original,rows,m,j)
    if engine is not None:
        engine.run([(k,p,base.MEANINGS) for k,p in jobs.items()],path(m,j))
    cache=load(path(m,j))
    assert set(cache)==set(fingerprints)
    for k,z in cache.items():
        assert z["hash"]==fingerprints[k]
        if k in old:
            assert z["tokens"]==old[k]["tokens"] and z["hash"]==old[k]["hash"]
        if z["p"]:
            assert 0<z["tokens"]<=3072 and 0<=z["mass"]<=1.00001
            assert set(z["p"])==set("ABCD") and all(math.isfinite(x) and 0<=x<=1 for x in z["p"].values())
            assert abs(sum(z["p"].values())-1)<.00001
        else:
            assert z["tokens"]>3072 and z["abstain"]=="over_budget"
    return cache,links,old


def plan():
    original,rows=prepare()
    for m in READERS:
        counts=[]
        for j in range(len(DISPLAYS)):
            jobs,links,old,_=packets(original,rows,m,j)
            counts.append((len(jobs),len(set(jobs)&set(old))))
        assert len(set(counts))==1
        print("Original positions verified",m,len(DISPLAYS)*len(links),*map(sum,zip(*counts)),flush=True)


def compute(m):
    original,rows=prepare()
    ROOT.mkdir(exist_ok=True)
    engine=base.reader(m)
    for j in range(len(DISPLAYS)):
        condition(original,rows,m,j,engine)
        print("Every message",m,j+1,"of",len(DISPLAYS),flush=True)


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit("Choose --plan or a pinned reader with assertions on.")
    if sys.argv[1]=="--plan":
        plan()
    elif sys.argv[1] in READERS:
        compute(sys.argv[1])
    else:
        raise SystemExit("Use --plan, q1, phi, q7 or m7.")
