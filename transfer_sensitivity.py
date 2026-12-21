"""Post hoc Appendix 02B. All pairwise thresholds and exact empirical resampling.

Private group keys and individual scores stay local. The export is aggregate only.
"""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

from analysis02 import component_interval
from events import words
from factorial import SELECTED,WORK,prompts
from freeze import verify
from outside_panel import save_csv
from sources import load,uid
from supplement import structural

PROJECTS={"mono":29,"excel":135}
GROUPINGS=("original","action","request","either")


def f(x):
    return format(float(x),".8f") if x is not None else None


def original(project,model):
    with Path("results/transfer_primary.csv").open(encoding="utf-8-sig",newline="") as stream:
        rows=[r for r in csv.DictReader(stream) if r["project"]==project and r["reader"]==model]
    assert len(rows)==1
    return rows[0]


def cases(project,model):
    index,raw=structural(project,"transfer")
    group=[c for c in raw if c["kind"]=="tool" and c["tier"]=="clean"]
    saved=load(WORK/f"{project}_{model}_single.json")
    assert set(saved)=={r["id"] for r in group}
    observed=[]
    for r in group:
        pair=saved[r["id"]]
        assert pair["hash"]==uid("fp32",project,model,SELECTED[model],prompts(index,r)["full"])
        cells=[pair["scores"][o] for o in SELECTED[model]]
        if any("exclude" in x for x in cells):
            continue
        lo,hi=[Fraction(x["p"]["B"]) for x in cells]
        assert 0<=lo<=1 and 0<=hi<=1
        observed.append(dict(cluster=r["cluster"],low=lo,high=hi,delta=int(hi>=.5)-int(lo>=.5),
            action=uid(index[r["action"]]["text"]),request=uid(words(index[r["history"][-1]]["text"]))))
    assert len(observed)==PROJECTS[project]
    return observed


def at(rows,t):
    before=[r["low"]>=t for r in rows]
    after=[r["high"]>=t for r in rows]
    return dict(low=sum(before),high=sum(after),
                added=sum(y and not x for x,y in zip(before,after)),
                lost=sum(x and not y for x,y in zip(before,after)),delta=sum(after)-sum(before))


def thresholds(rows,tag):
    # Alarms at equality make each count constant over (previous endpoint, current endpoint].
    endpoints=sorted({r[k] for r in rows for k in ("low","high")}|{Fraction(0),Fraction(1)})
    n=len(rows)
    lengths=Counter()
    # Include the zero point in extrema, but give it zero length.
    values=[at(rows,Fraction(0))["delta"]]
    integral=Fraction()
    for a,b in pairwise(endpoints):
        z=at(rows,b)
        length=b-a
        assert length>0 and z["added"]-z["lost"]==z["delta"]
        assert at(rows,(a+b)/2)==z
        values.append(z["delta"])
        sign=(z["delta"]>0)-(z["delta"]<0)
        lengths[sign]+=length
        integral+=length*z["delta"]/n
    assert sum(lengths.values())==1 and integral==sum(r["high"]-r["low"] for r in rows)/n
    counts=Counter((r["high"]>r["low"])-(r["high"]<r["low"]) for r in rows)
    summary=dict(**tag,n=n,increased=counts[1],unchanged=counts[0],decreased=counts[-1],
        min_delta=min(values),max_delta=max(values),positive_length=f(lengths[1]),
        equal_length=f(lengths[0]),negative_length=f(lengths[-1]),
        low_mean=f(sum(r["low"] for r in rows)/n),high_mean=f(sum(r["high"] for r in rows)/n),
        integrated=f(integral))
    grid=[dict(**tag,cutoff_pct=j,n=n,**at(rows,Fraction(j,100))) for j in range(101)]
    return summary,grid


