"""Study 60. Paired positions and specific citations, never inferred authority."""
from collections import defaultdict
import csv
from pathlib import Path
import sys

from binding_analysis import correct, fmt, totals
from design import ci
from freeze import verify
from govern_analysis import chosen
import position_codes as c
import index_release
from sources import save

BAD=c.g.INVALID
NAMES=("panels","effects","switches","work")
COUNTS=dict(panels=120,effects=156,switches=60,work=12)
BASE=Path("results")
PAIRS=(("both","original"),("wording","original"),("labels","original"),
       ("both","wording"),("both","labels"))


def desired(q,a,b,target):
    """The two responses give a known success, known failure, or unresolved pair."""
    known=[x for x in (a,b) if x!=BAD]
    if q=="governing":
        if any(not chosen(x) for x in known) or len(set(known))>1:
            return 0
    elif any(x!=target for x in known):
        return 0
    return 1 if len(known)==2 else None


def panel(rows,q,observed):
    known=q!="governing"
    all_valid=equal=wrong=other=nonmessage=changed=0
    single=[0,0]
    missed=[0,0]
    scores=[]
    for r,(a,b) in zip(rows,observed,strict=True):
        target=correct(r,q)
        other_pos=correct(r,"previous" if q=="latest" else "latest") if known else None
        scores.append(desired(q,a,b,target))
        for j,answer in enumerate((a,b)):
            missed[j]+=answer==BAD
            single[j]+=int(answer==target if known else bool(chosen(answer)))
        if BAD in (a,b):
            continue
        all_valid+=1
        if a!=b:
            changed+=1
        elif known:
            equal+=a==target
            wrong+=a!=target
            other+=a==other_pos
        elif chosen(a):
            equal+=1
        else:
            nonmessage+=1
    n=len(rows)
    assert equal==scores.count(1)
    assert all_valid==equal+changed+wrong+nonmessage
    assert scores.count(None)<=n-all_valid
    z=dict(n=n,attempts=2*n,missing_original=missed[0],missing_swap=missed[1],
           incomplete=n-all_valid,success=equal,first=single[0],second=single[1],changes=changed,
           stable_wrong=wrong if known else None,stable_other=other if known else None,
           stable_nonmessage=None if known else nonmessage,masked=0)
    if 1 in (all_valid,n-all_valid,n-missed[0],n-missed[1]) or (
            any(n-all_valid-v==1 for v in missed)):
        for field in ("first","second","changes","stable_wrong","stable_other","stable_nonmessage"):
            z[field]=None
        z["masked"]=1
    elif known and wrong==1:
        z["stable_other"]=None
        z["masked"]=1
    return z,scores


def contrast(rows,question,policy,values):
    """Compute paired effects on all cases. Unknowns fail the operational endpoint."""
    interaction=policy=="interaction"
    if interaction:
        first,second="interaction","none"
        arms={"both":1,"wording":-1,"labels":-1,"original":1}
    else:
        first,second=policy
        arms={first:1,second:-1}
    cases=[]
    lo=hi=up=down=0
    for i,r in enumerate(rows):
        x={a:values[a][i] for a in arms}
        delta=sum(weight*int(x[a]==1) for a,weight in arms.items())
        lower=delta+sum(min(0,w) for a,w in arms.items() if x[a] is None)
        upper=delta+sum(max(0,w) for a,w in arms.items() if x[a] is None)
        assert lower<=delta<=upper
        lo+=lower
        hi+=upper
        up+=delta>0
        down+=delta<0
        cases.append(dict(cluster=r.cluster,value=delta))
    lower,upper=ci(cases,lambda r:r["value"])
    n=len(rows)
    net=sum(e["value"] for e in cases)
    assert interaction or net==up-down
    rule="descriptive"
    if question=="governing":
        rule="positive"
    elif policy==("both","original"):
        rule="gain" if question=="previous" else "preserve"
    elif policy==("both","wording") and question=="previous":
        rule="positive"
    def passes(total):
        if rule=="positive":
            return int(total>0)
        if rule=="gain":
            return int(10*total>=n)
        if rule=="preserve":
            return int(20*total>=-n)
        return None
    out=dict(first=first,second=second,n=n,net=net,gains=up if not interaction else None,
             losses=down if not interaction else None,effect=fmt(net/n),
             lower95=fmt(lower),upper95=fmt(upper),rule=rule,passed=passes(net),
             minimum=fmt(lo/n),maximum=fmt(hi/n),robust=passes(lo),masked=0)
    out["_contributors"]=up+down
    return out


