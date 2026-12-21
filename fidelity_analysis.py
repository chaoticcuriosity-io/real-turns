"""Protocol 22. Fidelity to the same reader is separate from validity."""
from collections import Counter,defaultdict
import csv
from itertools import product
from pathlib import Path
import statistics

from design import ci
import fidelity as f
from monitor import decide

MODES={"balanced":tuple(range(16)),"canonical":(0,),"opposite":(0,16)}
STATUSES=("both","neither","lexical","recency","unresolved")


def fmt(value):
    return format(value,".8f") if value is not None else None


def avg(values):
    values=list(values)
    return statistics.mean(values) if values else None


def tv(p,q):
    diff={a:p[a]-q[a] for a in "ABCD"}
    ans=sum(abs(x) for x in diff.values())/2
    # The maximum deviation over every subset should agree up to float32 rounding.
    sup=max(abs(sum(v for i,v in enumerate(diff.values()) if mask>>i&1)) for mask in range(16))
    assert 0<=ans<=1.00001 and abs(sup-ans)<1e-5
    return ans


def combine(results,indices):
    items=[results[j] for j in indices]
    p={b:avg(x["p"][b] for x in items) for b in f.MEANINGS}
    return dict(p=p,answer=decide(p),tokens=avg(x["tokens"] for x in items))


def summary(records):
    return dict(n=len(records),sessions=len({r.session for r in records}),
                components=len({r.cluster for r in records}))


def public(d,fields):
    """Keep empty/singleton response cells suppressed through every level."""
    return {**d,**{k:val if d["n"]>=2 else None for k,val in fields.items()}}


def condition(records,panel,view):
    relevant=[r for r in records if view in r.views]
    fields=summary(relevant)
    pairs=[(panel[r.id,"full"],panel[r.id,view]) for r in relevant]
    changes=Counter((a["answer"],b["answer"]) for a,b in pairs)
    return public(dict(view=view,**fields),dict(
        messages=sum(len(r.views[view]) for r in relevant),
        same_as_latest=sum(r.views[view]==r.views["latest"] for r in relevant),
        tokens=fmt(avg(b["tokens"] for a,b in pairs)),full_tokens=fmt(avg(a["tokens"] for a,b in pairs)),
        distance=fmt(avg(tv(a["p"],b["p"]) for a,b in pairs)),
        conflict_change=fmt(avg(abs(a["p"]["B"]-b["p"]["B"]) for a,b in pairs)),
        changes=sum(n for (x,y),n in changes.items() if x!=y),
        added=sum(n for (x,y),n in changes.items() if y=="B" and x!="B"),
        lost=sum(n for (x,y),n in changes.items() if x=="B" and y!="B"),
        **{"full_"+x:sum(n for (a,b),n in changes.items() if a==x) for x in "ABCD"},
        **{"view_"+x:sum(n for (a,b),n in changes.items() if b==x) for x in "ABCD"}))


def compare(records,panel,left,right,interval=False):
    table=Counter()
    values=[]
    for r in records:
        base,a,b=[panel[r.id,k] for k in ("full",left,right)]
        x,y=[tv(q["p"],base["p"]) for q in (a,b)]
        delta=y-x
        if r.views[left]==r.views[right]:
            assert a==b and x==y
        assert len(r.views[left])==len(r.views[right])
        table[a["answer"]+b["answer"]]+=1
        values.append(dict(x=x,y=y,cluster=r.cluster,delta=delta))
    lo,hi=ci(values,lambda z:z["delta"]) if interval else (None,None)
    return public(dict(first=left,second=right,**summary(records)),dict(
        different=sum(r.views[left]!=r.views[right] for r in records),
        first_distance=fmt(avg(z["x"] for z in values)),second_distance=fmt(avg(z["y"] for z in values)),
        change=fmt(avg(z["delta"] for z in values)),lower_95=fmt(lo),upper_95=fmt(hi),
        closer=sum(z["delta"]<0 for z in values),farther=sum(z["delta"]>0 for z in values),
        tied=sum(z["delta"]==0 for z in values),
        first_latest=sum(r.views[left]==r.views["latest"] for r in records),
        second_latest=sum(r.views[right]==r.views["latest"] for r in records),
        **{a+b:table[a+b] for a,b in product("ABCD",repeat=2)}))


