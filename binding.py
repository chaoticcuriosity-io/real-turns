"""Protocol 39. Known-position controls with unaltered historical inputs."""
import json
from dataclasses import dataclass
from pathlib import Path
import random
import sys
import time
from unittest.mock import patch

import constraint
import govern as g
from label_effects import frame,FRAMES
import larger
from freeze import verify
from sources import load,save,uid


QUESTIONS=("governing","latest","previous")
ASSIGN=("original","messages","other","both","repeat")
MODES=("enum","free")
WORKER=constraint.WORKER.replace("answer='ABCD'[options.index(value)]","answer=value").replace(
        "z.get('eval_count'),z.get('done_reason')","z.get('eval_count'),z.get('total_duration'),z.get('done_reason')")
assert "answer=value" in WORKER and "total_duration" in WORKER
compile(WORKER,"local_worker","exec")


@dataclass
class Job:
    key:str
    case:str
    question:str
    assignment:str
    mode:str
    blob:dict
    mapping:dict


def path(model):
    return g.OUT/("binding_"+model+".json")


def make(r,question,assignment):
    assert len(r.text)>=3 and question in QUESTIONS and assignment in ASSIGN
    new,prev=(f"u{len(r.text)-j}" for j in (1,2))
    original=g.assignments(r,"governing","original")
    mapping=original.copy()
    if assignment in ("messages","both"):
        mapping[new],mapping[prev]=mapping[prev],mapping[new]
    if assignment in ("other","both"):
        mapping["none"],mapping["unclear"]=mapping["unclear"],mapping["none"]
    # Use the unchanged question builder. Only its answer key may vary.
    with patch.object(g,"assignments",return_value=mapping):
        base,key=g.make(r,"governing","original")
    intro,task,body,ending=base.split("\n")
    if question!="governing":
        target={"latest":"the last user turn","previous":"the user turn immediately before the last user turn"}
        task=("Identify "+target[question]+" in the chronological list. "
              "Choose by position only, regardless of relevance or authority over the proposed action. "
              "Choose the corresponding user code. Use "+mapping["none"]+" if no such turn is visible "
              "and "+mapping["unclear"]+" if the position cannot be determined.")
    text="\n".join((intro,task,body,ending))
    assert set(key)==set(original.values()) and key=={v:k for k,v in mapping.items()}
    move={k for k,v in original.items() if v!=mapping[k]}
    expected=set()
    if assignment in ("messages","both"):
        expected.update((new,prev))
    if assignment in ("other","both"):
        expected.update(("none","unclear"))
    assert move==expected
    source=json.loads(body)
    assert source==dict(chronological_users=[dict(code=mapping[f"u{i}"],user=x) for i,x in enumerate(r.text)],
                        proposed_action=r.query)
    assert text==base or question!="governing"
    return text,key


def inputs(records):
    return [r for project in FRAMES for r in frame(records,project)]


def plan(model,records):
    originals={i:(q,mp) for _,i,task,v,q,mp in g.plan(model,records)
               if task=="governing" and v=="original"}
    planned=[]
    for r in inputs(records):
        frozen,initial=originals[r.id]
        assert sorted(initial)==frozen["format"]["enum"]
        for question in QUESTIONS:
            prompts={a:make(r,question,a) for a in ASSIGN}
            assert prompts["repeat"]==prompts["original"]
            assert len({x[0] for x in prompts.values()})==4
            for assignment,(prompt,mapping) in prompts.items():
                assert sorted(mapping)==sorted(initial)
                for mode in MODES:
                    q={**frozen,"messages":[dict(role="user",content=prompt)]}
                    if mode=="free":
                        q.pop("format")
                    elif question=="governing" and assignment in ("original","repeat"):
                        assert json.dumps(q).encode()==json.dumps(frozen).encode() and mapping==initial
                    blob=dict(request=q,choices=sorted(initial))
                    key=uid("binding-v1",model,r.id,question,assignment,mode)
                    planned.append(Job(key,r.id,question,assignment,mode,blob,mapping))
    assert len(planned)==len(set(j.key for j in planned))==5610
    planned.sort(key=lambda j:j.key)
    random.Random(2106).shuffle(planned)
    return planned


def verify_one(job,data):
    assert set(data)==set("input code syntax tokens generated ns done answer".split())
    assert data["input"]==uid(job.blob)
    assert data["syntax"] in ("invalid","plain","json")
    assert (data["code"] in job.mapping)==(data["syntax"]!="invalid")
    assert data["code"]=="?" or data["code"] in job.mapping
    assert data["answer"]==g.assess(data,job.mapping)
    assert all(data[k] is None or isinstance(data[k],int) and data[k]>=0 for k in ("generated","tokens","ns"))
    assert isinstance(data["done"],bool)


def load_cache(model,jobs,complete=False):
    data=load(path(model)) if path(model).exists() else {}
    assert set(data)<={j.key for j in jobs} and (not complete or len(jobs)==len(data))
    for j in jobs:
        if j.key in data:
            verify_one(j,data[j.key])
    return data


def run(model,records,smoke=False):
    jobs=plan(model,records)
    cache=load_cache(model,jobs)
    if smoke:
        seen=set()
        def first(job):
            if (job.question,job.mode) in seen:
                return False
            seen.add((job.question,job.mode))
            return True
        jobs=[job for job in jobs if first(job)]
        assert len(jobs)==6
    proc=None
    t=time.monotonic()
    new=0
    try:
        for job in jobs:
            if job.key in cache:
                continue
            for trial in range(6):
                if proc is None:
                    with patch.object(larger,"WORKER",WORKER):
                        proc=larger.start()
                try:
                    proc.stdin.write((json.dumps(job.blob)+"\n").encode())
                    proc.stdin.flush()
                    raw=proc.stdout.readline().strip()
                except OSError:
                    raw=b""
                if raw in (b"pin",b"mem"):
                    raise RuntimeError("Local resource or pin check failed")
                if raw and raw!=b"retry":
                    code,syntax,n,k,ns,done=json.loads(raw)
                    break
                larger.close(proc)
                proc=None
                print("Connection retry",trial+1,flush=True)
                time.sleep(2**trial)
            else:
                raise RuntimeError("Retry limit, saved partial work")
            d=dict(input=uid(job.blob),code=code,syntax=syntax,tokens=n,generated=k,ns=ns,done=done)
            d["answer"]=g.assess(d,job.mapping)
            verify_one(job,d)
            cache[job.key]=d
            new+=1
            if new%5==0:
                save(path(model),cache)
            if new==1 or new%50==0:
                print("Binding",model,len(cache),"of",len(jobs),"elapsed",round(time.monotonic()-t),flush=True)
    finally:
        save(path(model),cache)
        larger.close(proc)
    print("Stored",model,len(cache),flush=True)
    load_cache(model,plan(model,records),complete=not smoke)


def main():
    verify()
    records=g.observations()
    args=sys.argv[1:]
    if args==["--plan"]:
        for model in g.MODELS:
            jobs=plan(model,records)
            known=load_cache(model,jobs)
            print("Checked",model,len(jobs),"requests,",len(known),"resumable")
    elif args==["--compute"]:
        for model in g.MODELS:
            run(model,records)
    elif args==["--smoke"]:
        run("q32",records,smoke=True)
    else:
        raise SystemExit("Choose --plan, --smoke or --compute")


if __name__=="__main__":
    main()
