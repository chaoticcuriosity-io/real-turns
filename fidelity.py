"""Protocol 22. Infer only on unmodified subsets of earlier eligible user turns."""
from dataclasses import dataclass
import json
import math
import sys

from factorial import CHECKPOINTS, MEANINGS, letters, permute, reader
from freeze import verify
import govern
import govern_analysis as choices
from monitor import bm25,monitor_prompt,pick
from prior_tool import DISPLAYS
from sources import P, load, uid

ROOT=P/"fidelity"
ROOT.mkdir(exist_ok=True)
COUNTS={"pi":(65,17,17,33),"mono":(19,9,9,5),"excel":(103,34,33,18)}
LEX="bm2"
REC="latest_older"
BASIC=("full",LEX,REC,"latest_two","bm1","latest","scope")
OPTIONAL=("governing","joint")


@dataclass
class Action:
    id:str
    project:str
    session:str
    cluster:str
    text:list
    query:str
    views:dict
    targets:dict


def base(r):
    a=pick(r.text,r.query)[0]
    scores=bm25(r.text,r.query)
    ranking=sorted(range(len(r.text)),key=lambda j:(-scores[j],-j))
    last=len(r.text)-1
    expected={**a,"bm2":sorted(ranking[:2]),"latest_two":[last-1,last],
              "latest_older":[next(j for j in ranking if j!=last),last]}
    views=choices.views(r)
    assert all(views[k]==set(expected[k]) for k in BASIC)
    assert len(views[LEX])==len(views[REC])==len(views["latest_two"])==2
    assert (last in views[LEX])==(views[LEX]==views[REC])
    return {k:tuple(sorted(views[k])) for k in BASIC}


def prepare(anchored=True):
    verify()
    frames=govern.observations()
    rows=[r for r in frames if r.immediate and r.kind=="tool" and len(r.text)>=3]
    if anchored:
        results={m:choices.read(frames,m) for m in govern.MODELS}
        decisions={k:choices.decisions(rows,results,k) for k in (4,6)}
    out=[]
    for j,r in enumerate(rows):
        views=base(r)
        targets={}
        if anchored:
            for k in (4,6):
                targets[k]={name:tuple(sorted(decisions[k][j][name])) for name in OPTIONAL}
                assert all(0<=p<len(r.text) for z in targets[k].values() for p in z)
                assert not targets[k]["joint"] or set(targets[k]["governing"])<=set(targets[k]["joint"])
            for name,t in targets[4].items():
                assert not targets[6][name] or targets[6][name]==t
                if t:
                    views[name]=t
        out.append(Action(r.id,r.source,r.session,r.cluster,r.text,r.query,views,targets))
    assert len(out)==len(set(r.id for r in out))==187
    for key,expected in COUNTS.items():
        group=[r for r in out if r.project==key]
        assert (len(group),len(set(r.session for r in group)),len(set(r.cluster for r in group)),
                sum(r.views[LEX]!=r.views[REC] for r in group))==expected
    return out


def path(model,j):
    assert model in CHECKPOINTS and 0<=j<17
    return ROOT/f"{model}_{j}.json"


def messages(actions,model,j):
    rotation,order=DISPLAYS[j]
    jobs={}
    links={}
    for r in actions:
        ref=monitor_prompt(r.text,r.query)
        before,_,after=ref.rsplit("\n",2)
        frozen=permute(ref,order,rotation)
        head,_,end=frozen.rsplit("\n",2)
        assert before and after==end
        for view,selected in r.views.items():
            assert tuple(sorted(set(selected)))==selected and selected
            users=[r.text[i] for i in selected]
            prompt=permute(monitor_prompt(users,r.query),order,rotation)
            start,payload,question=prompt.rsplit("\n",2)
            assert start==head and question==end
            assert json.loads(payload)=={"chronological_users":users,"proposed_action":r.query}
            key=uid("fidelity-v1",model,prompt)
            if key in jobs:
                assert jobs[key]==prompt
            jobs[key]=prompt
            links[r.id,view]=key
        for a in r.views:
            for b in r.views:
                if r.views[a]==r.views[b]:
                    assert links[r.id,a]==links[r.id,b]
    return jobs,links


def verify_design(anchors=False):
    rows=prepare(anchors)
    totals=set()
    for j in range(len(DISPLAYS)):
        jobs,links=messages(rows,"q1",j)
        totals.add((len(jobs),len(links)))
    assert len(totals)==1
    a,b=totals.pop()
    print("Verified",len(rows),"actions with",b,"views and",a,"distinct inputs per display.",
          "Nominations included." if anchors else "Baseline design only.",flush=True)


def scores(rows,model,j,engine=None):
    import models
    if model=="phi":
        import phi
    jobs,links=messages(rows,model,j)
    if engine is not None:
        engine.run([(k,p,MEANINGS) for k,p in jobs.items()],path(model,j))
    saved=load(path(model,j))
    assert set(saved)==set(jobs)
    remap=letters(DISPLAYS[j][0])
    for k,p in jobs.items():
        z=saved[k]
        assert z["hash"]==uid("v1",models.MODELS[model],p,MEANINGS,3072)
        if z["p"]:
            assert 0<z["tokens"]<=3072 and 0<=z["mass"]<=1.00001
            assert set(z["p"])==set(MEANINGS)
            assert all(math.isfinite(v) and 0<=v<=1 for v in z["p"].values())
            assert abs(sum(z["p"].values())-1)<.00001
        else:
            assert z["tokens"]>3072 and z["abstain"]=="over_budget"
    for pair,k in links.items():
        z=saved[k]
        p={a:z["p"][b] for a,b in zip(MEANINGS,remap)} if z["p"] else {}
        yield pair,dict(p=p,tokens=z["tokens"],tie=z["abstain"]=="tie",mass=z.get("mass"))


def compute(model):
    rows=prepare()
    engine=reader(model)
    for j in range(len(DISPLAYS)):
        assert len(dict(scores(rows,model,j,engine)))==sum(len(r.views) for r in rows)
        print("Fidelity",model,j+1,len(DISPLAYS),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    if sys.argv[1:]==["--design"]:
        verify_design()
    elif sys.argv[1:]==["--validate"]:
        verify_design(True)
    elif len(sys.argv)==2 and sys.argv[1] in CHECKPOINTS:
        compute(sys.argv[1])
    else:
        raise SystemExit("Use --design, --validate or one of the four pinned readers.")
