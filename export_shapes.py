"""Protocol 32A. Release checks and structural inspection before content selection."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
import sys
from urllib.parse import quote

from error_expiry import verify_data
from outside_panel import save_csv
from sources import P, get, load, save, valid

DATA={
    "vt": ("vinhnx90/vtcode-sessions","78049282e2b4fddb2a6d93a0a0e4784a7bd05fc1",100,21468595,
           "9088130c9bc75b3400c0800d53441ef662c02ea8fac38eedb17230827c367f55",
           "0ff7730639e987263e8876e55fa10bb7eb198e3c7be6d93a86997c125ed0a814"),
    "codex": ("RangaPrasath/coding-sessions","9745612dbb84733bd9da15544e7ca8cebaa82c2a",1,222722379,
              "bd148d6588616fbee8307950897be972b1338b49658026c8a8bde6c247ff5916",
              "54721a54a92f1b15b4a1fe398725fefb84de6d1d5dfe75e36bd6ab84d5a9a927")
}
DEST=P/"phase2"/"export_shapes.json"


def inventory(name):
    if not __debug__:
        raise SystemExit("Enable structural checks")
    repo,revision,n,total,tree,card=DATA[name]
    api="https://huggingface.co/api/datasets/"+repo
    base="https://huggingface.co/datasets/"+repo
    meta=json.loads(get(api+"?blobs=true"))
    if meta.get("sha")!=revision or meta.get("cardData",{}).get("license")!="mit" or any(
            meta.get(k) for k in ("gated","disabled","private")):
        raise RuntimeError("Review current release and terms before any access.")
    notices=json.loads(get(api+"/discussions"))
    if notices["count"]!=0 or notices["discussions"]:
        raise RuntimeError("Review new notices before access.")
    if sha256(get(base+"/raw/"+revision+"/README.md")).hexdigest()!=card:
        raise RuntimeError("Changed card.")
    indexes=[]
    for t in meta["siblings"]:
        key=t["rfilename"]
        if not (name=="vt" and key.endswith((".json",".jsonl")) or name=="codex" and key=="sessions.jsonl"):
            continue
        assert not key.startswith("/") and ".." not in key.split("/") and int(t["size"])>0
        indexes.append((key,int(t["size"]),t.get("lfs",{}).get("sha256",t["blobId"])))
    indexes.sort()
    assert len(indexes)==len({a for a,_,_ in indexes})==n
    assert sum(size for _,size,_ in indexes)==total<=300000000
    assert sha256(json.dumps(indexes,ensure_ascii=True).encode()).hexdigest()==tree
    return [dict(source=name,ext=k.rsplit(".",1)[1],size=size,digest=dig,
                 url=base+"/resolve/"+revision+"/"+quote(k)) for k,size,dig in indexes]


def fetch(job):
    raw=get(job["url"])
    if not valid(raw,job):
        raise ValueError("Size or digest changed.")
    return raw


def records(raw,ext):
    # Never include a decoder error or an original field in diagnostics.
    lines=io.BytesIO(raw) if ext=="jsonl" else (raw,)
    for line in lines:
        if not line.strip():
            continue
        try:
            decoded=json.loads(line)
        except (UnicodeError,ValueError,RecursionError):
            yield False,None
            continue
        yield True,decoded


# Restricted structural vocabulary, never export arbitrary field names or values.
ROLES=("user","assistant","agent","human","tool","system","developer","model","function","toolResult")
TYPES=("message","user","assistant","system","session","tool","tool_call","function_call",
       "function_call_output","tool_use","tool_result","toolCall","toolResult","text","input_text",
       "output_text","response_item","event_msg","user_message","agent_message","action","result",
       "observation","command","compaction","turn_context","session_meta","record","step")
ARRAYS=("messages","steps","conversation","conversations","turns","events","records","entries",
        "session","history","trajectory","transcript","items","tool_calls","toolCalls","calls",
        "content","parts","payload","data","actions","observation","results","segments","message","function")
FIELDS=ARRAYS+("id","session_id","sessionId","role","source","actor","speaker","type","kind","name",
        "user","text","input","output","arguments","args","parameters","command","action","result",
        "tool","tool_name","tool_call_id","tool_use_id","call_id","toolCallId","toolUseId","function_name",
        "timestamp","created_at","ts","metadata","schema_version","version","step_id","index","seq",
        "parent","parent_id","parentId","parent_uuid","parentUuid","uuid","parent_step_id","is_branch",
        "branch","branch_id","fork_id","isSidechain","is_sidechain","compacted","compaction","is_error",
        "error","status","result_id","permissions","authorization","approval","approved","decision",
        "tool_results","input_tokens","source_type","tool_response","toolResponses","answer","request",
        "response","model","agent","tool_call","tool_result","reasoning","completion","user_message")
assert len(FIELDS)==len(set(FIELDS))


def shape(x):
    if isinstance(x,dict):
        return "dict"
    if isinstance(x,list):
        return "array"
    if isinstance(x,str):
        return "string"
    if x is None:
        return "null"
    return "scalar"


def inspect(obj,counter):
    todo=[(obj,"root",0)]
    while todo:
        record,context,depth=todo.pop()
        if depth>10:
            counter[context,"structure","depth_limit"]+=1
            continue
        if isinstance(record,list):
            counter[context,"structure","list"]+=1
            for item in record:
                if type(item) in (list,dict):
                    todo.append((item,context if context!="root" else "item",depth+1))
                else:
                    counter[context,"structure","non_object_item"]+=1
            continue
        if not isinstance(record,dict):
            counter[context,"structure","scalar"]+=1
            continue
        counter[context,"structure","object"]+=1
        unknown=0
        for k,x in record.items():
            if k not in FIELDS:
                unknown+=1
                continue
            counter[context,k,shape(x)]+=1
            if k in ("type","kind","source","actor","role","speaker") and isinstance(x,str):
                group=(TYPES if k in ("type","kind") else ROLES)
                counter[context,"enum_"+k,x if x in group else "other"]+=1
            if k in ARRAYS and type(x) in (list,dict):
                todo.append((x,k,depth+1))
        if unknown:
            counter[context,"structure","other_fields"]+=unknown


def scan_one(job):
    raw=fetch(job)
    counts=Counter(files=1,byte_count=len(raw))
    counter=Counter()
    for ok,node in records(raw,job["ext"]):
        counts["records"]+=1
        if ok:
            counts[shape(node)]+=1
            inspect(node,counter)
        else:
            counts["failures"]+=1
    if counts["failures"]:
        counts["affected"]+=1
    return counts,counter


def scan():
    out,fields=[],[]
    for name in DATA:
        jobs=inventory(name)
        for ext in sorted({t["ext"] for t in jobs}):
            group=[t for t in jobs if t["ext"]==ext]
            stats,structure=Counter(),Counter()
            with ThreadPoolExecutor(4) as pool:
                for c,table in pool.map(scan_one,group):
                    stats.update(c)
                    structure.update(table)
            kinds=("dict","array","scalar","string","null","failures")
            assert stats["records"]==sum(stats[k] for k in kinds)
            out.append(dict(source=name,format=ext,distinct_files=len({v["digest"] for v in group}),
                **{k:stats[k] for k in ("files","byte_count","records",*kinds,"affected")}))
            fields.extend(dict(source=name,format=ext,context=k,attribute=a,category=t,n=v)
                          for (k,a,t),v in sorted(structure.items()) if v)
            print("Shape inventory",name,ext,stats["files"],stats["records"],stats["failures"],flush=True)
        assert inventory(name)==jobs
    return dict(inventory=out,fields=fields)


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"],["--metadata"]):
        raise SystemExit("Use --metadata, --compute, --verify-source or no arguments.")
    if args==["--metadata"]:
        for name in DATA:
            print(name,len(inventory(name)),"checked")
        raise SystemExit(0)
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
    print("Structural tables",sum(map(len,tables.values())))