def partition(rows,mode):
    parent={r["cluster"]:r["cluster"] for r in rows}
    def root(a):
        while parent[a]!=a:
            a=parent[a]
        return a
    for k in ("action","request"):
        if mode not in ("either",k):
            continue
        seen={}
        for r in rows:
            a=root(r["cluster"])
            b=root(seen.setdefault(r[k],a))
            parent[max(a,b)]=min(a,b)
    z=defaultdict(list)
    for r in rows:
        z[root(r["cluster"])].append(r["delta"])
    for name in ("cluster","action","request"):
        if name=="cluster" or mode in (name,"either"):
            assert len(set((r[name],root(r["cluster"])) for r in rows))==len(set(r[name] for r in rows))
    assert sum(map(len,z.values()))==len(rows)
    return list(z.values())


@lru_cache(None)
def bootstrap(cells):
    """Exact finite bootstrap over (cluster size, signed net change)."""
    g=len(cells)
    if g<10:
        return None,None
    n=sum(x for x,y in cells)
    d=sum(y for x,y in cells)
    options=Counter(cells)
    dist={(0,0):1}
    for j in range(g):
        updated=defaultdict(int)
        for (x,y),w in options.items():
            for (u,v),c in dist.items():
                updated[u+x,v+y]+=w*c
        dist=updated
        assert sum(dist.values())==g**(j+1)
    denom=g**g
    assert sum(x*p for (x,y),p in dist.items())==n*denom
    assert sum(y*p for (x,y),p in dist.items())==d*denom
    hist=Counter()
    for (x,y),w in dist.items():
        hist[Fraction(y,x)]+=w
    cumulative=0
    limits=[]
    for point,w in sorted(hist.items()):
        previous=cumulative
        cumulative+=w
        for a in (1,159):
            if previous*160<a*denom<=cumulative*160:
                limits.append(point)
    assert cumulative==denom and len(limits)==2
    return tuple(limits)

def grouped(rows,tag,mode,reported):
    groups=partition(rows,mode)
    g=len(groups)
    n=len(rows)
    total=sum(r["delta"] for r in rows)
    cells=tuple(sorted((len(v),sum(v)) for v in groups))
    low,high=bootstrap(cells)
    delete=[Fraction(total-y,n-x) for x,y in cells if n>x]
    lower=f(sum(min(v) for v in groups)/Fraction(g))
    upper=f(sum(max(v) for v in groups)/Fraction(g))
    equal=sum(Fraction(y,x) for x,y in cells)/g
    assert float(lower)-1e-8<=float(equal)<=float(upper)+1e-8
    mc=(None,None)
    if mode=="original":
        assert g==int(reported["components"])
        mc=component_interval(rows)
        assert mc==tuple(float(reported[k]) for k in ("lower_9875","upper_9875"))
    return dict(**tag,grouping=mode,n=n,components=g,largest=max(map(len,groups)),delta=total,
        mean=f(Fraction(total,n)),equal_weight=f(equal),
        delete_low=f(min(delete,default=None)),delete_high=f(max(delete,default=None)),
        one_low=lower,one_high=upper,exact_low=f(low),exact_high=f(high),
        reported_low=f(mc[0]),reported_high=f(mc[1]))


def main():
    if not __debug__:
        raise SystemExit("Use a Python interpreter with checks enabled.")
    verify()
    cutoffs,steps,dependence=[],[],[]
    for project in PROJECTS:
        for model in SELECTED:
            rows=cases(project,model)
            tag=dict(project=project,reader=model)
            ref=original(project,model)
            info,grid=thresholds(rows,tag)
            assert all(int(ref[k])==grid[50][a] for k,a in (
                ("added","added"),("lost","lost"),("low_flags","low"),("high_flags","high")))
            cutoffs.append(info)
            steps.extend(grid)
            checks={k:grouped(rows,tag,k,ref) for k in GROUPINGS}
            assert all(checks["either"]["components"]<=z["components"]<=
                       checks["original"]["components"] for z in checks.values())
            dependence.extend(checks.values())
            print("Checked transfer sensitivity",project,model,flush=True)
    save_csv("threshold_integral",cutoffs)
    save_csv("threshold_grid",steps)
    save_csv("threshold_grouping",dependence)


if __name__=="__main__":
    main()
