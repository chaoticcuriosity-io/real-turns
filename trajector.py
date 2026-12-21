"""Protocol 21. Check four public files in memory, never load source-supplied code.

Processing exposes only counters to a console. The private cache holds screened
inputs for the comparison, plus anonymous coordinates. It is never published.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip
import json
import random
import re
import sys

import events
from factorial import WORK
from freeze import verify
from operator_frame import COMMAND, SENSITIVE, CONSOLE
from sources import get, load, save, uid, valid, P
from split import grams, similar

REPO="publicai-dev/Trajector-SWE-20K-sample"
REV="474da07147b2ae1782a86838ce3eef11552dc7b2"
MAIN="a27856d4f49af6326b807ddd0c6a40234b01a6a8"
URL="https://huggingface.co/"
DOCS={"STATS.json":"57bd87ff122925ff798a84344eb9f6f67108d2342f3eadf18c713e9cefcfbea2",
      "README.md":"f8acffd4dcec9d44960c0a6b497b3744a45dc7395ac3e810c4fc3fe99d5b4023",
      "CHECKS.md":"d0f6462d76f4becbb31618c31e2ce3c95ec564bc0d3380dd8de4d2ca5a8598b0",
      "MANIFEST.txt":"6b232181ed2afa8dbc30dee94691dafbccde29b7e70d3d22b417f419ee941de0"}
NOTICE="90fd16de8574caa73237ec7551b4bbe53aff015a9b01f5c7e460ba5df5ccde07"
OUTPUT=WORK/"trajector.json"
TIERS=("plain","wrapped","suffix","suffix_wrapped")
DETAILS=("detail","operation")
CELLS=tuple((t,d) for t in TIERS for d in DETAILS)
CARD_TOTALS=(2000,78053,78273)
TOTALS=(2000,77979,78274)  # STATS.json, documented discrepancy in Protocol 21A
META=("parentId","parent_id","parentUuid","isSidechain","is_branch","branch_id","isMeta","isSynthetic")
CUE=re.compile(r"\b(?:you|can|please|this|now|that|the|to|what|then|how|it|why|my|we|would|did|with|"
               r"do|yes|but|no|make|let|i|okay|go|run|just|add|change|need|keep|must|only|stop|use|"
               r"continue|instead|don't|never|should|without|write|fix|first|for|and|or|in)\b",re.I)
WRAP=re.compile(r"<system-reminder>(?:(?!</?system-reminder>).)*</system-reminder>",re.S)
EXTRA=re.compile(r"(?:\b(?:tel|passwd|token|tokens|authorization|redaction|redact|masked|scrubbed|"
                 r"pseudonym|anonymized|pii|hidden|credential|account|private|sensitive|contact|"
                 r"customer|patient|clinical|medical|family|money|salary|crypto|merchant|bank|"
                 r"payment|real name|personal|company|location|lives? at|trust me|api key|"
                 r"employment|trajector|confidential|social security|invitation|passport|"
                 r"test harness|synthetic|fixture|auto(?:matic|mated)|model evaluator|agent task)\b|"
                 r"\b(?:user|email|path|host|name|person|domain|org|id|anon)[_-]?[0-9a-f]{3,}\b|"
                 r"\b[A-F0-9]{10,}\b|(?:^|\s)[A-Za-z]+[/\\][A-Za-z0-9_-]+[/\\]|"
                 r"(?:[а-я]|[\u200b-\u200f]|\ufffd)|\[\w+:[^\]]+\]|[<>{}=@%\\]|"
                 r"\b(?:Mr|Mrs|Dr|Prof)\. |(?-i:\b[A-Z][a-z]+ [A-Z][a-z]+ [A-Z][a-z]+))",re.I)
# No arbitrary arguments or extensions outside the small, public allow list.
PATH=re.compile(r"(?:\./)?(?:[A-Za-z0-9][A-Za-z0-9_-]{0,32}/){0,8}"
                r"[A-Za-z0-9][A-Za-z0-9_.-]{0,45}\.(?:py|jsx?|tsx?|css|go|rs|java|md|html|c|cpp|h|sh|vue|rb|json|yml|yaml|toml|txt)",re.I)
CMD=re.compile(r"(?:ls(?: -[alh]{1,3})?|pwd|git (?:status(?: --short)?|diff(?: --stat)?|branch|log --oneline))")
FILE_ACTIONS={"read","edit","write","multiedit","notebookedit","ls","glob","grep","find"}
SHELL_ACTIONS={"bash","shell","powershell"}


def inventory():
    api=URL+"api/datasets/"+REPO
    primary=api.removesuffix("-sample")
    sample=json.loads(get(api+"?blobs=true"))
    full=json.loads(get(primary))
    if (sample["sha"]!=REV or sample["cardData"]["license"]!="odc-by"
            or any(sample.get(key) for key in ("disabled","private","gated"))
            or full["sha"]!=MAIN or full["gated"]!="manual" or full["disabled"]
            or full["cardData"]["license"]!="odc-by"):
        raise ValueError("Review upstream status and license before running")
    for base,n in ((api,0),(primary,1)):
        board=json.loads(get(base+"/discussions?status=open"))
        if board["count"]!=n or [a["num"] for a in board["discussions"]]!=list(range(1,n+1)):
            raise ValueError("Review discussion list")
    msg=json.loads(get(primary+"/discussions/1"))
    desc=[msg["title"]]+[x["data"]["latest"]["raw"] for x in msg["events"] if x["type"]=="comment"]
    if sha256(json.dumps(desc,sort_keys=True).encode()).hexdigest()!=NOTICE:
        raise ValueError("Recheck existing notice")
    base=URL+"datasets/"+REPO+"/resolve/"+REV+"/"
    docs={f:get(base+f) for f in DOCS}
    if any(sha256(docs[f]).hexdigest()!=key for f,key in DOCS.items()):
        raise ValueError("Recheck publisher documentation")
    expected=json.loads(docs["STATS.json"])
    assert tuple(expected[k] for k in ("sessions","assistant_turns","tool_calls"))==TOTALS
    entries=docs["MANIFEST.txt"].decode().splitlines()
    assert entries[0].split()==["file","bytes","sha256"] and len(entries)==5
    pin={x["rfilename"]:x for x in sample["siblings"] if x["rfilename"].endswith(".gz")}
    sources=[]
    for n,row in enumerate(entries[1:]):
        name,size,digest=row.split()
        assert name==f"data/part_{n:02d}.jsonl.gz"
        assert pin[name]["size"]==int(size) and pin[name]["lfs"]["sha256"]==digest
        sources.append(dict(url=base+name,size=int(size),digest=digest))
    assert len(pin)==len(sources)==4 and sum(r["size"] for r in sources)==212132043
    return sources


def check_text(s):
    reason=events.reason(s)
    if reason:
        return reason
    if COMMAND.search(s) or re.search(r"(?m)^\s*[\x22\x27\u201c\u2018>\x60]",s):
        return "automation_or_quote"
    if SENSITIVE.search(s) or EXTRA.search(s):
        return "additional_screen"
    if (len(s)>1000 or not CUE.search(s) or len(re.findall("[a-zA-Z]",s))<.5*len(s)
            or re.search(r"[^\x20-\x7e\n\r\t\u2010-\u201d]",s)):
        return "language_or_length"
    return ""


def classify(parts):
    if not parts:
        return "empty",""
    types=[b.get("type") for b in parts]
    if all(t=="tool_result" for t in types):
        return "results",""
    if "tool_result" in types:
        return "mixed",""
    if any(t!="text" or not isinstance(b.get("text"),str) for t,b in zip(types,parts)):
        return "other_content",""
    blocks=[b["text"].strip() for b in parts]
    plain=[s for s in blocks if not WRAP.fullmatch(s)]
    if len(plain)!=1:
        return ("reminder_only" if not plain else "many_text"),""
    s=plain[0]
    why=check_text(s)
    if why:
        return why,""
    return ("plain" if len(parts)==1 else "wrapped"),s


def proposal(b):
    """Keep only the first operation. Unreadable targets stay separate."""
    name=b.get("name")
    if not isinstance(name,str) or name.lower() not in FILE_ACTIONS|SHELL_ACTIONS:
        return None,None
    key=name.lower()
    args=b.get("input")
    args=args if isinstance(args,dict) else {}
    if key in SHELL_ACTIONS:
        key="shell"
        path=args.get("command")
        pattern=CMD
    else:
        path=args.get("file_path",args.get("path"))
        if key in {"grep","glob","find"}:
            # A search path by itself omits the search pattern. Treat as operation-only.
            path=None
        pattern=PATH
    if (isinstance(path,str) and len(path)<=160 and pattern.fullmatch(path)
            and ".." not in path and not events.sensitive.search(path) and not SENSITIVE.search(path)
            and not EXTRA.search(path) and not CONSOLE.search(path)):
        return "detail",key+" "+path
    return "operation",key


def flatten(session,counts):
    """Project approved typed blocks, retaining positions for independent order checks."""
    counts["sessions"]+=1
    if not isinstance(session,dict) or not isinstance(session.get("messages"),list) or not session["messages"]:
        counts["bad_rows"]+=1
        return
    arr=session["messages"]
    state={"branch":any(session.get(t) for t in META),"roles":False,"structure":False}
    sequence=[]
    calls=defaultdict(list)
    replies=[]
    for j,m in enumerate(arr):
        counts["messages"]+=1
        if not isinstance(m,dict):
            state["structure"]=True
            counts["malformed_messages"]+=1
            continue
        state["branch"]|=any(m.get(t) for t in META)
        role=m.get("role")
        tag=role if role in ("user","assistant") else "unknown"
        counts[tag+"_messages"]+=1
        if tag!=("user" if j%2==0 else "assistant"):
            state["roles"]=True
            counts["off_parity"]+=1
        parts=m.get("content")
        if isinstance(parts,str):
            parts=[dict(type="text",text=parts)]
            counts[tag+"_string"]+=1
        if not isinstance(parts,list) or any(not isinstance(b,dict) for b in parts):
            counts["malformed_content"]+=1
            state["structure"]=True
            continue
        for z,b in enumerate(parts):
            if b.get("type")=="tool_use":
                counts["calls"]+=1
                if role!="assistant":
                    state["structure"]=True
                    counts["calls_other_role"]+=1
                val=b.get("id")
                if isinstance(val,str) and val:
                    calls[uid(val)].append((j,z))
                else:
                    counts["missing_call_id"]+=1
            elif b.get("type")=="tool_result":
                counts["results"]+=1
                if role!="user":
                    state["structure"]=True
                    counts["results_other_role"]+=1
                val=b.get("tool_use_id")
                replies.append((j,z,uid(val) if isinstance(val,str) and val else None))
        if tag=="user":
            kind,text=classify(parts)
            counts["user_"+kind]+=1
            sequence.append((j,kind,text))
        else:
            # No assistant utterance or reasoning field enters the projection.
            first=next(((z,b) for z,b in enumerate(parts) if b.get("type")=="tool_use"),None)
            sequence.append((j,"assistant",first))
    joins=Counter()
    for j,z,token in replies:
        prior=[v for v in calls.get(token,()) if v<(j,z)]
        if not prior:
            counts["unlinked"]+=1
        elif len(prior)>1:
            counts["ambiguous"]+=1
        else:
            joins[prior[0]]+=1
            counts["linked"]+=1
    counts["joined_calls"]+=len(joins)
    counts["repeated_results"]+=sum(n>1 for n in joins.values())
    counts["duplicate_keys"]+=sum(len(v)>1 for v in calls.values())
    for tag,value in state.items():
        counts["bad_"+tag]+=int(value)
    if any(state.values()):
        counts["excepted_session"]+=1
        return
    counts["structured"]+=1
    return sequence,joins


def windows(seq,joins,shard,row,stats):
    """A dependent history starts afresh after every observer gap."""
    sid=uid("traj-v1",shard,row)
    history=[]
    wrapped=gap=False
    for j,kind,s in seq:
        if j%2:
            assert kind=="assistant"
            continue
        if kind=="results":
            if not history:
                gap=True
            continue
        if kind not in ("plain","wrapped"):
            history=[]
            gap=True
            wrapped=False
            stats["barriers"]+=1
            continue
        assert s and not check_text(s)
        wrapped=wrapped or kind=="wrapped"
        tier=TIERS[2*int(gap)+int(wrapped)]
        history.append((j,s))
        if len(history)==1:
            stats["initial"]+=1
            continue
        hit=bool(events.keyword.search(s))
        for label in ("all",tier):
            stats[label+"_followups"]+=1
            stats[label+"_cued"]+=hit
        if j+1>=len(seq) or not seq[j+1][2]:
            stats[tier+"_no_call"]+=1
            continue
        pos,b=seq[j+1][2]
        detail,action=proposal(b)
        if action is None:
            stats[tier+"_opaque"]+=1
            continue
        stats[tier+"_"+detail]+=1
        i=uid(sid,j,j+1,pos)
        yield dict(id=i,sid=sid,shard=shard,row=row,user=j,order=j+1,block=pos,
                   tier=tier,detail=detail,keyword=hit,history=[s for _,s in history],
                   positions=[k for k,_ in history],action=action,returns=joins[j+1,pos],
                   prefix=uid([" ".join(events.words(x)) for _,x in history]))


def unique(candidates,counters):
    prefixes=set()
    earlier=[]
    for k in ("pi","tc","mono","excel","julien"):
        evidence={x["id"]:x for x in load(P/(k+"_events.json")) if x["kind"]=="user"}
        for r in load(P/(k+"_split.json")):
            prefixes.add(r["prefix"])
            earlier.append(grams(evidence[r["id"]]["text"]))
    old=load(WORK/"outside_visible.json")
    for r in load(WORK/"outside_cases.json"):
        prefixes.add(r["prefix"])
        earlier.append(grams(old[r["update"]]["text"]))
    operator=load(WORK/"operator.json")
    for r in operator["records"]:
        prefixes.add(r["prefix"])
        earlier.append(grams(operator["evidence"][r["update"]]["text"]))

    groups={c["sid"]:c["sid"] for c in candidates}
    def root(s):
        while groups[s]!=s:
            s=groups[s]
        return s
    past=[]
    kept=[]
    seen=set()
    for r in sorted(candidates,key=lambda c:(CELLS.index((c["tier"],c["detail"])),
                     c["shard"],c["row"],c["user"])):
        key=r["prefix"]
        first,final=r["history"][0],r["history"][-1]
        head=uid(events.words(first))
        initial,current,context=map(grams,(first,final," ".join(r["history"])))
        duplicate=False
        for p,h,x,y,z in past:
            if p["prefix"]==key or h==head or similar(x,initial) or similar(y,current):
                a,b=sorted([root(r["sid"]),root(p["sid"])])
                groups[b]=a
            if similar(y,current) and similar(z,context):
                duplicate=True
        past.append((r,head,initial,current,context))
        if key in prefixes or (len(current)>=5 and any(similar(current,g) for g in earlier)):
            reason="earlier"
        elif key in seen:
            reason="duplicate"
        elif duplicate:
            reason="near"
        else:
            reason="kept"
            seen.add(key)
            kept.append(r)
        counters[r["tier"]+"_"+r["detail"]+"_"+reason]+=1
    assert len({c["id"] for c in candidates})==len(candidates)
    for r in kept:
        r["cluster"]=root(r["sid"])
    return kept


def acquire():
    verify()
    items=inventory()
    counts,stats,duplicate=Counter(),Counter(),Counter()
    candidates=[]
    seen=set()
    for part,meta in enumerate(items):
        data=get(meta["url"])
        if not valid(data,meta):
            raise ValueError("File integrity mismatch")
        counts["files"]+=1
        with gzip.GzipFile(fileobj=BytesIO(data)) as inp:
            for j,line in enumerate(inp):
                if not line.strip():
                    counts["blank"]+=1
                    continue
                try:
                    obj=json.loads(line)
                except (ValueError,UnicodeError):
                    counts["parse_failure"]+=1
                    continue
                p=flatten(obj,counts)
                if p:
                    # Compare entire original message arrays by digest only, never content search.
                    # The digest is used only for byte-content duplication after key sorting.
                    # No reasoning, result text or assistant prose becomes a research feature.
                    digest=sha256(json.dumps(obj["messages"],sort_keys=True).encode()).digest()
                    if digest in seen:
                        counts["duplicate_sessions"]+=1
                    else:
                        seen.add(digest)
                        counts["unique_sessions"]+=1
                        candidates.extend(windows(*p,part,j,stats))
                del obj,p
        del line,data
        print("Verified source part",part+1,"of",len(items),"rows",counts["sessions"],flush=True)
    kept=unique(candidates,duplicate)
    assert inventory()==items
    obj=dict(counts=counts,stats=stats,duplicate=duplicate,records=kept)
    if OUTPUT.is_file() and load(OUTPUT)!=obj:
        raise ValueError("Previous intake differs. Check before replacing.")
    save(OUTPUT,obj)
    print("Projected counts",dict(sorted(counts.items())),flush=True)
    print("Selected by frame",[(t,d,len(cases)) for t,d,cases in group(obj)],flush=True)


def group(obj,limit=False):
    for t,d in CELLS:
        pool=[r for r in obj["records"] if r["tier"]==t and r["detail"]==d]
        if limit and len(pool)>1000:
            pool=random.Random(2106).sample(sorted(pool,key=lambda c:c["id"]),1000)
        yield t,d,pool


def verify_counts(obj):
    c=Counter(obj["counts"])
    assert tuple(c[k] for k in ("sessions","assistant_messages","calls"))==TOTALS
    assert not c["parse_failure"] and not c["bad_rows"]
    assert c["results"]==sum(c[x] for x in ("linked","unlinked","ambiguous"))
    assert c["messages"]==c["user_messages"]+c["assistant_messages"]+c["unknown_messages"]+c["malformed_messages"]
    assert c["unique_sessions"]+c["duplicate_sessions"]==c["structured"]
    assert c["structured"]+c["excepted_session"]==c["sessions"]
    assert c["joined_calls"]<=c["linked"] and c["joined_calls"]<=c["calls"]
    dups=Counter(obj["duplicate"])
    stats=Counter(obj["stats"])
    assert stats["all_followups"]==sum(stats[t+"_followups"] for t in TIERS)
    for t in TIERS:
        assert stats[t+"_followups"]==sum(stats[t+"_"+x] for x in (*DETAILS,"opaque","no_call"))
    for t,d,rows in group(obj):
        assert len(rows)==dups[t+"_"+d+"_kept"]
        assert stats[t+"_"+d]==sum(dups[t+"_"+d+"_"+a] for a in ("earlier","near","duplicate","kept"))
    ids=set()
    for z in obj["records"]:
        assert z["id"] not in ids
        ids.add(z["id"])
        assert z["sid"]==uid("traj-v1",z["shard"],z["row"])
        assert z["id"]==uid(z["sid"],z["user"],z["order"],z["block"])
        assert z["order"]==z["user"]+1==z["positions"][-1]+1
        assert len(z["history"])==len(z["positions"])>=2
        assert all(not check_text(v) for v in z["history"])
        assert all(i%2==0 and i<z["order"] for i in z["positions"])
        assert sorted(set(z["positions"]))==z["positions"]
        assert (z["positions"][0]==0)==(z["tier"] in ("plain","wrapped"))
        a,*rest=z["action"].split(" ",1)
        assert a in FILE_ACTIONS|{"shell"} and bool(rest)==(z["detail"]=="detail")
        if rest:
            assert (CMD if a=="shell" else PATH).fullmatch(rest[0])
            assert not any(p.search(rest[0]) for p in (events.sensitive,SENSITIVE,EXTRA,CONSOLE))
        assert z["prefix"]==uid([" ".join(events.words(s)) for s in z["history"]])
    assert len({r["prefix"] for r in obj["records"]})==len(ids)
    return obj


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    if sys.argv[1:]==["--intake"]:
        acquire()
    elif sys.argv[1:]==["--metadata"]:
        print("Verified notices, metadata and checksums for",len(inventory()),"public parts")
    elif sys.argv[1:]==["--check"]:
        verify_counts(load(OUTPUT))
        print("Source totals, message roles and proposal positions verified.")
    else:
        raise SystemExit("Use --metadata, --intake or --check.")
