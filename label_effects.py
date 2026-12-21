"""Protocol 38. Measure the dependence of a retrieval comparison on provisional labels."""
import csv
from collections import defaultdict
from pathlib import Path

import govern as g
from design import ci
from freeze import verify
from govern_analysis import chosen, read, views
from sources import P, save

FRAMES={"pi":(65,17,33),"mono":(19,9,5),"excel":(103,33,18)}
POLICIES={1:("latest","bm1"),2:("latest_older","bm2")}


def frame(records, source):
    rows=[r for r in records if r.source==source and r.kind=="tool" and r.immediate and len(r.text)>=3]
    size,groups,different=FRAMES[source]
    assert len(rows)==len(set(r.id for r in rows))==size
    assert len({r.cluster for r in rows})==groups
    assert sum(views(r)["bm2"]!=views(r)["latest_older"] for r in rows)==different
    return rows


def encode(rows,answers,task="governing",view_fn=views):
    out=[]
    for r in rows:
        choices={}
        menus=view_fn(r)
        for v in g.VARIANTS:
            z=answers[r.id,task,v]
            cited=chosen(z["answer"])
            assert len(cited)<=1 and (not cited or max(cited)<len(r.text))
            choices[v]=dict(answer=z["answer"],code=z["code"],specific=bool(cited),
                            valid=z["answer"]!=g.INVALID,positions=cited)
        out.append(dict(cluster=r.cluster,session=r.session,choices=choices,menus=menus))
    return out


def transitions(rows,v):
    pairs=[(r["choices"]["original"],r["choices"][v]) for r in rows]
    matched=[(a,b) for a,b in pairs if a["valid"] and b["valid"]]
    change=[(a,b) for a,b in matched if a["answer"]!=b["answer"]]
    same_code=sum(a["code"]==b["code"] for a,b in matched)
    stays_changed=sum(a["code"]==b["code"] for a,b in change)
    if v=="repeat":
        assert stays_changed==0 and same_code==len(matched)-len(change)
    if v=="rotated":
        assert stays_changed==same_code
    to_message=sum(not a["specific"] and b["specific"] for a,b in change)
    from_message=sum(a["specific"] and not b["specific"] for a,b in change)
    move=sum(a["specific"] and b["specific"] for a,b in change)
    other=sum(not a["specific"] and not b["specific"] for a,b in change)
    assert move+to_message+from_message+other==len(change)
    return dict(compare=v,n=len(pairs),missing=len(pairs)-len(matched),changes=len(change),
                same_code=same_code,same_code_change=stays_changed,other_message=move,
                gained_citation=to_message,lost_citation=from_message,no_message_change=other)


def scored(rows,slots,v):
    newest,lexical=POLICIES[slots]
    result=[]
    for r in rows:
        a=r["choices"][v]
        u,w=(r["menus"][key] for key in (newest,lexical))
        assert len(u)==len(w)==slots
        x,y=(int(bool(a["positions"] & selection)) for selection in (u,w))
        assert a["specific"] or x==y==0
        result.append(dict(cluster=r["cluster"],valid=a["valid"],specific=a["specific"],
                           different=u!=w,recency=x,lexical=y,delta=x-y))
    return result


def coverage(sample):
    n=len(sample)
    hits=sum(r["specific"] for r in sample)
    d=[r["delta"] for r in sample]
    gap=sum(d)
    unknown=sum(r["different"] and not r["specific"] for r in sample)
    return dict(n=n,groups=len({r["cluster"] for r in sample}),different=sum(r["different"] for r in sample),
        missing=sum(not r["valid"] for r in sample),nominations=hits,
        recency=sum(r["recency"] for r in sample),lexical=sum(r["lexical"] for r in sample),
        added=d.count(1),lost=d.count(-1),net=gap,per_proposal=round(gap/n,7),
        conditional=round(gap/hits,7) if hits else None,undetermined=unknown,
        minimum=gap-unknown,maximum=gap+unknown)


