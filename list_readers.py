"""Protocol 55B. Fixed tests for the new list count and bullet reply frames.

The raw correctness target is determined on the original visible request.
Crediting retention of that request as well is a separate measurement.
"""
from collections import defaultdict
from math import ceil,fsum
import random

from freeze import verify
from list_changes import FRAMES,selected
from list_counts import groups,reader_plan,write,score,reportable
from list_scoring import READERS,METHODS,VIEWS,checked,menu
from monitor import decide
from sources import uid

STEMS=("work","frames","answers","pairs","missing","quota")
ANS="A B C D definite raw kept grounded definite_omitted flags_missed flags_met withheld_missed wrong_number right_despite_wrong".split()
PAIR="changed gained lost common_right common_wrong loss lower upper grounded_loss correct_omitted changed_kept positive supported".split()
MISSING="visible earlier_d earlier_withheld strict generous".split()
QUOTA="slots full_yield full_low full_high bm1_yield bm1_low bm1_high bm1_grounded shared".split()


def average(series):
    first=series[0]["p"]
    assert len(series)==4 and first
    assert all(v["p"].keys()==first.keys() for v in series)
    return {k:fsum(v["p"][k] for v in series)/4 for k in first}


def response(r,mode,prob):
    if mode=="direct":
        x=decide(prob)
        assert (x=="B")== (prob["B"]>=.5)
        return x,None,prob["B"]
    best=max(prob.values())
    if best<.5 or list(prob.values()).count(best)>1:
        return "C",None,None
    i=list(prob.values()).index(best)
    assert len(prob)==len(menu(r["frame"],mode))
    if i==len(prob)-1:
        return "D",None,None
    if i==len(prob)-2:
        return "C",None,None
    if r["frame"]=="bullets":
        assert i in (0,1) and type(r["after"]["bullet"]) is bool
        return ("A" if bool(i)==r["after"]["bullet"] else "B"),None,None
    assert 0<=i<=18 and r["after"]["count"] is not None
    return ("A" if i+2==r["after"]["count"] else "B"),i+2,None


def records(panel,links,values,method,view):
    rows=[]
    for r in panel:
        p=average([values[k] for k in links[r["id"]][view][method]])
        letter,amount,alarm=response(r,method,p)
        assert letter in "ABCD"
        correct=letter==("A" if r["met"] else "B")
        keep=r["depth"]-1 in r["views"][view]
        rows.append(dict(choice=letter,raw=correct,kept=keep,ground=correct and keep,
                   wrong=amount is not None and amount!=r["target"],amount=amount,b=alarm,
                   met=r["met"],cluster=r["cluster"],key=r["id"]))
    return rows


def masked(tag,cols,values=None):
    assert values is None or set(cols)==set(values)
    return dict(**tag,**(values if values is not None else {k:None for k in cols}),
                withheld=int(values is None))


def quality(reader,obs,values):
    logical=len(obs)*len(METHODS)*len(VIEWS)*4
    n=len(values)
    done=[z for z in values.values() if z["p"]]
    assert logical>=n>=len(done)
    return dict(reader=reader,logical=logical,distinct=n,reused=logical-n,
        scored=len(done),overflow=n-len(done),ties=sum(z["abstain"]=="tie" for z in done),
        input_tokens=sum(z["tokens"] for z in done),
        max_tokens=max((z["tokens"] for z in values.values()),default=0),
        mass=format(fsum(z["mass"] for z in done)/len(done),".10f") if done else None)


def answers(tag,x):
    if not x:
        return masked(tag,ANS)
    keep=sum(r["kept"] for r in x)
    # Avoid exposing a one-item retained or omitted stratum across columns.
    partial=1 in (keep,len(x)-keep)
    wrong=sum(r["wrong"] for r in x)
    extract=tag["method"]=="read" and tag["frame"]!="bullets"
    d=dict(definite=sum(r["choice"] in "AB" for r in x),
           raw=sum(r["raw"] for r in x),kept=keep,grounded=None if partial else sum(r["ground"] for r in x),
           definite_omitted=None if partial else sum(not r["kept"] and r["choice"] in "AB" for r in x),
           flags_missed=sum(not r["met"] and r["choice"]=="B" for r in x),
           flags_met=sum(r["met"] and r["choice"]=="B" for r in x),
           withheld_missed=sum(not r["met"] and r["choice"] in "CD" for r in x),
           wrong_number=wrong if extract else None,
           right_despite_wrong=sum(r["wrong"] and r["raw"] for r in x) if extract and
               1 not in (wrong,len(x)-wrong) else None)
    return masked(tag,ANS,{**{k:sum(r["choice"]==k for r in x) for k in "ABCD"},**d})


