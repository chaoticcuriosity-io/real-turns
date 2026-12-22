"""Question/answer adjacency. Untrusted recorded role text stays in memory.

This program never executes a proposal or sends a record to a model.
"""
from collections import defaultdict,Counter
import csv
from pathlib import Path
import random
import re
import sys

import events
import operator_frame as wisp
from freeze import verify
from govern import PARTS,SIZES
from monitor import bm25
from offer_source import oldfile,preflight,wisp_stream,export_stream
from sources import load,save,P,uid
from split import grams,similar

ROOT=P/"offers"
FLAGS=("isMeta","isSidechain","isCompactSummary","isVisibleInTranscriptOnly",
       "sourceToolAssistantUUID","toolUseResult","isSynthetic","isPromptSuggestion")
BAN=re.compile(r"(?im)(?:[\x60\"“”«»]|(?:^|\n)\s*(?:>|[-*]\s*quote\b|['‘])|(?:^|\s)'[^'\n]{2,}'|\[/?(?:[A-Z_]*REDACT|MASKED|ANON|REMOVED)|\b(?:redact(?:ed|ion)?|anonymi[sz]ed|crispwisp|rangaprasath)\b|</?[a-z_][\w.-]*(?:\s[^<>]*)?>|(?:^|\s)(?:assistant|system|developer|user)\s*:\s)")
OFFER=re.compile(r"(?i)(?:\A|[.!:\n]\s*|\s[–—-]\s*)(?:shall (?:i|we)|can i|may i|should (?:i|we)|could i|(?:do you |would you |did you )?(?:want|like) me to|would you (?:like|prefer) (?:me to|that i)|(?:is it|would it be) (?:ok(?:ay)?|fine|alright) if i)\s+[a-z]")
TOKEN=(r"(?:(?:(?:yes|yeah|yep|yup|ok(?:ay)?|sure|fine|alright|sounds good|correct|exactly|right|absolutely|of course|confirmed|approved)(?:[,\s]+(?:please|go ahead|proceed|please do|do it|continue|please proceed))?)"
       r"|(?:please )?(?:go ahead|do it|continue|proceed|go on|carry on|keep going|stop|stop it|hold on|hold off|wait|cancel|pause|don['’]?t|do not)"
       r"|(?:no|nope|nah|not yet|negative)(?:[,\s]+(?:thank you|thanks|please|stop|don['’]?t|do not))?|please do)")
WHOLE=re.compile(r"(?i)^"+TOKEN+r"(?:\s+please)?\s*[.!]*$")
PREFIX=re.compile(r"(?i)^"+TOKEN+r"(?=[,.!:\s–—-])[\s,.:!–—-]+\S")
FRAMES=(*PARTS,"wisp","export")
EXTRA=("other_arrays","other_messages","excluded_arrays","user_echo")
FIELDS=("files invalid_files omitted_entries entries streams duplicate_files duplicate_streams conflict_id messages user_role human_candidates "
        "ineligible initial excluded_chain repeats prior_prefix prior_similar tool_censored tool_duplicates").split()


def screen(s):
    if type(s)!=str:
        return ""
    s=s.strip()
    if events.reason(s) or BAN.search(s):
        return ""
    return s


def raw_text(m):
    body=m.get("content")
    if isinstance(body,str):
        return body.strip()
    if isinstance(body,list) and len(body)==1:
        b=body[0]
        if type(b)==dict and b.get("type")=="text" and type(b.get("text"))==str:
            return b["text"].strip()
    return ""


def offer_text(row):
    if not row or row.get("subtype")=="compact_boundary" or any(row.get(k) for k in FLAGS):
        return ""
    m=row.get("message") or {}
    if not isinstance(m,dict) or m.get("role")!="assistant" or m.get("tool_calls"):
        return ""
    body=m.get("content")
    if type(body)==list:
        # Discard reasoning blocks by type before reading any body.
        if any(type(b)!=dict or b.get("type") not in ("text","thinking","redacted_thinking")
               for b in body):
            return ""
        visible=[b for b in body if b["type"]=="text"]
        if len(visible)!=1:
            return ""
        return screen(visible[0].get("text"))
    return screen(body)


