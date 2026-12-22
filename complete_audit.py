"""56B. Full coverage of the paired transfer proposals in one blind instrument.

The 54B file remains intact. No ratings, outcomes or new sources are read.
Every link to a prior study and every transcript-derived field stays local.
"""
from collections import defaultdict
import csv
from pathlib import Path
import sys

from events import history
from freeze import verify
from policy_bounds import OLD,PROJECTS,coefficients,collect,templates,check_controls,roster
import review_overlap as prior
from sources import P,load,save,uid
from transfer import WORK
from transfer_audit import first_events,sample


META=WORK/"complete_tool.json"
PAGE=P/"complete_tool.html"
STEMS=("roster","order","requires","walkthrough")


def link(project,u):
    return uid("56b",project,u,"tool")


def combine(events,clusters,projects):
    # Rebuild the prior union and check its current version before projection.
    _,packets=prior.build()
    previous,meta=packets["tool"]
    assert meta==load(prior.filename("tool"))
    assert (P/"union_tool.html").read_text(encoding="utf-8-sig")==prior.encode_page(previous)
    prior.validate_links(meta,"tool")
    convert={k:link(r["source"],r["update"]) for k,r in meta["records"].items()}
    entries={convert[k]:r for k,r in meta["records"].items()}
    assert len(entries)==len(convert)==292
    links={name:{convert[k]:key for k,key in items.items()} for name,items in meta["links"].items()}
    prior.validate_links(dict(records=entries,links=links),"tool")
    base=set(entries)
    census={}
    old=set()
    displays=set()
    stats=[]
    prompts=templates()
    for source in PROJECTS:
        cases,original,targets,priority=roster(source)
        idx={i:e for i,e in events.items() if projects[i]==source}
        eligible,_=sample(source)
        first=first_events(idx,eligible)
        current={}
        for i,c in cases.items():
            h=c["history"]
            u=h[-1]
            row=eligible[u]
            a=c["action"]
            key=link(source,u)
            assert row["history"]==h and row["cluster"]==c["cluster"]
            assert first[u,"tool"]["id"]==a and not idx[a]["exclude"]
            assert [e["id"] for e in history(idx,idx[a])]==h
            assert projects[u]==projects[a]==source and idx[a]["sid"]==c["sid"]
            assert all(idx[t]["kind"]=="user" and not idx[t]["exclude"] for t in h)
            assert idx[a]["kind"]=="tool" and u in clusters
            assert i==uid("neighbor",u,a) and key not in current and key not in census
            assert (key in entries)==(i in original)
            r=dict(source=source,kind="tool",history=h,update=u,state="shown",action=a)
            assert entries.setdefault(key,r)==r
            current[key]=i
        census.update(current)
        use=set()
        for m in OLD:
            data,ids,index=collect(source,m,prompts[source],defaultdict(list))
            assert sorted(cases)==ids and len(index)==len(ids)
            values=coefficients(ids,data)
            check_controls(source,m,ids,values,targets)
            use.update(i for i,v in zip(ids,values[1],strict=True) if v)
        assert priority<=use
        old.update(k for k,i in current.items() if i in priority)
        displays.update(k for k,i in current.items() if i in use)
        stats.append(dict(frame=source,n=len(current),existing=len(original),
                          added=len(current)-len(original),
                          sessions=len({r["sid"] for r in cases.values()}),
                          groups=len({r["cluster"] for r in cases.values()}),
                          fixed=len(priority),averaged=len(use),averaged_old=len(use&original)))
    assert old==set(links["priority"]) and len(old)==51 and len(displays)==161
    assert displays.issuperset(old) and len(displays&base)==139
    assert len(census)==len(set(census.values()))==164 and len(base&census.keys())==141
    assert base|census.keys()==entries.keys() and len(entries)==315
    assert {k for k,v in entries.items() if v["source"] in PROJECTS and v["state"]=="shown"}==census.keys()
    assert len({r["update"] for r in entries.values()})==len(entries)
    return entries,links,census,old,displays,stats,base


def chronological(entries,clusters,earlier):
    cells=defaultdict(list)
    def priority(i):
        return uid("56b-order",i)
    for k,r in entries.items():
        cells[clusters[r["update"]]].append(k)
    for members in cells.values():
        members.sort(key=lambda i:(len(entries[i]["history"]),priority(i)))
    order=[]
    for pass_id in range(max(map(len,cells.values()))):
        wave=[group[pass_id] for group in cells.values() if pass_id<len(group)]
        assert len({clusters[entries[i]["update"]] for i in wave})==len(wave)
        order.extend(sorted(wave,key=priority))
    assert set(order)==entries.keys() and len(order)==len(entries)
    pos={entries[k]["update"]:j for j,k in enumerate(order)}
    deps=[]
    for j,k in enumerate(order):
        r=entries[k]
        needed=sorted(pos[i] for i in earlier[r["update"]] if i in pos)
        # Independent check against complete, uninterrupted earlier user turns.
        assert needed==sorted(pos[u] for u in r["history"][:-1] if u in pos)
        assert all(0<=i<j for i in needed) and (not needed or j>=len(cells))
        deps.append(needed)
    return order,deps


