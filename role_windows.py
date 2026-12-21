"""Protocol 21B. A structural calculation on typed message positions only.

Each compressed release shard is verified before decoding in memory.
Only pooled indicators and distances survive a session.
"""
from collections import Counter,defaultdict
import csv
from hashlib import sha256
import gzip
import io
import json
import math
from statistics import mean
import sys

from outside_panel import save_csv
from sources import P, get, load, save, valid
from trajector import inventory

ROOT=P/"phase2"/"role_counts.json"
LIMITS=(1,2,4,8,16,32,64,128,"all")
SETS=("alternating","excluded")
ANCHORS=("possible","text")
TYPES=("result","text","mixed","other")
BANDS=(1,2,3,4,8,16,32,64,128,256,512,1024,2048,4096)
NAMES=("sessions","deciding","user","assistant","system","tool","unknown","result","text",
       "mixed","other","proposals","windows","parallel","in_parallel","max_session")
LINKS=("parentId","parent_id","parentUuid","isSidechain","is_branch","branch_id","isMeta","isSynthetic")


def project(row):
    """Yield a small role alphabet. Do not search strings or access any arguments."""
    messages=row["messages"]
    assert isinstance(messages,list) and messages
    valid_stream=not any(row.get(field) for field in LINKS)
    timeline=[]
    for j,r in enumerate(messages):
        assert isinstance(r,dict)
        role=r.get("role")
        valid_stream&=role==("user" if j%2==0 else "assistant") and not any(r.get(k) for k in LINKS)
        body=r["content"]
        if isinstance(body,str):
            types=["text"]
        else:
            assert isinstance(body,list) and all(isinstance(b,dict) for b in body)
            types=[part.get("type") for part in body]
        assert not ("tool_use" in types and role!="assistant")
        assert not ("tool_result" in types and role!="user")
        if role=="user":
            if types and set(types)=={"tool_result"}:
                category="result"
            elif types and set(types)=={"text"}:
                category="text"
            elif "tool_result" in types:
                category="mixed"
            else:
                category="other"
            timeline.append(("user",category))
        elif role=="assistant":
            timeline.append(("assistant",types.count("tool_use")))
        else:
            timeline.append((role if role in ("system","tool") else "unknown",0))
    return "alternating" if valid_stream else "excluded",timeline


def scan(timeline):
    """Forward pass, with zero for missing and 1 for nearest user-role distance."""
    c=Counter(sessions=1)
    history=[]
    last={"possible":0,"text":0}
    windows=[]
    for j,(role,tag) in enumerate(timeline):
        c[role]+=1
        if role=="user":
            history.append(tag)
            c[tag]+=1
            if tag!="result":
                last["possible"]=len(history)
            if tag=="text":
                last["text"]=len(history)
        if role=="assistant" and tag:
            c["windows"]+=1
            c["proposals"]+=tag
            c["parallel"]+=tag>1
            c["in_parallel"]+=tag if tag>1 else 0
            # A new pair of scalar positions copied at every decision.
            windows.append((j,len(history),last["possible"],last["text"]))
    c["deciding"]=int(bool(windows))
    return c,windows


def backward(timeline,windows):
    """Independently traverse each actual prefix back to both anchors."""
    checked=0
    for j,(role,tag) in enumerate(timeline):
        if role!="assistant" or tag<=0:
            continue
        possible=text=n=0
        for k in range(j-1,-1,-1):
            actor,category=timeline[k]
            if actor=="user":
                n+=1
                if not possible and category in ("mixed","text","other"):
                    possible=n
                if not text and category=="text":
                    text=n
        assert windows[checked]==(j,n,n-possible+1 if possible else 0,n-text+1 if text else 0)
        checked+=1
    assert checked==len(windows)


def distance_summary(dist):
    """Empirical order statistics with nearest rank, on available anchors only."""
    n=sum(dist.values())
    def quantile(x):
        cumulative=0
        for d in sorted(dist):
            cumulative+=dist[d]
            if cumulative>=math.ceil(n*x):
                return d
        return None
    return dict(n=n,p50=quantile(.5),p90=quantile(.9),p95=quantile(.95),p99=quantile(.99),
         maximum=max(dist,default=0),slots=sum(k*v for k,v in dist.items()))