def contrast(base,changed):
    assert len(base)==len(changed)
    paired=[]
    for a,b in zip(base,changed):
        assert a["cluster"]==b["cluster"] and a["different"]==b["different"]
        paired.append(dict(cluster=a["cluster"],both=a["specific"] and b["specific"],
            entry=a["specific"]!=b["specific"],delta=b["delta"]-a["delta"],
            valid=a["valid"] and b["valid"]))
    lo,hi=ci(paired,lambda r:r["delta"])
    x,y=(sum(r["delta"] for r in z) for z in (base,changed))
    sign=("reversal" if x*y<0 else "both_tied" if x==y==0 else
          "to_tie" if y==0 else "from_tie" if x==0 else "same_sign")
    shared=sum(r["delta"] for r in paired if r["both"])
    membership=sum(r["delta"] for r in paired if r["entry"])
    assert shared+membership==y-x
    return dict(n=len(paired),missing=sum(not r["valid"] for r in paired),original=x,alternative=y,
        outcome=sign,shift=y-x,average=round((y-x)/len(paired),7),lower95=lo,upper95=hi,
        changed_contribution=sum(r["delta"]!=0 for r in paired),
        both=sum(r["both"] for r in paired),membership=sum(r["entry"] for r in paired),
        common_shift=shared,membership_shift=membership)


def protect(key,r):
    from release_cells import hide,omit
    z=dict(r,withheld=0)
    if z["n"]<2 or z["missing"]:
        omit(z,"missing")
        z["missing"]=r["missing"]
    elif key=="changes" and min(z["changes"],z["n"]-z["changes"])==1:
        hide(z,"other_message gained_citation lost_citation no_message_change")
    elif key=="coverage" and z["nominations"]==1:
        omit(z,"recency")
    elif key=="shifts" and 1 in (z["both"],z["membership"],z["n"]-z["both"],z["n"]-z["membership"]):
        hide(z,"common_shift membership_shift")
    return z


def check(key,r):
    if not r["n"] or int(r["n"])<2 or r["missing"] not in ("0",0):
        raise ValueError("Reassess missing or sparse responses before release")
    if key in ("coverage","shifts"):
        first="nominations" if key=="coverage" else "original"
        if r[first] in ("",None):
            assert int(r["withheld"])==1
            assert all(r[k] in ("",None) for k in list(r)[list(r).index(first):] if k!="withheld")
            return
    if key=="shifts" and r["changed_contribution"] in ("",None,"1",1):
        assert int(r["withheld"]) and r["common_shift"] in (None,"") and r["membership_shift"] in (None,"")
    if key=="coverage" and int(r["nominations"])<2:
        raise ValueError("Review nominations and paired shifts before release")
    if key=="shifts" and 1 in (int(r["both"]),int(r["membership"]),int(r["n"])-int(r["both"]),
                             int(r["n"])-int(r["membership"])):
        if r["membership_shift"] not in (None,"") or r["common_shift"] not in (None,""):
            raise ValueError("Sparse change components")
    if key=="changes" and min(int(r["changes"]),int(r["n"])-int(r["changes"]))==1:
        if any(r[k] not in (None,"") for k in ("other_message","gained_citation","lost_citation","no_message_change")):
            raise ValueError("Sparse changes")


def disclosure(tables):
    from release_cells import omit,hide
    # In a comparison that changes only a single mapped answer, suppress
    # conditional coverage in the alternative and any derived comparison.
    pub={k:[protect(k,r) for r in rows] for k,rows in tables.items()}
    keys={ (r["project"],r["reader"],r["compare"]) for r in pub["changes"]
           if r["changes"]==1 }
    for r in pub["coverage"]:
        if (r["project"],r["reader"],r["assignment"]) in keys:
            omit(r,"nominations")
    for r in pub["shifts"]:
        if (r["project"],r["reader"],r["compare"]) in keys:
            omit(r,"original")
        elif r["changed_contribution"]==1:
            hide(r,"changed_contribution common_shift membership_shift")
    return pub


def analyze():
    verify()
    records=g.observations()
    tables=defaultdict(list)
    for model in g.MODELS:
        answers=read(records,model)
        for source in FRAMES:
            data=encode(frame(records,source),answers)
            keys=dict(project=source,reader=model)
            for v in g.VARIANTS[1:]:
                tables["changes"].append(dict(**keys,**transitions(data,v)))
            for slots in POLICIES:
                panels={v:scored(data,slots,v) for v in g.VARIANTS}
                for v,values in panels.items():
                    tables["coverage"].append(dict(**keys,slots=slots,assignment=v,**coverage(values)))
                for v in g.VARIANTS[1:]:
                    tables["shifts"].append(dict(**keys,slots=slots,compare=v,
                                                **contrast(panels["original"],panels[v])))
    save(P/"phase2"/"labels_original.json",dict(tables))
    for key,result in disclosure(tables).items():
        for z in result:
            check(key,z)
        with (Path("results")/("labels_"+key+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=result[0])
            w.writeheader()
            w.writerows(result)
    print("Label sensitivity, three projects, two readers, two budgets.")


if __name__=="__main__":
    analyze()
