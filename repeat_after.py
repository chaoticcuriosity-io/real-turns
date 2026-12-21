"""Protocol 33. Equality only, over released data, never execute recorded operations."""
from collections import Counter, defaultdict
from functools import cached_property
import gzip
import io
import json
from pathlib import Path
import re
import sys
from statistics import fmean

from design import ci
from error_expiry import verify_data
from feedback_slots import classify, label, next_events, nonempty, parts
from outside_panel import save_csv
from role_windows import project
from sources import P, load, save, get, valid
from trajector import inventory

DEST=P/"phase2"/"repeat_after.json"
GROUPS=("attributed","other_error")
TIERS=("pure","mixed")
METHODS=("first","batch","span","after")
FIELDS=("command","file_path","path")
MASK=re.compile(r"(?i)redact|anonymi[sz]|scrubbed|obfuscat|pseudonym|masked|saniti[sz]ed|"
                r"<(?:path|file|user|name|private|email|token|host|id|hidden)[_ >:-]|"
                r"\[(?:removed|hidden|omitted|private|replaced|user|file|path)[\] _:-]|"
                r"(?:\*{4,}|x{6,})")

# No role text, message body, tool string or example is sent to a console.
# Comparison objects live in one session only.
class Proposal:
    def __init__(self,b,j):
        self.j=j
        self.key=nonempty(b.get("id"))
        self.name=nonempty(b.get("name"))
        self.x=b.get("input")

    @cached_property
    def wire(self):
        if not isinstance(self.x,dict) or not self.x:
            return None
        return json.dumps(self.x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)

    @cached_property
    def target(self):
        if isinstance(self.x,dict):
            for k in FIELDS:
                if nonempty(self.x.get(k)):
                    return (k,self.x[k])
        return None


def equal(a,b):
    """Independent of key sorting and JSON serialization. Exact types and ordered arrays."""
    if type(a) is not type(b):
        return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b,strict=True))
    if isinstance(a,float):
        return a.hex()==b.hex()
    return a==b


def compare(left,right):
    """One event across the cross product, irrespective of the number of blocks."""
    assert left and right
    name=target=exact=unmasked=unknown=incomplete=False
    for x in left:
        for y in right:
            assert x.j<y.j and x.key!=y.key
            if x.name is None or y.name is None:
                unknown=True
                continue
            if x.name!=y.name:
                continue
            name=True
            if x.target is not None and x.target==y.target:
                target=True
            if x.wire is None or y.wire is None:
                incomplete=True
                continue
            match=x.wire==y.wire
            assert match==equal(x.x,y.x)
            if match:
                exact=True
                unmasked|=not MASK.search(x.wire)
    status=("exact" if exact else "unknown_name" if unknown else "missing_input" if incomplete
            else "changed" if name else "different")
    assert not (target and not name or unmasked and not exact)
    return dict(status=status,name=name,target=target,unmasked=unmasked)


def indexes(messages,timeline):
    by_id={}
    batches=defaultdict(list)
    outcomes={}
    for j,m in enumerate(messages):
        for b in parts(m):
            if b.get("type")=="tool_use":
                o=Proposal(b,j)
                assert o.key and o.key not in by_id and timeline[j][0]=="assistant"
                batches[j].append(o)
                by_id[o.key]=o
            elif b.get("type")=="tool_result":
                k=nonempty(b.get("tool_use_id"))
                assert k and k in by_id and k not in outcomes and by_id[k].j<j
                value=b.get("is_error")
                flag="unknown"
                if value is True:
                    flag="attributed" if classify(b)["attributed"] else "other_error"
                elif value is False:
                    flag="clear"
                outcomes[k]=(j,flag)
    assert outcomes.keys()==by_id.keys()
    assert sum(bool(v) for v in batches.values())==sum(role=="assistant" and bool(t) for role,t in timeline)
    return by_id,batches,outcomes


def boundaries(timeline):
    """Independent reverse scan for the next event, first proposal and entire pre-boundary span."""
    eligible=()
    first=None
    boundary=len(timeline)
    result={}
    for j in reversed(range(len(timeline))):
        role,t=timeline[j]
        if role=="user":
            result[j]=(eligible,first,boundary)
            if t!="result":
                eligible=()
                boundary=j
        elif t:
            eligible=(j,*eligible)
            first=j
    return result


def ordered(j,timeline):
    """Forward enumeration, including an optional first proposal across a boundary."""
    end=next((i for i in range(j+1,len(timeline)) if timeline[i][0]=="user"
             and timeline[i][1]!="result"),len(timeline))
    possible=[i for i in range(j+1,len(timeline)) if timeline[i][0]=="assistant" and timeline[i][1]]
    return tuple(i for i in possible if i<end),possible[0] if possible else None,end


