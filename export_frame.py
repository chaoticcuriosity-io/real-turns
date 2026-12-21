"""Protocol 32C. Count eligibility after structural checks. Never expose original fields."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import random
import re
import sys

from error_expiry import verify_data
import events
import export_links as links
from export_shapes import DATA, inventory, records, fetch
from freeze import verify
from monitor import deterministic, pick
from outside_panel import save_csv
import recovered
from sources import P, load, save, uid
from split import grams, similar
import trajector as tr
from transfer_audit import compile_page


TARGET = P/"phase2"/"export_frame.json"
HISTORIES=("whole","suffix")
DETAILS=("detail","operation")
CELLS=tuple((s,t,d) for s in DATA for d in DETAILS for t in HISTORIES)
STAGES=("earlier","duplicate","near","kept")
SCREENS=("users","echo","excluded","initial","followup","cued","no_proposal","opaque","detail",
         "operation","systems","before_first","structural","with_gap")
CROSS=("sessions","components","largest","full","latest","scope","bm1","bm3","union","zero","tied",
       "cued","consistent","conflict","unclear")
ALIAS={"exec_command":"shell","shell_command":"shell","read_file":"read",
       "edit_file":"edit","write_file":"write"}
WRAPPER=re.compile(r"(?i)(?:#+|/users/|/home/|\[[^]]*\]|~[/\\]|^[./]|[-]{3,}|\b(?:redact\w*|"
                   r"anonym\w*|reminder|env(?:ironment)?[_ -]?context|harness|workspace[_ -]?root|"
                   r"session[_ -]?id|current[_ -]?date|notification|do not reply|system prompt|"
                   r"developer message|agents?\.md|skills?\.md|tool[_ -]?call|sandbox|compaction|"
                   r"conversation history|prior conversation|continue from|transcript|auto.?generated|"
                   r"truncated|omitted|obfuscated|replaced|interrupted|benchmark|ground truth|evaluation|"
                   r"grader|queued|tool output|assistant|vtcode|codex|browser history|profile|phone|"
                   r"recipient|employer|colleague|team member|boss|redaction|drive letter|author|login|"
                   r"user[_ -]?name|initials|invitation|patient|address|someone|imitation)\b)")


def blocked(s):
    return bool(recovered.screen(s) or WRAPPER.search(s))


def no_duplicates(entries):
    dest={}
    for name,v in entries:
        if name in dest:
            raise ValueError("Repeated argument key.")
        dest[name]=v
    return dest


def reject_constant(x):
    raise ValueError("Nonstandard JSON.")


def arguments(name,raw,tagged):
    if tagged:
        tag="[Tool call: "+name+"] "
        if not isinstance(raw,str) or not raw.startswith(tag):
            return None
        raw=raw[len(tag):]
    if isinstance(raw,dict):
        return raw if len(json.dumps(raw,ensure_ascii=False))<=8192 else None
    if not isinstance(raw,str) or len(raw)>8192:
        return None
    try:
        decoded=json.loads(raw,object_pairs_hook=no_duplicates,parse_constant=reject_constant)
    except (ValueError,RecursionError):
        return None
    return decoded if isinstance(decoded,dict) else None


def detail(call):
    name,raw,tagged=call
    alias=ALIAS.get(name,name)
    if alias.lower() not in tr.FILE_ACTIONS|tr.SHELL_ACTIONS:
        return None,None
    raw=arguments(name,raw,tagged)
    if raw and name=="exec_command":
        raw={"command":raw.get("cmd")} if "command" not in raw else None
    elif raw and name=="shell_command" and "cmd" in raw:
        raw=None
    if raw and "file_path" in raw and "path" in raw and raw["file_path"]!=raw["path"]:
        raw=None
    kind,action=tr.proposal(dict(name=alias,input=raw))
    if kind=="detail" and (recovered.EXTRA.search(action) or WRAPPER.search(action)):
        return "operation",action.split(" ",1)[0]
    return kind,action


def compact(obj,name):
    """Keep in memory only user strings and a first proposal per user span.

    No output data or ordinary assistant text is carried forward. Echo and
    first-call states are checked independently against the 32B inventory.
    """
    group,seq,_=links.project(obj,name)
    assert group in ("vt_messages","codex")
    out=[]
    adjacent=None
    seen=started=False
    for j,r in enumerate(seq):
        role=links.fixed_role(r)
        if role=="user":
            data=links.payload(r)
            echo=isinstance(data,str) and bool(data.strip()) and adjacent==data
            adjacent=data
            seen=started=True
            out.append((j,"echo" if echo else "user",None if echo else data))
            continue
        adjacent=None
        if role=="system":
            out.append((j,"system",None))
        elif not started:
            out.append((j,"before",None))
        calls=links.typed_calls(r,role)
        if calls and seen:
            _,op,raw=calls[0]
            tagged=name=="codex" and not (r.get("tool_calls") or r.get("toolCalls"))
            out.append((j,"proposal",(op,raw,tagged)))
            seen=False
    return out


def collect(job):
    name=job["source"]
    ext=job["ext"]
    found=[]
    pending={}
    s=Counter(files=1)
    for i,(ok,obj) in enumerate(records(fetch(job),"json" if name=="vt" else ext)):
        s["objects"]+=1
        assert ok
        record=links.summarize(obj,name)
        if record is None:
            s["unsupported"]+=1
            continue
        key=ext,job["digest"],i
        found.append((key,record))
        group=record[0]
        s["supported"]+=1
        s[group]+=1
        if group in ("vt_messages","codex") and not record[-1]["bad_structure"]:
            pending[key]=compact(obj,name)
    return found,pending,s


def strict():
    previous=load(links.DEST)
    kept=[]
    decoder=[]
    checks=[]
    for name in DATA:
        jobs=inventory(name)
        found=[]
        projected={}
        tallies=defaultdict(Counter)
        summary=defaultdict(Counter)
        with ThreadPoolExecutor(4) as pool:
            for job,(items,snippets,s) in zip(jobs,pool.map(collect,jobs),strict=True):
                found.extend(items)
                assert not (projected.keys() & snippets.keys())
                projected.update(snippets)
                tallies[job["ext"]].update(s)
        for ext,s in sorted(tallies.items()):
            decoder.append(dict(source=name,format=ext,**{k:s[k] for k in (
                "files","objects","failed_parse","unsupported","supported",*links.CONTEXT)}))
        for pos,group,flags,s in links.restrict(found):
            agg=summary[pos[0],group]
            agg.update(s)
            agg.update(flags)
            if flags["strict"]:
                agg.update(strict_users=s["collapsed_users"],strict_proposals=s["proposals"],
                           strict_raw=s["raw"],strict_collapsed=s["collapsed"],strict_batches=s["batch"],
                           strict_sessions=int(s["collapsed"]>0))
                if group!="vt_steps":
                    seq=projected.pop(pos)
                    assert sum(k=="user" for _,k,_ in seq)==s["collapsed_users"]
                    assert sum(k=="echo" for _,k,_ in seq)==s["user_echo"]
                    kept.append((name,pos,seq,s))
        for (ext,group),s in sorted(summary.items()):
            checks.append(dict(source=name,format=ext,category=group,**{k:s[k] for k in links.MEASURES}))
        assert jobs==inventory(name)
    assert decoder==previous["decoder"] and checks==previous["links"]
    verify_data("exports_decoder",decoder)
    verify_data("exports_links",checks)
    return kept


def candidates(name,pos,seq,s,totals):
    sid=uid("export32",name,pos)
    gap=False
    prior=False
    h=[]
    waiting=None
    users=tools=0
    for j,role,data in seq:
        if role=="echo":
            totals["echo"]+=1
            continue
        if role=="proposal" and users>=2:
            tools+=1
        if role in ("system","user") and waiting:
            totals["no_proposal"]+=1
            totals[waiting+"_no_proposal"]+=1
            waiting=None
        if role in ("before","system"):
            if role=="before" or prior:
                totals["before_first" if role=="before" else "systems"]+=1
                gap=prior=True
                h=[]
            continue
        if role=="user":
            prior=True
            users+=1
            totals["users"]+=1
            if blocked(data):
                totals["excluded"]+=1
                gap=True
                h=[]
                continue
            h.append((j,data))
            if len(h)==1:
                totals["initial"]+=1
                continue
            waiting=HISTORIES[int(gap)]
            totals["followup"]+=1
            totals[waiting+"_followup"]+=1
            if events.keyword.search(data):
                totals["cued"]+=1
                totals[waiting+"_cued"]+=1
            continue
        assert role=="proposal"
        if not waiting:
            continue
        t=waiting
        waiting=None
        d,action=detail(data)
        if d is None:
            totals["opaque"]+=1
            totals[t+"_opaque"]+=1
            continue
        totals[d]+=1
        totals[t+"_"+d]+=1
        history=[x for _,x in h]
        yield dict(source=name,id=uid("call32",sid,j),sid=sid,order=j,tier=t,detail=d,
                   history=history,positions=[k for k,_ in h],action=action,
                   prefix=uid([" ".join(events.words(x)) for x in history[-2:]]),key=pos)
    if waiting:
        totals["no_proposal"]+=1
        totals[waiting+"_no_proposal"]+=1
    assert users==s["collapsed_users"] and tools==s["collapsed"]
    totals["structural"]+=tools
    totals["with_gap"]+=gap
    totals["sessions"]+=1


def unique(cases,stats):
    prefixes,older=recovered.prior()
    for r in recovered.check(load(recovered.OUTPUT))["records"]:
        prefixes.add(r["prefix"])
        older.append(grams(r["history"][-1]))
    keys={r["sid"]:r["sid"] for r in cases}
    def root(x):
        while keys[x]!=x:
            x=keys[x]
        return x
    selected=[]
    past=[]
    seen=set()
    def rank(r):
        return (DETAILS.index(r["detail"]),HISTORIES.index(r["tier"]),
                list(DATA).index(r["source"]),r["key"],r["order"])
    for r in sorted(cases,key=rank):
        source,t,d=r["source"],r["tier"],r["detail"]
        r.pop("key")
        h=r["history"]
        head=uid(events.words(h[0]))
        start,last,both=map(grams,(h[0],h[-1]," ".join(h[-2:])))
        near=False
        for p,a,b,c,e in past:
            if p["source"]==source and (a==head or similar(start,b) or similar(last,c) or p["prefix"]==r["prefix"]):
                x,y=sorted((root(p["sid"]),root(r["sid"])))
                keys[y]=x
            if similar(c,last) and similar(e,both):
                near=True
        if r["prefix"] in prefixes or any(similar(last,x) for x in older):
            why="earlier"
        elif r["prefix"] in seen:
            why="duplicate"
        elif near:
            why="near"
        else:
            why="kept"
            selected.append(r)
            seen.add(r["prefix"])
            past.append((r,head,start,last,both))
        stats[source][t+"_"+d+"_"+why]+=1
    assert len({r["id"] for r in cases})==len(cases)
    for r in selected:
        r["cluster"]=root(r["sid"])
    return selected


def acquire():
    flow={k:Counter() for k in DATA}
    items=[]
    for name,key,seq,s in strict():
        items.extend(candidates(name,key,seq,s,flow[name]))
    return dict(records=unique(items,flow),flow=flow)


def group(obj):
    for name,t,d in CELLS:
        yield name,t,d,[r for r in obj["records"] if (r["source"],r["tier"],r["detail"])==(name,t,d)]


def check(obj):
    for name,(sessions,users,structural) in zip(DATA,((24,41,3),(60,660,329)),strict=True):
        s=Counter(obj["flow"][name])
        assert (s["sessions"],s["users"],s["structural"])==(sessions,users,structural)
        assert users==s["excluded"]+s["initial"]+s["followup"]
        assert s["followup"]==sum(s[k] for k in ("no_proposal","opaque",*DETAILS))
        assert s["followup"]-s["no_proposal"]<=structural<1000
        for k in ("followup","cued","no_proposal","opaque",*DETAILS):
            assert sum(s[t+"_"+k] for t in HISTORIES)==s[k]
    ids=set()
    prefixes=set()
    for name,t,d,rows in group(obj):
        s=Counter(obj["flow"][name])
        key=t+"_"+d
        assert len(rows)==s[key+"_kept"]
        assert s[key]==sum(s[key+"_"+tag] for tag in STAGES)
        for r in rows:
            h=r["history"]
            assert len(h)>=2 and len(h)==len(r["positions"]) and not any(map(blocked,h))
            assert r["positions"]==sorted(set(r["positions"])) and r["positions"][-1]<r["order"]
            assert r["id"]==uid("call32",r["sid"],r["order"]) and r["id"] not in ids
            assert r["prefix"]==uid([" ".join(events.words(x)) for x in h[-2:]]) and r["prefix"] not in prefixes
            ids.add(r["id"])
            prefixes.add(r["prefix"])
            assert set(r)=={"source","id","sid","order","tier","detail","history","positions","action","prefix","cluster"}
            op,*arg=r["action"].split(" ",1)
            assert op in tr.FILE_ACTIONS|{"shell"} and bool(arg)==(d=="detail")
            if arg:
                assert (tr.CMD if op=="shell" else tr.PATH).fullmatch(arg[0])
                assert not any(p.search(arg[0]) for p in (events.sensitive,tr.SENSITIVE,tr.EXTRA,tr.CONSOLE))
                assert not any(p.search(r["action"]) for p in (recovered.EXTRA,WRAPPER))
    assert len(ids)==len(obj["records"])
    return obj


def report(obj):
    overview=[]
    flow=[]
    sample=[]
    for name in DATA:
        s=Counter(obj["flow"][name])
        overview.append(dict(source=name,sessions=s["sessions"],**{k:s[k] for k in SCREENS}))
        for t in HISTORIES:
            fields=("followup","cued","no_proposal","opaque",*DETAILS,*(d+"_"+k for d in DETAILS for k in STAGES))
            flow.append(dict(source=name,tier=t,**{k:s[t+"_"+k] for k in fields}))
    for name,t,d,rows in group(obj):
        sizes=Counter(r["cluster"] for r in rows)
        s=Counter(sessions=len({r["sid"] for r in rows}),components=len(sizes),largest=max(sizes.values(),default=0))
        for r in rows:
            h=r["history"]
            views,diag=pick(h,r["action"])
            for k,v in views.items():
                s[k]+=len(h)-1 in v
            s["tied"]+=diag["tied"]
            s["zero"]+=diag["zero"]
            s["cued"]+=bool(events.keyword.search(h[-1]))
            if d=="detail":
                k=deterministic(h[-1],r["action"])
                s[{"A":"consistent","B":"conflict","C":"unclear"}[k]]+=1
        sample.append(dict(source=name,tier=t,proposal=d,n=len(rows),
            **{k:s[k] if k in CROSS[:3] or (len(rows)>=2 and (d=="detail" or k not in CROSS[-3:])) else None for k in CROSS}))
    save_csv("exports_screen",overview)
    save_csv("exports_flow",flow)
    save_csv("exports_sample",sample)
    items=[dict(id=uid("blind32",r["id"]),state="shown",history=r["history"],action=r["action"])
           for r in obj["records"] if r["detail"]=="detail"]
    if items:
        random.Random(2106).shuffle(items)
        payload=dict(version=1,kind="tool",manifest=uid("32",items),records=items)
        compile_page("audit.html",P/"exports_tool.html",payload)
    print("Export counts checked",len(obj["records"]),"detailed",len(items),flush=True)


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in ([],["--compute"]):
        raise SystemExit("Enable assertions. Use --compute or no arguments.")
    verify()
    if sys.argv[1:]:
        result=check(acquire())
        if TARGET.exists():
            assert load(TARGET)==result
        save(TARGET,result)
    report(check(load(TARGET)))
