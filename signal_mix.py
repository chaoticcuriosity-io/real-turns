"""Protocol 34. Reproduce existing ranks, then disaggregate the measurement.

Fixed readers use only the original prefix. Outcome joins enter evaluation.
Nothing about a later response enters Ask-first or the proposal-only filter.
"""
from collections import Counter
from dataclasses import replace
import gzip
import io
import json
import sys

import first_signal as g
import forecast
from flag_composition import previous
from error_expiry import verify_data
from marker_origins import REVERSE
from outside_panel import save_csv
from role_windows import project
from sources import P, get, load, save, valid
from trajector import inventory

DEST=P/"phase2"/"signal_mix.json"
FROZEN=("constant","operation","clock","error")
READERS=(*FROZEN,"ask")
RATES=(1,5,10)


def prefix(messages):
    # Read only names in the proposed message. No need for proposal arguments.
    out={}
    for j,m in enumerate(messages):
        if m["role"]!="assistant":
            continue
        names=[]
        for b in g.f.parts(m):
            if b.get("type")=="tool_use":
                name=b.get("name")
                names.append(REVERSE.get(name.casefold() if isinstance(name,str) else "","other"))
        if names:
            out[j]=names
    return out


def pool(cats):
    if "approval" in cats:
        return "ask"
    if any(k in ("change","shell") for k in cats):
        return "action"
    return "other"


def mark(cats):
    if not cats:
        return "unmarked"
    if all(k=="approval" for k in cats):
        return "ask"
    if any(k in ("change","shell") for k in cats):
        return "action"
    return "other"


def labels(messages,offered):
    # Join a marked result to its particular block in the batch. Order
    # comparisons between the same number of records would not suffice.
    origins={}
    found=set()
    marked={k:[] for k in offered}
    for j,m in enumerate(messages):
        i=0
        for b in g.f.parts(m):
            if b.get("type")=="tool_use":
                key=g.f.nonempty(b.get("id"))
                assert key and key not in origins
                origins[key]=(j,offered[j][i])
                i+=1
            elif b.get("type")=="tool_result":
                key=g.f.nonempty(b.get("tool_use_id"))
                assert key and key not in found
                start,kind=origins[key]
                assert start<j
                found.add(key)
                if b.get("is_error") is True and g.f.classify(b)["attributed"]:
                    marked[start].append(kind)
        assert i==len(offered.get(j,()))
    assert set(origins)==found
    independent=forecast.responses(messages,Counter())
    assert set(marked)==set(independent)
    for j,hits in marked.items():
        assert len(hits)==sum(v[2] for v in independent[j])
    return marked


def read():
    jobs=inventory()
    c=Counter()
    groups=Counter()
    data=[]
    sid=0
    for part,job in enumerate(jobs):
        raw=get(job["url"])
        if not valid(raw,job):
            raise RuntimeError("Release integrity mismatch.")
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            for line in stream:
                if not line.strip():
                    continue
                sid+=1
                row=json.loads(line)
                if project(row)[0]!="alternating":
                    continue
                offered=prefix(row["messages"])
                view={j:pool(v) for j,v in offered.items()}
                samples=g.example_stream(row,sid,c)
                marked=labels(row["messages"],offered)
                assert samples
                groups[samples[0].group]+=1
                visible=list(view)[:len(samples)]
                for i,r in zip(visible,samples,strict=True):
                    assert r.observed==int(bool(marked[i]))
                    assert r.operation==g.operations(row["messages"][i])
                    data.append((r,sid,view[i],mark(marked[i])))
                del row,offered,view,marked
        del raw,line
        print("Checked open file",part+1,len(jobs),flush=True)
    assert sid==2000 and inventory()==jobs
    assert sum(groups.values())==c["sessions"]==1433 and c["windows"]==45811 and c["attributed"]==144
    assert len(data)==41061 and sum(r.observed for r,_,_,_ in data)==85
    assert sum(k=="ask" for *_,k in data)==33
    train=[r for r,*_ in data if g.fit_side(r.group)]
    test=[d for d in data if not g.fit_side(d[0].group)]
    for frame,subset in (("fit",train),("test",[r for r,*_ in test])):
        yes,=[row for row in previous("first_split") if row["frame"]==frame]
        assert {k:str(v) for k,v in g.split_summary(frame,groups,subset).items()}==yes
    assert len(train)==25379 and len(test)==15682
    return train,test


def validate(stem,row):
    assert {k:str(v) if v is not None else "" for k,v in row.items()} in previous(stem)


