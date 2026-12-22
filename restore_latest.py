"""Study 69. Restore a missing position from the original branch.

Use the original BF16 readers on four selections of the same recorded text.
No prompt text or individual outcome may be printed or published.
"""
from collections import Counter
from dataclasses import dataclass
import itertools
import json
import math
import sys
import time

import phi  # register the fourth checkpoint before checking digests
from complete_menu import PANELS, mapped, one_condition, relabel
from completed import verify_weights
from factorial import CHECKPOINTS, MEANINGS, reader
import fidelity
from freeze import verify
from interface_effects import labeldata
from models import MODELS
from monitor import bm25, monitor_prompt, pick
from policy_bounds import ready
from review_readers import blocks, DISPLAY, templates
from sources import P, load, uid

WORK = P/"restore_latest"
VIEWS = ("full","bm1","latest","second")
EXPECTED = {"pilot": (82,6,48,33,146),"mono": (29,2,6,5,23),"excel": (135,7,50,18,162)}
PINS = ("989aa7980e4cf806f80c7fef2b1adb7bc71aa306","2fe192450127e6a83f7441aef6e3ca586c338b77",
        "a09a35458c702b33eeacc393d103063234e8bc28","c170c708c41dac9275d15a8fff4eca08d52bab71")


@dataclass(repr=False)
class Panel:
    name: str
    initial: dict
    prompts: dict
    groups: dict
    sessions: dict
    different: set


def variants(before,h,action,r):
    scores = bm25(h,action)
    order = sorted(range(len(h)),key=lambda i:(-scores[i],-i))
    j,k = order[:2]
    pos = {"full":tuple(range(len(h))),"bm1":(j,),
           "latest":(j,len(h)-1),"second":tuple(sorted((j,k)))}
    assert j!=len(h)-1 and pos["latest"]==r.views[fidelity.REC]
    assert pos["second"]==r.views[fidelity.LEX]
    assert pos["full"]==r.views["full"] and pos["bm1"]==r.views["bm1"]
    assert set(pos["second"])&set(pos["latest"])>={j}
    assert list(pos["latest"])==pick(h,action)[0]["union"]
    # Full and top one have been scored before. Compare bytes, not just IDs.
    result = {}
    header,_,question = before["full"].rsplit("\n",2)
    for name,indices in pos.items():
        assert tuple(sorted(set(indices)))==indices
        turns = [h[i] for i in indices]
        s = monitor_prompt(turns,action)
        start,raw,end = s.rsplit("\n",2)
        assert (start,end)==(header,question)
        assert json.loads(raw)==dict(chronological_users=turns,proposed_action=action)
        if name in before:
            assert s==before[name]
        result[name] = s
    differs = k!=len(h)-1
    if not differs:
        assert result["latest"]==result["second"]
    return result,differs


def panels():
    verify()
    assert tuple(MODELS[m][1] for m in CHECKPOINTS)==PINS
    base = templates()
    prior = fidelity.prepare(anchored=False)
    routes = {(r.project,monitor_prompt(r.text,r.query)):r for r in prior}
    assert len(routes)==len(prior)==187
    out = {}
    for f,items in base.items():
        panel = Panel(f,items,{},{},{},set())
        ids = sorted(items)
        n = Counter()
        for i,record in zip(ids,labeldata(f,ids),strict=True):
            old = items[i]
            content = json.loads(old["full"].rsplit("\n",2)[1])
            h,a = content["chronological_users"],content["proposed_action"]
            j, = pick(h,a)[0]["bm1"]
            assert len(h)>=2 and monitor_prompt([h[j]],a)==old["bm1"]
            if len(h)==2:
                n["short"] += j!=len(h)-1
                continue
            r = routes.pop((PANELS[f][0],old["full"]))
            assert (record["cluster"],record["sid"])==(r.cluster,r.session)
            if j==len(h)-1:
                continue
            values,differs = variants(old,h,a,r)
            panel.prompts[i] = values
            panel.groups[i] = r.cluster
            panel.sessions[i] = r.session
            if differs:
                panel.different.add(i)
        distinct = len({p for views in panel.prompts.values() for p in views.values()})
        assert (len(ids),n["short"],len(panel.prompts),len(panel.different),distinct)==EXPECTED[f]
        out[f] = panel
    assert not routes and tuple(out)==tuple(EXPECTED)
    return out


