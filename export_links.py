"""Protocol 32B. Aggregate structure and linkage on whole released objects."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import sys

from error_expiry import verify_data
from export_shapes import DATA, fetch, inventory, records, inspect
from outside_panel import save_csv
from sources import P, load, save

DEST=P/"phase2"/"export_links.json"
BRANCH=("branch","branchId","branch_id","fork","forkId","fork_id","isSidechain","is_sidechain",
        "parent_id","parentId","parent_uuid","parentUuid","parent_step_id","parent","compaction","compacted")
TAGS=("user","assistant","agent","system","toolresult","tool","human","developer")
CONTEXT=("vt_steps","vt_messages","codex","other","absent")


def flag(x):
    return isinstance(x,dict) and any(x.get(k) for k in BRANCH)


def clean(x):
    if isinstance(x,str):
        return x.casefold().replace("-","").replace("_","")
    return ""


def structural_id(x):
    return x if isinstance(x,str) and x.strip() else None


def fixed_role(obj):
    role=clean(obj.get("role",obj.get("source")))
    return role if role in TAGS else "unknown"


def call_fields(r):
    return (structural_id(r.get("toolCallId") or r.get("tool_call_id") or r.get("id")),
            structural_id(r.get("toolName") or r.get("function_name") or r.get("name")))


def identity(v):
    # Only for in-memory exact equality. This does not expose the input.
    return sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).digest()


def project(obj,source):
    """Return export category, message array and session key, without using prose."""
    if not isinstance(obj,dict):
        return None
    if source=="vt" and isinstance(obj.get("steps"),list):
        return "vt_steps",obj["steps"],structural_id(obj.get("session_id"))
    if not isinstance(obj.get("messages"),list):
        return None
    if source=="vt":
        return "vt_messages",obj["messages"],structural_id(obj.get("session_id") or obj.get("id"))
    tag=clean(obj.get("source"))
    return ("codex" if tag=="codex" else "other" if tag else "absent"),obj["messages"],structural_id(obj.get("id"))


def payload(r,steps=False):
    return r.get("message" if steps else "content")


def typed_calls(r,role):
    if role not in ("assistant","agent"):
        return []
    if r.get("tool_calls") or r.get("toolCalls"):
        entries=r.get("tool_calls") or r.get("toolCalls")
        if not isinstance(entries,list):
            return [(None,None,None)]
        out=[]
        for c in entries:
            if not isinstance(c,dict):
                out.append((None,None,None))
                continue
            link,op=call_fields(c)
            body=c["function"] if isinstance(c.get("function"),dict) else c
            out.append((link,op or structural_id(body.get("name")),body.get("arguments")))
        return out
    if "toolName" in r or r.get("toolCallId") or r.get("tool_call_id"):
        # This is the whole recorded payload. Do not parse any argument in this pass.
        return [(structural_id(r.get("toolCallId") or r.get("tool_call_id")),
                 structural_id(r.get("toolName")),payload(r))]
    return []


def outcomes(r,role):
    if role in ("toolresult","tool"):
        return [(structural_id(r.get("toolCallId") or r.get("tool_call_id")),payload(r))]
    obs=r.get("observation")
    if isinstance(obs,dict) and isinstance(obs.get("results"),list):
        return [(structural_id(t.get("source_call_id") or t.get("tool_call_id")),t.get("content"))
                if isinstance(t,dict) else (None,None) for t in obs["results"]]
    return []


def candidate_counts(roles,collapse):
    count=user=eligible=pending=0
    for role,echo,calls in roles:
        if role=="user":
            if collapse and echo:
                continue
            user+=1
            pending=int(user>=2)
        elif pending and calls:
            eligible+=1
            count+=int(calls>1)
            pending=0
    return user,eligible,count


def summarize(obj,name):
    item=project(obj,name)
    if item is None:
        return
    group,messages,session=item
    steps=group=="vt_steps"
    s=Counter(rows=1,messages=len(messages),no_key=int(not session),branch=int(flag(obj)),empty=int(not messages))
    roles=[]
    fingerprints=[]
    users=[]
    links={}
    offered=set()
    returned=set()
    premature=Counter()
    previous=None
    order=None
    def ref(key):
        return links.setdefault(key,len(links)) if key else -1
    for m in messages:
        if not isinstance(m,dict):
            s["unknown"]+=1
            previous=None
            continue
        role=fixed_role(m)
        if role in ("human","developer"):
            role="unknown"
        if role=="agent":
            role="assistant"
        if role=="tool":
            role="toolresult"
        s["branch"]+=int(flag(m))
        if steps:
            i=m.get("step_id")
            if type(i) is not int or (order is not None and i<=order):
                s["bad_step"]+=1
            else:
                order=i
        calls=typed_calls(m,role)
        results=outcomes(m,role)
        data=payload(m,steps)
        # Equality of raw content only. No parsing, tokenization or display.
        h=identity(data)
        echo=previous==(role,h) and isinstance(data,str) and bool(data.strip())
        roles.append((role,echo,len(calls)))
        s[role]+=1
        if role=="user":
            s["user_echo"]+=int(echo)
            users.append(h)
        if role=="assistant":
            s["ordinary"]+=int(not calls)
            s["assistant_echo"]+=int(not calls and echo)
        previous=(role,h) if not calls else None
        proposal=[]
        for key,operation,args in calls:
            s["proposals"]+=1
            proposal.append([ref(key),operation,identity(args).hex()])
            if not key or not operation:
                s["bad_proposal"]+=1
                continue
            if key in offered:
                s["repeated_call"]+=1
            offered.add(key)
            s["missing_argument_field"]+=int(args is None)
        observation=[]
        for key,value in results:
            s["results"]+=1
            observation.append([ref(key),identity(value).hex()])
            if key is None:
                s["no_result_id"]+=1
                continue
            if key in returned:
                s["repeated_result"]+=1
            if key not in offered:
                s["no_prior_call"]+=1
                premature[key]+=1
            returned.add(key)
        fingerprints.append([role,h.hex(),proposal,observation])
    s["unreturned"]=len(offered-returned)
    s["orphan"]=len(returned-offered)
    s["forward"]=sum(n for key,n in premature.items() if key in offered)
    assert s["forward"]>=0
    _,raw,_=candidate_counts(roles,False)
    reduced,after,batches=candidate_counts(roles,True)
    s.update(raw=raw,collapsed=after,collapsed_users=reduced,batch=batches)
    assert reduced+s["user_echo"]==s["user"]
    assert after<=max(0,reduced-1) and after<=s["proposals"]
    s["bad_structure"]=int(any(s[k] for k in ("unknown","branch","bad_step","bad_proposal","repeated_call",
                            "no_result_id","repeated_result","no_prior_call","empty")))
    return group,session,identity(fingerprints),tuple(users),s


def whole(job):
    raw=fetch(job)
    ext=job["ext"]
    source=job["source"]
    mode="json" if source=="vt" else ext
    s=Counter(files=1)
    shapes=Counter()
    collection=[]
    for i,(ok,obj) in enumerate(records(raw,mode)):
        s["objects"]+=1
        if not ok:
            s["failed_parse"]+=1
            continue
        inspect(obj,shapes)
        record=summarize(obj,source)
        if record is None:
            s["unsupported"]+=1
            continue
        s["supported"]+=1
        s[record[0]]+=1
        collection.append(((ext,job["digest"],i),record))
    assert s["objects"]==s["supported"]+s["failed_parse"]+s["unsupported"]
    return s,shapes,collection


def restrict(collection):
    groups=defaultdict(set)
    for pos,(_,session,sig,users,s) in collection:
        if session:
            groups[session].add(sig)
    duplicate=set()
    exposed=set()
    keys=set()
    for pos,(group,session,sig,users,s) in sorted(collection,key=lambda r:r[0]):
        bad_key=bool(session and len(groups[session])>1)
        exact=sig in duplicate
        repeated=bool(users and users in exposed)
        repeated_key=bool(session and session in keys)
        duplicate.add(sig)
        if session:
            keys.add(session)
        if users:
            exposed.add(users)
        keep=not (bad_key or exact or s["bad_structure"] or group not in ("vt_steps","vt_messages","codex"))
        yield pos,group,dict(bad_key=int(bad_key),duplicate=int(exact),repeated_users=int(repeated),
                             repeated_key=int(repeated_key),strict=int(keep)),s


MEASURES=("rows messages no_key branch empty bad_step user user_echo assistant ordinary assistant_echo "
          "system toolresult unknown proposals bad_proposal repeated_call missing_argument_field "
          "results no_result_id repeated_result no_prior_call orphan forward unreturned raw collapsed "
          "collapsed_users batch bad_structure bad_key duplicate repeated_users repeated_key strict "
          "strict_users strict_proposals strict_raw strict_collapsed strict_batches strict_sessions").split()


def scan():
    table,links,fields=[],[],[]
    for name in DATA:
        jobs=inventory(name)
        collection=[]
        for ext in sorted({j["ext"] for j in jobs}):
            selected=sorted([j for j in jobs if j["ext"]==ext],key=lambda j:j["digest"])
            stats,shapes=Counter(),Counter()
            with ThreadPoolExecutor(4) as pool:
                for s,c,rows in pool.map(whole,selected):
                    stats.update(s)
                    shapes.update(c)
                    collection.extend(rows)
            table.append(dict(source=name,format=ext,
                **{k:stats[k] for k in ("files","objects","failed_parse","unsupported","supported",*CONTEXT)}))
            fields.extend(dict(source=name,format=ext,context=k,attribute=a,category=t,n=v)
                          for (k,a,t),v in sorted(shapes.items()) if v)
        agg=defaultdict(Counter)
        for (ext,_,_),group,checks,s in restrict(collection):
            stats=agg[ext,group]
            stats.update(s)
            stats.update(checks)
            if checks["strict"]:
                stats.update(strict_users=s["collapsed_users"],strict_proposals=s["proposals"],
                             strict_raw=s["raw"],strict_collapsed=s["collapsed"],strict_batches=s["batch"],
                             strict_sessions=int(s["collapsed"]>0))
        for (ext,group),s in sorted(agg.items()):
            assert s["messages"]==sum(s[k] for k in ("user","assistant","toolresult","system","unknown"))
            links.append(dict(source=name,format=ext,category=group,**{k:s[k] for k in MEASURES}))
        assert inventory(name)==jobs
        print("Export structure",name,len(collection),"objects",flush=True)
    return dict(decoder=table,links=links,shapes=fields)


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Enable assertions. Use --compute, --verify-source or no arguments.")
    tables=scan() if args else load(DEST)
    if args==["--compute"]:
        DEST.parent.mkdir(exist_ok=True,parents=True)
        if DEST.exists():
            assert load(DEST)==tables
        save(DEST,tables)
    for key,rows in tables.items():
        if args==["--verify-source"]:
            verify_data("exports_"+key,rows)
        else:
            save_csv("exports_"+key,rows)
    print("Export link tables",sum(map(len,tables.values())))
