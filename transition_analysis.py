"""Aggregate fixed proposal and retrieval contrasts. No case or fine-grained project outcomes."""
from collections import Counter,defaultdict
import csv
import itertools
from pathlib import Path
from statistics import mean,median
import sys

from analysis02 import component_interval
from transition_sources import checked,FRAMES,PROJECTS
from transition_score import VIEWS,SMALL,orders,loaded,earlier

ROOT=Path("results")
ROOT.mkdir(exist_ok=True)


def basic(cases):
    return dict(n=len(cases),sessions=len({r["sid"] for r in cases}),
                groups=len({r["cluster"] for r in cases}),projects=len({r["project"] for r in cases}),
                largest=max(Counter(r["project"] for r in cases).values(),default=0))


def release(shape):
    return int(shape["n"])>=5 and int(shape["groups"])>=3


def inference(frame,shape):
    return int(shape["n"])>=20 and int(shape["groups"])>=10 and (frame=="separate" or int(shape["projects"])>=2)


def fmt(x):
    return f"{x:.9f}" if x is not None else ""


def save(name,rows):
    if not rows:
        return
    path=ROOT/("transitions_"+name+".csv")
    if any(list(r)!=list(rows[0]) for r in rows):
        raise ValueError("Field order differs")
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def survey(cases,paths):
    result={"sources":paths,"selection":[]}
    assert len(cases)==sum(r["included"] for r in paths)
    for key in FRAMES:
        rs=[r for r,t in cases if r["frame"]==key]
        shape=basic(rs)
        show=release(shape)
        fields={col:sum(r[col] for r in rs) for col in ("tied","zero","latest","scope","three")}
        for v in VIEWS:
            counts=Counter(r["rule_"+v] for r in rs)
            assert set(counts).issubset(set("ABC"))
            for target in "ABC":
                fields["rule_"+v+"_"+target]=counts[target]
        result["selection"].append(dict(frame=key,**shape,withheld=int(not show),
                                         **{k:(v if show else "") for k,v in fields.items()}))
    return result


def score_forms(panel,m,frame,tables):
    key=dict(frame=frame,reader=m)
    common=[(r,c) for r,c in panel if all("exclude" not in g for d in c.values() for g in d.values())]
    shape=basic([r for r,c in common])
    show=release(shape)
    displays=orders(m)
    for v,o in itertools.product(VIEWS,displays):
        info=[c[v][o] for r,c in panel]
        ok=[s for s in info if "exclude" not in s]
        fields=dict(overflow=sum(s.get("exclude")=="overflow" for s in info),
                    nonfinite=sum(s.get("exclude")=="nonfinite" for s in info),
                    median_tokens=median(s["tokens"] for s in ok) if ok else "",
                    max_tokens=max((s["tokens"] for s in ok),default=""),
                    ties=sum(s["tie"] for s in ok),
                    min_mass=fmt(min((s["mass"] for s in ok),default=None)),
                    median_mass=fmt(median(s["mass"] for s in ok) if ok else None))
        tables["work"].append(dict(**key,view=v,order=o,initial=len(panel),
                         **{k:(v if show else "") for k,v in shape.items()},
                         excluded=(len(panel)-len(common) if show else ""),withheld=int(not show),
                         **{k:(s if show else "") for k,s in fields.items()}))
    if not show:
        return
    top=[(r,c) for r,c in common if not any(s["tie"] for z in c.values() for s in z.values())]
    ok=release(basic([r for r,c in top]))
    letters={o:sum(max(c["full"][o]["p"],key=c["full"][o]["p"].get)!=
                   max(c["bm1"][o]["p"],key=c["bm1"][o]["p"].get) for r,c in top) for o in displays}
    for threshold in (50,25,75):
        tally(key,common,shape,displays,threshold,tables,len(top),letters,ok)


