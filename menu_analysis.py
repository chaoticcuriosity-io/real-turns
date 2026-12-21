"""Protocol 06A. Disjoint reference and complete display family, using only real cases."""
from collections import defaultdict
from itertools import product
import csv
import math
from pathlib import Path
import statistics
import sys

import numpy as np

from balance import plans, selected, describe, round7
from complete_menu import ALL, MAPPINGS, PANELS, CYCLIC, OTHER, WORK, MEANINGS, VIEWS, checked_templates, one_condition
from freeze import verify
from sources import load, save, uid

OUT = Path("results")


def rotated_scores(frame, model, base):
    stem = f"pilot_{model}" if frame=="pilot" else f"balance_{frame}_{model}"
    scores = load(WORK / f"{stem}.json")
    assert set(scores)==set(base)
    from complete_menu import relabel
    for r, a in enumerate(CYCLIC):
        for order in ALL:
            original = load(WORK / f"{stem}_{r}_{order}.json")
            chosen = {}
            for i, views in base.items():
                for v in VIEWS:
                    q = relabel(views[v],order,a)
                    raw = original[uid(stem,q)]
                    rec = scores[i][f"{v}_{r}_{order}"]
                    assert len(rec["p"])==len(raw["p"])
                    if raw["p"]:
                        assert all(rec["p"][m]==raw["p"][a[j]] for j,m in enumerate(MEANINGS))
                    chosen[i,v]=rec
            yield a,order,chosen


def additional(frame,model,base):
    for a,o in product(OTHER,ALL):
        yield a,o,one_condition(model,frame,a,o,base)