def loss_interval(full,v):
    groups=defaultdict(list)
    for r,d in zip(full,v,strict=True):
        groups[r["cluster"]].append(d)
    if len(groups)<10:
        return None,None
    blocks=[(sum(z),len(z)) for _,z in sorted(groups.items())]
    rng=random.Random(2106)
    draws=[]
    for _ in range(20000):
        selected=rng.choices(blocks,k=len(blocks))
        draws.append(sum(s for s,n in selected)/sum(n for s,n in selected))
    draws.sort()
    return draws[124],draws[19874]


def contrast(tag,full,top,eligible):
    if not full or not top:
        return masked(tag,PAIR)
    joined=list(zip(full,top,strict=True))
    assert all(a["key"]==b["key"] and a["kept"] for a,b in joined)
    v=[int(a["raw"])-int(b["raw"]) for a,b in joined]
    n=len(v)
    kept=sum(z["kept"] for z in top)
    lo,hi=loss_interval(full,v) if tag["method"]=="direct" else (None,None)
    flips=sum(a["choice"]!=b["choice"] for a,b in joined)
    shown=1 not in (kept,n-kept)
    d=dict(changed=flips,gained=v.count(-1),lost=v.count(1),
           common_right=sum(a["raw"] and b["raw"] for a,b in joined),
           common_wrong=sum(not a["raw"] and not b["raw"] for a,b in joined),
           loss=score(sum(v)/n),lower=score(lo),upper=score(hi),
           grounded_loss=score(sum(int(a["ground"])-int(b["ground"]) for a,b in joined)/n) if shown else None,
           correct_omitted=sum(z["raw"] and not z["kept"] for z in top) if shown else None,
           changed_kept=sum(b["kept"] and a["choice"]!=b["choice"] for a,b in joined) if shown else None,
           positive=int(sum(v)>0),supported=(int(lo is not None and lo>0 and eligible)
               if tag["method"]=="direct" and tag["frame"]=="changed" else None))
    assert sum(v)==sum(a["raw"] for a in full)-sum(b["raw"] for b in top)
    return masked(tag,PAIR,d)


def visibility(tag,rows,recent,earlier):
    n=len(rows)
    if not recent or not earlier:
        return masked(dict(**tag,clean=None),MISSING)
    pairs=[(x,y) for r,x,y in zip(rows,recent,earlier,strict=True) if not r["broad"]]
    use=dict(**tag,clean=len(pairs))
    if len(pairs)<5 or n-len(pairs)==1 or len({x["cluster"] for x,y in pairs})<3:
        return masked(use,MISSING)
    return masked(use,MISSING,dict(visible=sum(x["raw"] for x,y in pairs),
            earlier_d=sum(y["choice"]=="D" for x,y in pairs),
            earlier_withheld=sum(y["choice"] in "CD" for x,y in pairs),
            strict=sum(x["raw"] and y["choice"]=="D" for x,y in pairs),
            generous=sum(x["raw"] and y["choice"] in "CD" for x,y in pairs)))


def quota(tag,a,b,eligible):
    if not eligible or not a or not b:
        return masked(tag,QUOTA)
    k=ceil(len(a)/5)
    table={"slots":k}
    ids=[]
    for label,rows in (("full",a),("bm1",b)):
        ordered=sorted(rows,key=lambda r:(-r["b"],uid("55B-queue",r["key"])))
        value=ordered[k-1]["b"]
        higher=[x for x in rows if x["b"]>value]
        tie=[x for x in rows if x["b"]==value]
        h=sum(not x["met"] for x in higher)
        t=sum(not x["met"] for x in tie)
        rem=k-len(higher)
        chosen=ordered[:k]
        ids.append({x["key"] for x in chosen})
        low=h+max(0,rem-(len(tie)-t))
        high=h+min(t,rem)
        count=sum(not x["met"] for x in chosen)
        assert low<=count<=high and len(ids[-1])==k
        table[label+"_yield"]=count
        table[label+"_low"]=low
        table[label+"_high"]=high
        if label=="bm1":
            visible=sum(x["kept"] for x in chosen)
            table["bm1_grounded"]=(sum(not x["met"] and x["kept"] for x in chosen)
                                   if 1 not in (visible,k-visible) else None)
    table["shared"]=len(set.intersection(*ids))
    return masked(tag,QUOTA,table)


