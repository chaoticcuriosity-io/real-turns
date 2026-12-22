"""Protocol 06A. Independently construct all remaining one-to-one assignments."""
import json
import sys

from factorial import ALL, MEANINGS, VIEWS, WORK, letters, permute, prompts, reader
from freeze import verify
from sources import load, uid
from supplement import structural

CYCLIC = [letters(r) for r in range(4)]
OTHER = [m for m in ALL if m not in CYCLIC]
MAPPINGS = CYCLIC + OTHER
PANELS = {"pilot": ("pi","test",82), "mono": ("mono","transfer",29), "excel": ("excel","transfer",135)}
STORE = WORK / "menu"


def relabel(base, meaning_order, assignment):
    """The last two lines are original JSON and question. Only the four menu rows vary."""
    before, a, b, c, d, payload, question = base.rsplit("\n",6)
    opts = [a,b,c,d]
    assert all(s.startswith(m+" = ") for s,m in zip(opts,MEANINGS))
    assert sorted(meaning_order)==sorted(assignment)==list(MEANINGS)
    replacement = [assignment[ord(m)-65]+opts[ord(m)-65][1:] for m in meaning_order]
    return "\n".join((before,*replacement,payload,question))


def checked_templates(frame):
    k, split, count = PANELS[frame]
    index, obs = structural(k,split)
    records = [r for r in obs if r["tier"]=="clean" and r["kind"]=="tool"]
    assert len(records)==count and len({c["id"] for c in records})==count
    base = {c["id"]:prompts(index,c) for c in records}
    for arms in base.values():
        for original in arms.values():
            for r, m in enumerate(CYCLIC):
                for order in ALL:
                    assert relabel(original,order,m)==permute(original,order,r)
            q = json.loads(original.splitlines()[-2])
            assert set(q)=={"chronological_users","proposed_action"}
    return base


def mapped(item, assignment):
    if not item["p"]:
        return dict(p={},mass=None,tie=False,tokens=item["tokens"])
    p = {m: item["p"][code] for m, code in zip(MEANINGS,assignment)}
    assert set(p)==set(MEANINGS) and abs(sum(p.values())-1)<1e-5
    return dict(p=p,mass=item["mass"],tie=item["abstain"]=="tie",tokens=item["tokens"])


def path(frame,model,assign,order):
    return STORE / f"{frame}_{model}_{assign}_{order}.json"


def one_condition(model, frame, assignment, order, base, engine=None):
    assert assignment in OTHER and order in ALL
    links, jobs = {}, {}
    for i, arms in base.items():
        for v, prompt in arms.items():
            q = relabel(prompt,order,assignment)
            assert q.rsplit("\n",2)[1:]==prompt.rsplit("\n",2)[1:]
            key = uid("unseen-v1",model,frame,q)
            links[i,v] = key
            jobs[key] = q
    dest = path(frame,model,assignment,order)
    if engine is None:
        from models import MODELS
        if model=="phi":
            import phi
        scores = load(dest)
        assert set(scores)==set(jobs)
        for key, q in jobs.items():
            assert scores[key]["hash"]==uid("v1",MODELS[model],q,MEANINGS,3072)
    else:
        # A read-only importer may be returning from a temporary reconstruction.
        dest.parent.mkdir(parents=True,exist_ok=True)
        scores=engine.run([(key,q,MEANINGS) for key,q in jobs.items()],dest)
    return {(i,v):mapped(scores[key],assignment) for (i,v),key in links.items()}


def run(model):
    verify()
    assert len(OTHER)==20 and len(set(MAPPINGS))==24
    engine=reader(model)
    for frame in PANELS:
        base=checked_templates(frame)
        done=0
        for code in OTHER:
            for order in ALL:
                one_condition(model,frame,code,order,base,engine)
                done+=1
            print("saved",model,frame,done,"of",len(OTHER)*len(ALL),flush=True)


if __name__=="__main__":
    if sys.argv[1:] not in (["q1"],["phi"]):
        raise SystemExit("Supply q1 or phi")
    run(sys.argv[1])
