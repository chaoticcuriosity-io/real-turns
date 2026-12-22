"""75. Proposal-dependent nominations and exact repeated-call controls."""
from collections import Counter
import sys

import binding
from freeze import verify
import govern as g
from govern_analysis import describe,read
from mask_jobs import PLACEMENTS,REPEATS,export,intervals,points,protect,work
import proposal_screen as s
import word_service as service

RANKS=(32,4969)


def earlier(records,actions):
    """Exercise grouping and repeat comparisons only on real earlier calls."""
    for m in g.MODELS:
        old=read(records,m)
        for source,n in s.SIZE.items():
            pairs=[]
            for u,r in actions:
                if r.source!=source:
                    continue
                a,b=[old[u.id,"change",v]["answer"] for v in ("original","repeat")]
                diff=int(a in g.POSITIVE)-int(b in g.POSITIVE)
                pairs.append((r.cluster,diff))
            assert len(pairs)==n
            intervals(pairs,RANKS)
    print("Earlier user screens and groups checked. Zero new calls.")


def classify(responses):
    """Return signed reversal, penalty, exact category and placement flags."""
    hide,after,before=(responses[k] for k in PLACEMENTS)
    shown=(*after,*before)
    entire=(*hide,*shown)
    assert len(entire)==6 and all(x in (*g.CATEGORIES,g.INVALID) for x in entire)
    positive=lambda seq:{x in g.POSITIVE for x in seq}
    penalty=g.INVALID in entire or len(positive(hide))>1
    reverse=0
    if not penalty and len(positive(shown))==1:
        reverse=int(shown[0] in g.POSITIVE)-int(hide[0] in g.POSITIVE)
    strict=(g.INVALID not in entire and len(set(hide))==len(set(shown))==1 and hide[0]!=shown[0])
    moved=(g.INVALID not in shown and len(positive(before))==len(positive(after))==1
           and positive(before)!=positive(after))
    assert not (reverse and (penalty or moved))
    return reverse,int(penalty),int(strict),int(moved)


def audit(raw,calculated):
    # Independent vector of all six raw categories. No union over proposal IDs
    # across readers. The two diagnostic counts need not be nested.
    a,b,c,d,e,f=raw
    q=[-1 if x==g.INVALID else int(x not in ("none","unclear")) for x in raw]
    err=-1 in q or q[0]!=q[1]
    up=q==[0,0,1,1,1,1]
    down=q==[1,1,0,0,0,0]
    assert calculated==(int(up)-int(down),int(err),int(-1 not in q and a==b and a!=c and c==d==e==f),
                        int(q[2:] in ([0,0,1,1],[1,1,0,0])))


def panel(m,records):
    tasks=s.plan(m,records)
    store=service.load_checked(s.path(m),tasks,complete=True,check=binding.verify_one)
    found={j.cell:store[j.key]["answer"] for j in tasks}
    assert len(found)==s.CALLS
    return found,work(m,store,s.CALLS)


def tabulate(source,m,form,rows,found):
    detail={}
    contributions=[]
    for r in rows:
        answers={k:tuple(found[r.id,"change",form,k,t] for t in REPEATS) for k in PLACEMENTS}
        result=classify(answers)
        audit([x for seq in answers.values() for x in seq],result)
        detail[r.id]=result
        contributions.append((r.cluster,abs(result[0])-result[1]))
    n=len(rows)
    assert len(detail)==n==s.SIZE[source]
    flips=sum(abs(z[0]) for z in detail.values())
    penalty=sum(z[1] for z in detail.values())
    net=flips-penalty
    assert flips+penalty<=n and net==sum(x for k,x in contributions)
    summary=describe(rows)
    assert summary["n"]==n
    uncertainty=intervals(contributions,RANKS) if form=="original" else dict(boot_lo="",boot_hi="",drop_lo="",drop_hi="")
    core=dict(project=source,reader=m,form=form,n=n,sessions=summary["sessions"],groups=summary["components"],
              reversals=flips,repeat_problems=penalty,net=net,points=points(net,n),
              clears_five=int(20*net>=n),**uncertainty)
    counts=dict(category=sum(z[2] for z in detail.values()),placement=sum(z[3] for z in detail.values()))
    diagnostics=dict(project=source,reader=m,form=form,n=n,**protect(counts,n))
    return core,diagnostics,{k:v[0] for k,v in detail.items()}


def overlap(a,b):
    assert set(a)==set(b)
    pairs=Counter((v,b[k]) for k,v in a.items())
    return pairs[-1,-1]+pairs[1,1]


def compute(records,actions):
    out={"proposal_work":[],"proposal_screen":[],"proposal_checks":[],"proposal_overlap":[]}
    readers={}
    for m in g.MODELS:
        readers[m],counts=panel(m,records)
        out["proposal_work"].append(counts)
    for project,n in s.SIZE.items():
        rows=[r for _,r in actions if r.source==project]
        signed={}
        for m in g.MODELS:
            for form in s.FORMS:
                core,diagnostics,signed[m,form]=tabulate(project,m,form,rows,readers[m])
                out["proposal_screen"].append(core)
                out["proposal_checks"].append(diagnostics)
        values={m:overlap(signed[m,"original"],signed[m,"rotated"]) for m in g.MODELS}
        values["readers"]=overlap(signed["q32","original"],signed["ll70","original"])
        out["proposal_overlap"].append(dict(project=project,n=n,**protect(values,n)))
    assert list(map(len,out.values()))==[2,12,12,3]
    main=[r for r in out["proposal_screen"] if r["project"]!="pi" and r["form"]=="original"]
    assert len(main)==4
    assert all(r["clears_five"]==int(r["net"]>=dict(mono=2,excel=7)[r["project"]]) for r in main)
    assert sum(r["calls"] for r in out["proposal_work"])==5904
    return out


def main(args):
    if not __debug__ or args not in ([],["--earlier"]):
        raise SystemExit("Use --earlier for an earlier-data check or no flag for the final analysis")
    verify()
    records=g.observations()
    actions=s.sample(records)
    if args:
        earlier(records,actions)
        return
    export(compute(records,actions))


if __name__=="__main__":
    main(sys.argv[1:])