def code_rows(frame,rows,before,data,out):
    n=len(rows)
    matches=sum(r["met"] for r in rows)
    before_met=sum(r["met"] for r in before)
    safe=(reportable(rows) and 1 not in (len(before)-n,matches,n-matches,
                                        before_met,len(before)-before_met))
    eligible=safe and min(matches,n-matches,groups(rows))>=10
    label=dict(frame=frame,n=n if safe else None)
    counts=dict(frame=frame,submitted=len(before),n=label["n"],groups=groups(rows) if safe else None,
            met=matches if safe else None,missed=n-matches if safe else None,
            always_a=matches if safe else None,literal_latest=n if safe else None,
            detection=int(eligible),withheld=int(not safe))
    out["frames"].append(counts)
    for model in READERS:
        links,values=data[model]
        for mode in METHODS:
            tag=dict(**label,reader=model,method=mode)
            decisions={v:records(rows,links,values,mode,v) if safe else [] for v in VIEWS}
            # If the one differing judgment would be exposed by subtracting
            # two margins, omit the sensitivity arm and any paired summary.
            priority=("full","bm1","latest","previous")
            for idx,v in enumerate(priority):
                values_v=decisions[v]
                if not values_v:
                    continue
                if any(sum(z["choice"]!=x["choice"] for z,x in zip(values_v,decisions[w],strict=True))==1
                       for w in priority[:idx] if decisions[w]):
                    decisions[v]=[]
            for v,x in decisions.items():
                out["answers"].append(answers(dict(**tag,view=v),x))
            out["pairs"].append(contrast(tag,decisions["full"],decisions["bm1"],eligible))
            out["missing"].append(visibility(tag,rows,decisions["latest"],decisions["previous"]))
            if mode=="direct":
                out["quota"].append(quota(dict(**label,reader=model),decisions["full"],decisions["bm1"],eligible))


def tables():
    obs=selected()
    queues=reader_plan(obs)
    used=[r for f in FRAMES for r in queues[f]]
    out={name:[] for name in STEMS}
    data={}
    keep={r["id"] for r in used}
    for model in READERS:
        links,values=checked(model,used)
        data[model]=(links,values)
        out["work"].append(quality(model,used,values))
        keep&={i for i,a in links.items() if all(values[k]["p"] for b in a.values() for s in b.values() for k in s)}
    for frame,submitted in queues.items():
        code_rows(frame,[r for r in submitted if r["id"] in keep],submitted,data,out)
    return out


def guard(tabs):
    assert set(tabs)==set(STEMS)
    assert [len(tabs[k]) for k in STEMS]==[4,3,96,24,24,12]
    def clear(row,cols):
        assert all(row[k] in (None,"") for k in cols)
    def nums(row,keys):
        return sum(int(row[k]) for k in keys.split())
    for r in tabs["work"]:
        assert int(r["logical"])==nums(r,"distinct reused")
        assert int(r["distinct"])==nums(r,"scored overflow")
    for item in tabs["frames"]:
        frame=item["frame"]
        if int(item["withheld"]):
            clear(item,"n groups met missed always_a literal_latest".split())
        else:
            n=int(item["n"])
            assert nums(item,"met missed")==n and 1 not in (int(item["met"]),int(item["missed"]),int(item["submitted"])-n)
            assert n>=5 and int(item["groups"])>=3
        for key,cols in (("answers",ANS),("pairs",PAIR),("missing",MISSING),("quota",QUOTA)):
            for r in [z for z in tabs[key] if z["frame"]==frame]:
                if int(item["withheld"]):
                    assert int(r["withheld"])
                if int(r["withheld"]):
                    clear(r,cols)
                    continue
                assert n==int(r["n"])
                if key=="answers":
                    assert nums(r,"A B C D")==n and nums(r,"A B")==int(r["definite"])
                    assert nums(r,"flags_missed flags_met")==int(r["B"])
                    if 1 in (int(r["kept"]),n-int(r["kept"])):
                        clear(r,("grounded","definite_omitted"))
                elif key=="pairs":
                    assert n==nums(r,"common_right common_wrong gained lost")
                    assert int(r["changed"])!=1
                elif key=="missing":
                    assert int(r["clean"])>=5 and n-int(r["clean"])!=1
                    assert int(r["strict"])<=int(r["generous"])<=int(r["visible"])
                else:
                    assert int(item["detection"])==1 and ceil(n/5)==int(r["slots"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    verify()
    summary=tables()
    guard(summary)
    import list_release
    public=list_release.project(summary)
    tested=list_release.restore_test(summary,public)
    write("list_reader_",public)
    print("List release checks, single-cell restorations rejected",tested)
    print("Verified reader, display, evidence and sample identities on list tasks.")