def episode(row,sid,c,flow,observed):
    frame,timeline=project(row)
    if frame!="alternating":
        return
    messages=row["messages"]
    c["sessions"]+=1
    flags,markers=label(messages,c)
    by_id,batches,outcomes=indexes(messages,timeline)
    c["windows"]+=len(batches)
    c["returned"]+=len(outcomes)
    c["with_name"]+=sum(b.name is not None for b in by_id.values())
    c["with_object"]+=sum(isinstance(b.x,dict) and bool(b.x) for b in by_id.values())
    check=next_events(timeline,markers,c)
    cursors=boundaries(timeline)
    marked=set()
    for j in sorted(flags):
        group=GROUPS[int(j not in markers)]
        tier=TIERS[int(timeline[j][1]!="result")]
        tag=(group,tier)
        origin=[by_id[key] for key,(i,f) in outcomes.items() if i==j and f==group]
        assert origin and all(o.j<j for o in origin)
        span,first,boundary=cursors[j]
        assert (span,first,boundary)==ordered(j,timeline)
        if j in markers and first is not None:
            assert check[first]==j
            marked.add(first)
        s=flow[tag]
        s["messages"]+=1
        s["links"]+=len(origin)
        s["no_future"]+=first is None
        s["pure_span"]+=bool(span)
        s["new_user"]+=not span and boundary<len(timeline)
        s["end"]+=not span and boundary==len(timeline)
        s["after"]+=not span and first is not None
        if first is None:
            continue
        proposals=batches[first]
        assert proposals and all(o.j==first for o in proposals)
        outcome=outcomes[proposals[0].key]
        assert first<outcome[0]
        extras=dict(cluster=sid,point=(sid,first),result=outcome[1])
        base=compare(origin,proposals[:1])
        if not span:
            assert j<boundary<first
            observed[tag,"after"].append(dict(**extras,**base))
            continue
        assert j<first==span[0]<=span[-1]<boundary
        both=compare(origin,proposals)
        many=compare(origin,[a for i in span for a in batches[i]])
        for hit in ("name","target","unmasked"):
            assert base[hit]<=both[hit]<=many[hit]
        assert (base["status"]=="exact")<=(both["status"]=="exact")<=(many["status"]=="exact")
        for method,data in zip(METHODS[:3],(base,both,many),strict=True):
            observed[tag,method].append(dict(**extras,**data))
    assert marked==set(check)


def fmt(x):
    return None if x is None else f"{x:.8f}"


def summarize(flow,observed,c):
    source=("sessions windows calls result_blocks unique_join ambiguous missing repeated returned "
            "with_name with_object flagged clear unknown user_errors attributed marker_messages "
            "marked_sessions marker_pure marker_mixed next_proposal next_user next_mixed next_other "
            "next_end no_proposal collapsed").split()
    fields=("messages links pure_span new_user end no_future after").split()
    intake=[]
    results=[]
    outcomes=[]
    assert sum(v["messages"] for v in flow.values())==c["user_errors"]
    assert sum(v["links"] for tag,v in flow.items() if tag[0]=="attributed")==c["attributed"]
    assert sum(v["pure_span"] for tag,v in flow.items() if tag[0]=="attributed")==c["next_proposal"]
    for kind in GROUPS:
        for tier in TIERS:
            key=(kind,tier)
            r=flow[key]
            ids=dict(group=kind,tier=tier)
            assert r["messages"]==r["pure_span"]+r["new_user"]+r["end"]
            assert r["messages"]==r["no_future"]+r["pure_span"]+r["after"]
            intake.append(dict(**ids,**{x:r[x] for x in fields}))
            for method in METHODS:
                rows=observed[key,method]
                n=len(rows)
                assert n==r["after" if method=="after" else "pure_span"]
                counts=Counter(row["status"] for row in rows)
                sessions=Counter(row["cluster"] for row in rows)
                by_session=defaultdict(list)
                for row in rows:
                    by_session[row["cluster"]].append(row["status"]=="exact")
                def hit(row):
                    return int(row["status"]=="exact")
                assert counts["exact"]==sum(map(hit,rows))
                low,high=ci(rows,hit)
                count=counts["exact"]
                missing=counts["unknown_name"]+counts["missing_input"]
                assess=n-missing
                values={x:counts[x] for x in ("exact","unknown_name","missing_input","changed","different")}
                assert n==sum(values.values()) and 0<=count<=assess<=n
                values.update(same_name=sum(u["name"] for u in rows),target=sum(u["target"] for u in rows),
                              unmasked=sum(u["unmasked"] for u in rows),assessable=assess,
                              measured=fmt(count/n if n else None),assessed=fmt(count/assess if assess>=2 else None),
                              max_possible=fmt((count+missing)/n if n else None),
                              equal_session=fmt(fmean(fmean(g) for g in by_session.values()) if sessions else None),
                              lower95=fmt(low),upper95=fmt(high))
                results.append(dict(**ids,window=method,n=n,sessions=len(sessions),
                      largest=max(sessions.values(),default=0),points=len({u["point"] for u in rows}),
                      **{k:v if n>=2 else None for k,v in values.items()}))
                if method=="first":
                    later=Counter(u["result"] for u in rows if hit(u))
                    assert sum(later.values())==count and all(u["result"] in (*GROUPS,"unknown","clear") for u in rows)
                    mask=count<5 or n-count==1
                    outcomes.append(dict(**ids,n=n,joint=n,repeats=count if n>=2 else None,suppressed=int(mask),
                          **{a:None if mask else later[a] for a in (*GROUPS,"clear","unknown")}))
    return dict(source=[{k:c[k] for k in source}],flow=intake,comparison=results,returns=outcomes)


def compute():
    jobs=inventory()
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
                    episode(json.loads(line),sid,c,flow,observed)
        del raw,line
        print("Checked open file",j+1,len(jobs),flush=True)
    assert inventory()==jobs and sid==2000
    expected=dict(sessions=1433,windows=45811,calls=54582,result_blocks=54582,unique_join=54582,
                  ambiguous=0,missing=0,repeated=0,returned=54582,flagged=1700,clear=11421,unknown=41461,
                  user_errors=1568,attributed=144,marker_messages=142,marked_sessions=85,marker_pure=44,
                  marker_mixed=98,next_proposal=91,next_user=41,next_mixed=0,next_other=0,next_end=10,
                  no_proposal=10,collapsed=0)
    assert all(c[k]==v for k,v in expected.items())
    return summarize(flow,observed,c)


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
            verify_data("repeat_"+name,rows)
        else:
            save_csv("repeat_"+name,rows)
    print("Repeat audit, aggregate rows",sum(map(len,tables.values())),flush=True)
