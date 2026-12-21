"""Protocol 26. Two-message selectors use metadata only, without attribution labels."""
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import sys

import denial_rules
from design import ci
from outside_panel import save_csv
from recovered import UNWILLING
from role_windows import SETS, project
from sources import P, get, load, save, valid
from trajector import inventory


DEST = P/"phase2"/"feedback_slots.json"
POLICIES = ("recent","text","pinned","error")
ROWS = ("primary","mixed_included")
MEASURES = (
    "sessions windows calls result_blocks unique_join ambiguous missing repeated flagged clear unknown "
    "no_text actor access broad unwilling both attributed attributed_access "
    "user_errors marker_messages marker_pure marker_mixed marked_sessions largest_marked "
    "next_proposal next_user next_mixed next_other next_end no_proposal collapsed targets mixed_target "
    "no_prior_text pure_no_text slots_short before_text after_text"
).split()
COST = ("n slots filled available distinct_available distinct_selected text_absent latest_text two_available two_text new_pair lost_pair "
        "any_error any_result latest_result no_target flagged_no_target").split()


def nonempty(x):
    return x if isinstance(x,str) and x else None


def parts(message):
    body=message["content"]
    return body if isinstance(body,list) else ()


def classify(block):
    """As in 25. The caller has already required a joined, explicitly flagged error."""
    value=block.get("content")
    prefix=""
    if isinstance(value,str):
        prefix=value[:400]
    elif isinstance(value,list):
        for z in value:
            if isinstance(z,dict) and z.get("type")=="text" and isinstance(z.get("text"),str):
                prefix=(prefix+(" " if prefix else "")+z["text"][:400])[:400]
            if len(prefix)>=400:
                break
    hits=denial_rules.classify(prefix)
    unwilling=bool(UNWILLING.search(prefix))
    present=hits["actor"] or unwilling
    return dict(no_text=not prefix,actor=hits["actor"],broad=hits["broad"],access=hits["access"],
                unwilling=unwilling,both=unwilling and hits["actor"],attributed=present,
                attributed_access=present and hits["access"])


def label(messages,c):
    owners=defaultdict(list)
    results=Counter()
    for j,msg in enumerate(messages):
        for b in parts(msg):
            if b.get("type")=="tool_use":
                owners[nonempty(b.get("id"))].append(j)
                c["calls"]+=1
            if b.get("type")=="tool_result":
                results[nonempty(b.get("tool_use_id"))]+=1
    flags=set()
    markers=set()
    for j,msg in enumerate(messages):
        for b in parts(msg):
            if b.get("type")!="tool_result":
                continue
            key=nonempty(b.get("tool_use_id"))
            c["result_blocks"]+=1
            iserror=b.get("is_error") is True
            if iserror:
                flags.add(j)
            if key is None or not owners.get(key) or min(owners[key])>=j:
                c["missing"]+=1
            elif len(owners[key])!=1:
                c["ambiguous"]+=1
            elif results[key]!=1:
                c["repeated"]+=1
            else:
                c["unique_join"]+=1
                if iserror:
                    c["flagged"]+=1
                    hit=classify(b)
                    c.update(hit)
                    if hit["attributed"]:
                        markers.add(j)
                elif b.get("is_error") is False:
                    c["clear"]+=1
                else:
                    c["unknown"]+=1
    c["user_errors"]+=len(flags)
    c["marker_messages"]+=len(markers)
    c["marked_sessions"]+=bool(markers)
    c["largest_marked"]=max(c["largest_marked"],len(markers))
    assert markers<=flags
    return flags,markers


def policies(users,texts,errors):
    """Return observed positions under the cap. No marker, role body or later action input."""
    recent=tuple(users[-2:])
    latest=tuple(texts[-2:])
    pinned=recent
    if latest:
        pinned=tuple(sorted({latest[-1],*([v for v in recent if v!=latest[-1]][-1:])}))
    both=tuple(sorted((latest[-1],errors[-1]))) if latest and errors else pinned
    return dict(recent=recent,text=latest,pinned=pinned,error=both)


def next_events(timeline,markers,c):
    # A new textual turn can intervene before the first tool-bearing message.
    at={}
    for j in sorted(markers):
        assert timeline[j][0]=="user" and timeline[j][1] in ("mixed","result")
        c["marker_pure" if timeline[j][1]=="result" else "marker_mixed"]+=1
        end="end"
        for role,kind in timeline[j+1:]:
            if role=="assistant":
                if kind:
                    end="proposal"
                    break
            elif role=="user":
                if kind!="result":
                    end="mixed" if kind=="mixed" else "user"
                    break
            else:
                end="other"
                break
        c["next_"+end]+=1
        point=next((k for k in range(j+1,len(timeline)) if timeline[k][0]=="assistant" and timeline[k][1]),None)
        if point is None:
            c["no_proposal"]+=1
        else:
            if point in at:
                c["collapsed"]+=1
            at[point]=j
    return at


