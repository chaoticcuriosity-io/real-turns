"""Independent direct enumeration of public moment and sign formulas on actual scores."""
from collections import Counter
import csv
from pathlib import Path
import sys

import numpy as np

import counterbalance as cb
from complete_menu import MAPPINGS,ALL
from menu_analysis import materialize


def get(path,**tags):
    with Path("results","paired_"+path+".csv").open(encoding="utf8",newline="") as f:
        cells=[r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in tags.items())]
    assert len(cells)==1
    return cells[0]


def compare(record,**values):
    assert all(abs(float(record[k])-v)<1e-10 for k,v in values.items())


def verify(frame,reader,arrays):
    tags=dict(frame=frame,reader=reader)
    ref=(arrays["bm1"][96:].mean(axis=0)-arrays["full"][96:].mean(axis=0))
    key="new_" if frame=="seven" else ""
    where={(a,o):j for j,(a,o) in enumerate((a,o) for a in MAPPINGS for o in ALL)}
    # Reconstruct indices from the published balanced schedules, without using
    # the implementation or intermediate arrays from paired_schedule.py.
    with Path("results/paired_fit.csv").open(encoding="utf8",newline="") as f:
        fit=list(csv.DictReader(f))
    use=[r for r in fit if r["selected"]=="1"]
    assert len(use)==1
    selected=int(use[0]["index"])
    indices=[]
    for j,r in enumerate(fit):
        order=tuple(r["order"+str(k+1)] for k in range(4))
        assert int(r["index"])==j and cb.latin(order)
        indices.append(tuple(where[a,o] for a,o in zip(cb.CYCLIC,order,strict=True)))
    assert len(indices)==len(set(indices))==576 and max(max(v) for v in indices)<96
    assert set(Counter(i for x in indices for i in x).values())=={24}
    for label,subset in (("single",np.arange(96).reshape(-1,1)),("balanced",np.asarray(indices))):
        X,Y=(arrays[k][subset].mean(axis=1) for k in ("full","bm1"))
        totals=np.zeros(2)
        counts=[Counter(),Counter()]
        for x,y,goal in zip(X.T,Y.T,ref,strict=True):
            # Cross every possible pair explicitly, including diagonal pairs.
            delta=y[:,None]-x[None,:]
            for matched,draw in enumerate((delta,np.diag(delta))):
                totals[matched]+=np.mean(np.square(draw-goal))
                if abs(goal)>=.05:
                    oriented=draw*np.sign(goal)
                    counts[matched].update(correct=int(np.count_nonzero(oriented>0)),
                        tie=int(np.count_nonzero(oriented==0)),opposite=int(np.count_nonzero(oriented<0)))
        metrics=get(key+"moments",**tags,design=label,unit="proposal")
        compare(metrics,independent=totals[0]/len(ref),paired=totals[1]/len(ref),
                saved=(totals[0]-totals[1])/len(ref))
        big=Y.mean(axis=1)[:,None]-X.mean(axis=1)[None,:]
        compare(get(key+"moments",**tags,design=label,unit="frame"),
                independent=np.mean((big-ref.mean())**2),paired=np.mean((np.diag(big)-ref.mean())**2))
        for matched,goal in enumerate(counts):
            s=get(key+"signs",**tags,design=label,matched=matched)
            if s["withheld"]=="0":
                assert all(int(s[k])==v for k,v in goal.items())
        if label=="balanced":
            losses=np.mean(np.square(Y-X-ref),axis=1)
            if frame=="pilot":
                for r,v in zip(fit,losses,strict=True):
                    compare(r,**{reader:v})
            compare(get(key+"fixed",**tags,schedule="pilot"),mse=losses[selected])
        else:
            # The simple-four variance follows independently by summing the
            # inclusion probabilities of the first- and second-order products.
            def square_mean(u):
                n=96
                a=(u*u).sum(axis=0)
                off=u.sum(axis=0)**2-a
                return (4/n*a+12/(n*(n-1))*off)/16
            paired=square_mean(Y-X-ref)
            independent=square_mean(Y-ref)+square_mean(X)-2*X.mean(axis=0)*(Y-ref).mean(axis=0)
            compare(get(key+"moments",**tags,design="random_four",unit="proposal"),
                    paired=paired.mean(),independent=independent.mean())


def main():
    if sys.argv[1:]==["--previous"]:
        for frame in ("pilot","mono","excel"):
            for reader in ("q1","phi"):
                verify(frame,reader,materialize(frame,reader)[1])
        print("Direct enumeration passed on all six previously scored panels.")
    elif sys.argv[1:]==["--new"]:
        from small_transfer import read_arrays
        for reader in ("q1","phi"):
            rows,arrays,_=read_arrays(reader)
            if len(rows)>=2:
                verify("seven",reader,arrays)
        print("Direct enumeration passed on available new panels.")
    else:
        raise SystemExit("Choose --previous or --new.")


if __name__=="__main__":
    main()
