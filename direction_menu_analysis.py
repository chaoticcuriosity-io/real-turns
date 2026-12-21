"""Check ranking stability against observed word-count direction. Protocol 06B only."""
from collections import defaultdict
import math

import numpy as np

from balance import BATCH, DISPLAY, INDEX, selected, plans, round7
from direction_analysis import truth, visible, write
from direction_score import ROOT, VIEWS
from freeze import verify
from monitor import decide
from sources import load

FAMILIES = ("q1","phi")


def single_counts(pred,obs,hit,q):
    picked,ties=selected(pred[None,:,1],q)
    mask=picked[0]
    # Exact tie policy matches monitor.decide.
    choices=np.array([decide(dict(zip("ABCD",p))) for p in pred])
    is_failure=obs=="B"
    flag=choices=="B"
    definite=(choices=="A")|flag
    return dict(flags=int(flag.sum()),coverage=int(definite.sum()),unresolved=int((~definite).sum()),
        correct=int((obs==choices).sum()),grounded_correct=int(((obs==choices)&hit).sum()),
        detected=int((is_failure&flag).sum()),false_alarms=int(((~is_failure)&flag).sum()),
        surfaced=int((is_failure & mask).sum()),grounded_surfaced=int((is_failure & mask & hit).sum()),
        boundary_tie=int(ties[0]))


def subset_counts(a,obs,hit,q,subsets):
    failures=obs=="B"
    hist=np.zeros(q+1,dtype=np.int64)
    total=0
    grounded=0
    ties=0
    for start in range(0,len(subsets),BATCH):
        design=subsets[start:start+BATCH]
        z=a[design[:,0]].copy()
        for j in range(1,4):
            z+=a[design[:,j]]
        z/=4
        mask,tie=selected(z,q)
        ties+=int(tie.sum())
        found=mask[:,failures].sum(axis=1)
        total+=int(found.sum())
        grounded+=int(mask[:,failures & hit].sum())
        hist+=np.bincount(found,minlength=q+1)
    n=len(subsets)
    assert hist.sum()==n and int(np.dot(hist,np.arange(q+1)))==total
    require=np.nonzero(hist)[0]
    return dict(policies=n,boundary_ties=ties,total_surfaced=total,mean_surfaced=round7(total/n),
                min_surfaced=int(require.min()),max_surfaced=int(require.max()),
                total_grounded=grounded,mean_grounded=round7(grounded/n)),hist


def run():
    verify()
    pool={r["id"]:r for r in load(ROOT/"observations.json") if not r["multiple_directives"]}
    scores={m:load(ROOT/f"menu_{m}.json") for m in FAMILIES}
    assert all(set(s)==set(pool) for s in scores.values())
    keys=sorted(i for i in pool if all(all(c["p"] for c in s[i].values()) for s in scores.values()))
    obs=np.array([truth(pool[i]) for i in keys])
    n=len(keys)
    q=math.ceil(n*.2)
    policies=plans()
    tables=defaultdict(list)
    for m,z in scores.items():
        print("Chat display analysis",m,n,flush=True)
        for v in VIEWS:
            hit=np.array([visible(pool[i],v) for i in keys])
            cells=[[z[i][f"{v}_{r}_{o}"] for i in keys] for r,o in DISPLAY]
            probs=np.array([[[x["p"][l] for l in "ABCD"] for x in row] for row in cells],dtype=np.float64)
            assert probs.shape==(96,n,4)
            b=probs[:,:,1]
            meta=dict(reader=m,view=v,n=n,excluded=len(pool)-n,slots=q,
                failures=int((obs=="B").sum()),visible_failures=int(((obs=="B")&hit).sum()))
            per=[]
            for j,(r,o) in enumerate(DISPLAY):
                counts=single_counts(probs[j],obs,hit,q)
                tables["menu_cells"].append(dict(**meta,rotation=r,meanings=o,
                    top_ties=sum(x["tie"] for x in cells[j]),**counts))
                per.append(counts)
            fluct=int(((b.min(axis=0)<.5)&(b.max(axis=0)>=.5)).sum())
            summary=dict(**meta,alarm_variable=fluct)
            for k in ("correct","grounded_correct","coverage","flags","detected","false_alarms",
                      "unresolved","surfaced","grounded_surfaced"):
                vals=[r[k] for r in per]
                summary["min_"+k]=min(vals)
                summary["max_"+k]=max(vals)
            tables["menu_ranges"].append(summary)
            for design,p in [("canonical",probs[INDEX[0,"ABCD"]]),
                             ("reverse_pair",probs[[INDEX[0,"ABCD"],INDEX[0,"DCBA"]]].mean(axis=0)),
                             ("all",probs.mean(axis=0))]:
                tables["menu_controls"].append(dict(**meta,design=design,**single_counts(p,obs,hit,q)))
            for design in ("balanced_four","uniform_four"):
                info,hist=subset_counts(b,obs,hit,q,policies[design])
                tables["menu_rank"].append(dict(**meta,design=design,**info))
                for i,t in enumerate(hist):
                    tables["menu_histogram"].append(dict(reader=m,view=v,design=design,surfaced=i,policies=int(t)))
    for name,rows in tables.items():
        write(name,rows)
    print("Extended direction tables",{k:len(v) for k,v in tables.items()})


if __name__=="__main__":
    run()
