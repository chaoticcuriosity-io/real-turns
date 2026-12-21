"""Protocol 33B. Only fixed name classes and structural equality leave a session."""
from collections import Counter, defaultdict
import gzip
import io
import json
import sys

from error_expiry import verify_data
from outside_panel import save_csv
import repeat_after as old
from role_windows import project
from sources import P, get, load, save, valid
from trajector import inventory

DEST=P/"phase2"/"marker_origins.json"
CLASSES={
    "approval":{"exitplanmode","askuserquestion"},
    "change":{"edit","multiedit","write","notebookedit"},
    "shell":{"bash","powershell","shell"},
    "inspect":{"read","ls","glob","grep","find"},
    "other":set()
}
REVERSE={key:group for group,keys in CLASSES.items() for key in keys}
assert len(REVERSE)==sum(map(len,CLASSES.values()))


def family(obj):
    return REVERSE.get(obj.name.casefold() if obj.name else "","other")


def origin(calls):
    assert calls
    groups={family(a) for a in calls}
    return next(iter(groups)) if len(groups)==1 else "combined"


def detail(source,next_call):
    """Count an overlap once per source message, without exposing any key or value."""
    s=Counter()
    for a in source:
        if not a.name or a.name!=next_call.name:
            continue
        group=family(a)
        s[group+"_name"]=1
        if group not in ("change","shell") or a.target is None or not next_call.target:
            continue
        keys=("command",) if group=="shell" else ("file_path","path")
        if a.target[0] not in keys or a.target[0]!=next_call.target[0]:
            continue
        s[group+"_available"]=1
        if a.target!=next_call.target:
            continue
        s[group+"_target"]=1
        key=a.target[0]
        left={k:v for k,v in a.x.items() if k!=key}
        right={k:v for k,v in next_call.x.items() if k!=key}
        if old.equal(left,right):
            assert a.wire==next_call.wire
            s[group+"_full"]=1
        else:
            assert a.wire!=next_call.wire
    return s


def missing(earlier,later):
    bad=set()
    sides=set()
    for a in earlier:
        for b in later:
            if a.name!=b.name or not a.name:
                continue
            for side,call in zip(("earlier","later"),(a,b),strict=True):
                if call.wire is None:
                    bad.add("empty" if type(call.x) is dict and not call.x else "other")
                    sides.add(side)
    assert bad and sides
    return ("other" if "other" in bad else "empty","both" if len(sides)==2 else next(iter(sides)))


def audit(row,sid,counts,marked,episodes,per_session):
    frame,seq=project(row)
    if frame!="alternating":
        return
    by_id,batches,outcomes=old.indexes(row["messages"],seq)
    groups=defaultdict(list)
    positive=defaultdict(list)
    for i,(j,status) in outcomes.items():
        a=by_id[i]
        unit=family(a)
        counts[unit][status]+=1
        if status=="attributed":
            groups[j].append(a)
            positive[a.j].append(a)
            marked[unit].add(sid)
    if not groups:
        return
    j=min(groups)
    k=min(positive)
    # The first recorded result may in principle correspond to a later proposed action.
    # Count an ordering difference if the earliest positive batches are different.
    start=min(a.j for a in groups[j])
    exposed=[i for i in batches if i<j]
    assert [i for i in exposed if i in positive]==[exposed[-1]]==[k]
    per_session["marked_sessions"]+=1
    per_session["marked_results"]+=len(groups)
    per_session["marked_proposals"]+=len(positive)
    per_session["ordered_different"]+=start!=k
    per_session["first_result_approval"]+=origin(groups[j])=="approval"
    per_session["first_proposal_approval"]+=origin(positive[k])=="approval"
    per_session["first_batch_approval"]+=origin(batches[k])=="approval"
    per_session["proposal_approval"]+=sum(origin(v)=="approval" for v in positive.values())
    per_session["batch_approval"]+=sum(origin(batches[pos])=="approval" for pos in positive)
    for j,source in groups.items():
        span,first,boundary=old.ordered(j,seq)
        event=dict(kind=origin(source),tier="pure" if seq[j][1]=="result" else "mixed",
                   reached=bool(span),metric=None,fields=None,missing=None)
        if span:
            assert first<boundary
            proposals=[o for a in span for o in batches[a]]
            event["metric"]=old.compare(source,proposals[:1])
            event["fields"]=detail(source,proposals[0])
            if old.compare(source,proposals)["status"]=="missing_input":
                event["missing"]=missing(source,proposals)
        episodes.append(event)