def indicators(scores,displays,cut):
    full,one=[[int(scores[v][o]["p"]["B"]>=cut) for o in displays] for v in VIEWS]
    delta=[y-x for x,y in zip(full,one)]
    return full,one,delta


def interval(rs,values,enabled):
    low,high=(component_interval([dict(cluster=r["cluster"],delta=x) for r,x in zip(rs,values)])
              if enabled else (None,None))
    return fmt(low),fmt(high)


def tally(key,common,shape,displays,threshold,tables,ntop,letters,top_ok):
    cut=threshold/100
    n=len(common)
    rs=[r for r,c in common]
    a,b,d=map(list,zip(*(indicators(c,displays,cut) for r,c in common)))
    totals=[sum(col) for col in zip(*d)]
    for j,o in enumerate(displays):
        repeated=threshold==50 and top_ok
        counts=Counter(z[j] for z in d)
        assert counts[1]-counts[-1]==totals[j]
        tables["edits"].append(dict(**key,cut=threshold,order=o,n=n,full=sum(z[j] for z in a),
            retrieved=sum(z[j] for z in b),added=counts[1],lost=counts[-1],
            net=totals[j],delta=fmt(totals[j]/n),tiefree=ntop if repeated else "",
            top_changed=letters[o] if repeated else ""))
    allow=threshold==50 and inference(key["frame"],shape)
    variable=[int(max(z)>min(z)) for z in d]
    opposite=sum(min(z)<0<max(z) for z in d)
    pairs=[sum(z[x]!=z[y] for z in d) for x,y in itertools.combinations(range(3),2)]
    full_var=[len(set(row))>1 for row in a]
    one_var=[len(set(row))>1 for row in b]
    both=sum(x and y for x,y in zip(full_var,one_var))
    assert all(not v or x or y for v,x,y in zip(variable,full_var,one_var))
    assert sum(pairs)==2*sum(variable)+sum(len(set(z))==3 for z in d)
    assert opposite<=sum(variable)<=sum(full_var)+sum(one_var)-both
    lo,hi=interval(rs,variable,allow)
    tables["effects"].append(dict(**key,cut=threshold,**shape,full_var=sum(full_var),retrieved_var=sum(one_var),
        both=both,any_effect=sum(any(z) for z in d),changed=sum(variable),fraction=fmt(sum(variable)/n),
        opposite=opposite,low_high=pairs[0],low_usual=pairs[1],high_usual=pairs[2],
        net_min=min(totals),net_max=max(totals),mean_range=fmt((max(totals)-min(totals))/n),
        sign_reverse=int(min(totals)<0<max(totals)),lower=lo,upper=hi))
    differences=[z[1]-z[0] for z in a]
    sessions=defaultdict(list)
    for r,delta in zip(rs,differences):
        sessions[r["sid"]].append(delta)
    lo,hi=interval(rs,differences,allow)
    scores=[c["full"][displays[1]]["p"]["B"]-c["full"][displays[0]]["p"]["B"] for r,c in common]
    tables["replication"].append(dict(**key,cut=threshold,**shape,low_order=displays[0],high_order=displays[1],
        low=sum(r[0] for r in a),high=sum(r[1] for r in a),added=differences.count(1),
        lost=differences.count(-1),higher_score=sum(x>0 for x in scores),equal_score=scores.count(0),
        delta=fmt(mean(differences)),equal_session=fmt(mean(mean(x) for x in sessions.values())),
        lower=lo,upper=hi,supported=int(float(lo)>0) if allow else ""))


