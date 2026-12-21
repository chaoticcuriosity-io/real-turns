"""Protocol 29. Compare designs on identical, disjoint-reference panels."""
from collections import Counter,defaultdict
import csv
from itertools import product
from functools import lru_cache
import math
from pathlib import Path
import sys

import numpy as np
from balance import BATCH,round7,selected
from complete_menu import MAPPINGS,PANELS,VIEWS
import counterbalance as cb
from freeze import verify
from menu_analysis import materialize,components
from outside_panel import save_csv

ROOT=Path("results")
CELLS=tuple(product(MAPPINGS,cb.ALL))
FIRST=tuple(next(zip(*cb.design())))
FAMILIES=("free","conflict","positions","pairs","first")
DIFFS=(("pairs","conflict"),("pairs","positions"),("positions","conflict"),("pairs","free"))


def index(plans):
    order={s:j for j,s in enumerate(cb.ALL)}
    x=np.asarray([[24*i+order[o] for i,o in enumerate(plan)] for plan in plans],dtype=np.uint8)
    assert x.ndim==2 and x.shape[1]==4 and (np.diff(x.astype(int),axis=1)>0).all()
    return x


@lru_cache(None)
def common():
    free=np.indices((24,24,24,24),dtype=np.uint8).reshape(4,-1).T+np.arange(0,96,24,dtype=np.uint8)
    return dict(free=free,conflict=index(cb.conflict()),positions=index(cb.orders()))


def schedules(group):
    all_choices=common()
    out={k:all_choices[k] for k in ("conflict","positions")}
    paired=cb.orthogonal(group)
    if paired:
        out["pairs"]=index(paired)
        out["free"]=all_choices["free"]
    if group==FIRST:
        out["first"]=out["pairs"][:1]
    return out


def number(x):
    return format(float(x),".10f")


