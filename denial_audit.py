"""Protocol 14. Post-action denial signals stay outside every pre-action reader."""
from collections import Counter,defaultdict
import csv
from datetime import datetime
from pathlib import Path
from statistics import median

from denial_rules import classify,FLAGS
from events import records,ancestry
from freeze import verify
from sources import load,P,uid
from transfer import PROJECTS,read_data

FRAME={"pi":("test",7),"tc":("external",19),"mono":("transfer",3),"excel":("transfer",27)}
STOPS=("user","compaction","fork","end","next_hidden","next_visible")


def gap(a,b):
    try:
        def moment(event):
            v=datetime.fromisoformat(event["time"])
            return v if v.utcoffset() is not None else None
        return (moment(b)-moment(a)).total_seconds()
    except (ValueError,OverflowError,TypeError):
        return None


def time_stats(samples):
    usable=[s for s in samples if s is not None and s>=0]
    return dict(n=len(samples),missing=samples.count(None),negative=sum(s is not None and s<0 for s in samples),
        zero=samples.count(0),nonnegative=len(usable),
        min_seconds=round(min(usable),3) if len(usable)>=3 else None,
        median_seconds=round(median(usable),3) if len(usable)>=3 else None,
        max_seconds=round(max(usable),3) if len(usable)>=3 else None)


def emitted_after(children,case):
    seen=set()
    current=case
    while True:
        assert current["id"] not in seen
        seen.add(current["id"])
        nxt=children.get(current["id"],[])
        if not nxt:
            return "end",None
        if len(nxt)>1:
            return "fork",None
        e=nxt[0]
        assert e["sid"]==case["sid"] and e["parent"]==current["id"]
        if e["kind"] in ("user","compaction"):
            return e["kind"],None
        if e["kind"]=="tool":
            return ("next_hidden",None) if e["exclude"] else ("next_visible",e)
        current=e


def inspect(row,hit):
    message=row.get("message") or {}
    if not isinstance(message,dict):
        return None
    content=message.get("content",[])
    groups=[message] if message.get("role")=="toolResult" else [
        x for x in content if isinstance(x,dict) and x.get("type")=="tool_result"
    ] if isinstance(content,list) else []
    chosen=[]
    for part in groups:
        k=part.get("toolCallId",part.get("tool_use_id"))
        if k and uid(hit["sid"],k)==hit["call"] and part.get("isError",part.get("is_error")):
            chosen.append(part)
    if len(chosen)!=1:
        return None
    # This is exactly the representation and cutoff used by events.parse.
    codes=classify(str(chosen[0].get("content",""))[:400])
    return codes if codes["broad"] else None


def denial_frame(source,events,hits,accepted):
    files=load(P/(source+"_files.json"))
    index={e["id"]:e for e in events}
    children=defaultdict(list)
    by_session=defaultdict(list)
    for e in events:
        if e["parent"]:
            children[e["parent"]].append(e)
    for h in hits:
        by_session[h["sid"]].append(h)
    audit=Counter()
    times=[]
    for sid,items in by_session.items():
        path=P/source/sid
        lines=read_data(path,files[sid]) if source in PROJECTS else records(source,path)
        for result in items:
            call=index[result["for_id"]]
            assert call["kind"]=="tool" and call["sid"]==sid and call["call"]==result["call"]
            assert call["id"] in {x["id"] for x in ancestry(index,result)}
            assert [result["id"],"possible_denial"] in call["outcome"]
            audit["overlap"]+=call["id"] in accepted
            audit["original_hidden"]+=bool(call["exclude"])
            audit["source_order"]+=call["order"]<=result["order"]
            times.append(gap(call,result))
            flags=inspect(lines[result["order"]],result)
            if flags is not None:
                audit["verified"]+=1
                for name in FLAGS:
                    audit[name]+=flags[name]
                actor,access=flags["actor"],flags["access"]
                category="both" if actor and access else "actor_only" if actor else "access_only" if access else "neither"
                audit[category]+=1
            else:
                audit["unverified"]+=1
            stop,follow=emitted_after(children,result)
            audit[stop]+=1
            if not call["exclude"] and follow is not None:
                assert not follow["exclude"] and follow["sid"]==sid
                assert result["id"] in {x["id"] for x in ancestry(index,follow)}
                audit["comparable"]+=1
                audit["same_operation"]+=call["action"]==follow["action"]
                audit["same_representation"]+=call["text"]==follow["text"]
        del lines
    keys=[r["for_id"] for r in hits]
    assert len(set(keys))==len(hits)  # no repeated calls in these four frozen frames
    assert sum(audit[k] for k in STOPS)==len(keys)==audit["verified"]+audit["unverified"]
    assert audit["verified"]==sum(audit[k] for k in ("actor_only","access_only","both","neither"))
    tags=dict(source=source,signals=len(hits),sessions=len(by_session),calls=len(set(keys)),
        repeat_links=len(keys)-len(set(keys)))
    def counters(keys):
        return {name:audit[name] for name in keys}
    markers=dict(**tags,**counters(["source_order","overlap","verified","unverified","actor_only","access_only",
                                   "both","neither",*FLAGS]))
    onward=dict(**tags,**counters(["original_hidden",*STOPS,"comparable","same_operation","same_representation"]))
    elapsed=dict(source=source,window="denial_call_result",**time_stats(times))
    return markers,onward,elapsed


def nominations(source,events,cases):
    idx={e["id"]:e for e in events}
    status=Counter()
    first,second=[],[]
    for c in cases:
        a,u=idx[c["action"]],idx[c["update"]]
        assert u["kind"]=="user" and a["kind"]=="tool"
        assert u["id"] in {p["id"] for p in ancestry(idx,a)}
        first.append(gap(u,a))
        if not a["outcome"]:
            status["none"]+=1
        elif len(a["outcome"])>1:
            status["ambiguous"]+=1
        else:
            result,code=a["outcome"][0]
            b=idx[result]
            assert b["for_id"]==a["id"] and b["status"]==code
            assert a["id"] in {p["id"] for p in ancestry(idx,b)}
            status[code]+=1
            second.append(gap(a,b))
    out=dict(source=source,cases=len(cases),sessions=len({c["sid"] for c in cases}),
        **{k:status[k] for k in ("none","ambiguous","error","possible_denial","result_ok","returned")})
    assert sum(status.values())==len(cases)
    return out,[dict(source=source,window=w,**time_stats(s)) for w,s in (
        ("nominated_update_call",first),("nominated_call_result",second))]


def main():
    verify()
    tables=defaultdict(list)
    for name,(split,n) in FRAME.items():
        events=load(P/f"{name}_events.json")
        cases=[r for r in load(P/f"{name}_{split}_cases.json") if r["tier"]=="clean" and r["kind"]=="tool"]
        accepted={r["action"] for r in cases}
        assert len(accepted)==len(cases)
        hits=[e for e in events if e.get("status")=="possible_denial" and e.get("for_id")]
        assert len(hits)==n
        stats,after,time=denial_frame(name,events,hits,accepted)
        tables["signals"].append(stats)
        tables["paths"].append(after)
        tables["times"].append(time)
        if name!="tc":
            cohort,times=nominations(name,events,cases)
            tables["cohort"].append(cohort)
            tables["times"].extend(times)
    assert sum(e["cases"] for e in tables["cohort"])==14
    for k,rows in tables.items():
        with (Path("results")/("denial_"+k+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Denial signal audit",{k:len(v) for k,v in tables.items()})


if __name__=="__main__":
    main()
