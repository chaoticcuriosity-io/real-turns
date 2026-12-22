"""75. Screen substantive updates with or without the observed request.

The original hidden prompt, form and settings are verified against study 10.
No outcomes or old classifications determine membership or assignments.
"""
from collections import Counter
import json
import sys

from freeze import verify
import govern as g
from govern_analysis import read
from mask_jobs import Job, PLACEMENTS, REPEATS, check_grid, run
from sources import P,uid

FORMS=("original","rotated")
SIZE={"pi":82,"mono":29,"excel":135}
CALLS=2952
ROOT=P/"proposal_screen"


def path(model):
    return ROOT/(model+"_calls.json")


def sample(records):
    by_user={(r.source,r.user):r for r in records if r.kind=="screen"}
    assert len(by_user)==sum(r.kind=="screen" for r in records)==609
    actions=[r for r in records if r.immediate and r.kind=="tool"]
    assert Counter(r.source for r in actions)==SIZE
    result=[]
    for r in actions:
        u=by_user[r.source,r.user]
        assert r.id!=u.id and r.action and not u.action and r.query and not u.query
        assert r.text==u.text and r.session==u.session and r.cluster==u.cluster
        assert len(r.text)>=2 and all(isinstance(t,str) and t for t in r.text)
        result.append((u,r))
    assert len(result)==len({u.id for u,r in result})==len({r.id for u,r in result})==246
    return result


def render(prompt,users,action,placement):
    lines=prompt.split("\n")
    assert len(lines)==11 and placement in PLACEMENTS
    base=json.loads(lines[-2])
    assert base==dict(chronological_users=users)
    extra=dict(proposed_action=action)
    data={"hidden":base,"after":{**base,**extra},"before":{**extra,**base}}[placement]
    lines[-2]=json.dumps(data,ensure_ascii=False)
    text="\n".join(lines)
    original=prompt.split("\n")
    assert lines[:-2]==original[:-2] and lines[-1]==original[-1]
    check=json.loads(text.split("\n")[-2])
    assert check==data and list(check)==list(data)
    if placement=="hidden":
        assert text==prompt
    else:
        assert text!=prompt and check.pop("proposed_action")==action
    assert check==base
    return text


def plan(m,records):
    prior=read(records,m)
    frozen={(i,v):(request,mapping) for _,i,q,v,request,mapping in g.plan(m,records) if q=="change"}
    assert len(frozen)==3*609
    jobs=[]
    for u,r in sample(records):
        for form in FORMS:
            original,key=frozen[u.id,form]
            prompt=original["messages"][0]["content"]
            assert g.make(u,"change",form)==(prompt,key)
            assert len(key)==7 and set(key.values())==set(g.CATEGORIES)
            assert sorted(key)==original["format"]["enum"]
            assert prior[u.id,"change",form]["input"]==uid(original)
            if form=="original":
                assert prior[u.id,"change","repeat"]["input"]==uid(original)
            else:
                assert all(frozen[u.id,"original"][1][k]!=v for k,v in key.items())
            for pos in PLACEMENTS:
                text=render(prompt,u.text,r.query,pos)
                request={**original,"messages":[dict(role="user",content=text)]}
                if pos=="hidden":
                    assert json.dumps(request)==json.dumps(original)
                blob=dict(request=request,choices=sorted(key))
                for copy in REPEATS:
                    cell=(r.id,"change",form,pos,copy)
                    jobs.append(Job(uid("proposal-screen-75",m,*cell),blob,cell,key))
    check_grid(jobs,CALLS)
    return jobs


def main(args):
    if not __debug__ or args not in (["--plan"],["--compute"]):
        raise SystemExit("Choose --plan or --compute with assertions enabled")
    verify()
    records=g.observations()
    for m in g.MODELS:
        tasks=plan(m,records)
        print("Verified",m,len(tasks),"request identities on",sum(SIZE.values()),"first proposals.",flush=True)
        if args==["--compute"]:
            run("ProposalScreen",path(m),tasks,m)


if __name__=="__main__":
    main(sys.argv[1:])