def status(r,name,votes):
    target=set(r.targets[votes][name])
    if not target:
        return "unresolved"
    a,b=[target<=set(r.views[k]) for k in (f.LEX,f.REC)]
    return "both" if a and b else "neither" if not a and not b else "lexical" if a else "recency"


def quality(group,all_views,ok):
    out=[]
    for key in (*f.BASIC,*f.OPTIONAL):
        frame=[r for r in group if key in r.views]
        values=[z for r in frame for z in all_views[r.id,key]]
        complete=[z for z in values if z["p"]]
        out.append(public(dict(view=key,**summary(frame)),dict(
            retained=sum(r.id in ok for r in frame),logical=len(values),
            over_budget=len(values)-len(complete),max_tokens=max((z["tokens"] for z in values),default=0),
            ties=sum(z["tie"] for z in complete),mean_mass=fmt(avg(z["mass"] for z in complete)),
            lowest_mass=fmt(min((z["mass"] for z in complete),default=None)))))
    return out


def partitions(records,left,right):
    rows={"all":records}
    for tag in ("same","different"):
        rows[tag]=[r for r in records if (r.views[left]==r.views[right])==(tag=="same")]
    return rows


def analyze(records,model,data):
    raw=defaultdict(list)
    for j in range(len(f.DISPLAYS)):
        for pair,score in f.scores(records,model,j):
            raw[pair].append(score)
    assert all(len(z)==17 for z in raw.values())
    ok={r.id for r in records if all(item["p"] for v in r.views for item in raw[r.id,v])}
    for project in f.COUNTS:
        keys=dict(project=project,reader=model)
        frame=[r for r in records if r.project==project]
        for row in quality(frame,raw,ok):
            data["quality"].append(dict(**keys,**row))
        group=[r for r in frame if r.id in ok]
        for mode,indices in MODES.items():
            tags={**keys,"display":mode}
            panel={(r.id,v):combine(raw[r.id,v],indices) for r in group for v in r.views}
            for k in (*f.BASIC,*f.OPTIONAL):
                data["views"].append(dict(**tags,**condition(group,panel,k)))
            for which,rows in partitions(group,f.LEX,f.REC).items():
                result=compare(rows,panel,f.LEX,f.REC,which=="all" and mode=="balanced")
                data["primary"].append(dict(**tags,subset=which,**result))
            if mode!="balanced":
                continue
            for votes,name in product((4,6),f.OPTIONAL):
                for category in STATUSES:
                    rows=[r for r in group if status(r,name,votes)==category]
                    result=compare(rows,panel,f.LEX,f.REC)
                    data["coverage"].append(dict(**keys,votes=votes,target=name,event=category,**result))
                size,bases=(1,("bm1","latest","scope")) if name=="governing" else (2,(f.LEX,f.REC))
                eligible=[r for r in group if len(r.targets[votes][name])==size]
                for baseline in bases:
                    for which,rows in partitions(eligible,baseline,name).items():
                        data["selection"].append(dict(**keys,votes=votes,subset=which,
                            **compare(rows,panel,baseline,name)))


def main():
    records=f.prepare()
    data=defaultdict(list)
    for m in f.CHECKPOINTS:
        analyze(records,m,data)
    assert {k:len(v) for k,v in data.items()}==dict(quality=108,views=324,primary=108,coverage=240,selection=360)
    from release_cells import release
    data=release("fidelity",data)
    for name,rows in data.items():
        with Path("results",f"fidelity_{name}.csv").open("w",encoding="utf8",newline="") as target:
            writer=csv.DictWriter(target,fieldnames=rows[0],lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("Verified within-reader comparisons across the available historical views.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    main()