def materialize(frame,model,with_ids=False):
    from itertools import chain
    base=checked_templates(frame)
    ids=sorted(base)
    n=len(ids)
    arrays={v:np.full((576,n),np.nan) for v in VIEWS}
    rows=[]
    for j,(a,o,z) in enumerate(chain(rotated_scores(frame,model,base),additional(frame,model,base))):
        assert MAPPINGS[j//24]==a and ALL[j%24]==o
        for v in VIEWS:
            vals=[z[i,v] for i in ids]
            good=[x for x in vals if x["p"]]
            arrays[v][j]=[x["p"].get("B",np.nan) for x in vals]
            mass=[x["mass"] for x in good]
            rows.append(dict(project=frame, reader=model, view=v, assignment=a, meanings=o,
                 cyclic=int(a in CYCLIC), conflict_letter=a[1], conflict_position=o.index("B")+1,
                 n=len(good), excluded=n-len(good), top_ties=sum(int(x["tie"]) for x in good),
                 median_mass=round7(statistics.median(mass)) if good else None,
                 min_mass=round7(min(mass)) if good else None,
                 max_tokens=max(x["tokens"] for x in vals),
                 alarms=sum(x["p"]["B"]>=.5 for x in good),
                 mean_conflict=round7(np.nanmean(arrays[v][j])) if good else None))
    assert len(rows)==1152
    common=np.isfinite(arrays["full"]).all(axis=0) & np.isfinite(arrays["bm1"]).all(axis=0)
    assert common.any()
    arrays={v:a[:,common] for v,a in arrays.items()}
    if with_ids:
        return rows,arrays,[i for i,kept in zip(ids,common) if kept]
    return rows,arrays


def components(a):
    assert a.shape[0]==576
    # Shape is conflict letter, conflict position, other 3! × 3! assignments, record.
    groups=defaultdict(list)
    for j,(assignment,order) in enumerate(product(MAPPINGS,ALL)):
        groups[assignment[1],order.index("B")].append(j)
    order=[j for key in sorted(groups) for j in groups[key]]
    assert sorted(order)==list(range(576)) and all(len(g)==36 for g in groups.values())
    grid=a[order].reshape(4,4,36,a.shape[1])
    total=a.var(axis=0).sum()
    letter=grid.mean(axis=(1,2)).var(axis=0).sum()
    pos=grid.mean(axis=(0,2)).var(axis=0).sum()
    joint=grid.mean(axis=2).var(axis=(0,1)).sum()
    other=grid.var(axis=2).mean(axis=(0,1)).sum()
    assert abs(joint+other-total)<1e-9
    return dict(letter_share=round7(letter/total), position_share=round7(pos/total),
        interaction_share=round7((joint-letter-pos)/total), residual_share=round7(other/total))


def analyze(frame,model,policies):
    out=defaultdict(list)
    out["conditions"],matrices=materialize(frame,model)
    n=matrices["full"].shape[1]
    q=math.ceil(.2*n)
    common=dict(project=frame,reader=model,n=n,excluded=PANELS[frame][2]-n,slots=q)
    for v,a in matrices.items():
        tags=dict(**common,view=v)
        cyclic, disjoint=a[:96],a[96:]
        c,d=cyclic.mean(axis=0),disjoint.mean(axis=0)
        pooled=a.mean(axis=0)
        refs,ties=selected(np.stack((c,d,pooled)),q)
        out["reference"].append(dict(**tags,cyclic_flags=int((c>=.5).sum()),
            noncyclic_flags=int((d>=.5).sum()),pooled_flags=int((pooled>=.5).sum()),
            replacements=int(np.count_nonzero(refs[0]&~refs[1])),
            flags_changed=int(np.count_nonzero((c>=.5)!=(d>=.5))),
            cyclic_boundary_tie=int(ties[0]),noncyclic_boundary_tie=int(ties[1]),
            mean_abs_difference=round7(np.abs(c-d).mean()),max_abs_difference=round7(np.abs(c-d).max()),
            crosses=int(np.count_nonzero((a.min(axis=0)<.5)&(a.max(axis=0)>=.5))),
            **components(a)))
        by={}
        for name,p in policies.items():
            z,hist=describe(cyclic,d,refs[1],q,p)
            by[name]=z
            out["policies"].append(dict(**tags,design=name,**z))
        b,u=by["balanced_four"],by["uniform_four"]
        change=b["total_replaced"]/b["policies"]-u["total_replaced"]/u["policies"]
        out["contrast"].append(dict(**tags,balanced_slots=b["mean_slots"],uniform_slots=u["mean_slots"],
                          slot_difference=round7(change),fraction_difference=round7(change/q)))
        print("Disjoint reference",frame,model,v,n,flush=True)
    a,b=matrices["full"],matrices["bm1"]
    for j,(assignment,order) in enumerate(product(MAPPINGS,ALL)):
        f,t=a[j]>=.5,b[j]>=.5
        out["changes"].append(dict(**common,assignment=assignment,meanings=order,
            full_only=int(np.sum(f&~t)),top_only=int(np.sum(t&~f)),
            both=int(np.sum(f&t)),neither=int(np.sum(~f&~t))))
    for family,s in [("cyclic",slice(0,96)),("noncyclic",slice(96,None)),("all",slice(None))]:
        full,top=a[s],b[s]
        delta=(top>=.5).sum(axis=1)-(full>=.5).sum(axis=1)
        mean=full.mean(axis=0),top.mean(axis=0)
        picks,_=selected(np.stack(mean),q)
        out["evidence"].append(dict(**common,family=family,displays=len(full),
            fewer=int((delta<0).sum()),same=int((delta==0).sum()),more=int((delta>0).sum()),
            min_change=int(delta.min()),max_change=int(delta.max()),mean_change=round7(delta.mean()),
            mean_full_alarms=round7((full>=.5).sum(axis=1).mean()),
            mean_top_alarms=round7((top>=.5).sum(axis=1).mean()),
            avg_full_flags=int((mean[0]>=.5).sum()),avg_top_flags=int((mean[1]>=.5).sum()),
            avg_added=int(np.sum((mean[0]<.5)&(mean[1]>=.5))),
            avg_lost=int(np.sum((mean[0]>=.5)&(mean[1]<.5))),
            avg_replacements=int(np.sum(picks[0]&~picks[1]))))
    return out


def main():
    verify()
    tables=defaultdict(list)
    policies=plans()
    for frame,model in product(PANELS,("q1","phi")):
        for name,rows in analyze(frame,model,policies).items():
            tables[name].extend(rows)
    for name,rows in tables.items():
        with (OUT/f"menu_{name}.csv").open("w",newline="",encoding="utf8") as f:
            writer=csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    print("Complete-format tables", {k:len(v) for k,v in tables.items()})


if __name__=="__main__":
    main()