def partitions(data):
    # Withhold small groups and differences that reveal a single case.
    strata=Counter(r["kind"] for r in data)
    if min(strata.values(),default=0)>=5:
        return [(k,[r for r in data if r["kind"]==k]) for k in sorted(strata)]
    n=strata["approval"]
    if min(n,len(data)-n)>=5:
        return [(k,[r for r in data if (r["kind"]=="approval")==test])
                for k,test in (("approval",True),("not_all_approval",False))]
    return [("pooled",data)]


def summarize(counts,marked,episodes,per_session):
    calls=[]
    for unit in CLASSES:
        s=counts[unit]
        n=sum(s.values())
        assert n>=5
        calls.append(dict(family=unit,n=n,marked_sessions=len(marked[unit]),
                     **{k:s[k] for k in (*old.GROUPS,"clear","unknown")}))
    assert len(episodes)==142 and sum(r["reached"] for r in episodes)==91
    assert sum(r["attributed"] for r in calls)==144
    assert sum(r["n"] for r in calls)==54582
    tables=[]
    missing_rows=[]
    fields=[]
    for tier in old.TIERS:
        selected=[r for r in episodes if r["tier"]==tier]
        reached=[r for r in selected if r["reached"]]
        for frame,rows in (("all",selected),("first",reached)):
            for k,group in partitions(rows):
                s=Counter()
                if frame=="first":
                    for r in group:
                        z=r["metric"]
                        s["same"]+=z["name"]
                        s["target"]+=z["target"]
                        s["exact"]+=z["status"]=="exact"
                tables.append(dict(tier=tier,frame=frame,origin=k,n=len(group),
                        **{x:s[x] if frame=="first" and len(group)>=5 else None for x in ("same","target","exact")}))
        hidden=[r for r in reached if r["missing"]]
        err=Counter()
        for r in hidden:
            err.update(r["missing"])
            err["approval"]+=r["kind"]=="approval"
        assert err["empty"]+err["other"]==err["earlier"]+err["later"]+err["both"]==len(hidden)
        missing_rows.append(dict(tier=tier,n=len(hidden),**{k:err[k] if len(hidden)>=5 else None
                             for k in ("empty","other","earlier","later","both","approval")}))
        for k in ("shell","change"):
            data=[r["fields"] for r in reached]
            n=sum(z[k+"_name"] for z in data)
            available=sum(z[k+"_available"] for z in data)
            target=sum(z[k+"_target"] for z in data)
            full=sum(z[k+"_full"] for z in data)
            assert n>=available>=target>=full
            # Avoid releasing named comparison details for rare conditional groups.
            fields.append(dict(tier=tier,family=k,n=n,available=available if n>=5 else None,
                           target=target if available>=5 else None,full=full if target>=5 else None))
    first=("marked_sessions marked_results marked_proposals ordered_different first_result_approval "
           "first_proposal_approval first_batch_approval proposal_approval batch_approval").split()
    assert per_session["marked_sessions"]==85 and per_session["marked_results"]==142
    return dict(calls=calls,messages=tables,missing=missing_rows,fields=fields,
                chronology=[{k:per_session[k] for k in first}])


def compute():
    jobs=inventory()
    counts=defaultdict(Counter)
    marked=defaultdict(set)
    per_session=Counter()
    episodes=[]
    c=Counter()
    flow=defaultdict(Counter)
    observed=defaultdict(list)
    sid=0
    for j,job in enumerate(jobs):
        raw=get(job["url"])
        if not valid(raw,job):
            raise RuntimeError("Release integrity mismatch.")
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            for line in stream:
                if line.strip():
                    sid+=1
                    row=json.loads(line)
                    old.episode(row,sid,c,flow,observed)
                    audit(row,sid,counts,marked,episodes,per_session)
                    del row
        del raw,line
        print("Checked open file",j+1,len(jobs),flush=True)
    assert inventory()==jobs and sid==2000
    for name,rows in old.summarize(flow,observed,c).items():
        verify_data("repeat_"+name,rows)
    return summarize(counts,marked,episodes,per_session)


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Enable assertions. Use --compute, --verify-source or no arguments.")
    tables=compute() if args else load(DEST)
    if args==["--compute"]:
        DEST.parent.mkdir(exist_ok=True,parents=True)
        if DEST.exists():
            assert load(DEST)==tables
        save(DEST,tables)
    for name,rows in tables.items():
        if args==["--verify-source"]:
            verify_data("origins_"+name,rows)
        else:
            save_csv("origins_"+name,rows)
    print("Marker origins, aggregate rows",sum(map(len,tables.values())),flush=True)