def scoring(train,data):
    test=[r for r,*_ in data]
    y=[r.observed for r in test]
    forecasts={}
    for reader in FROZEN:
        w,info=g.fit(train,reader)
        validate("first_fit",info)
        scores,checks=g.predict(w,test,reader)
        validate("first_scores",checks)
        forecasts[reader]=scores
        for pct in RATES:
            _,ref=g.group_scores("test",reader,pct,y,scores)
            validate("first_rank",ref)
    forecasts["ask"]=[int(p=="ask") for _,_,p,_ in data]
    return forecasts


def disclosure(data):
    """One coarsening for both frames, including the optional exclusion."""
    merge=False
    for frames in (data,[r for r in data if r[2]!="ask"]):
        counts=Counter(r[3] for r in frames if r[3]!="unmarked")
        if min(counts["ask"] or 5,counts["other"] or 5)<5:
            merge=True
    return merge


def analyze(frame,data,scores,tables,merge):
    n=len(data)
    tags={"frame":frame}
    proposal=[r[2] for r in data]
    raw=[r[3] for r in data]
    origin=[("remainder" if merge and k in ("ask","other") else k) for k in raw]
    outcome=("action","remainder") if merge else ("ask","action","other")
    categories=Counter(origin)
    publish=all(categories[k]==0 or categories[k]>=5 for k in outcome)
    sizes=Counter(r[0].group for r in data)
    sources=Counter(r[1] for r in data)
    total=n-categories["unmarked"]
    require_action=publish and categories["action"]>=5
    summary=dict(**tags,n=n,sessions=len(sources),groups=len(sizes),positive=total,
                 ask=proposal.count("ask"),action=proposal.count("action"),other=proposal.count("other"),
                 coarsened=int(merge),components_shown=int(publish))
    tables["frames"].append(summary)
    # No cross table with a cell containing a small group of positive cases.
    for k in ("ask","action","other"):
        use=[i for i,p in enumerate(proposal) if p==k]
        positives=sum(raw[i]!="unmarked" for i in use)
        tables["offers"].append(dict(**tags,kind=k,n=len(use),sessions=len({data[i][1] for i in use}),
              groups=len({data[i][0].group for i in use}),
              unmarked=len(use)-positives if not use or min(len(use),positives or 5)>=5 else None))
    # Complementary suppression applies jointly, before any output.
    if any(r["unmarked"] is None for r in tables["offers"] if r["frame"]==frame):
        for r in tables["offers"]:
            if r["frame"]==frame:
                r["unmarked"]=None
    endpoints={"any":[int(k!="unmarked") for k in origin]}
    if publish:
        endpoints.update({k:[int(v==k) for v in origin] for k in outcome})
    endpoints.update({"offers_"+k:[int(v==k) for v in proposal] for k in ("ask","action","other")})
    # Capacity and score lists cannot depend on the outcome channel being counted.
    for pct in RATES:
        point={}
        fixed={}
        for key,y in endpoints.items():
            cuts={}
            for m in READERS:
                cuts[m],row=g.group_scores(frame,m,pct,y,scores[m])
                fixed.setdefault(m,(cuts[m][0],row["tied"],row["open_slots"]))
                assert fixed[m]==(cuts[m][0],row["tied"],row["open_slots"])
                point[m,key]=cuts[m][1].mean()
                tables["rank"].append(dict(channel=key,**row))
                if frame=="test" and m in FROZEN and key=="any":
                    validate("first_rank",row)
            if not key.startswith("offers_"):
                diff=g.compare(frame,pct,"clock",y,scores,cuts)
                tables["pairs"].append(dict(channel=key,**diff))
                if frame=="test" and key=="any":
                    validate("first_pairs",diff)
                if key=="action" and pct==5 and require_action:
                    rows=[replace(r,observed=hit) for (r,*_),hit in zip(data,y,strict=True)]
                    affected=len({r.group for r in rows if r.observed})
                    result=g.bootstrap(rows,scores,dict(affected_groups=affected),diff)
                    result.pop("criterion")
                    tables["interval"].append(dict(**tags,**result))
        for m in READERS:
            if publish:
                assert point[m,"any"]==sum(point[m,key] for key in outcome)
            assert n*pct//100==sum(point[m,"offers_"+k] for k in ("ask","action","other"))
            if frame=="exclude_ask":
                assert point[m,"any"]==point["constant","any"] or m!="ask"

def compute():
    train,data=read()
    scores=scoring(train,data)
    tables=dict(frames=[],offers=[],rank=[],pairs=[],interval=[])
    merge=disclosure(data)
    analyze("test",data,scores,tables,merge)
    kept=[i for i,d in enumerate(data) if d[2]!="ask"]
    analyze("exclude_ask",[data[i] for i in kept],{k:[v[i] for i in kept] for k,v in scores.items()},tables,merge)
    return {k:v for k,v in tables.items() if v}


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
            verify_data("mix_"+name,rows)
        else:
            save_csv("mix_"+name,rows)
    print("First-signal partitions",sum(map(len,tables.values())),flush=True)