def requirements(frame,events,subsets,base):
    order=frame["keys"]
    ids={v:i for i,v in enumerate(order)}
    deps=frame["requires"]
    rows=frame["records"]
    out=[]
    for name,subset in subsets.items():
        asked={ids[k] for k in subset}
        parents=set().union(*(set(deps[i]) for i in asked))
        closed=asked|parents
        # A second pass through actual access constraints computes the same closure.
        frontier=list(asked)
        reached=set()
        while frontier:
            i=frontier.pop()
            if i in reached:
                continue
            reached.add(i)
            frontier.extend(deps[i])
        assert reached==closed
        assert all(set(deps[i])<=closed for i in closed)
        keys={order[j] for j in closed}
        needed=[rows[k] for k in keys]
        out.append(dict(target=name,n=len(subset),in_prior=len(subset&base),
            sessions=len({events[r["update"]]["sid"] for r in needed}),
            prerequisite_pairs=sum(len(deps[j]) for j in asked),
            gated=sum(bool(deps[j]) for j in asked),
            extra=len(parents-asked),closure=len(closed),in_prior_closed=len(keys&base),
            shown=sum(r["state"]=="shown" for r in needed),
            censored=sum(r["state"]=="censored" for r in needed),
            absent=sum(r["state"]=="absent" for r in needed)))
    return out


def build():
    verify()
    events,clusters,projects=prior.index_all()
    rows,links,census,old,displays,stats,base=combine(events,clusters,projects)
    guides=prior.guides()
    sources=dict(complete_tool=rows,**guides)
    trails=prior.earlier(events,sources)
    order,deps=chronological(rows,clusters,trails)
    data,frame=prior.prepare("tool",rows,links,events,order,deps)
    data.pop("manifest")
    frame["manifest"]=data["manifest"]=uid("56b-complete",data)
    frame["census"]=census
    assert [r["id"] for r in data["records"]]==order
    assert not (set(data)&{"census","links","projects","scores","predictions"})
    agreement=prior.context_count("complete_tool",{k:rows[k] for k in order},clusters,trails)
    assert agreement["user_pairs"]==sum(map(len,deps))
    assert agreement["user_later"]==sum(map(bool,deps))
    targets=dict(fixed=old,averaged=displays,transfer=set(census))
    tabs=dict(roster=stats,order=[agreement],requires=requirements(frame,events,targets,base))
    # Additional exposure check after the primary prerequisite counts.
    tabs["walkthrough"]=[]
    for name,guide in guides.items():
        result=prior.pair_counts("complete_tool",name,sources,trails)
        result["early_items"]=sum(any(r["update"] in trails[t["history"][-1]] for t in guide.values())
                                  for r in rows.values())
        tabs["walkthrough"].append(result)
    guard(tabs)
    return tabs,data,frame


def guard(tabs):
    assert set(tabs)==set(STEMS)
    def total(r,names):
        return sum(int(r[c]) for c in names.split())
    assert tuple(x["frame"] for x in tabs["roster"])==("mono","excel")
    for r,n,g in zip(tabs["roster"],(29,135),(16,42),strict=True):
        assert int(r["n"])==total(r,"existing added")==n
        assert int(r["groups"])==g<=int(r["sessions"])<=n
        assert int(r["fixed"])<=int(r["averaged_old"])<=int(r["averaged"])<=n
    r,=tabs["order"]
    assert int(r["n"])==315==total(r,"shown censored absent")
    assert (int(r["shown"]),int(r["censored"]),int(r["absent"]))==(197,69,49)
    assert total(r,"user_inversions proposal_inversions user_affected proposal_affected")==0
    assert int(r["user_pairs"])>=int(r["proposal_pairs"])>=387
    assert tuple(x["second"] for x in tabs["walkthrough"])==prior.GUIDES
    for x in tabs["walkthrough"]:
        assert x["first"]=="complete_tool" and int(x["left"])==315
        assert int(x["same_proposal"])<=int(x["right"]) and int(x["early_items"])<=int(x["left_earlier"])
    req=tabs["requires"]
    assert [r["target"] for r in req]==["fixed","averaged","transfer"]
    for r,n,old in zip(req,(51,161,164),(51,139,141),strict=True):
        assert int(r["n"])==n and int(r["in_prior"])==old
        assert int(r["closure"])==total(r,"n extra")==total(r,"shown censored absent")
        assert 0<=int(r["extra"])<=int(r["prerequisite_pairs"])
        assert n<=int(r["shown"])<=197 and old<=int(r["in_prior_closed"])<=292
    for name in ("closure","prerequisite_pairs","gated","sessions","shown","censored","absent"):
        values=[int(r[name]) for r in req]
        assert values==sorted(values)


def page(data):
    html=prior.encode_page(data)
    assert html.count("private-union-")==1
    return html.replace("private-union-","private-complete-")


def verify_files(data,frame):
    assert not META.is_symlink() and not PAGE.is_symlink()
    assert load(META)==frame and PAGE.read_text(encoding="utf-8-sig")==page(data)
    assert data==prior.local_page("complete_tool","payload")
    subset=set().union(*(set(v) for v in frame["links"].values()))
    assert len(subset)==292
    prior.validate_links(dict(records={k:v for k,v in frame["records"].items() if k in subset},
                              links=frame["links"]),"tool")


def main():
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use without arguments with checks enabled.")
    tabs,data,meta=build()
    assert META.resolve().parent==WORK.resolve() and PAGE.resolve().parent==P.resolve()
    assert not META.is_symlink() and not PAGE.is_symlink()
    if not META.exists():
        save(META,meta)
    if not PAGE.exists():
        with PAGE.open("x",encoding="utf-8",newline="\n") as f:
            f.write(page(data))
    verify_files(data,meta)
    for k,rows in tabs.items():
        with Path("results/complete_audit_"+k+".csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Confirmed transfer census, original projections and prerequisite closure.")


if __name__=="__main__":
    main()
