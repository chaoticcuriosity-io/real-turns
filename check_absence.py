"""Independent checks for 41B by scalar score readout and expanded resamples."""
from collections import defaultdict
import csv
from itertools import product
from math import fsum
from pathlib import Path

import numpy as np

import counterbalance
from freeze import verify
import matched_chat as source


def row(name,**filters):
    with Path("results/absence_"+name+".csv").open(encoding="utf8",newline="") as f:
        matches=[r for r in csv.DictReader(f) if all(r[k]==v for k,v in filters.items())]
    [record]=matches
    return record


def compare(r,**kw):
    assert all(abs(float(r[k])-v)<1e-10 for k,v in kw.items())


def inputs(reader,records):
    # Reconstruct the set of displays by their actual assignment and ordering.
    pilot=set(zip(counterbalance.CYCLIC,list(counterbalance.orders())[154],strict=True))
    sums=defaultdict(lambda:defaultdict(list))
    for j,(letters,order) in enumerate(source.DISPLAYS):
        if letters not in counterbalance.CYCLIC:
            key="reference"
        elif (letters,order) in pilot:
            key="pilot"
        else:
            continue
        full,_,_=source.recover(reader,j,records)
        for i,pair in enumerate(full):
            for v in range(2):
                d=pair[v]
                sums[key][i,v].append([*[d["p"][c] for c in letters],d["tokens"]])
    def aggregate(values):
        return [fsum(z)/len(values) for z in zip(*values,strict=True)]
    series={}
    for k,items in sums.items():
        assert all(len(a)==(4 if k=="pilot" else 480) for a in items.values())
        series[k]=[(aggregate(items[i,0]),aggregate(items[i,1])) for i in range(len(records))]
    return series


def choice(a):
    if a[1]>=.5:
        return 1
    if a[0]>=.5:
        return 0
    return 3 if a[3]>=.5 else 2


def refit(samples,training):
    result=[]
    for sample in samples:
        # Reconstruct records explicitly instead of order statistics of weights.
        values=sorted(training[i] for i in sample)
        result.append(values[-1-len(values)//10])
    return result


def experiment(panel,series,records,fold,boot):
    # The independently generated threshold can differ in the last floating
    # point digits. No comparison below uses a tolerance to change a verdict.
    thresholds={}
    draws={}
    for k,col in (("score",3),("length",4)):
        train={i:series[i][0][col] for i in fold["fit"]}
        thresholds[k]=sorted(train.values(),reverse=True)[7]
        draws[k]=refit(boot["fit"],train)
        c=thresholds[k]
        compare(row("fit",**panel,gate=k),above=sum(t>c for t in train.values()),equal=sum(t==c for t in train.values()))
    for name in ("direction","other","structure"):
        idx=fold[name]
        head=dict(**panel,frame=name)
        for k,col in (("score",3),("length",4)):
            s=row("ranks",**head,signal=k)
            def rank(j,i):
                a,b=series[j][1][col],series[i][0][col]
                return 1 if a>b else 0 if a<b else .5
            compare(s,paired=fsum(rank(i,i) for i in idx)/len(idx),
                    auc=fsum(rank(j,i) for j,i in product(idx,idx))/len(idx)**2)
        true={i:int(not records[i]["met"]) for i in idx}
        def passes(i,gate,c):
            a,b=series[i]
            col=3 if gate=="score" else 4
            return choice(a)==true[i] and (gate is None or a[col]<=c) and (
                choice(b)==3 or (gate is not None and b[col]>c))
        for gate in (None,"score","length"):
            count=sum(passes(i,gate,thresholds.get(gate)) for i in idx)
            compare(row("gates",**head,rule=gate or "original"),strict=count)
        if name=="direction":
            continue
        distributions={"original":[],"length":[]}
        for j,sample in enumerate(boot[name]):
            won=sum(passes(i,"score",draws["score"][j]) for i in sample)
            for label,gate in (("original",None),("length","length")):
                total=sum(passes(i,gate,draws["length"][j]) for i in sample)
                distributions[label].append((won-total)/len(sample))
        for label,dist in distributions.items():
            dist.sort()
            compare(row("paired",**head,comparison=label),lower=dist[149],upper=dist[11849])


def main():
    if not __debug__:
        raise RuntimeError("Enable checks")
    verify()
    records=source.confirm()
    coords={x["id"]:(x["shard"],x["group"]) for part in source.earlier().values() for x in part}
    by_frame=defaultdict(lambda:defaultdict(list))
    for i,x in enumerate(records):
        by_frame[x["frame"]][coords[x["id"]]].append(i)
    by_frame["fit"]={k:v for k,v in by_frame["direction"].items()
                     if k not in by_frame["other"] and k not in by_frame["structure"]}
    fold={k:sorted(i for group in groups.values() for i in group) for k,groups in by_frame.items()}
    assert len(fold["fit"])==72
    rng=np.random.default_rng(2106)
    boot={}
    for name in ("fit","other","structure"):
        groups=[v for k,v in sorted(by_frame[name].items())]
        g=len(groups)
        boot[name]=[[i for j in selected for i in groups[j]] for selected in rng.integers(g,size=(12000,g))]
    for reader in source.READERS:
        for budget,series in inputs(reader,records).items():
            experiment(dict(reader=reader,budget=budget),series,records,fold,boot)
    print("Verified absence ranks, refits and endpoint differences with expanded clusters.")


if __name__=="__main__":
    main()