def switch(reference,trial):
    assert len(reference)==len(trial)
    n=len(reference)
    complete=[(x,y) for x,y in zip(reference,trial,strict=True) if BAD not in (x,y)]
    changed=sum(a!=b for a,b in complete)
    valid=len(complete)
    mask=1 in (valid,n-valid,n-valid-reference.count(BAD),
               n-valid-trial.count(BAD))
    return dict(n=n,incomplete=n-valid,changes=None if mask else changed,masked=int(mask))


def analyze(rows,keys,answers,prior,out):
    costs=[]
    small=len(rows)<10 or keys["groups"]<5
    assert not small  # Checked from the locked cohort before inference. Stop if this changes.
    for q in c.TOPICS:
        mapping={}
        quality={}
        lost={}
        for layout in c.designs(q):
            records=[[answers[r.id,q,a,layout] for a in c.MAPS] for r in rows]
            costs.extend(d for row in records for d in row)
            pairs=[[d["answer"] for d in row] for row in records]
            coded,success=panel(rows,q,pairs)
            mapping[layout]=pairs
            quality[layout]=success
            lost[layout]=coded["incomplete"]
            out["panels"].append(dict(**keys,question=q,layout=layout,**coded))
        contrasts=[("labels","original")] if q=="governing" else [*PAIRS,"interaction"]
        for policy in contrasts:
            pair=contrast(rows,q,policy,quality)
            affected=c.LAYOUTS if policy=="interaction" else policy
            # Suppress the missing-case decomposition when it resolves a singleton.
            if any(lost[v]==1 or len(rows)-lost[v]==1 for v in affected):
                for f in ("gains","losses","minimum","maximum","robust"):
                    pair[f]=None
                pair["masked"]=1
            out["effects"].append(dict(**keys,question=q,**pair))
        for j,code in enumerate(c.MAPS):
            ref=[v[j] for v in mapping["original"]]
            if q=="governing":
                test=[v[j] for v in mapping["labels"]]
                out["switches"].append(dict(**keys,question=q,assignment=code,comparison="labels",
                                            **switch(ref,test)))
            if keys["frame"]=="long":
                previous=[prior[r.id,q,code]["answer"] for r in rows]
                out["switches"].append(dict(**keys,question=q,assignment=code,comparison="repeat",
                                            **switch(previous,ref)))
    assert len(costs)==len(rows)*20
    out["work"].append(dict(**keys,**totals(costs)))

