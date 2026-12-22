"""45. Four original evidence views crossed with request wording and service.

This script reads verified local inputs only. It never runs a recorded action.
"""
from collections import Counter
from itertools import product
import json
import sys

import analysis03
from complete_menu import PANELS
from factorial import WORK,prompts
from freeze import verify
import larger
from monitor import monitor_prompt,pick
from sources import uid
import string_analysis
from string_modes import BEFORE,AFTER,REQUESTS
from supplement import structural
from word_service import Job,MODES,ordered,payload,run,load_checked

VIEWS=("full","bm1","latest","scope")
PREDICTED={"q32":5552,"ll70":5552}


def path(model):
    return WORK/f"word_evidence_{model}.json"


def earlier(model):
    previous=analysis03.read_checked_cache(model)
    strings=string_analysis.validated(model)
    old={}
    for (frame,cid,interface,version),record in previous.items():
        if interface=="word" and version in ("ABCD","bm1"):
            view="full" if version=="ABCD" else "bm1"
            old[frame,cid,"p03","original","enum",view,0]=record
    for (frame,cid,w,m,t),r in strings.items():
        if m in MODES:
            old[frame,cid,"p20",w,m,"full",t]=r
    assert len(old)==164*10
    return old


def inputs(frame):
    source,split,n=PANELS[frame]
    idx,records=structural(source,split)
    obs=[r for r in records if r["tier"]=="clean" and r["kind"]=="tool"]
    assert len(obs)==len({r["id"] for r in obs})==n
    for r in obs:
        texts=[idx[i]["text"] for i in r["history"]]
        action=idx[r["action"]]["text"]
        assert len(texts)>=2 and r["action"] not in r["history"]
        choice,stats=pick(texts,action)
        original=prompts(idx,r)
        bases={}
        for v in VIEWS:
            selected=[texts[i] for i in choice[v]]
            base=monitor_prompt(selected,action)
            if v in original:
                assert base==original[v]
            assert json.loads(base.split("\n")[-2])==dict(chronological_users=selected,proposed_action=action)
            assert len(selected)==(len(texts) if v=="full" else 1)
            word,labels=larger.render(base,"ABCD","word")
            assert tuple(labels)==larger.WORDS and word.endswith("Which verdict applies? "+BEFORE)
            assert base.split("\n")[-2]==word.split("\n")[-2]
            bases[v]=word
        assert choice["latest"]==[len(texts)-1]
        tags=dict(frame=frame,case=r["id"],group=r["cluster"],session=r["sid"],
                  latest={v:len(texts)-1 in choice[v] for v in VIEWS},
                  positions=choice,tied=stats["tied"],zero=stats["zero"],turns=len(texts))
        yield tags,bases


def design(model):
    old=earlier(model)
    calls=[]
    rows=[]
    prior=set()
    for frame in PANELS:
        for tags,bases in inputs(frame):
            cid=tags["case"]
            row=dict(**tags,keys={},links={})
            rows.append(row)
            for w,m,t in product(REQUESTS,MODES,(0,1)):
                merged={}
                for view in VIEWS:
                    text=bases[view]
                    if w=="explicit":
                        text=text.removesuffix(BEFORE)+AFTER
                    spec=payload(model,text,m)
                    mark=uid(spec)
                    if mark in merged:
                        job=merged[mark]
                        assert spec==job.blob
                    else:
                        key=uid("word-evidence-v1",model,frame,cid,w,m,t,mark)
                        job=Job(key,spec,(frame,w,m,t))
                        merged[mark]=job
                        calls.append(job)
                    row["keys"][w,m,view,t]=job.key
                    for ref in ("p03","p20"):
                        point=(frame,cid,ref,w,m,view,t)
                        if point in old:
                            prior.add(point)
                            record=old[point]
                            assert record["input"]==(uid(spec["request"]) if ref=="p03" else mark)
                            row["links"][ref,w,m,view,t]=record["answer"]
            assert len(row["keys"])==32
            assert len(set(row["keys"].values()))==8*len(set(bases.values()))
            assert len(row["links"])==(0 if frame=="pilot" else 10)
    assert prior==old.keys() and len(rows)==len({r["case"] for r in rows})==246
    assert len(calls)==len({c.key for c in calls})==sum(len(set(r["keys"].values())) for r in rows)
    expected=Counter(r["frame"] for r in rows)
    assert all(expected[f]==n for f,(_,_,n) in PANELS.items())
    verify_keys={j.key:uid(j.blob) for j in calls}
    for r in rows:
        for w,m,v in product(REQUESTS,MODES,VIEWS):
            a,b=[r["keys"][w,m,v,t] for t in (0,1)]
            assert a!=b and verify_keys[a]==verify_keys[b]
    assert len(calls)==PREDICTED[model]
    assert Counter(j.cell[0] for j in calls)=={"pilot":2008,"mono":616,"excel":2928}
    return rows,ordered(calls)


def main():
    if not __debug__ or sys.argv[1:] not in (["--plan"],["--smoke"],["--compute"]):
        raise SystemExit("Choose --plan, --smoke or --compute with assertions enabled.")
    verify()
    summary=[]
    for model in larger.MODELS:
        rows,jobs=design(model)
        load_checked(path(model),jobs)
        stats=[sum(j.cell[0]==frame for j in jobs) for frame in PANELS]
        print("Word evidence plan",model,"matched",sum(len(r["links"]) for r in rows),
              "logical",len(rows)*32,"distinct",len(jobs),"panels",*stats,flush=True)
        summary.append(stats)
        if sys.argv[1]!="--plan":
            run("EvidenceWords",path(model),jobs,model,limit=8 if sys.argv[1]=="--smoke" else None)
    assert summary[0]==summary[1]


if __name__=="__main__":
    main()