def guard(tables):
    if set(tables)-{"selection","sources","replay","work","effects","edits","replication"}:
        raise ValueError("Unknown release table")
    if "selection" in tables:
        for r in tables["selection"]:
            assert int(r["withheld"])==int(not release(r))
            if not release(r):
                assert all(r[c]=="" for c in list(r)[list(r).index("withheld")+1:])
    blocked=set()
    if "work" in tables:
        for r in tables["work"]:
            if int(r["withheld"]):
                blocked.add((r["frame"],r["reader"]))
                assert all(r[c]=="" for c in list(r)[list(r).index("initial")+1:] if c!="withheld")
            else:
                assert release(r)
    for k in ("edits","effects","replication"):
        for r in tables.get(k,[]):
            assert int(r["n"])>=5
            assert (r["frame"],r["reader"]) not in blocked
            if k!="edits":
                assert release(r)
                if not inference(r["frame"],r) or int(r["cut"])!=50:
                    assert r["lower"]==r["upper"]==""
            elif r["tiefree"]!="":
                assert int(r["tiefree"])>=5
            else:
                assert r["top_changed"]==""
    for key in set(tables)-{"sources"}:
        assert all("project" not in r and "id" not in r and "sid" not in r and "cluster" not in r for r in tables[key])


def original():
    # Structural check with existing cases only. No new outcome is read here.
    from factorial import WORK,prompts
    from sources import load
    from supplement import structural
    from transition_score import earlier,read_one
    for m in SMALL:
        earlier(m,original=True)
        for project,n in (("mono",29),("excel",135)):
            idx,obs=structural(project,"transfer")
            cases=[r for r in obs if r["kind"]=="tool" and r["tier"]=="clean"]
            assert len(cases)==n
            d=load(WORK/f"{project}_{m}_single.json")
            selected=orders(m)[:2]
            records=[read_one(d[r["id"]],project,m,selected,prompts(idx,r)["full"]) for r in cases]
            shifts=[int(x[selected[1]]["p"]["B"]>=.5)-int(x[selected[0]]["p"]["B"]>=.5) for x in records]
            low,high=interval(cases,shifts,True)
            with (ROOT/"transfer_primary.csv").open(encoding="utf-8-sig") as f:
                entry,=[r for r in csv.DictReader(f) if r["project"]==project and r["reader"]==m]
            assert all(x in (0,1) for x in shifts)
            assert sum(shifts)==int(entry["added"]) and int(entry["lost"])==0
            assert float(low)==float(entry["lower_9875"]) and float(high)==float(entry["upper_9875"])
            # Exercise the six-condition summary on the earlier BF16 comparisons.
            quota=load(WORK/f"{project}_{m}_quota.json")
            panel=[]
            for r in cases:
                entry=quota[r["id"]]
                panel.append((dict(r,project=project),
                    {v:{o:entry[f"{v}_0_{o}"] for o in orders(m)} for v in VIEWS}))
            tabs=defaultdict(list)
            score_forms(panel,m,"separate",tabs)
            guard(tabs)
            with (ROOT/"transfer_budgets.csv").open(encoding="utf-8-sig") as f:
                budget={(r["view"],r["order"]):int(r["flags"]) for r in csv.DictReader(f)
                        if r["project"]==project and r["reader"]==m}
            assert len(budget)==6
            for item in tabs["edits"]:
                if item["cut"]==50:
                    assert item["full"]==budget["full",item["order"]]
                    assert item["retrieved"]==budget["bm1",item["order"]]
    print("Four earlier FP32 estimates and intervals plus all 24 BF16 counts matched.")


def main(only_source=False):
    cases,paths=checked(create=only_source)
    tabs=defaultdict(list,survey(cases,paths))
    if not only_source:
        for m in SMALL:
            tabs["replay"].append(earlier(m))
            scored=loaded(m,cases)
            for group in FRAMES:
                panel=[(r,s) for r,s in scored if r["frame"]==group]
                score_forms(panel,m,group,tabs)
    guard(tabs)
    for name,rows in tabs.items():
        save(name,rows)
    print("All requested transition tables passed the release checks.")


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    if sys.argv[1:]==["--original"]:
        original()
    elif sys.argv[1:] in (["--source"],[]):
        main(bool(sys.argv[1:]))
    else:
        raise SystemExit("Choose --original, --source or no arguments")
