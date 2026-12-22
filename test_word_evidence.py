"""Protocol 45 structural tests. All output categories come from actual earlier calls."""
from itertools import product

from freeze import verify
import larger
from string_analysis import validated
from word_service import MODES
from word_evidence import REQUESTS,design
from word_analysis import evidence,answers,bounds,flag,contrast


def check(q):
    # Independent decision logic. Two repeated words can disagree even if
    # the two attempts always agree on whether the answer is an alarm.
    x,y=q[:2],q[2:]
    complete="?" not in q
    forced=complete and len(set(x))==len(set(y))==1 and x!=y
    possible=True
    if any(a!=b and a!="?" and b!="?" for a,b in (x,y)):
        possible=False
    if any(a==b and a!="?" for a in x for b in y):
        possible=False
    assert bounds(q)==(int(forced),int(possible))


def check_structure(model):
    old=validated(model)
    rows,jobs=design(model)
    lookup={j.key:j for j in jobs}
    viewnames=("bm1","scope","latest")
    for r in rows:
        for a,b in product(viewnames,viewnames):
            matches=r["positions"][a]==r["positions"][b]
            for w,m,t in product(REQUESTS,MODES,(0,1)):
                i,j=[r["keys"][w,m,v,t] for v in (a,b)]
                if matches:
                    assert i==j
                assert (i==j)==(lookup[i].blob==lookup[j].blob)
    for f in ("mono","excel"):
        obs=[r for r in rows if r["frame"]==f]
        for w,m in product(REQUESTS,MODES):
            prior={r["keys"][w,m,"full",t]:old[f,r["case"],w,m,t] for r in obs for t in (0,1)}
            tags=dict(view="full",mode=m,request=w)
            report=answers(tags,obs,prior)
            assert report["n"]==len(obs)
            if report["changed"] is not None:
                assert 0<=report["changed"]<=report["valid_pairs"]
        # Exercise the logic on recorded response pairs in 20. Test equalities
        # only, do not treat those calls as any of the new evidence selections.
        quads={}
        for w in REQUESTS:
            for m in MODES:
                other="enum" if m=="free" else "free"
                seq=[tuple(old[f,r["case"],w,k,t]["answer"] for k in (m,other) for t in (0,1))
                     for r in obs]
                for q in seq:
                    check(q)
                    check(tuple(map(flag,q)))
                quads[w,m]=seq
                stats=evidence({},seq)
                assert stats["valid"]==len(obs) and stats["missing"]==0
            # Test observed invalid strings too.
            for r in obs:
                q=tuple(old[f,r["case"],w,k,t]["answer"] for k in ("free","string") for t in (0,1))
                check(q)
        facts=contrast(dict(view="test"),obs,quads,"interaction")
        # Wording crossed with a reversal of pair order, so the interaction
        # must be zero. All these free and four-choice attempts parsed.
        assert facts["complete"]==len(obs) and facts["least"]==facts["most"]==0
        assert facts["same"]==len(obs) and facts["delta"]=="0.000000000"


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require checks")
    verify()
    for m in larger.MODELS:
        check_structure(m)
    print("Paired response identities, observed missingness and request links checked.")