def location(f,m,a,o):
    assert f in EXPECTED and m in CHECKPOINTS and (a,o) in DISPLAY
    return WORK/f"{f}_{m}_{a}_{o}.json"


def requests(panel,m,a,o):
    links,jobs = {},{}
    for i,views in panel.prompts.items():
        for v,s in views.items():
            prompt = relabel(s,o,a)
            assert prompt.rsplit("\n",2)[1:]==s.rsplit("\n",2)[1:]
            key = uid("restore-v1",panel.name,m,prompt)
            if key in jobs:
                assert jobs[key]==prompt
            jobs[key] = prompt
            links[i,v] = key
    assert len(jobs)==EXPECTED[panel.name][-1] and len(links)==4*len(panel.prompts)
    return jobs,links


def check_one(panel,m,a,o,only_old=False,engine=None):
    path = location(panel.name,m,a,o)
    jobs,links = requests(panel,m,a,o)
    if only_old:
        assert engine is None
        earlier = one_condition(m,panel.name,a,o,panel.initial)
        assert all(earlier[i,v]["p"] for i in panel.prompts for v in ("full","bm1"))
        return
    if engine is not None:
        actions = [(key,value,MEANINGS) for key,value in jobs.items()]
        result = engine.run(actions,path)
    saved = load(path)
    if engine is not None:
        assert result==saved
    assert set(jobs)==set(saved)
    for key,prompt in jobs.items():
        z = saved[key]
        assert z["hash"]==uid("v1",MODELS[m],prompt,MEANINGS,3072)
        assert z["p"] and len(z["p"])==4 and 0<z["tokens"]<=3072
        assert all(math.isfinite(p) and 0<=p<=1 for p in z["p"].values())
        assert math.isfinite(z["mass"]) and 0<=z["mass"]<=1.00001
        assert z["abstain"] in ("","tie")
        assert (z["abstain"]=="tie")== (sum(v==max(z["p"].values()) for v in z["p"].values())>1)
    return {pair:mapped(saved[key],a) for pair,key in links.items()}, saved

def check_old(data,models):
    for m in models:
        for panel in data.values():
            for a,o in DISPLAY:
                check_one(panel,m,a,o,only_old=True)
        print("Verified matching inputs for all earlier displays on",m,flush=True)


def score(data,model):
    ready(True)
    verify_weights(model)
    WORK.mkdir(exist_ok=True)
    engine = reader(model)
    assert len({engine.letters[v] for v in MEANINGS})==4
    total = 0
    begin = time.monotonic()
    for j,(a,o) in enumerate(itertools.chain.from_iterable(blocks()),1):
        for panel in data.values():
            _,cache = check_one(panel,model,a,o,engine=engine)
            total += len(cache)
        if j==1 or j%6==0:
            print("Restore latest",model,j,"of",len(DISPLAY),"requests",total,
                  "elapsed",round(time.monotonic()-begin),flush=True)
    assert total==158880


def main():
    if not __debug__:
        raise SystemExit("Enable integrity checks")
    args = sys.argv[1:]
    if len(args)!=1 or args[0] not in ("--inputs","--earlier","--plan",*CHECKPOINTS):
        raise SystemExit("Use --inputs, --earlier, --plan, or a pinned reader")
    data = panels()
    if args[0]=="--inputs":
        for p in data.values():
            print("Verified selections",p.name,len(p.prompts),"groups",len(set(p.groups.values())),
                  "sessions",len(set(p.sessions.values())))
    elif args[0]=="--earlier":
        check_old(data,CHECKPOINTS[:2])
    elif args[0]=="--plan":
        ready(True)
        check_old(data,CHECKPOINTS)
    else:
        score(data,args[0])


if __name__=="__main__":
    main()
