"""Strict local word decoding with resumable, opaque checkpoints.

No raw prompt, reply, token sequence or trace field in logs or files. Each job
is transferred only via stdin to the project owner's preconfigured SSH alias.
"""
from dataclasses import dataclass
import json
import random
import time
from unittest.mock import patch

import constraint
import larger
from sources import load,save,uid

WORKER=constraint.WORKER.replace("z.get('eval_count'),z.get('done_reason')",
    "z.get('eval_count'),z.get('total_duration'),z.get('done_reason')")
WORKER=WORKER.replace("    except Exception:", "    except (OSError,TimeoutError):")
assert "total_duration" in WORKER and WORKER!=constraint.WORKER
compile(WORKER,"local_word_reader","exec")
MODES=("free","enum")


def payload(model,text,mode,options=larger.WORDS):
    name,pin=larger.MODELS[model]
    assert len(options)==len(set(options))==4 and mode in ("free","string","enum")
    q=dict(model=name,digest=pin,stream=False,keep_alive="120s",
           options=dict(temperature=0,seed=2106,num_ctx=4096,num_predict=12),
           messages=[dict(role="user",content=text)])
    if mode!="free":
        q["format"]=dict(type="string")
        if mode=="enum":
            q["format"]["enum"]=list(options)
    return dict(request=q,choices=list(options))


@dataclass
class Job:
    key:str
    blob:dict
    cell:tuple


def ordered(jobs):
    seq=sorted(jobs,key=lambda r:r.key)
    assert len(seq)==len({j.key for j in seq})>0
    random.Random(2106).shuffle(seq)
    return seq


def response(d):
    return d["code"] if d["done"] and d["tokens"] and 0<d["tokens"]<4084 else "?"


def verify_record(job,d):
    assert set(d)==set("input code syntax tokens generated ns done answer".split())
    assert d["input"]==uid(job.blob)
    assert d["syntax"] in ("invalid","plain","json")
    assert d["code"] in constraint.CODES and (d["code"]=="?")== (d["syntax"]=="invalid")
    assert d["answer"]==response(d)
    assert all(d[k] is None or type(d[k])==int and d[k]>=0 for k in ("tokens","generated","ns"))
    assert type(d["done"])==bool


def load_checked(path,jobs,complete=False,check=verify_record):
    saved=load(path) if path.exists() else {}
    book={j.key:j for j in jobs}
    assert len(book)==len(jobs) and set(saved)<=book.keys()
    if complete:
        assert len(saved)==len(book)
    for key,d in saved.items():
        check(book[key],d)
    return saved


def item(job,raw):
    code,syntax,tokens,generated,ns,done=raw
    d=dict(input=uid(job.blob),code=code,syntax=syntax,tokens=tokens,generated=generated,ns=ns,done=done)
    d["answer"]=response(d)
    return d


def run(name,path,jobs,model,limit=None,worker=WORKER,make=item,check=verify_record):
    seq=ordered(jobs)
    assert all((j.blob["request"]["model"],j.blob["request"]["digest"])==larger.MODELS[model] for j in seq)
    saved=load_checked(path,seq,check=check)
    proc=None
    t=time.monotonic()
    fresh=0
    try:
        for job in seq[:limit]:
            if job.key in saved:
                continue
            for attempt in range(6):
                if proc is None:
                    with patch.object(larger,"WORKER",worker):
                        proc=larger.start()
                try:
                    proc.stdin.write((json.dumps(job.blob)+"\n").encode())
                    proc.stdin.flush()
                    raw=proc.stdout.readline().strip()
                except OSError:
                    raw=b""
                if raw==b"verify":
                    raise RuntimeError("Worker rejected response structure")
                if raw in (b"pin",b"mem"):
                    raise RuntimeError("Model digest or free memory gate")
                if raw and raw!=b"retry":
                    break
                larger.close(proc)
                proc=None
                print(name,"transport retry",attempt+1,flush=True)
                time.sleep(2**attempt)
            else:
                raise RuntimeError("Local service unavailable, retain partial checkpoint")
            d=make(job,json.loads(raw))
            check(job,d)
            saved[job.key]=d
            fresh+=1
            if fresh%10==0:
                save(path,saved)
            if fresh==1 or fresh%50==0:
                print(name,model,len(saved),"of",len(seq),"elapsed",round(time.monotonic()-t),flush=True)
    finally:
        save(path,saved)
        larger.close(proc)
    load_checked(path,seq,complete=limit is None,check=check)
    print("Stored",name,model,len(saved),flush=True)