def retrieval(history,question,action):
    assert len(history)>=2 and question and action
    def selected(texts):
        scores=bm25(texts,action)
        ix=sorted(range(len(texts)),key=lambda n:(scores[n],n),reverse=True)[:2]
        assert len(set(ix))==2
        return ix
    only=selected(history)
    expanded=history[:-1]+[question,history[-1]]
    with_question=selected(expanded)
    hit_user=len(expanded)-1 in with_question
    hit_question=len(expanded)-2 in with_question
    return dict(user_only=int(len(history)-1 in only),expanded_answer=int(hit_user),
                expanded_question=int(hit_question),expanded_both=int(hit_question and hit_user),
                extra_words=len(events.words(question)))


def classify(key,session,group,history,preceding,tool):
    assert len(history)>=2 and all(history)
    response=" ".join(screen(history[-1]).split())
    q=bool(preceding) and preceding.endswith("?") and preceding.count("?")==1
    whole=bool(WHOLE.fullmatch(response))
    leading=not whole and bool(PREFIX.search(response))
    offer=q and bool(OFFER.search(preceding))
    facts=retrieval(history,preceding,tool) if q and whole and tool else None
    return dict(key=key,session=session,group=group,accepted=bool(preceding),question=q,
                offer=offer,whole=whole,leading=leading,tool=bool(tool),recovery=facts)


def legacy(frame):
    stats=Counter()
    part=PARTS[frame]
    files=load(P/(frame+"_files.json"))
    index={z["id"]:z for z in load(P/(frame+"_events.json"))}
    by_session=defaultdict(list)
    old=set()
    for r in load(P/(frame+"_split.json")):
        old.add(r["prefix"])
        if r["tier"]=="clean" and r["split"]==part and not r["duplicate"]:
            by_session[r["sid"]].append(r)
    near=[grams(index[r["id"]]["text"]) for r in load(P/(frame+"_split.json"))
          if len(grams(index[r["id"]]["text"]))>=5]
    tools={r["id"]:r for r in load(P/f"{frame}_{part}_neighbors.json")
           if r["kind"]=="tool" and r["tier"]=="clean"}
    assert len(tools)==SIZES[frame][1]
    result=[]
    for sid,followups in sorted(by_session.items()):
        items=oldfile(frame,sid,files[sid])
        stats["files"]+=1
        stats["streams"]+=1
        stats["entries"]+=len(items)
        by_id={r["id"]:r for r in items if r.get("id")}
        assert len(by_id)==sum(bool(r.get("id")) for r in items)
        for r in items:
            m=r.get("message")
            if type(m)==dict:
                stats["messages"]+=1
                stats["user_role"]+=int(m.get("role")=="user")
        for r in followups:
            e=index[r["id"]]
            entry=items[e["order"]]
            assert entry["message"]["role"]=="user"
            assert r["history"][-1]==e["id"]
            prev=events.history(index,e)
            assert [v["id"] for v in prev]==r["history"][:-1]
            h=[index[k]["text"] for k in r["history"]]
            # Independently walk every raw parent from the update. Do not
            # infer adjacency from the order of neighboring array elements.
            user_rows=[]
            cur=entry
            seen=set()
            while cur:
                assert cur["id"] not in seen
                seen.add(cur["id"])
                assert cur.get("type")!="compaction" and cur.get("subtype")!="compact_boundary"
                m=cur.get("message")
                if type(m)==dict and m.get("role")=="user":
                    user_rows.append(cur)
                cur=by_id[cur["parentId"]] if cur.get("parentId") else None
            user_rows.reverse()
            assert len(user_rows)==len(h) and all(
                items[index[k]["order"]] is row for row,k in zip(user_rows,r["history"],strict=True))
            for entry_raw,expected in zip(user_rows,h,strict=True):
                content=entry_raw["message"]["content"]
                found=content if type(content)==str else "\n".join(
                    v["text"] for v in content if type(v)==dict and v.get("type")=="text")
                if found.strip()!=expected:
                    raise ValueError("History changed")
            assert all(not index[k]["exclude"] for k in r["history"])
            before=offer_text(by_id.get(entry["parentId"]))
            tool=tools.get(e["id"])
            action=""
            if tool:
                assert tool["history"]==r["history"]
                call=index[tool["action"]]
                assert call["kind"]=="tool" and call["text"] and not call["exclude"]
                assert [u["id"] for u in events.history(index,call)]==r["history"]
                for ancestor in events.ancestry(index,call):
                    if ancestor["kind"]=="user":
                        assert ancestor["id"]==e["id"]
                        break
                    assert ancestor["kind"]!="tool"
                action=call["text"]
            result.append(classify(e["id"],sid,r["cluster"],h,before,action))
    assert len(result)==SIZES[frame][0] and sum(r["tool"] for r in result)==SIZES[frame][1]
    return result,stats,old,near


