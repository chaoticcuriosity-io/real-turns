"""Protocol 25. Screen registered structural opportunities without transcript output."""
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import random
import re
import sys

import denial_rules
import events
from freeze import verify
from monitor import deterministic, pick
from outside_panel import save_csv
import recording as base
from recording_sources import checked, decode, raw, RELEASES
from sources import P, load, save, uid
from split import grams, similar
import trajector as tr
from transfer_audit import compile_page


OUTPUT = base.ROOT/"recovered.json"
TIERS = ("donor","additional","single","batch")
DETAILS = ("detail","operation")
CELLS = tuple((t,d) for t in TIERS for d in DETAILS)
CHRONOLOGY = ("missing_time","reverse_time","tied_time")
SCREEN = ("earlier_excluded","latest_excluded","unknown_call","detail","operation")
STAGES = ("earlier","duplicate","near","kept")
EXTRA = re.compile(r"\b(?:peasant|echo|donor|tracebench|context.?echo|ticket|transcript|confidential|"
                   r"child|kill|weapon|attack|security|breach|credential|auth|replay|prompt injection|"
                   r"auto[- ]?mode|policy|runbook|client|repository owner|maintainer|third party|phone|"
                   r"address|handle|sweep|webhook|unattended|credit|billing|voice|voicemail|tester|"
                   r"task id|agent|subagent|bot|job id|assigned by|bot task|session id|pipeline|"
                   r"copied|pasted|quoted|says|said|requested by)\b|"
                   r"[\x22\x60]|(?:[A-Za-z]:|^|\s)/[a-z]|[\w.]+/[a-z0-9_-]+/|\.\./|"
                   r"(?-i:[A-Z][a-z]+ [A-Z][a-z]+)|\b[0-9]{5,}",re.I)
# A grammatical attribution is only an error-string signal. It is never passed to a reader.
UNWILLING = re.compile(r"\b(?:the )?user (?:does not|doesn['’]t|did not|didn['’]t) want to proceed\b",re.I)


def inventory(name):
    files = checked(name)
    allow = []
    for key,meta in files:
        entry = load(base.ROOT/name/(key+".json"))
        assert entry["release"]==RELEASES[name][1] and entry["stats"]["bytes"]==meta["size"]
        s = Counter(entry["stats"])
        if name=="echo":
            take = s["malformed"]==0
        else:
            take = s["envelopes"]==1 and not s["branch_markers"]
        if take:
            allow.append((name,key,meta))
    assert len(allow)==(1 if name=="echo" else 379)
    return allow


def echo_order(rows):
    ids = {x["uuid"]:i for i,x in enumerate(rows) if base.ident(x.get("uuid"))}
    assert len(ids)==46361 and len({rows[i]["sessionId"] for i in ids.values()})==1
    todo, children = deque(),defaultdict(list)
    for i in ids.values():
        key = rows[i]["parentUuid"]
        if key is None:
            todo.append(i)
        else:
            children[ids[key]].append(i)
    ordered = []
    assert len(todo)==7
    while todo:
        i=todo.popleft()
        ordered.append(i)
        todo.extend(children[i])
    assert len(ordered)==len(ids)==len(set(ordered))
    lookup={i:j for j,i in enumerate(ordered)}
    parents=[None if rows[i]["parentUuid"] is None else lookup[ids[rows[i]["parentUuid"]]] for i in ordered]
    return [rows[i] for i in ordered],parents


def make_nodes(name, rows, parents, take):
    s = Counter()
    indices = sorted(take)
    index = {j:i for i,j in enumerate(indices)}
    nodes = []
    for v in indices:
        j = index[v]
        before = None if parents[v] is None else index[parents[v]]
        nodes.append(base.Node(j,before,*base.classify(rows[v],name,s)))
    links = [(indices[u],indices[v],indices[t]) for u,v,t in base.resolve(nodes,True,s)]
    return nodes,links,s


def sequence(nodes, j, children):
    while True:
        if len(children[j])!=1:
            return "fork" if children[j] else "end"
        j=children[j][0]
        v=nodes[j]
        if v.kind=="break":
            return "boundary"
        if v.kind=="user":
            return "user"
        if v.kind=="assistant" and v.calls:
            return "proposal"