def check_reverse(timeline,j,flags,selected):
    # A second implementation walking backward without access to target positions.
    users,tx,err=[],[],[]
    for i in range(j-1,-1,-1):
        role,kind=timeline[i]
        if role!="user":
            continue
        users.append(i)
        if kind=="text":
            tx.append(i)
        if i in flags:
            err.append(i)
        if len(users)>=2 and len(tx)>=2 and err:
            break
    first=tx[:1]
    pinned=(first+[v for v in users if v not in first])[:2]
    mixed=first+err[:1] if first and err else pinned
    for pol,answer in zip(POLICIES,(users[:2],tx[:2],pinned,mixed),strict=True):
        assert tuple(sorted(answer))==selected[pol]


def at_window(users,texts,errors,results,choices,target,costs):
    current=set(users)
    truth=set(texts[-2:])
    base=len(truth)==2 and truth<=set(choices["recent"])
    for p,seq in choices.items():
        sel=set(seq)
        assert len(sel)==len(seq)<=2 and sel<=current
        c=costs[p]
        c["n"]+=1
        c["slots"]+=len(sel)
        c["filled"]+=len(sel)==2
        c["available"]+=len(users)
        c["text_absent"]+=not texts
        c["latest_text"]+=bool(texts and texts[-1] in sel)
        c["two_available"]+=len(truth)==2
        hit=len(truth)==2 and truth<=sel
        c["two_text"]+=hit
        c["new_pair"]+=hit and not base
        c["lost_pair"]+=base and not hit
        c["any_result"]+=bool(sel.intersection(results))
        c["latest_result"]+=bool(results and results[-1] in sel)
        has_error=bool(sel.intersection(errors))
        c["any_error"]+=has_error
        c["no_target"]+=target is None
        c["flagged_no_target"]+=has_error and target is None


def one_session(row,session,counters,costs,panels):
    key,timeline=project(row)
    c=counters[key]
    c["sessions"]+=1
    flags,markers=label(row["messages"],c)
    reference=next_events(timeline,markers,c)
    ever={p:set() for p in POLICIES}
    reachable=0
    pending=None
    users,texts,errors,results=[],[],[],[]
    for j,(role,category) in enumerate(timeline):
        if role=="user":
            users.append(j)
            if category=="text":
                texts.append(j)
            if category in ("result","mixed"):
                results.append(j)
            if j in flags:
                errors.append(j)
            if j in markers:
                pending=j
        elif role=="assistant" and category:
            c["windows"]+=1
            assert reference.get(j)==pending
            marker,pending=pending,None
            choices=policies(users,texts,errors)
            check_reverse(timeline,j,flags,choices)
            reachable=len(users)
            for p,seq in choices.items():
                ever[p].update(seq)
            at_window(users,texts,errors,results,choices,marker,costs[key])
            if marker is None:
                continue
            assert marker<j
            c["targets"]+=1
            pure=timeline[marker][1]=="result"
            c["mixed_target"]+=not pure
            if not texts:
                c["no_prior_text"]+=1
                c["pure_no_text"]+=pure
                continue
            if len(users)<2:
                c["slots_short"]+=1
                continue
            assert texts[-1]!=marker
            if pure:
                c["before_text" if marker<texts[-1] else "after_text"]+=1
            scores={p:(texts[-1] in v,marker in v) for p,v in choices.items()}
            assert all(scores[p][0] for p in ("text","error","pinned"))
            assert not scores["text"][1]
            r=dict(cluster=session,scores=scores)
            if pure:
                panels[key,"primary"].append(r)
            panels[key,"mixed_included"].append(r)

    for p,ids in ever.items():
        costs[key][p]["distinct_available"]+=reachable
        costs[key][p]["distinct_selected"]+=len(ids)


def success(r,p):
    return all(r["scores"][p])