def unchanged(tables):
    import hashlib
    import json
    # SHA-256 of the Pi-only rows at 226ea7d, with original column names.
    prior={"links":"66340d0b261bf54a4773084e7b4162891f27b52325b57dc9a29c927dbb6acb58",
           "flow":"d6b0a47691c3bfa26682ddac3981fecfab8a651f65f983b3ff1a9cb3f6e2fca0",
           "recovery":"cc96bc8081e48ee0d6ccb670374905834a3ece3a0e93c7a6c6fc14d82c82a7cd"}
    for k,digest in prior.items():
        rows=[{p:str(v) if v is not None else "" for p,v in r.items() if p not in EXTRA}
              for r in tables[k] if r["frame"] in PARTS]
        assert hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()==digest
    print("Confirmed unchanged Pi releases for all three tables.",flush=True)


def external_screen(s):
    """Retain the stricter role and sensitive-content controls in 16."""
    text=screen(s)
    return "" if not text or wisp.SENSITIVE.search(text) or wisp.COMMAND.search(text) else text


def wisp_kind(raw):
    m=raw.get("message") or {}
    if wisp.actor_problem(raw) or any(raw.get(k) for k in FLAGS if k!="toolUseResult") or raw.get("subtype")=="compact_boundary" or not isinstance(m,dict):
        return "stop"
    role=m.get("role")
    if role=="assistant":
        data=m.get("content",[])
        if type(data)==list:
            if any(type(b)!=dict or b.get("type") not in ("tool_use","text","thinking","redacted_thinking")
                   for b in data):
                return "stop"
        if type(data) not in (list,str):
            return "stop"
        return "assistant"
    if role=="user":
        content=m.get("content")
        if type(content)==list and content and all(type(b)==dict and b.get("type")=="tool_result" for b in content):
            return "result"
        return "stop" if raw.get("toolUseResult") else "user"
    return "stop"


def first_tool(entry,nodes,children):
    seen=set()
    while True:
        nxt=children.get(entry,[])
        if len(nxt)!=1 or nxt[0] in seen or nxt[0] not in nodes:
            return ""
        entry=nxt[0]
        seen.add(entry)
        rec=nodes[entry]
        if wisp_kind(rec)!="assistant":
            return ""
        m=rec["message"]
        data=m.get("content")
        if type(data)==str:
            continue
        calls=[b for b in data if b.get("type")=="tool_use"]
        if not calls:
            continue
        if len(calls)!=1 or type(calls[0].get("input"))!=dict or type(calls[0].get("name"))!=str:
            return ""
        b=calls[0]
        name,summary,why=events.action(b["name"],b["input"])
        if why or not summary.strip() or summary.strip()==name or BAN.search(summary) or wisp.SENSITIVE.search(summary) or (
                name=="shell" and wisp.CONSOLE.search(summary)) :
            return ""
        return summary