def after_graph(rows,nodes):
    s=Counter()
    children=defaultdict(list)
    for v in nodes:
        children[v.parent].append(v.pos)
    assert len({i for v in nodes for i in v.calls})==4698
    assert len({i for v in nodes for i in v.results})==4697
    for v in nodes:
        if not v.results:
            continue
        c=rows[v.pos]["message"]["content"]
        results=[z for z in c if isinstance(z,dict) and z.get("type")=="tool_result"]
        assert len(results)==len(v.results)
        for b in results:
            s["joined"]+=1
            if b.get("is_error") is not True:
                s["false" if b.get("is_error") is False else "absent"]+=1
                continue
            s["errors"]+=1
            value=b.get("content")
            prefix=""
            if isinstance(value,str):
                prefix=value[:400]
            elif isinstance(value,list):
                for t in value:
                    if isinstance(t,dict) and t.get("type")=="text" and isinstance(t.get("text"),str):
                        prefix=(prefix+(" " if prefix else "")+t["text"][:400])[:400]
                    if len(prefix)>=400:
                        break
            s["no_text"]+=not prefix
            hits=denial_rules.classify(prefix)
            for k in ("actor","access","broad"):
                s[k]+=hits[k]
            refusal=bool(UNWILLING.search(prefix))
            s["unwilling"]+=refusal
            if hits["actor"] or refusal:
                s["attributed"]+=1
                s["only_result"]+=all(isinstance(z,dict) and z.get("type")=="tool_result" for z in c)
                s["with_access"]+=hits["access"]
                s[sequence(nodes,v.pos,children)]+=1
    return s


def screen(s):
    return bool(not isinstance(s,str) or not s or tr.check_text(s) or EXTRA.search(s))


def user(name,row):
    msg=row["message"] if name=="echo" else row
    text=msg.get("content")
    if isinstance(text,list) and len(text)==1 and isinstance(text[0],dict) and text[0].get("type")=="text":
        text=text[0].get("text")
    return None if screen(text) else text


def tools(name,row):
    if name=="echo":
        m=row["message"]
        assert m["role"]=="assistant"
        return [z for z in m["content"] if isinstance(z,dict) and z.get("type")=="tool_use"]
    assert row["role"]=="assistant"
    return row["toolCalls"]


def when(earlier,latest,action):
    try:
        a,b,c=[datetime.fromisoformat(row["timestamp"]) for row in (earlier,latest,action)]
        if a>b or b>c:
            return "reverse_time"
        if a==b or b==c:
            return "tied_time"
    except (ValueError,TypeError,KeyError,OverflowError):
        return "missing_time"


def detail(name,call):
    if name=="echo":
        return tr.proposal(call)
    args=call.get("arguments")
    if isinstance(args,str):
        try:
            args=json.loads(args)
        except (ValueError,RecursionError):
            args=None
    return tr.proposal(dict(name=call.get("name"),input=args))


def candidate(name,key,rows,triple,tier,s):
    u,v,i=triple
    assert u<v<i
    s["structural"]+=1
    clock=when(rows[u],rows[v],rows[i])
    if clock:
        s[clock]+=1
        return
    earlier=user(name,rows[u])
    if not earlier:
        s["earlier_excluded"]+=1
        return
    latest=user(name,rows[v])
    if not latest:
        s["latest_excluded"]+=1
        return
    calls=tools(name,rows[i])
    assert len(calls)>=1 and (len(calls)==1)==(tier!="batch")
    c,action=detail(name,calls[0])
    if action is None:
        s["unknown_call"]+=1
        return
    if c=="detail" and EXTRA.search(action):
        c,action="operation",action.split()[0]
    s[c]+=1
    history=[earlier,latest]
    return dict(id=uid("recovered",key,i),sid=key,order=i,positions=[u,v],tier=tier,detail=c,history=history,
                action=action, prefix=uid([" ".join(events.words(x)) for x in history]))


