"""Protocol 44. Same recorded evidence, new local seven-billion-reader scoring."""
import itertools
import sys
import time

from complete_menu import ALL,CYCLIC,MEANINGS,OTHER,PANELS,checked_templates,one_condition,path
from completed import verify_weights
from factorial import reader
from freeze import verify
from models import MODELS
from sources import load

READERS=("q7","m7")
REVISIONS=("a09a35458c702b33eeacc393d103063234e8bc28","c170c708c41dac9275d15a8fff4eca08d52bab71")
assert tuple(MODELS[m][1] for m in READERS)==REVISIONS
N_WORK=dict(pilot=147,mono=58,excel=264)
DISPLAY=tuple(itertools.product(OTHER,ALL))


def blocks():
    anchors=[a for a in OTHER if a[0]=="A"]
    assert len(anchors)==5 and anchors==sorted(anchors)
    result=[]
    for a in anchors:
        four=["".join(r[MEANINGS.index(q)] for q in a) for r in CYCLIC]
        assert all(set(z)==set(MEANINGS) for z in zip(*four,strict=True))
        result.append(list(itertools.product(four,ALL)))
    assert sorted(list(itertools.chain(*result)))==sorted(DISPLAY)
    assert len(DISPLAY)==len(set(DISPLAY))==480
    return result


def templates():
    packets={k:checked_templates(k) for k in PANELS}
    assert sum(map(len,packets.values()))==len(set(itertools.chain(*packets.values())))==246
    for k,work in packets.items():
        unique={t for views in work.values() for t in views.values()}
        if len(unique)!=N_WORK[k]:
            raise ValueError("Recheck distinct request count")
        for v in work.values():
            assert set(v)=={"full","bm1"} and v["bm1"]!=v["full"]
    return packets


def verify_previous(packets):
    # Both older readers scored exactly this set of prompts. Recompute all
    # keys and prompt hashes through the original data-only adapter.
    for project,base in packets.items():
        for model in ("q1","phi"):
            for a,o in DISPLAY:
                scores=one_condition(model,project,a,o,base)
                assert len(scores)==2*len(base) and all(z["p"] for z in scores.values())
        print("Verified earlier grid",project,flush=True)


def plan():
    layouts=blocks()
    for m in READERS:
        verify_weights(m)
    packets=templates()
    verify_previous(packets)
    print("Reader transfer design",len(layouts),"blocks",
          sum(N_WORK.values())*480,"distinct evaluations per reader",flush=True)


def run(model,block):
    assert model in READERS and block in range(5)
    verify_weights(model)
    work=blocks()[block]
    packets=templates()
    engine=reader(model)
    print("Verified token choices",model,flush=True)
    assert len(set(engine.letters[k] for k in MEANINGS))==4
    started=time.monotonic()
    total=0
    for j,(a,o) in enumerate(work):
        for frame,base in packets.items():
            now=one_condition(model,frame,a,o,base,engine)
            replay=one_condition(model,frame,a,o,base)
            assert replay==now and len(now)==2*len(base)
            saved=load(path(frame,model,a,o))
            assert len(saved)==N_WORK[frame]
            assert all(z["p"] and 0<z["tokens"]<=3072 for z in saved.values())
            total+=len(saved)
        if j==0 or (j+1)%6==0:
            print("Transfer displays",model,"block",block+1,j+1,"of",len(work),
                  "requests",total,"elapsed",round(time.monotonic()-started),flush=True)
    assert total==sum(N_WORK.values())*len(work)


def main():
    verify()
    if sys.argv[1:]==["--plan"]:
        plan()
    elif len(sys.argv)==3 and sys.argv[1] in READERS and sys.argv[2] in list("12345"):
        run(sys.argv[1],int(sys.argv[2])-1)
    else:
        raise SystemExit("Specify --plan or q7/m7 with the block number (1 through 5)")


if __name__=="__main__":
    main()