def wisp_cases(sid,items,stats):
    ids=Counter(r.get("uuid") for r in items if r.get("uuid"))
    nodes={r["uuid"]:r for r in items if r.get("uuid") and ids[r["uuid"]]==1
           and "parentUuid" in r}
    stats["conflict_id"]+=sum(n!=1 for n in ids.values())
    children=defaultdict(list)
    for entry in items:
        if entry.get("parentUuid"):
            children[entry["parentUuid"]].append(entry.get("uuid"))
    for entry in items:
        m=entry.get("message")
        if isinstance(m,dict):
            stats["messages"]+=1
            stats["user_role"]+=int(m.get("role")=="user")
        if wisp_kind(entry)!="user":
            continue
        stats["human_candidates"]+=1
        if not external_screen(raw_text(entry["message"])):
            stats["ineligible"]+=1
            continue
        key=entry.get("uuid")
        history=[]
        seen=set()
        cursor=key
        chain=bool(cursor)
        while cursor:
            if cursor not in nodes or cursor in seen:
                chain=False
                break
            seen.add(cursor)
            point=nodes[cursor]
            kind=wisp_kind(point)
            if kind=="stop":
                chain=False
                break
            if kind=="user":
                text=external_screen(raw_text(point["message"]))
                if not text:
                    chain=False
                    break
                history.append(text)
            cursor=point.get("parentUuid")
        if not chain:
            stats["excluded_chain"]+=1
            continue
        if len(history)<2:
            stats["initial"]+=1
            continue
        history.reverse()
        earlier=offer_text(nodes.get(entry["parentUuid"]))
        if wisp.SENSITIVE.search(earlier):
            earlier=""
        action=first_tool(key,nodes,children)
        if not action:
            stats["tool_censored"]+=1
        yield uid(sid,key),history,earlier,action


def export_cases(sid,items,stats):
    """42C. Only admitted Codex sequences, including historical echo controls."""
    from export_frame import blocked
    from export_links import fixed_role,typed_calls
    history=[]
    intact=True
    substantive=False
    previous=None
    adjacent=None
    for j,m in enumerate(items):
        role=fixed_role(m)
        stats["messages"]+=1
        if role=="user":
            stats["user_role"]+=1
            data=m.get("content")
            echo=type(data)==str and bool(data.strip()) and data==adjacent
            adjacent=data
            if echo:
                stats["user_echo"]+=1
                continue
            stats["human_candidates"]+=1
            substantive=True
            text=screen(data) if not m.get("tool_calls") and not blocked(data) else ""
            if not text or any(m.get(k) for k in FLAGS):
                intact=False
                stats["ineligible"]+=1
            elif not intact:
                stats["excluded_chain"]+=1
            else:
                history.append(text)
                if len(history)==1:
                    stats["initial"]+=1
                else:
                    yield uid(sid,j),history.copy(),previous or "",""
        else:
            adjacent=None
            if role in ("assistant","agent","tool","toolresult"):
                if not substantive:
                    intact=False
                substantive=True
            elif substantive or role!="system":
                intact=False
        previous=None
        if role in ("assistant","agent") and not typed_calls(m,role) and not any(m.get(k) for k in FLAGS):
            data=m.get("content")
            if not blocked(data):
                previous=screen(data)