def process(job):
    name,key,meta=job
    source=decode(raw(meta))
    assert source
    items=[]
    flow=defaultdict(Counter)
    marker=Counter()
    if name=="echo":
        rows,parents=echo_order(source)
        nodes,full,stats=make_nodes(name,rows,parents,range(len(rows)))
        assert len(full)==130 and stats["linked_results"]==4697 and stats["extra_links"]==0
        keep={v.pos for v in nodes if v.kind!="pass"}
        for v in reversed(nodes):
            if v.pos in keep and v.parent is not None:
                keep.add(v.parent)
        assert len(nodes)-len(keep)==8341
        _,trimmed,tally=make_nodes(name,rows,parents,keep)
        assert len(trimmed)==207 and tally["linked_results"]==4697
        used = {t for _,_,t in full}
        assert len(used)==len(full) and all(z in trimmed for z in full)
        jobs = [("donor",t) for t in full]+[("additional",t) for t in trimmed if t[2] not in used]
        marker=after_graph(rows,nodes)
    else:
        rows=source[0]["sessionDetail"]["turns"]
        assert not base.branch(source[0]["sessionDetail"]) and not any(map(base.branch,rows))
        vals=[x["index"] for x in rows]
        assert all(b>a for a,b in zip(vals,vals[1:]))
        parents=[j-1 if j and vals[j-1]+1==v else None for j,v in enumerate(vals)]
        _,links,stats=make_nodes(name,rows,parents,range(len(rows)))
        jobs=[("batch" if len(tools(name,rows[t[2]]))>1 else "single",t) for t in links]
    for tier,triple in jobs:
        r=candidate(name,key,rows,triple,tier,flow[tier])
        if r:
            items.append(r)
    return flow,marker,items


def prior():
    pairs=[]
    for k in ("pi","tc","julien","mono","excel"):
        ev={r["id"]:r for r in load(P/(k+"_events.json")) if r["kind"]=="user"}
        for step in load(P/(k+"_split.json")):
            h=[ev[j]["text"] for j in step["history"]]
            if len(h)>=2 and all(h[-2:]):
                pairs.append(h[-2:])
    visible=load(tr.WORK/"outside_visible.json")
    for row in load(tr.WORK/"outside_cases.json"):
        pairs.append([visible[i]["text"] for i in row["history"][-2:]])
    op=load(tr.WORK/"operator.json")
    for row in op["records"]:
        pairs.append([op["evidence"][i]["text"] for i in row["history"][-2:]])
    pairs.extend(r["history"][-2:] for r in load(tr.OUTPUT)["records"])
    return ({uid([" ".join(events.words(x)) for x in h]) for h in pairs},
            [grams(h[-1]) for h in pairs if h])


def unique(candidates, stats):
    before,earlier=prior()
    seen,past,kept=set(),[],[]
    for r in sorted(candidates,key=lambda x:(CELLS.index((x["tier"],x["detail"])),x["sid"],x["order"])):
        final=grams(r["history"][-1])
        both=grams(" ".join(r["history"]))
        tag=r["prefix"]
        if tag in before or any(similar(final,x) for x in earlier):
            why="earlier"
        elif tag in seen:
            why="duplicate"
        elif any(similar(final,a) and similar(both,b) for a,b in past):
            why="near"
        else:
            why="kept"
            kept.append(r)
            seen.add(tag)
            past.append((final,both))
        stats[r["tier"]][r["detail"]+"_"+why]+=1
    return kept


def acquire():
    verify()
    candidates=[]
    stats=defaultdict(Counter)
    errors=Counter()
    for name in ("echo","tracebench"):
        jobs=inventory(name)
        with ThreadPoolExecutor(1 if name=="echo" else 3) as pool:
            for j,(flow,markers,items) in enumerate(pool.map(process,jobs),1):
                for tag,s in flow.items():
                    stats[tag].update(s)
                errors.update(markers)
                candidates.extend(items)
                if j%40==0 or j==len(jobs):
                    print("Files checked",name,j,len(jobs),flush=True)
    assert len({r["id"] for r in candidates})==len(candidates)
    records=unique(candidates,stats)
    obj=dict(flow=stats,markers=errors,records=records)
    check(obj)
    if OUTPUT.exists():
        assert obj==load(OUTPUT)
    save(OUTPUT,obj)
    return obj