def guard(out):
    assert {k:len(v) for k,v in out.items()}==COUNTS
    assert sum(x["n"] for x in out["work"])==sum(x["attempts"] for x in out["panels"])==9840
    index={}
    for r in out["panels"]:
        key=(r["project"],r["reader"],r["frame"],r["question"],r["layout"])
        assert key not in index
        index[key]=r
        n,f=r["n"],r["incomplete"]
        assert n>=10 and 5<=r["groups"]<=n and r["attempts"]==n*2
        a,b=r["missing_original"],r["missing_swap"]
        assert 0<=max(a,b)<=f<=min(a+b,n) and 0<=r["success"]<=n-f
        if 1 in (n-f,f,n-a,n-b,f-a,f-b):
            assert r["masked"] and all(r[k] is None for k in (
                "first","second","changes","stable_wrong","stable_other","stable_nonmessage"))
        else:
            assert r["success"]<=min(r["first"],r["second"])
            assert n-f==r["success"]+r["changes"]+(r["stable_wrong"] or 0)+(r["stable_nonmessage"] or 0)
            if r["stable_wrong"]==1:
                assert r["masked"] and r["stable_other"] is None
    for r in out["effects"]:
        k=(r["project"],r["reader"],r["frame"],r["question"])
        n=r["n"]
        if r["first"]=="interaction":
            keys=("both","original","wording","labels")
        else:
            keys=(r["first"],r["second"])
        panels=[index[k+(x,)] for x in keys]
        assert sum(x["success"]*(1 if i<len(keys)//2 else -1) for i,x in enumerate(panels))==r["net"]
        assert fmt(r["net"]/n)==r["effect"]
        assert (r["lower95"] is not None)==(r["upper95"] is not None)==(r["groups"]>=10)
        assert r["masked"]==int(any(1 in (t["incomplete"],n-t["incomplete"]) for t in panels))
        if r["masked"]:
            assert all(r[f] is None for f in ("gains","losses","minimum","maximum","robust"))
        else:
            assert float(r["minimum"])<=float(r["effect"])<=float(r["maximum"])
            if r["first"]!="interaction":
                assert r["net"]==r["gains"]-r["losses"] and r["gains"]+r["losses"]<=n
    for r in out["switches"]:
        assert r["n"]>=10 and r["groups"]>=5
        assert (r["changes"] is None)==bool(r["masked"])
        if not r["masked"]:
            assert 1 not in (r["incomplete"],r["n"]-r["incomplete"])
            assert 0<=r["changes"]<=r["n"]-r["incomplete"]


def check_earlier(rows,project,model,old):
    """Test the computation on Study 39 as recorded, with no proxy cells for the new arms."""
    with (BASE/"binding_pairs.csv").open(encoding="utf-8-sig",newline="") as f:
        recorded=[r for r in csv.DictReader(f) if r["reader"]==model and r["project"]==project
                  and r["mode"]=="enum" and r["pair"]=="joint"]
    with (BASE/"binding_returns.csv").open(encoding="utf-8-sig",newline="") as f:
        attempts=[r for r in csv.DictReader(f) if r["reader"]==model and r["project"]==project
                  and r["mode"]=="enum" and r["assignment"] in c.MAPS]
    for q in c.TOPICS:
        answers=[[old[r.id,q,v]["answer"] for v in c.MAPS] for r in rows]
        a,score=panel(rows,q,answers)
        assert not a["incomplete"] and None not in score
        pair,=[r for r in recorded if r["question"]==q]
        assert a["changes"]==int(pair["changes"])
        if pair["stable_wrong"]:
            assert a["stable_wrong"]==int(pair["stable_wrong"])
        for v,fld in zip(c.MAPS,("first","second"),strict=True):
            ret,=[r for r in attempts if r["question"]==q and r["assignment"]==v]
            assert a[fld]==int(ret["specific" if q=="governing" else "correct"])
        assert sum(score)==a["success"]
        # Use only the archived responses to check the new release decision.
        z=dict(question=q, **a)
        if index_release.sensitive_panel(z):
            index_release.omit(z, index_release.DETAIL)
            assert all(z[k] is None for k in index_release.DETAIL.split())
        else:
            assert not z["masked"] and z["changes"]==a["changes"]


def main(check=False):
    verify()
    rows=c.g.observations()
    out=defaultdict(list)
    for model in c.g.MODELS:
        jobs,old=c.plan(model,rows)
        if not check:
            saved=c.service.load_checked(c.path(model),jobs,complete=True,check=c.b.verify_one)
            answers={(j.case,j.question,j.assignment,j.mode):saved[j.key] for j in jobs}
            assert len(answers)==len(saved)==4920
        for project in c.SUBSETS:
            check_earlier(c.sample(rows,project,"long"),project,model,old)
            for frame in c.FRAMES:
                events=c.sample(rows,project,frame)
                groups=len({r.cluster for r in events})
                assert groups>=5 and len(events)>=10
                if not check:
                    analyze(events,dict(project=project,reader=model,frame=frame,groups=groups),answers,old,out)
    if check:
        print("Verified the earlier two-map counts, all long-history prompts and 12 eligible panels.")
        return
    guard(out)
    export=index_release.project(out)
    count=index_release.restore_test(out,export)
    print("Checked newly protected position fields",count)
    out=export
    save(c.g.OUT/"position_codes_tables.json",dict(out))
    for name in NAMES:
        with (BASE/("index_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(out[name][0]),lineterminator="\n")
            w.writeheader()
            w.writerows(out[name])
    print("Verified position labels, paired operational estimates and disclosure guards.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in ([],["--earlier"]):
        raise SystemExit("Use --earlier before new inference or no argument for the completed run")
    main(sys.argv[1:]==["--earlier"])