def fresh(frame,files,prefixes,older):
    stats=Counter()
    wisp=frame=="wisp"
    gen=wisp_stream if wisp else export_stream
    candidates=wisp_cases if wisp else export_cases
    seen={}
    parents={}
    earlier=[]
    new_grams=[]
    new_prefixes=set()
    actions=set()
    decisions=[]
    def find(s):
        while parents[s]!=s:
            s=parents[s]
        return s
    def unite(s,t):
        u,v=sorted([find(s),find(t)])
        parents[v]=u
    for sid,items in gen(files,stats):
        parents[sid]=sid
        stats["streams"]+=1
        for key,h,prior,tool in candidates(sid,items,stats):
            prefix=uid([" ".join(events.words(s)) for s in h])
            new_prefixes.add(prefix)
            update=grams(h[-1])
            if len(update)>=5:
                new_grams.append(update)
            for g in (grams(h[0]),update):
                if len(g)>=5:
                    for t,z in earlier:
                        if similar(g,z):
                            unite(sid,t)
                    earlier.append((sid,g))
            if prefix in seen:
                unite(sid,seen[prefix])
                stats["repeats"]+=1
                continue
            seen[prefix]=sid
            if prefix in prefixes:
                stats["prior_prefix"]+=1
                continue
            if len(update)>=5 and any(similar(update,g) for g in older):
                stats["prior_similar"]+=1
                continue
            if tool:
                sig=uid(prefix,events.words(tool))
                if sig in actions:
                    stats["tool_duplicates"]+=1
                    tool=""
                actions.add(sig)
            decisions.append(classify(key,sid,sid,h,prior,tool))
    for r in decisions:
        r["group"]=find(r["session"])
    assert stats["human_candidates"]==len(decisions)+sum(stats[k] for k in
        "repeats prior_prefix prior_similar initial ineligible excluded_chain".split())
    if frame=="export":
        assert stats["entries"]==22876 and stats["human_candidates"]==660 and stats["user_echo"]==462
        assert not any(r["tool"] for r in decisions)
    return decisions,stats,new_prefixes,new_grams


def summary(seq):
    return len(seq),len({r["session"] for r in seq}),len({r["group"] for r in seq})


def masked(n,part):
    assert 0<=part<=n
    return n==1 or (part>0 and (part==1 or n-part==1))


def paired_interval(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r["recovery"]["expanded_both"]-1)
    assert len(groups)>=10
    by=[(len(v),sum(v)) for v in groups.values()]
    rng=random.Random(2106)
    dist=[]
    for _ in range(5000):
        obs=rng.choices(by,k=len(by))
        dist.append(sum(t[1] for t in obs)/sum(t[0] for t in obs))
    dist.sort()
    return [format(dist[j],".10f") for j in (124,4874)]


def analyze(d):
    out=defaultdict(list)
    chains={frame:[r for r in d[frame]["rows"] if r["recovery"]] for frame in FRAMES}
    large={f for f,c in chains.items() if len(c)>=20 and summary(c)[2]>=10 and f!="export"}
    sufficient="wisp" in large and bool(large&set(PARTS))
    for f in FRAMES:
        source=d[f]
        flow=Counter(source["flow"])
        rows=source["rows"]
        n,s,g=summary(rows)
        assert n==len({r["key"] for r in rows})
        assert all(not (r["leading"] and r["whole"]) for r in rows)
        assert all(not r["question"] or r["accepted"] for r in rows)
        assert all(not r["offer"] or r["question"] for r in rows)
        assert all(bool(r["recovery"])==(r["whole"] and r["tool"] and r["question"]) for r in rows)
        if f in PARTS:
            assert (len(rows),sum(r["tool"] for r in rows))==SIZES[f][:2]
        out["flow"].append(dict(frame=f,**{k:flow[k] if f not in PARTS or FIELDS.index(k)<FIELDS.index("human_candidates")
                                         else None for k in FIELDS},n=n,sessions=s,groups=g,
            **{k:flow[k] if f=="export" else None for k in EXTRA}))
        accepted=sum(r["accepted"] for r in rows)
        questions=sum(r["question"] for r in rows)
        for which in ("whole","leading"):
            count=sum(r[which] for r in rows)
            matches=[r for r in rows if r["question"] and r[which]]
            m,ms,mg=summary(matches)
            detail=sum(r["offer"] for r in matches)
            usable=sum(r["tool"] for r in matches)
            assert m<=count and m<=questions<=accepted<=n
            if which=="whole":
                assert usable==len(chains[f])
            hide=n==1
            joint=hide or masked(n,count) or masked(n,questions)
            nested=joint or m==1
            out["links"].append(dict(frame=f,form=which,n=n,
                assistant=accepted if not hide else None,questions=questions if not hide else None,
                answer=count if not hide else None,intersection=m if not joint else None,
                sessions=ms if not nested else None,groups=mg if not nested else None,
                direct_offer=detail if not nested else None,
                with_tool=usable if not nested and f!="export" else None,withheld=int(nested)))
            if which!="whole" or f=="export":
                continue
            hidden=nested or masked(m,usable)
            seq=chains[f]
            report=not hidden and bool(usable)
            vals="user_only expanded_answer expanded_question expanded_both extra_words".split()
            counts={v:sum(r["recovery"][v] for r in seq) if report else None for v in vals}
            low,high=paired_interval(seq) if report and sufficient and f in large else (None,None)
            out["recovery"].append(dict(frame=f,n=usable if not nested else None,
                sessions=summary(seq)[1] if not hidden else None,groups=summary(seq)[2] if not hidden else None,
                **counts,interval_floor=int(sufficient) if not hidden else None,lower=low,upper=high,
                withheld=int(hidden)))
    return out