def register():
    assert cb.verify()==Counter({0:18,48:6})
    rows=[]
    for j,g in enumerate(cb.groups()):
        plans=schedules(g)
        for key,v in plans.items():
            assert (v<96).all()
            assert all(np.array_equal(v[:,i]//24,np.full(len(v),i)) for i in range(4))
            if key!="first":
                assert np.all(np.bincount(v.ravel(),minlength=96)==len(v)//24)
        rows.append(dict(group=j+1,**{f"assignment_{i+1}":a for i,a in enumerate(g)},
                         cyclic=int(g==cb.CYCLIC),eligible=int("pairs" in plans),
                         **{k:len(plans.get(k,())) for k in FAMILIES}))
    return rows


def describe(a,policies,ref,target,q):
    """Stable selection at a partial tie and the best and worst tie changes."""
    size,n=len(policies),a.shape[1]
    hist=np.zeros(q+1,dtype=np.int64)
    tied=low=high=changes=0
    err=0.0
    for start in range(0,size,BATCH):
        z=policies[start:start+BATCH]
        avg=a[z[:,0]].copy()
        for k in (1,2,3):
            avg+=a[z[:,k]]
        avg/=4
        mask,ties=selected(avg,q)
        replaced=q-mask[:,target].sum(axis=1)
        hist+=np.bincount(replaced,minlength=q+1)
        tied+=int(ties.sum())
        low+=int(replaced[~ties].sum())
        high+=int(replaced[~ties].sum())
        if ties.any():
            sample=avg[ties]
            threshold=np.partition(sample,-q,axis=1)[:,-q,None]
            above=sample>threshold
            equal=sample==threshold
            left=q-above.sum(axis=1)
            inside=above[:,target].sum(axis=1)
            best=q-inside-np.minimum(left,equal[:,target].sum(axis=1))
            worst=q-inside-np.maximum(0,left-equal[:,~target].sum(axis=1))
            assert np.all(best<=replaced[ties]) and np.all(worst>=replaced[ties])
            low+=int(best.sum())
            high+=int(worst.sum())
        changes+=int(np.count_nonzero((avg>=.5)!=(ref>=.5)))
        err+=float(np.square(avg-ref).sum())
    assert hist.sum()==size
    total=int(np.arange(q+1)@hist)
    assert low<=total<=high<=q*size and high-low<=q*tied
    return dict(policies=size,total_replaced=total,total_min=low,total_max=high,
                mean_slots=round7(total/size),mean_fraction=round7(total/size/q),
                p90_slots=int(np.searchsorted(hist.cumsum(),math.ceil(size*.9))),
                boundary_ties=tied,decision_changes=changes,decision_fraction=round7(changes/size/n),
                score_mse=round7(err/size/n))


@lru_cache(None)
def blocks():
    groups=defaultdict(list)
    for i,(a,o) in enumerate(CELLS):
        groups[a[1],o.index("B")].append(i)
    panels=[]
    for group,idx in sorted(groups.items()):
        tags=[(CELLS[i][1],CELLS[i][0],cb.printed(*CELLS[i])) for i in idx]
        codes=np.asarray([[sorted(set(v)).index(x) for x in v] for v in zip(*tags)])
        for i,j in ((0,1),(0,2),(1,2)):
            assert sorted(codes[i]*6+codes[j])==list(range(36))
        panels.append((idx,codes))
    assert len(panels)==16
    return panels


def residual(a):
    """Break out the earlier joint-cell residual using three orthogonal projections."""
    terms=np.zeros(4)
    sums=0.
    for idx,codes in blocks():
        values=a[idx]
        centered=values-values.mean(axis=0)
        rem=centered.copy()
        projections=[]
        for j,v in enumerate(codes):
            means=np.stack([centered[v==k].mean(axis=0) for k in range(6)])
            fitted=means[v]
            terms[j]+=np.square(fitted).sum()
            rem-=fitted
            for prior in projections:
                assert np.max(np.abs(np.sum(prior*fitted,axis=0)))<1e-11
            projections.append(fitted)
        assert all(np.max(np.abs(np.sum(rem*x,axis=0)))<1e-11 for x in projections)
        terms[3]+=np.square(rem).sum()
        sums+=np.square(centered).sum()
    assert math.isclose(sum(terms),sums,rel_tol=1e-11)
    tot=float(np.square(a-a.mean(axis=0)).sum())
    ref=components(a)
    assert abs(sum(terms)/tot-float(ref["residual_share"]))<1e-7
    return dict(**ref,**{k:number(v/tot) for k,v in zip(("order","assignment","printed","unexplained"),terms)},
                printed_largest=int(terms[2]>max(terms[:2])))


def effects(panel,tags):
    rows=[]
    for design,control in DIFFS:
        valid=[d for d in panel if design in d and control in d]
        assert len(valid)==(24 if design=="positions" else 6)
        def mean(name,col,denominator):
            return sum(v[name][col]/v[name]["policies"] for v in valid)/len(valid)/denominator
        def agg(name,measure):
            return sum(float(v[name][measure]) for v in valid)/len(valid)
        q=tags["slots"]
        gaps=[(v[design]["total_replaced"]/v[design]["policies"]-
               v[control]["total_replaced"]/v[control]["policies"])/q for v in valid]
        x=mean(design,"total_replaced",q)
        y=mean(control,"total_replaced",q)
        assert abs(x-y-sum(gaps)/len(valid))<1e-12
        rows.append(dict(**tags,design=design,baseline=control,groups=len(valid),
                         primary=int(tags["project"]!="pilot" and tags["view"]=="full" and
                                     (design,control)==DIFFS[0]),
                         fraction=number(x),control=number(y),difference=number(x-y),
                         minimum=number(min(gaps)),maximum=number(max(gaps)),
                         better=sum(v<0 for v in gaps),same=sum(v==0 for v in gaps),
                         worse=sum(v>0 for v in gaps),
                         lower=number(mean(design,"total_min",q)-mean(control,"total_max",q)),
                         upper=number(mean(design,"total_max",q)-mean(control,"total_min",q)),
                         cutoff_difference=number(mean(design,"decision_changes",tags["n"])-
                                                  mean(control,"decision_changes",tags["n"])),
                         mse_difference=round7(agg(design,"score_mse")-agg(control,"score_mse"))))
    return rows

def lookup(name,fields,filter_fn):
    with (ROOT/(name+".csv")).open(encoding="utf-8-sig",newline="") as stream:
        return {tuple(r[k] for k in fields):r for r in csv.DictReader(stream) if filter_fn(r)}


def main():
    verify()
    tables=dict(design=register(),lists=[],effects=[],decomposition=[])
    fields=["project","reader","view"]
    baseline=lookup("menu_policies",fields,lambda r:r["design"]=="balanced_four")
    raw=lookup("menu_reference",fields,lambda r:True)
    assert len(baseline)==len(raw)==12
    for frame,model in product(PANELS,("q1","phi")):
        _,arrays=materialize(frame,model)
        for view in VIEWS:
            key=(frame,model,view)
            a=arrays[view]
            n=a.shape[1]
            assert a.shape==(576,n) and np.isfinite(a).all()
            q=math.ceil(.2*n)
            assert 0<q<n
            tags=dict(project=frame,reader=model,view=view,n=n,slots=q,excluded=PANELS[frame][2]-n)
            terms=residual(a)
            assert all(terms[k]==raw[key][k] for k in ("letter_share","position_share","interaction_share","residual_share"))
            tables["decomposition"].append(dict(**tags,**terms))
            panel=[]
            for j,group in enumerate(cb.groups()):
                train=[CELLS.index((x,y)) for x in group for y in cb.ALL]
                other=[i for i,(x,_) in enumerate(CELLS) if x not in group]
                assert sorted(train+other)==list(range(576)) and len(other)==480
                if group==cb.CYCLIC:
                    assert train==list(range(96)) and other==list(range(96,576))
                ref=a[other].mean(axis=0)
                picks,tied=selected(ref[None,:],q)
                run={}
                for name,plans in schedules(group).items():
                    obj=describe(a[train],plans,ref,picks[0],q)
                    run[name]=obj
                    if group==cb.CYCLIC and name=="conflict":
                        assert all(str(v)==baseline[key][k] for k,v in obj.items() if k not in ("total_min","total_max"))
                        assert int(tied[0])==int(raw[key]["noncyclic_boundary_tie"])
                    tables["lists"].append(dict(**tags,group=j+1,design=name,reference_tie=int(tied[0]),**obj))
                panel.append(run)
            tables["effects"].extend(effects(panel,tags))
            print("Balanced group checks",frame,model,view,n,flush=True)
    assert {k:len(v) for k,v in tables.items()}==dict(design=24,lists=732,effects=48,decomposition=12)
    for key,rows in tables.items():
        save_csv("square_"+key,rows)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    if sys.argv[1:]==["--design"]:
        print("Assignment groups",len(register()),"residual blocks",len(blocks()))
        print("Eligible groups",sum(r["eligible"] for r in register()))
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit("Use --design or no flag.")
