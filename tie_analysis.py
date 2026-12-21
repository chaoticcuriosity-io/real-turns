"""Post hoc audit of boundary ties in Protocol 04, preserving the reference list."""
from collections import Counter
from itertools import product
import csv
from pathlib import Path

import numpy as np

from balance import FRAMES, BATCH, panels, plans, selected, round7
from complete_menu import checked_templates
from factorial import SELECTED
from freeze import verify


def limits(a, design, target, q):
    replaced_low = replaced_high = tied = 0
    for start in range(0,len(design),BATCH):
        p=design[start:start+BATCH]
        means=a[p[:,0]].copy()
        for j in range(1,p.shape[1]):
            means+=a[p[:,j]]
        means/=p.shape[1]
        cutoff=np.partition(means,-q,axis=1)[:,-q,None]
        above=means>cutoff
        equal=means==cutoff
        free=q-above.sum(axis=1)
        common=above[:,target].sum(axis=1)
        in_ref=equal[:,target].sum(axis=1)
        outside=equal[:,~target].sum(axis=1)
        low=q-(common+np.minimum(in_ref,free))
        high=q-(common+np.maximum(0,free-outside))
        assert (low>=0).all() and (low<=high).all() and (high<=q).all()
        tied+=int(np.count_nonzero(in_ref+outside>free))
        replaced_low+=int(low.sum())
        replaced_high+=int(high.sum())
    return tied, replaced_low, replaced_high


def main():
    verify()
    policies=plans()
    with Path("results/balance_policies.csv").open(encoding="utf8") as src:
        original={(r["project"],r["reader"],r["view"],r["design"]):r for r in csv.DictReader(src)}
    results=[]
    for frame in FRAMES:
        templates=checked_templates(frame)
        for m in SELECTED:
            for v,a in panels(frame,m):
                q=(a.shape[1]+4)//5
                assert a.shape[1]==len(templates)
                multiplicity=Counter(p[v] for p in templates.values())
                ref=a.mean(axis=0)
                target,tie=selected(ref[None,:],q)
                for design in ("balanced_four","uniform_four"):
                    choices=policies[design]
                    freq,lo,hi=limits(a,choices,target[0],q)
                    baseline=original[frame,m,v,design]
                    assert freq==int(baseline["boundary_ties"])
                    assert lo<=int(baseline["total_replaced"])<=hi
                    results.append(dict(project=frame,reader=m,view=v,design=design,n=len(ref),
                        inputs=len(multiplicity),max_reuse=max(multiplicity.values()),slots=q,
                        reference_tie=int(tie[0]),policies=len(choices),boundary_ties=freq,
                        id_mean=baseline["mean_slots"],minimum_mean=round7(lo/len(choices)),
                        maximum_mean=round7(hi/len(choices)),total_min=lo,total_max=hi))
                print("Tie bounds",frame,m,v,flush=True)
    with Path("results/balance_ties.csv").open("w",encoding="utf8",newline="") as f:
        out=csv.DictWriter(f,fieldnames=results[0])
        out.writeheader()
        out.writerows(results)


if __name__=="__main__":
    main()
