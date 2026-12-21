"""Protocol 09. Project public structural fields only. Never download full shards."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
import json
import random
import sys

import pyarrow as pa
import pyarrow.parquet as pq

from ranges import Remote
from sources import P,get,save

STASH=P/"linkage"
STASH.mkdir(exist_ok=True)
DATA="risenlab/agentlogs"
REV="26d873c4774c19038b3bfe53acf5931bf5d5798f"
AGREED="1.0-20261008"
META="https://huggingface.co/api/datasets/"+DATA
BASE="https://huggingface.co/datasets/"+DATA
CARD="bde4ae519780e99848caae35130d89b9ffdb3bb722f44cfc6cdc02ff25b5e3b3"
TERMS="3e435e7e29379e36756418d9930bff15353dd405f88e9e55cacb49a76dd3a782"
NOTICES={
    1:"f65e555b00fdac5170d01823913cd8731c30ce97e1d731d923d05ac9de2be620",
    2:"9dad3fd2366bd3c9a2ca9f8a4295c72ae24205e5c95242be1b02ca34d35bb566"
}
INVENTORY={
    "agent_sessions":(3,"405c853504348b78bf5b9628bbd47cf101d1bf629c103596ea9316ab55034dc9"),
    "agent_session_logs":(505,"b1fbb948602661d95392c9bf249733058d7b75b3d216c82291966f1a034f3367")
}
PARTS=tuple(sorted(random.Random(2106).sample(range(505),24)))
assert PARTS==(13,27,34,61,74,105,106,137,171,195,243,264,286,299,304,325,349,358,375,398,423,454,475,489)
SESSION_FIELDS=("id","task.id","session_index","user.type","log_found","created_at","completed_at")
CHOICE="data.choices.list.element."
EVENT_FIELDS=("session.id","entry_index","parsed","data.role","data.tool_call_id",
    CHOICE+"index",CHOICE+"message.role",CHOICE+"delta.role",
    CHOICE+"message.tool_calls.list.element.id",CHOICE+"delta.tool_calls.list.element.id")


def digest(value):
    return sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def opaque(x):
    if not isinstance(x,str) or not x:
        return None
    return sha256(x.encode()).digest()[:16].hex()


def check():
    a=json.loads(get(META+"?blobs=true"))
    if a["sha"]!=REV or a.get("gated") or a.get("disabled") or a.get("private") or a["cardData"]["license"]!="cc-by-4.0":
        raise ValueError("Review source revision and permissions")
    base=BASE+"/raw/"+REV+"/"
    for name,expected in (("README.md",CARD),("DATA_LICENSE",TERMS)):
        assert sha256(get(base+name)).hexdigest()==expected
    assert get(base+"VERSION").decode().strip()==AGREED
    d=json.loads(get(META+"/discussions"))
    assert d["count"]==len(NOTICES) and {x["num"] for x in d["discussions"]}==set(NOTICES)
    for i,expected in NOTICES.items():
        notice=json.loads(get(META+"/discussions/"+str(i)))
        assert notice["status"]=="open" and digest([x["data"]["latest"]["raw"] for x in notice["events"]])==expected
    out={}
    for k,(n,lock) in INVENTORY.items():
        data=sorted((x["rfilename"],x["size"],x["lfs"]["sha256"]) for x in a["siblings"]
            if x["rfilename"].startswith(k+"/") and x["rfilename"].endswith(".parquet"))
        assert len(data)==n and digest(data)==lock
        for i,(path,length,h) in enumerate(data):
            assert path==f"{k}/part_{i:05d}_of_{n:05d}.parquet"
            out[k,i]=dict(url=BASE+"/resolve/"+REV+"/"+path,size=length,digest=h)
    print("Permissions, notices, inventory verified",flush=True)
    return out


def leaves(field,prefix=""):
    path=prefix+field.name
    if pa.types.is_struct(field.type):
        for child in field.type:
            yield from leaves(child,path+".")
    elif pa.types.is_list(field.type) or pa.types.is_large_list(field.type):
        yield from leaves(field.type.value_field,path+".list.")
    else:
        yield path


def open_projected(meta,fields,structure=False):
    assert fields in (SESSION_FIELDS,EVENT_FIELDS)
    r=Remote(meta)
    pf=pq.ParquetFile(r,pre_buffer=False)
    names=set(pf.schema.column(i).path for i in range(pf.metadata.num_columns))
    if not names.issuperset(fields):
        print("Documented paths missing",[field for field in fields if field not in names],flush=True)
        raise ValueError("Field mapping needs review")
    if structure:
        print("Rows, groups, allowed fields, leaf count",pf.metadata.num_rows,pf.num_row_groups,len(fields),
            len(names),flush=True)
    return r,pf


def project(pf,fields):
    assert fields in (SESSION_FIELDS,EVENT_FIELDS)
    for batch in pf.iter_batches(columns=list(fields),batch_size=8192,use_threads=False):
        actual=[x.replace(".list.item.",".list.element.") for f in batch.schema for x in leaves(f)]
        assert len(actual)==len(fields) and set(actual)==set(fields)
        yield from batch.to_pylist()


def schema():
    meta=check()
    for scope,i,fields in (("agent_sessions",0,SESSION_FIELDS),("agent_session_logs",PARTS[0],EVENT_FIELDS)):
        stream,pf=open_projected(meta[scope,i],fields,True)
        print("Inspected metadata bytes",stream.total,flush=True)

def read_sessions(meta):
    stream,pf=open_projected(meta,SESSION_FIELDS)
    summary=Counter()
    ordered=[]
    for s in project(pf,SESSION_FIELDS):
        user=(s["user"] or {}).get("type")
        who="user" if user and user.lower()=="user" else "unknown" if not user else "other"
        sid,task=opaque(s["id"]),opaque((s["task"] or {}).get("id"))
        summary["account_"+who]+=1
        summary["sessions"]+=1
        summary["log_found"]+=int(s["log_found"] is True)
        if not sid or not task:
            summary["missing_key"]+=1
            continue
        ordered.append((task,sid,s["session_index"],s["created_at"],s["completed_at"],who,s["log_found"] is True))
    summary["session_bytes"]=stream.total
    assert summary["sessions"]==pf.metadata.num_rows
    return summary,ordered


def sessions(meta):
    counts=Counter()
    tasks=defaultdict(list)
    ids=Counter()
    origin=None
    with ThreadPoolExecutor(3) as pool:
        for flow,rows in pool.map(read_sessions,[meta["agent_sessions",k] for k in range(3)]):
            counts.update(flow)
            for task,sid,index,start,end,kind,found in rows:
                tasks[task].append((sid,index,start,end,kind,found))
                ids[sid]+=1
                if index is not None:
                    origin=min(origin,index) if origin is not None else index
            print("Structural session rows",counts["sessions"],flush=True)
    assert origin in (0,1)
    counts["session_origin"]=origin
    counts["tasks"]=len(tasks)
    counts["repeated_session_keys"]=sum(n>1 for n in ids.values())
    assert counts["sessions"]==635886
    eligible={}
    for task,rows in tasks.items():
        if any(ids[row[0]]!=1 for row in rows):
            counts["task_duplicate"]+=1
            continue
        if any(i is None for _,i,*_ in rows) or sorted(r[1] for r in rows)!=list(range(origin,origin+len(rows))):
            counts["task_gap"]+=1
            continue
        if len(rows)==1:
            counts["singleton"]+=1
            continue
        counts["followups"]+=1
        rows.sort(key=lambda r:r[1])
        (prev,_,begin,end,person,prior),(sid,_,start,_,actor,current)=rows[:2]
        if any(x is None for x in [start,begin,end]):
            time="missing"
        elif end<begin or start<begin:
            time="reversed"
        elif end>start:
            time="overlap"
        else:
            time="ordered"
        pair="other" if "other" in (person,actor) else "unknown" if "unknown" in (person,actor) else "user"
        logs="both" if current and prior else "only_prior" if prior else "only_current" if current else "neither"
        counts["time_"+time]+=1
        counts["pair_"+pair]+=1
        counts["logs_"+logs]+=1
        counts["ordered_"+pair]+=time=="ordered"
        counts["valid_"+pair]+=time=="ordered" and logs=="both"
        assert sid not in eligible and sid!=prev
        eligible[sid]=[time,pair,logs]
    assert sum(counts[x] for x in ("task_duplicate","task_gap","singleton","followups"))==counts["tasks"]
    save(STASH/"pairs.json",eligible)
    save(STASH/"session_flow.json",counts)
    print("Task and chronology verification",counts["tasks"],"tasks",len(eligible),"first follow-ups",flush=True)


def marker(data):
    """Earliest list only. A streamed fragment with no ID still counts as a list."""
    choices=data.get("choices") or []
    flags,slots=[],[]
    for pick in choices:
        for key in ("message","delta"):
            piece=(pick or {}).get(key) or {}
            tools=piece.get("tool_calls") or []
            if not tools:
                continue
            flags.append(piece.get("role")=="assistant")
            slots.append([opaque((tool or {}).get("id")) for tool in tools])
    if not slots:
        return None,None
    if len(choices)!=1 or any(len(s)!=1 for s in slots) or len({s[0] for s in slots})!=1:
        return "multiple",None
    if not slots[0][0]:
        return "missing_id",None
    if not all(flags):
        return "unclear_role",None
    return "identified",slots[0][0]


@dataclass
class Block:
    number:int=0
    first:int|None=None
    last:int|None=None
    gap:bool=False
    bad:bool=False
    found:str|None=None
    token:str|None=None
    later:int=0
    linked:int=0
    user_role:bool=False

    def consume(self,row):
        index=row["entry_index"]
        if not self.number:
            self.first=index
        elif self.last is None or index!=self.last+1:
            self.gap=True
        if index is None:
            self.gap=True
        self.number+=1
        self.last=index
        data=row["data"] or {}
        if self.found:
            if self.token and opaque(data.get("tool_call_id"))==self.token:
                self.later+=1
                self.linked+=data.get("role")=="tool"
            return
        self.user_role |= data.get("role")=="user"
        self.bad |= row["parsed"] is not True
        what,self.token=marker(data)
        if what:
            if self.bad:
                self.found="unparsed"
                self.token=None
            else:
                self.found=what

    def result(self):
        state=self.found or ("unparsed" if self.bad else "absent")
        return [self.first,self.gap,state,self.later,self.linked,self.user_role]


def events(item):
    i,meta=item
    stream,pf=open_projected(meta,EVENT_FIELDS)
    seen={}
    repeat=set()
    edge=set()
    current=None
    block=None
    counts=Counter()
    low=None
    for row in project(pf,EVENT_FIELDS):
        sid=opaque((row["session"] or {}).get("id"))
        counts["event_rows"]+=1
        counts["unparsed_rows"]+=row["parsed"] is not True
        if row["entry_index"] is not None:
            low=min(low,row["entry_index"]) if low is not None else row["entry_index"]
        if not sid:
            counts["missing_event_key"]+=1
            if current:
                edge.add(current)
                seen[current]=block.result()
            current=None
            continue
        if sid!=current:
            if current is not None:
                seen[current]=block.result()
            else:
                edge.add(sid)
            if sid in seen:
                repeat.add(sid)
            current=sid
            block=Block()
        block.consume(row)
    if current is not None:
        edge.add(current)
        seen[current]=block.result()
    assert counts["event_rows"]==pf.metadata.num_rows and low is not None
    counts["event_bytes"]=stream.total
    out=dict(partition=i,origin=low,counts=counts,blocks=seen,repeated=sorted(repeat),boundary=sorted(edge))
    save(STASH/f"part_{i}.json",out)
    print("Partition",i,"event rows",counts["event_rows"],"distinct blocks",len(seen),flush=True)


def main():
    flags=sys.argv[1:]
    if flags==["--schema"]:
        schema()
        return
    if flags not in (["--compute"],["--sessions"],["--blocks"]):
        raise SystemExit("Choose --schema, --sessions, --blocks or --compute")
    meta=check()
    if flags!=["--blocks"] and not all((STASH/p).exists() for p in ("pairs.json","session_flow.json")):
        sessions(meta)
    if flags!=["--sessions"]:
        jobs=[(i,meta["agent_session_logs",i]) for i in PARTS if not (STASH/f"part_{i}.json").exists()]
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(events,jobs))
    print("Finished structural projection",flush=True)


if __name__=="__main__":
    main()