def aggregate(data):
    all_rows=defaultdict(list)
    for frame in SETS:
        c,panels=data[frame]
        all_rows["inventory"].append(dict(frame=frame,**{k:c[k] for k in NAMES}))
        assert c["user"]==sum(c[k] for k in TYPES)
        assert c["windows"]==sum(len(s) for s in panels)
        assert c["proposals"]==c["in_parallel"]+c["windows"]-c["parallel"]
        for ix,kind in enumerate(ANCHORS,2):
            scope=dict(frame=frame,anchor=kind)
            none=sum(w[1]==0 for sess in panels for w in sess)
            missing=sum(w[1]>0 and w[ix]==0 for sess in panels for w in sess)
            # Only integer role distances and ephemeral within-session indices.
            sessions=[[(w[ix],w[1]-w[ix]+1) for w in sess if w[ix]] for sess in panels]
            sessions=[s for s in sessions if s]
            lengths=Counter(d for s in sessions for a,d in s)
            n=sum(lengths.values())
            assert n+missing+none==c["windows"]
            all_rows["distance"].append(dict(**scope,no_user=none,no_anchor=missing,
                sessions=len(sessions),largest=max(map(len,sessions),default=0),**distance_summary(lengths)))
            lo=1
            for b in (*BANDS,None):
                hi=b if b is not None else max(lo,max(lengths,default=0))
                n_band=sum(v for d,v in lengths.items() if lo<=d<=hi)
                all_rows["histogram"].append(dict(**scope,minimum=lo,maximum=b,n=n_band))
                lo=hi+1
            for budget in LIMITS:
                cap=budget if budget!="all" else float("inf")
                lose=sum(v for d,v in lengths.items() if d>cap)
                extra=sum((d-cap)*v for d,v in lengths.items() if d>cap)
                by_session=[]
                by_span=[]
                for s in sessions:
                    run=defaultdict(list)
                    for index,d in s:
                        run[index].append(int(d>cap))
                    by_span.extend(mean(v) for v in run.values())
                    by_session.append((sum(d>cap for a,d in s),len(s)))
                assert sum(v for v,j in by_session)==lose
                leave=[(lose-v)/(n-j) for v,j in by_session if n>j]
                def fmt(x):
                    return None if x is None else format(x,".8f")
                all_rows["budget"].append(dict(**scope,slots=budget,windows=c["windows"],no_user=none,
                     no_anchor=missing,eligible=n,kept=n-lose,lost=lose,extra=int(extra),
                     sessions=len(by_session),spans=len(by_span),rate=fmt(lose/n if n else None),
                     equal_session=fmt(mean(v/j for v,j in by_session) if by_session else None),
                     equal_span=fmt(mean(by_span) if by_span else None),
                     leave_min=fmt(min(leave,default=None)),leave_max=fmt(max(leave,default=None))))
    return all_rows


def compute(compare=False):
    items=inventory()
    data={k:(Counter(),[]) for k in SETS}
    seen=set()
    for part,meta in enumerate(items):
        raw=get(meta["url"])
        if not valid(raw,meta):
            raise ValueError("Size or digest mismatch")
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as reader:
            for b in reader:
                if not b.strip():
                    continue
                row=json.loads(b)
                key,timeline=project(row)
                if key=="alternating":
                    finger=sha256(json.dumps(row["messages"],sort_keys=True).encode()).digest()
                    assert finger not in seen
                    seen.add(finger)
                del row
                c,windows=scan(timeline)
                backward(timeline,windows)
                acc,panels=data[key]
                acc.update(c)
                acc["max_session"]=max(acc["max_session"],c["windows"])
                # No content, action label, session or record key is stored.
                panels.append(windows)
        del raw,b
        print("Role metadata verified",part+1,len(items),flush=True)
    assert inventory()==items
    assert len(seen)==1433
    merged=data["alternating"][0]+data["excluded"][0]
    assert (merged["sessions"],merged["user"],merged["assistant"],merged["proposals"])==(2000,78076,77979,78274)
    assert merged["result"]==64991 and merged["mixed"]==1495
    tables=aggregate(data)
    if compare:
        for k,v in tables.items():
            with open("results/role_"+k+".csv",encoding="utf-8-sig",newline="") as f:
                original=list(csv.DictReader(f))
            rebuilt=[{a:str(b) if b is not None else "" for a,b in z.items()} for z in v]
            assert original==rebuilt,k
        print("Matched all",sum(map(len,tables.values())),"published rows against the pinned public source.")
        return
    if ROOT.exists():
        assert load(ROOT)==tables
    save(ROOT,tables)


def output():
    tables=load(ROOT)
    assert {k:len(v) for k,v in tables.items()}==dict(inventory=2,distance=4,histogram=60,budget=36)
    for k,v in tables.items():
        save_csv("role_"+k,v)
    print("Verified",sum(len(t) for t in tables.values()),"aggregate role rows.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    if sys.argv[1:]==["--compute"]:
        compute()
    elif sys.argv[1:]==["--verify-source"]:
        compute(compare=True)
        raise SystemExit(0)
    elif sys.argv[1:]:
        raise SystemExit("Use --compute, --verify-source or no argument for cached aggregate tables.")
    output()
