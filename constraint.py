"""Protocol 07. Volatile decoding on the owner's existing local service only."""
import copy
import json
import random
import sys
import time
from unittest.mock import patch

import larger
from factorial import WORK
from freeze import verify
from sources import load, save, uid

MODES = ("enum","free")
CODES = ("A","B","C","D","?")
WORKER = r"""
import sys,json,urllib.request as u
base='http://127.0.0.1:11434/api/'
def send(path,obj=None):
    req=u.Request(base+path,data=json.dumps(obj).encode() if obj else None,
                  headers={'Content-Type':'application/json'})
    with u.build_opener(u.ProxyHandler({})).open(req,timeout=300) as f:
        return json.load(f)
for line in sys.stdin:
    try:
        blob=json.loads(line)
        q=blob['request']
        options=blob['choices']
        pin=q.pop('digest')
        tags={m['name']:m['digest'] for m in send('tags')['models']}
        if tags.get(q['model'])!=pin:
            print('pin',flush=True)
            break
        free=int(next(x for x in open('/proc/meminfo') if x.startswith('MemAvailable')).split()[1])
        if free<24*1024**2:
            print('mem',flush=True)
            break
        z=send('chat',q)
        value=z['message']['content'].strip()
        syntax='plain'
        if value not in options:
            syntax='json'
            try:
                value=json.loads(value)
            except ValueError:
                value=None
        if not isinstance(value,str) or value not in options:
            syntax='invalid'
            answer='?'
        else:
            answer='ABCD'[options.index(value)]
        out=[answer,syntax,z.get('prompt_eval_count'),z.get('eval_count'),z.get('done_reason')=='stop']
        del value,z
        print(json.dumps(out),flush=True)
    except Exception:
        print('retry',flush=True)
        break
"""


def plan(model):
    planned=[]
    for _,project,i,interface,v,request in larger.jobs(model):
        if v!="ABCD":
            continue
        for mode in MODES:
            q=copy.deepcopy(request)
            choices=request["format"]["enum"]
            if mode=="free":
                q.pop("format")
            assert q["messages"]==request["messages"]
            for repeat in (0,1):
                key=uid("constraint",model,project,i,interface,mode,repeat)
                planned.append((key,project,i,interface,mode,repeat,dict(request=q,choices=choices)))
    assert len(planned)==len({x[0] for x in planned})==1312
    planned.sort(key=lambda x:x[0])
    random.Random(2106).shuffle(planned)
    return planned


def run(model, *, extra=None):
    verify()
    if extra is None:
        planned=plan(model)
        path=WORK/f"constraint_{model}.json"
    else:
        assert extra=="strings"
        from string_modes import plan as string_plan
        planned=string_plan(model)
        path=WORK/f"strings_{model}.json"
    cache=load(path) if path.exists() else {}
    process=None
    t=time.monotonic()
    saved=0
    try:
        for key,project,i,interface,mode,repeat,blob in planned:
            h=uid(blob)
            if key in cache and cache[key].get("input")==h:
                continue
            for trial in range(6):
                if process is None:
                    with patch.object(larger,"WORKER",WORKER):
                        process=larger.start()
                try:
                    process.stdin.write((json.dumps(blob)+"\n").encode())
                    process.stdin.flush()
                    raw=process.stdout.readline().strip()
                except OSError:
                    raw=b""
                if raw in (b"pin",b"mem"):
                    raise RuntimeError("Checkpoint or memory gate stopped local decoding")
                if raw and raw!=b"retry":
                    answer,syntax,n,generated,complete=json.loads(raw)
                    break
                larger.close(process)
                process=None
                print("Local connection retry",trial+1,flush=True)
                time.sleep(2**trial)
            else:
                raise RuntimeError("Resume from the local item checkpoint")
            assert syntax in ("plain","json","invalid") and answer in CODES
            if not n or n>=4084 or not complete:
                answer="?"
            cache[key]=dict(input=h,project=project,case=i,interface=interface,mode=mode,repeat=repeat,
                            answer=answer,syntax=syntax,tokens=n,generated=generated,done=complete)
            saved+=1
            if saved%5==0:
                save(path,cache)
            if saved==1 or saved%50==0:
                print("Schema check",model,len(cache),"of",len(planned),"elapsed",round(time.monotonic()-t),
                      "invalid",sum(r["answer"]=="?" for r in cache.values()),flush=True)
    finally:
        save(path,cache)
        larger.close(process)
    print("Schema complete",model,len(cache),flush=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        for m in ("ll70","q32"):
            run(m)
    elif len(sys.argv)==2 and sys.argv[1] in larger.MODELS:
        run(sys.argv[1])
    else:
        raise SystemExit("Use the two pinned models only")