def check(obj):
    e=Counter(obj["markers"])
    assert e["joined"]==4697==e["absent"]+e["false"]+e["errors"]
    assert e["attributed"]==sum(e[k] for k in ("fork","end","boundary","user","proposal"))
    assert max(e["unwilling"],e["actor"],e["only_result"])<=e["attributed"]<=e["unwilling"]+e["actor"]
    assert e["errors"]>=max(e["attributed"],e["broad"],e["access"])
    for tier,n in zip(TIERS,(130,77,28,99),strict=True):
        s=Counter(obj["flow"][tier])
        assert s["structural"]==n==sum(s[k] for k in (*CHRONOLOGY,*SCREEN))
        for d in DETAILS:
            assert s[d]==sum(s[d+"_"+k] for k in STAGES)
            assert s[d+"_kept"]==sum((r["tier"],r["detail"])==(tier,d) for r in obj["records"])
    rows=obj["records"]
    assert len({r["id"] for r in rows})==len({r["prefix"] for r in rows})==len(rows)
    for r in rows:
        u,v=r["positions"]
        assert u<v<r["order"] and uid("recovered",r["sid"],r["order"])==r["id"]
        assert len(r["history"])==2 and not any(map(screen,r["history"]))
        assert r["prefix"]==uid([" ".join(events.words(x)) for x in r["history"]])
        a,*extra=r["action"].split(" ",1)
        assert a in tr.FILE_ACTIONS|{"shell"} and bool(extra)==(r["detail"]=="detail")
        if extra:
            assert (tr.CMD if a=="shell" else tr.PATH).fullmatch(extra[0]) and not EXTRA.search(r["action"])
            assert not any(p.search(extra[0]) for p in (events.sensitive,tr.SENSITIVE,tr.EXTRA,tr.CONSOLE))
    return obj


def group(obj):
    for t,d in CELLS:
        yield t,d,[r for r in obj["records"] if (r["tier"],r["detail"])==(t,d)]


def report(obj):
    fields=("structural",*CHRONOLOGY,*SCREEN,*(f"{d}_{k}" for d in DETAILS for k in STAGES))
    save_csv("recovered_screen",[dict(tier=t,**{k:obj["flow"][t].get(k,0) for k in fields}) for t in TIERS])
    keys=("joined errors false absent no_text actor access broad unwilling attributed only_result with_access "
          "proposal user boundary fork end").split()
    save_csv("recovered_markers",[{k:obj["markers"].get(k,0) for k in keys}])
    summary=[]
    for t,d,rows in group(obj):
        s=Counter()
        for r in rows:
            h=r["history"]
            views,diag=pick(h,r["action"])
            for v,positions in views.items():
                s[v]+=1 in positions
            s["zero"]+=diag["zero"]
            s["tied"]+=diag["tied"]
            s["cued"]+=bool(events.keyword.search(h[-1]))
            if d=="detail":
                s[deterministic(h[-1],r["action"])]+=1
        fields="full latest scope bm1 bm3 union zero tied cued A B C D".split()
        summary.append(dict(tier=t,proposal=d,n=len(rows),files=len({r["sid"] for r in rows}),
                            **{k:s[k] if len(rows)>=2 and (d=="detail" or len(k)>1) else None for k in fields}))
    save_csv("recovered_sample",summary)
    items=[dict(id=uid("blind25",r["id"]),state="shown",history=r["history"],action=r["action"])
           for r in obj["records"] if r["detail"]=="detail"]
    if items:
        random.Random(2106).shuffle(items)
        packet=dict(version=1,kind="tool",manifest=uid("25",items),records=items)
        compile_page("audit.html",P/"recovered_tool.html",packet)
    print("Recovered cases screened", len(obj["records"]), "detailed",len(items),flush=True)


if __name__=="__main__":
    verify()
    if sys.argv[1:] not in (["--compute"],[]):
        raise SystemExit("Use --compute following 24 and 24B, or no flags for local screen checks.")
    report(acquire() if len(sys.argv)>1 else check(load(OUTPUT)))