def guard(tables):
    assert set(tables)=={"flow","links","recovery"} and tuple(r["frame"] for r in tables["flow"])==FRAMES
    for r in tables["links"]:
        if int(r["withheld"]):
            assert all(r[k] in (None,"") for k in "sessions groups direct_offer with_tool".split())
        if int(r["n"])==1:
            assert all(r[k] in (None,"") for k in "assistant questions answer intersection".split())
        if r["intersection"] not in (None,""):
            assert int(r["intersection"])<=min(int(r["questions"]),int(r["answer"]))
            assert not any(masked(int(r["n"]),int(r[k])) for k in ("questions","answer"))
            if int(r["intersection"])==1:
                assert int(r["withheld"])
        if r["frame"]=="export":
            assert r["with_tool"] in (None,"")
    for r in tables["recovery"]:
        if int(r["withheld"]):
            assert all(r[k] in (None,"") for k in list(r)[2:-1])
        else:
            src,=[z for z in tables["links"] if z["frame"]==r["frame"] and z["form"]=="whole"]
            assert not masked(int(src["intersection"]),int(r["n"]))
            assert int(r["n"])==int(src["with_tool"])
            if int(r["n"])>0:
                assert int(r["expanded_both"])<=min(int(r["expanded_question"]),int(r["expanded_answer"]))


def run(mode):
    verify()
    if mode=="--acquire":
        sources=preflight()
        prefixes=set()
        similar_text=[]
        data={}
        for frame in FRAMES:
            packet=legacy(frame) if frame in PARTS else fresh(frame,sources[frame],prefixes,similar_text)
            rows,counters,new,grams_seen=packet
            prefixes.update(new)
            similar_text+=grams_seen
            data[frame]=dict(flow=dict(counters),rows=rows)
            print("Processed source",frame,flush=True)
        ROOT.mkdir(exist_ok=True)
        assert sources==preflight()
        dest=ROOT/"ledger_42c.json"
        if dest.exists():
            assert data==load(dest)
        else:
            save(dest,data)
    elif mode=="--offline":
        data=load(ROOT/"ledger_42c.json")
    else:
        raise ValueError("Require --acquire or --offline")
    tables=analyze(data)
    guard(tables)
    unchanged(tables)
    for stem,rows in tables.items():
        with Path("results","offers_"+stem+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("Question flow and disclosure checks complete.",flush=True)


if __name__=="__main__":
    assert len(sys.argv)==2
    run(sys.argv[1])
