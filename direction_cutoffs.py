"""Post hoc tie and recomputation checks for Protocol 06B. No additional inference."""
import csv
from pathlib import Path
import numpy as np

from balance import DISPLAY, INDEX, plans, selected, round7
from direction_analysis import write
from direction_score import ROOT, VIEWS
from direction_menu_analysis import FAMILIES
from freeze import verify
from monitor import decide
from sources import load
from tie_analysis import limits


def unique(file,**fields):
    with Path("results/direction_"+file+".csv").open(encoding="utf8") as f:
        z=[r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in fields.items())]
    assert len(z)==1
    return z[0]


def main():
    verify()
    obs={r["id"]:r for r in load(ROOT/"observations.json") if not r["multiple_directives"]}
    scores={m:load(ROOT/f"menu_{m}.json") for m in FAMILIES}
    keys=sorted(i for i in obs if all(all(z["p"] for z in s[i].values()) for s in scores.values()))
    fail=np.array([not obs[k]["correct"] for k in keys])
    q=(len(keys)+4)//5
    base=plans()
    bounds,repeats=[],[]
    for m in FAMILIES:
        prior=load(ROOT/f"{m}_scores.json")
        for v in VIEWS:
            z=scores[m]
            a=np.asarray([[[z[k][f"{v}_{r}_{o}"]["p"][l] for l in "ABCD"] for k in keys]
                           for r,o in DISPLAY],dtype=np.float64)
            pair=a[[INDEX[0,"ABCD"],INDEX[0,"DCBA"]]].mean(axis=0)
            previous=np.asarray([[prior[k][v]["p"][l] for l in "ABCD"] for k in keys],dtype=np.float64)
            choices=np.array([decide(dict(zip("ABCD",p))) for p in pair])
            earlier=np.array([prior[k][v]["prediction"] for k in keys])
            assert sum(choices=="B")==int(unique("menu_controls",reader=m,view=v,design="reverse_pair")["flags"])
            oldlist=selected(previous[None,:,1],q)[0][0]
            newlist=selected(pair[None,:,1],q)[0][0]
            repeats.append(dict(reader=m,view=v,n=len(keys),slots=q,
                verdict_changes=int(np.count_nonzero(earlier!=choices)),
                flag_changes=int(np.count_nonzero((earlier=="B")!=(choices=="B"))),
                before=int((earlier=="B").sum()),after=int((choices=="B").sum()),
                before_yield=int((oldlist&fail).sum()),after_yield=int((newlist&fail).sum()),
                replaced=int((oldlist&~newlist).sum()),
                mean_b_diff=round7(np.abs(pair[:,1]-previous[:,1]).mean())))
            for design in ("canonical","reverse_pair","all","uniform_one","balanced_four","uniform_four"):
                if design=="all":
                    predictions=a.mean(axis=0)[None,:,1]
                    subsets=np.array([[0]])
                else:
                    predictions=a[:,:,1]
                    subsets=base[design]
                if design.endswith("_four"):
                    row=unique("menu_rank",reader=m,view=v,design=design)
                    total=int(row["total_surfaced"])
                    ties=int(row["boundary_ties"])
                else:
                    means=predictions[subsets].mean(axis=1)
                    mask,t=selected(means,q)
                    total=int(mask[:,fail].sum())
                    ties=int(t.sum())
                    if design!="uniform_one":
                        row=unique("menu_controls",reader=m,view=v,design=design)
                        assert total==int(row["surfaced"]) and ties==int(row["boundary_tie"])
                # limits returns quota minus overlap with target. The target here is the failing class.
                count,low,high=limits(predictions,subsets,fail,q)
                min_hits=len(subsets)*q-high
                max_hits=len(subsets)*q-low
                assert count==ties and 0<=min_hits<=total<=max_hits<=len(subsets)*int(fail.sum())
                bounds.append(dict(reader=m,view=v,design=design,n=len(keys),slots=q,
                    failures=int(fail.sum()),policies=len(subsets),boundary_ties=count,
                    minimum=min_hits,actual=total,maximum=max_hits,minimum_mean=round7(min_hits/len(subsets)),
                    actual_mean=round7(total/len(subsets)),maximum_mean=round7(max_hits/len(subsets))))
            print("Cutoff audit",m,v,flush=True)
    write("menu_ties",bounds)
    write("menu_repeat",repeats)


if __name__=="__main__":
    main()