def summarize(counters,costs,panels):
    tables=defaultdict(list)
    for frame in SETS:
        c=counters[frame]
        assert set(c)<=set(MEASURES)
        assert c["result_blocks"]==sum(c[k] for k in ("unique_join","repeated","ambiguous","missing"))
        assert c["unique_join"]==c["clear"]+c["flagged"]+c["unknown"]
        assert c["attributed"]==c["actor"]+c["unwilling"]-c["both"]
        assert c["marker_messages"]==c["marker_pure"]+c["marker_mixed"]==sum(v for k,v in c.items() if k.startswith("next_"))
        assert c["marker_messages"]==c["targets"]+c["no_proposal"]+c["collapsed"]
        tables["intake"].append(dict(frame=frame,**{k:c[k] for k in MEASURES}))
        for p in POLICIES:
            s=costs[frame][p]
            assert set(s)<=set(COST)
            assert s["n"]==c["windows"] and s["n"]==s["no_target"]+c["targets"]
            assert s["two_text"]==costs[frame]["recent"]["two_text"]+s["new_pair"]-s["lost_pair"]
            assert s["distinct_selected"]<=s["distinct_available"]<=s["available"]
            assert s["slots"]<=2*s["n"] and s["filled"]*2<=s["slots"]
            tables["cost"].append(dict(frame=frame,policy=p,**{k:s[k] for k in COST}))
        for sample in ROWS:
            rows=panels[frame,sample]
            n=len(rows)
            if sample=="primary":
                assert n==c["before_text"]+c["after_text"]==c["targets"]-c["mixed_target"]-c["pure_no_text"]
            else:
                assert n==c["targets"]-c["no_prior_text"]-c["slots_short"]
            cl=Counter(r["cluster"] for r in rows)
            tag=dict(frame=frame,sample=sample,n=n,sessions=len(cl),largest=max(cl.values(),default=0))
            counts={}
            for p in POLICIES:
                cells=Counter(r["scores"][p] for r in rows)
                counts[p]=cells[True,True]
                tables["joint"].append(dict(**tag,policy=p,both=counts[p],text_only=cells[True,False],
                    marker_only=cells[False,True],neither=cells[False,False]))
            assert counts["pinned"]>=counts["recent"]
            passes=counts["error"]>max(counts["recent"],counts["pinned"]) and all(
                r["scores"]["error"][0] or not r["scores"]["pinned"][0] for r in rows)
            for baseline in POLICIES[:-1]:
                def diff(r):
                    return int(success(r,"error"))-int(success(r,baseline))
                steps=list(map(diff,rows))
                assert sum(steps)==counts["error"]-counts[baseline]
                a,b=ci(rows,diff)
                tables["paired"].append(dict(**tag,baseline=baseline,base=counts[baseline],error=counts["error"],
                    gains=steps.count(1),losses=steps.count(-1),net=sum(steps),lower95=a,upper95=b,
                    criterion=(("pass" if passes else "fail") if n else "inconclusive")
                    if frame=="alternating" and sample=="primary" else "secondary"))
    return dict(tables)


def compute():
    media=inventory()
    counts=defaultdict(Counter)
    costs={k:{p:Counter() for p in POLICIES} for k in SETS}
    panels=defaultdict(list)
    session=0
    for j,meta in enumerate(media):
        archive=get(meta["url"])
        if not valid(archive,meta):
            raise ValueError("Release file mismatch")
        with gzip.GzipFile(fileobj=io.BytesIO(archive)) as stream:
            for line in stream:
                if line.strip():
                    session+=1
                    one_session(json.loads(line),session,counts,costs,panels)
        del archive,line
        print("Files checked",j+1,len(media),flush=True)
    assert inventory()==media and session==2000
    for k,n,w,a in (("alternating",1433,45811,54582),("excluded",567,20675,23692)):
        assert (counts[k]["sessions"],counts[k]["windows"],counts[k]["calls"])==(n,w,a)
    assert sum(s["unique_join"] for s in counts.values())==78274
    return summarize(counts,costs,panels)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    args=sys.argv[1:]
    if args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Run --compute, --verify-source or no flags to write summaries from pooled counts.")
    data=compute() if args else load(DEST)
    assert {k:len(v) for k,v in data.items()}==dict(intake=2,cost=8,joint=16,paired=12)
    if args==["--compute"]:
        if DEST.exists():
            assert load(DEST)==data
        DEST.parent.mkdir(exist_ok=True,parents=True)
        save(DEST,data)
    for k,rows in data.items():
        if args==["--verify-source"]:
            with (Path("results")/("feedback_"+k+".csv")).open(encoding="utf-8-sig",newline="") as f:
                assert list(csv.DictReader(f))==[{k:str(v) if v is not None else "" for k,v in r.items()} for r in rows]
        else:
            save_csv("feedback_"+k,rows)
    print("Feedback summaries verified",sum(map(len,data.values())))
