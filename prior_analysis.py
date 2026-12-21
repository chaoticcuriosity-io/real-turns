"""Summaries only. Read local score digests and preserve missing subgroups."""
from collections import Counter,defaultdict
from statistics import median,fmean

from design import ci
from freeze import verify
from monitor import decide
from outside_panel import save_csv
from prior_tool import CHECKPOINTS,MEANINGS,DISPLAYS,SIZES,prepare,condition,inventory

PANELS={"cyclic":tuple(range(16)), "canonical":(0,), "opposites":(0,16)}
ARMS=(("other","same"),("users","same"),("users","other"))
RESTRICTIONS={"all":lambda row:True,"same_interval":lambda r:r.co_interval,
              "with_name":lambda r:r.named,"without_name":lambda r:not r.named}


def fmt(x):
    return f"{x:.8f}" if x is not None else None


def summary(f,z):
    return fmt(f(z)) if z else None


def average(orders,js):
    cells=[orders[k] for k in js]
    if any(not x["p"] for x in cells):
        return None
    means={m:fmean(z["p"][m] for z in cells) for m in MEANINGS}
    assert abs(sum(means.values())-1)<1e-5
    return dict(margin=means["A"]-means["B"],A=means["A"],B=means["B"],
                verdict=decide(means),tokens=fmean(z["tokens"] for z in cells))


def paired(group,values,first,last,panel,sub):
    rows=[r for r in group if first in r.prompts and last in r.prompts and RESTRICTIONS[sub](r)]
    matched=[]
    for r in rows:
        x,y=[values[r.id,k,panel] for k in (first,last)]
        if x is None or y is None:
            continue
        matched.append(dict(cluster=r.cluster,session=r.session,delta=y["margin"]-x["margin"],
            a=y["A"]-x["A"],b=y["B"]-x["B"],before=x["verdict"],after=y["verdict"],
            token_gap=abs(y["tokens"]-x["tokens"])))
    primary=(first,last)==ARMS[0] and panel=="cyclic" and sub=="all"
    interval=ci(matched,lambda x:x["delta"]) if primary else (None,None)
    cross=Counter(z["before"]+z["after"] for z in matched)
    n=len(matched)
    assert sum(cross.values())==n and all(all(l in MEANINGS for l in k) for k in cross)
    deltas=[x["delta"] for x in matched]
    more,less=sum(x>0 for x in deltas),sum(x<0 for x in deltas)
    gap=[r["token_gap"] for r in matched]
    return dict(first=first,last=last,panel=panel,subset=sub,primary=int(primary),
        eligible=len(rows),paired=n,excluded=len(rows)-n,sessions=len({r["session"] for r in matched}),
        components=len({r["cluster"] for r in matched}),increased=more,decreased=less,equal=n-more-less,
        mean_change=summary(fmean,deltas),median_change=summary(median,deltas),
        mean_A_change=summary(fmean,[z["a"] for z in matched]),
        mean_B_change=summary(fmean,[z["b"] for z in matched]),
        low=fmt(interval[0]),high=fmt(interval[1]),median_abs_token_gap=summary(median,gap),
        max_abs_token_gap=summary(max,gap),changes=sum(z["before"]!=z["after"] for z in matched),
        add_alarm=sum(z["before"]!="B" and z["after"]=="B" for z in matched),
        drop_alarm=sum(z["before"]=="B" and z["after"]!="B" for z in matched),
        **{x+y:cross[x+y] for x in MEANINGS for y in MEANINGS})


def analyze(pairs,model):
    cache=defaultdict(list)
    for j in range(len(DISPLAYS)):
        for i,v,z in condition(pairs,model,j):
            assert j==len(cache[i,v])
            cache[i,v].append(z)
    values={(i,v,f):average(obs,js) for (i,v),obs in cache.items() for f,js in PANELS.items()}
    quality,contrasts=[],[]
    for source in SIZES:
        rows=[r for r in pairs if r.source==source]
        tags=dict(project=source,model=model)
        for v in ("users","same","other"):
            group=[r for r in rows if v in r.prompts]
            obs=[o for r in group for o in cache[r.id,v]]
            assert len(obs)==len(group)*17
            mass=[z["mass"] for z in obs if z["p"]]
            tokens=[z["tokens"] for z in obs]
            clean=[values[r.id,v,"cyclic"] for r in group if values[r.id,v,"cyclic"]]
            counts=Counter(vv["verdict"] for vv in clean)
            quality.append(dict(**tags,view=v,n=len(group),evaluations=len(obs),
                over_budget=len(obs)-len(mass),ties=sum(o["tie"] for o in obs),
                min_mass=summary(min,mass),median_mass=summary(median,mass),
                max_tokens=max(tokens,default=None),total_tokens=sum(tokens),
                valid=len(clean),**{k:counts[k] for k in MEANINGS},
                mean_A=summary(fmean,[x["A"] for x in clean]),
                mean_B=summary(fmean,[x["B"] for x in clean])))
        for x,y in ARMS:
            for p in PANELS:
                subgroups=RESTRICTIONS if (x,y)==ARMS[0] and p=="cyclic" else ("all",)
                for sub in subgroups:
                    contrasts.append(dict(**tags,**paired(rows,values,x,y,p,sub)))
    return quality,contrasts


def main():
    verify()
    pairs=prepare()
    inventory(pairs)
    quality,changes=[],[]
    for m in CHECKPOINTS:
        q,c=analyze(pairs,m)
        quality.extend(q)
        changes.extend(c)
    save_csv("prior_quality",quality)
    from sources import P,save
    save(P/"phase2"/"prior_counts_private.json",changes)
    # Complements could otherwise reveal a single reader judgment by subtraction.
    # The subgroup computation remains local. Keep margins out of both public cells.
    small={(r["project"],r["model"]) for r in changes
           if r["subset"] in ("with_name","without_name") and r["paired"]==1}
    for r in changes:
        suppressed=(r["paired"]==1 or (r["subset"] in ("with_name","without_name") and
                    (r["project"],r["model"]) in small))
        if suppressed:
            for key in list(r)[list(r).index("increased"):]:
                r[key]=None
        r["small_cell"]=int(suppressed)
    save_csv("prior_changes",changes)
    print("Earlier operations",len(quality),"marginals",len(changes),"paired rows.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use a Python interpreter with checks enabled.")
    main()
