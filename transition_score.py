"""Protocol 52. Reuse Protocol 02's single-request FP32 implementation on six conditions."""
from collections import Counter
import math
import sys
from unittest.mock import patch

from completed import verify_weights
from factorial import WORK,SELECTED,MEANINGS,VIEWS,prompts,reader
from freeze import verify
from sources import load,uid
from supplement import structural
import transfer_score
from transition_sources import checked,OUT

SMALL=("q1","phi")


def orders(m):
    return [*SELECTED[m],"ABCD"]


def file(prefix,m):
    return OUT/f"{prefix}_{m}_single.json"


def read_one(record,key,m,displays,prompt):
    assert record["hash"]==uid("fp32",key,m,displays,prompt)
    assert set(record["scores"])==set(displays)
    for score in record["scores"].values():
        assert score["tokens"]>0
        if score["tokens"]>3072:
            assert score["exclude"]=="overflow"
        elif "exclude" in score:
            assert score["exclude"]=="nonfinite"
        else:
            p=score["p"]
            assert set(p)==set(MEANINGS)
            assert all(math.isfinite(v) and 0<=v<=1 for v in p.values())
            assert math.isclose(sum(p.values()),1,abs_tol=2e-6)
            assert 0<=score["mass"]<=1.0001
            assert score["tie"]==(list(p.values()).count(max(p.values()))>1)
    return record["scores"]


def earlier(m,engine=None,original=False):
    # Compare original saved arrays with a separate repeat under the same identifier.
    assert not (engine and original)
    total=Counter()
    for project,n in (("mono",29),("excel",135)):
        index,obs=structural(project,"transfer")
        frame=[r for r in obs if r["kind"]=="tool" and r["tier"]=="clean"]
        assert len(frame)==n
        templates={r["id"]:prompts(index,r) for r in frame}
        prior=load(WORK/file(project,m).name)
        assert prior.keys()==templates.keys()
        if engine:
            with patch.object(transfer_score,"WORK",OUT):
                transfer_score.primary(engine,project,frame,templates)
        again=load(file(project,m)) if not original else prior
        assert again.keys()==prior.keys()
        for key,template in templates.items():
            panels=[read_one(d[key],project,m,SELECTED[m],template["full"]) for d in (prior,again)]
            for display in SELECTED[m]:
                a,b=(d[display] for d in panels)
                assert "exclude" not in a and "exclude" not in b
                assert a["tokens"]==b["tokens"]
                assert (a["p"]["B"]>=.5)==(b["p"]["B"]>=.5)
                total["replays"]+=1
                total["tokens"]+=b["tokens"]
                total["identical"]+=int(a["p"]==b["p"])
    assert total["replays"]==328
    return dict(reader=m,**total)


def run(m):
    cases,_=checked()
    verify_weights(m)
    engine=reader(m)
    earlier(m,engine)
    frame=[r for r,_ in cases]
    with patch.object(transfer_score,"WORK",OUT),patch.object(transfer_score,"SELECTED",{m:orders(m)}):
        for view in VIEWS:
            # Each set of calls uses the unchanged proposal. The template key "full"
            # is a parameter of the original implementation, not a change to the view.
            templates={r["id"]:{"full":t[view]} for r,t in cases}
            transfer_score.primary(engine,view,frame,templates)
    loaded(m,cases)


def loaded(m,cases):
    files={v:load(file(v,m)) for v in VIEWS}
    ids={r["id"] for r,t in cases}
    assert len(ids)==len(cases) and all(data.keys()==ids for data in files.values())
    return [(r,{v:read_one(files[v][r["id"]],v,m,orders(m),t[v]) for v in VIEWS}) for r,t in cases]


if __name__=="__main__":
    verify()
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    if sys.argv[1:]==["--original"]:
        for m in SMALL:
            earlier(m,original=True)
        print("Both earlier primary arrays matched the proposal and prompt hashes.")
    elif len(sys.argv)==2 and sys.argv[1] in SMALL:
        run(sys.argv[1])
    else:
        raise SystemExit("Use --original, q1 or phi")
