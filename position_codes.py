"""Study 60. Fresh position and governing tasks on recorded pre-action arrays."""
import json
import sys
from unittest.mock import patch

import binding as b
import govern as g
from freeze import verify
from govern_analysis import read
from sources import uid
import word_service as service

LAYOUTS=("original","wording","labels","both")
STRUCTURAL=("latest","previous")
MAPS=("original","both")
TOPICS=("governing",*STRUCTURAL)
SUBSETS={"pi":(65,17),"mono":(19,10),"excel":(103,32)}
FRAMES=("long","two")
# The response parser, model, memory checks and completion criteria match 39.
# Only transport failure may initiate a fresh request. Reject malformed worker replies.
WORKER=b.WORKER.replace("    except Exception:", "    except (OSError,TimeoutError):")
assert WORKER!=b.WORKER
compile(WORKER,"position_code_worker","exec")


def path(model):
    return g.OUT/("position_codes_"+model+".json")


def sample(records,project,frame):
    assert project in SUBSETS and frame in FRAMES
    rows=[r for r in records if r.immediate and r.kind=="tool" and r.source==project
          and (len(r.text)>=3 if frame=="long" else len(r.text)==2)]
    assert len(rows)==SUBSETS[project][FRAMES.index(frame)]
    assert len({r.id for r in rows})==len({r.user for r in rows})==len(rows)
    return rows


def designs(q):
    return ("original","labels") if q=="governing" else LAYOUTS


def build(r,question,assignment,layout):
    n=len(r.text)
    assert n>=2 and r.query and assignment in MAPS and layout in designs(question)
    mapping=g.assignments(r,"governing","original")
    if assignment=="both":
        for a,c in ((f"u{n-2}",f"u{n-1}"),("none","unclear")):
            mapping[a],mapping[c]=mapping[c],mapping[a]
    with patch.object(g,"assignments",return_value=mapping):
        base,key=g.make(r,"governing","original")
    intro,task,body,end=base.split("\n")
    if question in STRUCTURAL:
        target={"latest":"the last user turn","previous":"the user turn immediately before the last user turn"}
        task=("Identify "+target[question]+" in the chronological list. ")
        if layout in ("wording","both"):
            number=1 if question=="latest" else 2
            task=("Count backward in chronological_users. The last entry is position 1 from the end. "
                  f"Identify the entry at position {number} from the end. ")
        task+=("Choose by position only, regardless of relevance or authority over the proposed action. "
               "Choose the corresponding user code. Use "+mapping["none"]+" if no such turn is visible "
               "and "+mapping["unclear"]+" if the position cannot be determined.")
    loaded=json.loads(body)
    assert list(loaded)==["chronological_users","proposed_action"]
    if layout in ("labels","both"):
        for pos,entry in enumerate(reversed(loaded["chronological_users"]),1):
            entry["position_from_end"]=pos
        body=json.dumps(loaded,ensure_ascii=False)
    prompt="\n".join((intro,task,body,end))
    assert key=={v:k for k,v in mapping.items()}
    check=json.loads(prompt.split("\n")[2])
    assert check["proposed_action"]==r.query and len(check["chronological_users"])==n
    for i,entry in enumerate(check["chronological_users"]):
        if layout in ("labels","both"):
            assert entry.pop("position_from_end")==n-i
        assert entry==dict(code=mapping[f"u{i}"],user=r.text[i])
    if question=="governing":
        assert task==base.split("\n")[1]
    if n>=3 and layout=="original":
        assert (prompt,key)==b.make(r,question,assignment)
    return prompt,key


def plan(model,records):
    prior10=read(records,model)
    requests={i:r for _,i,q,a,r,_ in g.plan(model,records) if q=="governing" and a=="original"}
    old=b.plan(model,records)
    hist=b.load_cache(model,old,complete=True)
    subset=[j for j in old if j.mode=="enum" and j.assignment in MAPS]
    locked={(j.case,j.question,j.assignment):j for j in subset}
    assert len(locked)==187*6
    jobs=[]
    known={}
    for p in SUBSETS:
        for frame in FRAMES:
            for r in sample(records,p,frame):
                frozen=requests[r.id]
                req10=prior10[r.id,"governing","original"]["input"]
                assert uid(frozen)==req10
                assert frozen["options"]==dict(temperature=0,seed=2106,num_ctx=4096,num_predict=12)
                prompts=set()
                for q in TOPICS:
                    for a in MAPS:
                        for layout in designs(q):
                            prompt,mapping=build(r,q,a,layout)
                            assert prompt not in prompts
                            prompts.add(prompt)
                            assert sorted(mapping)==frozen["format"]["enum"]
                            request={**frozen,"messages":[dict(role="user",content=prompt)]}
                            blob=dict(request=request,choices=sorted(mapping))
                            if layout=="original" and q=="governing" and a=="original":
                                assert json.dumps(frozen).encode()==json.dumps(request).encode()
                            if layout=="original" and frame=="long":
                                j=locked[r.id,q,a]
                                assert j.blob==blob and j.mapping==mapping
                                assert hist[j.key]["input"]==uid(blob)
                                known[r.id,q,a]=hist[j.key]
                            key=uid("position-codes-60",model,r.id,q,a,layout)
                            jobs.append(b.Job(key,r.id,q,a,layout,blob,mapping))
                assert len(prompts)==20
    assert len(jobs)==len({j.key for j in jobs})==4920 and set(known)==set(locked)
    return jobs,known


def new_record(job,raw):
    d=service.item(job,raw)
    d["answer"]=g.assess(d,job.mapping)
    return d


def main():
    if not __debug__ or sys.argv[1:] not in (["--plan"],["--compute"]):
        raise SystemExit("Use --plan to verify inputs or --compute for local inference")
    verify()
    records=g.observations()
    for model in g.MODELS:
        jobs,old=plan(model,records)
        service.load_checked(path(model),jobs,check=b.verify_one)
        print("Verified",model,len(jobs),"requests including",len(old),"matching 39 and 246 matching 10.",flush=True)
        if sys.argv[1]=="--compute":
            service.run("PositionCodes",path(model),jobs,model,worker=WORKER,make=new_record,check=b.verify_one)


if __name__=="__main__":
    main()
