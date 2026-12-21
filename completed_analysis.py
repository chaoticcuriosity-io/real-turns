"""Protocol 37. Use registered group comparisons, keep ineligible responses explicit."""
from collections import Counter,defaultdict
import csv
from itertools import chain
from math import comb
from pathlib import Path
import sys

from analysis02 import component_interval
from completed import (ALL,CAP,LIMIT,MEANINGS,PANELS,SELECTED,SMALL,VIEWS,WORK,checked_templates,
                       destination,probability_bound,queries)
from freeze import verify
from menu_analysis import rotated_scores,additional
from monitor import decide
from sources import P,load,save,uid
from supplement import structural

RULES=("threshold","forced","first","answer")
STAGES=(("threshold","forced"),("forced","first"),("first","answer"),("forced","answer"),
        ("threshold","answer"))
FLAGS={"?":None,"A":0,"B":1,"C":0,"D":0}


def output(name,rows):
    with Path("results","completed_"+name+".csv").open("w",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def bounds_only():
    out=[]
    for frame in PANELS:
        base=checked_templates(frame)
        for model in SMALL:
            stats=defaultdict(Counter)
            for a,o,z in chain(rotated_scores(frame,model,base),additional(frame,model,base)):
                for (i,v),item in z.items():
                    key=stats[(v,"original" if a=="ABCD" else "rotated" if a in ("BCDA","CDAB","DABC") else "other")]
                    key["n"]+=1
                    if not item["p"]:
                        key["missing"]+=1
                        continue
                    proof=probability_bound(item["p"],item["mass"])
                    key["lead"]+=proof
                    key["unique"]+=proof and not item["tie"]
                    key["ties"]+=item["tie"]
                    key["unknown"]+=not proof
                    key["alarm"]+=item["p"]["B"]>=.5
                    key["unconfirmed_alarm"]+=item["p"]["B"]>=.5 and not proof
            for (v,family),s in stats.items():
                assert s["n"]==s["unknown"]+s["lead"]+s["missing"]
                assert s["n"]==len(base)*dict(original=24,rotated=72,other=480)[family]
                assert s["unique"]<=s["lead"] and s["lead"]-s["unique"]<=s["ties"]
                cols="n missing lead unique ties unknown alarm unconfirmed_alarm".split()
                out.append(dict(project=frame,reader=model,view=v,family=family,**{k:s[k] for k in cols}))
    assert len(out)==36 and sum(r["n"] for r in out)==566784
    output("mass",out)
    print("Existing panel, checked mass-based leading token condition",len(out),"rows")


def verify_cache(frame,model,base):
    records=defaultdict(dict)
    for order in ALL:
        cache=load(destination(frame,model,order))
        jobs=queries(frame,model,base,order)
        assert {k for k,*_ in jobs}==cache.keys()
        for key,digest,i,v,prompt in jobs:
            z=cache[key]
            assert z["hash"]==digest
            if "exclude" in z:
                assert z["exclude"]=="overflow" and z["tokens"]>CAP
                z.update({rule:"?" for rule in RULES})
            else:
                assert set(z) == set("hash tokens generated work p mass tied forced first tie bound answer syntax".split())
                p=z["p"]
                assert set(p)==set(MEANINGS)
                assert z["bound"]==probability_bound(p,z["mass"])
                assert z["first"] in FLAGS and z["answer"] in FLAGS and z["forced"] in FLAGS
                assert not z["bound"] or z["first"]!="?"
                if not z["tied"]:
                    assert p[z["forced"]]==max(p.values())
                    assert z["first"] in ("?",z["forced"])
                else:
                    assert z["forced"]=="?"
                assert z["syntax"] in {"letter","empty","syntax","limit"}
                assert (z["syntax"]=="letter")==(z["answer"]!="?")
                assert z["syntax"]!="letter" or z["generated"]>=2
                assert z["syntax"]!="limit" or z["generated"]==LIMIT
                assert z["tokens"]<=CAP and 1<=z["generated"]<=LIMIT
                assert z["work"]==z["generated"]*z["tokens"]+comb(z["generated"],2)
                z["threshold"]=decide(p)
            records[i][v,order]=z
    assert records.keys()==base.keys() and all(len(z)==48 for z in records.values())
    return records


def reproduction(frame,model,base,records):
    orders=SELECTED[model]
    prior=load(P/f"precision_{model}.json" if frame=="pilot" else WORK/f"{frame}_{model}_single.json")
    assert set(prior)==set(records)
    out=[]
    for j,order in enumerate(orders):
        pairs=[]
        for i,item in prior.items():
            if frame=="pilot":
                r=item[j]
                assert ALL[r["order"]]==order
                old=r["prob"]
            else:
                assert item["hash"]==uid("fp32",frame,model,orders,base[i]["full"])
                r=item["scores"][order]
                old=r["p"]
            new=records[i]["full",order]
            assert old and new["p"] and r["tokens"]==new["tokens"]
            pairs.append((max(abs(old[k]-new["p"][k]) for k in MEANINGS),
                          int(old["B"]>=.5),int(new["p"]["B"]>=.5)))
        out.append(dict(project=frame,reader=model,order=order,n=len(pairs),
            before=sum(z[1] for z in pairs),now=sum(z[2] for z in pairs),
            changed=sum(a!=b for d,a,b in pairs),identical=sum(d==0 for d,a,b in pairs),
            max_abs_delta=format(max(d for d,a,b in pairs),".12f")))
    return out


def return_counts(row):
    obs=[z for z in row if "exclude" not in z]
    counts=Counter(z["syntax"] for z in obs)
    leads=[z for z in obs if z["first"]!="?"]
    valid=[z for z in obs if z["answer"]!="?"]
    return dict(n=len(row),usable=len(obs),excluded=len(row)-len(obs),first=len(leads),
        unique_lead=sum(not z["tie"] for z in leads),ties=sum(z["tie"] for z in obs),
        forced_ties=sum(z["tied"] for z in obs),mass_check=sum(z["bound"] for z in obs),
        valid=len(valid),valid_from_other=sum(z["first"]=="?" for z in valid),
        equal=sum(z["answer"]==z["first"] for z in valid),empty=counts["empty"],
        syntax=counts["syntax"],limit=counts["limit"],input_tokens=sum(z["tokens"] for z in obs),
        output_tokens=sum(z["generated"] for z in obs),forward_tokens=sum(z["work"] for z in obs),
        max_input=max((z["tokens"] for z in obs),default=0))


def versions(rows,a,b):
    pairs=[(z[a],z[b]) for z in rows if z[a]!="?" and z[b]!="?"]
    comparable=len(pairs)
    return dict(n=len(rows),comparable=comparable,
        changed=sum(x!=y for x,y in pairs),first_alarm=sum(x=="B" for x,y in pairs),
        last_alarm=sum(y=="B" for x,y in pairs),added=sum(x!="B" and y=="B" for x,y in pairs),
        lost=sum(x=="B" and y!="B" for x,y in pairs),first_invalid=sum(z[a]=="?" for z in rows),
        last_invalid=sum(z[b]=="?" for z in rows))


def contrast(records,group,rule,orders,transfer):
    low=high=0
    paired=[]
    for c in group:
        row=records[c["id"]]
        a,b=[FLAGS[row["full",order][rule]] for order in orders]
        low+=(b if b is not None else 0)-(a if a is not None else 1)
        high+=(b if b is not None else 1)-(a if a is not None else 0)
        if a is not None and b is not None:
            paired.append(dict(a=a,b=b,cluster=c["cluster"],delta=b-a))
    n=len(paired)
    assert high-low>=len(group)-n
    total=sum(r["delta"] for r in paired)
    lo,hi=component_interval(paired) if transfer else (None,None)
    return dict(n=len(group),paired=n,components=len({r["cluster"] for r in paired}),
                low=sum(r["a"] for r in paired),high=sum(r["b"] for r in paired),
                added=sum(r["delta"]==1 for r in paired),lost=sum(r["delta"]==-1 for r in paired),
                change=round(total/n,7) if n else None,lower=lo,upper=hi,bound_low=low,bound_high=high)


def variation(records,valid,rule):
    differing=changed=0
    for i in valid:
        full=[FLAGS[records[i]["full",o][rule]] for o in ALL]
        top=[FLAGS[records[i]["bm1",o][rule]] for o in ALL]
        n=sum(full)
        d=n*(len(ALL)-n)
        assert d==sum(a!=b for j,a in enumerate(full) for b in full[:j])
        differing+=d
        changed+=sum(a!=b for a,b in zip(full,top))
    a=comb(len(ALL),2)*len(valid)
    b=len(ALL)*len(valid)
    return dict(frame=len(records),n=len(valid),order_pairs=a,order_changes=differing,
                evidence_pairs=b,evidence_changes=changed,display=round(differing/a,7) if a else None,
                retrieval=round(changed/b,7) if b else None,
                gap=round(differing/a-changed/b,7) if b else None)


def disclosure(data):
    save(WORK/"completed_original.json",dict(data))
    def suppress(r,k):
        for key in list(r)[list(r).index(k):]:
            r[key]=None
    for r in data["contrasts"]:
        if 1 in (r["paired"],r["n"]-r["paired"]):
            suppress(r,"low")
    for r in data["switches"]:
        if 1 in (r["comparable"],r["n"]-r["comparable"]):
            for k in "changed first_alarm last_alarm added lost".split():
                r[k]=None
    for r in data["returns"]:
        if 1 in (r["valid"],r["first"]):
            r["equal"]=r["valid_from_other"]=None
    for r in data["variation"]:
        if r["n"]==1:
            suppress(r,"order_changes")
    # If availability differs by one response-complete observation,
    # do not release the narrower paired outcomes for that rule.
    for a,b in zip(data["variation"][::2],data["variation"][1::2],strict=True):
        assert a["sample"]=="within" and b["sample"]=="common" and a["rule"]==b["rule"]
        if a["n"]-b["n"]==1:
            suppress(b,"order_changes")


def main():
    verify()
    data=defaultdict(list)
    for frame,(source,split,count) in PANELS.items():
        _,original=structural(source,split)
        group=[c for c in original if c["tier"]=="clean" and c["kind"]=="tool"]
        base=checked_templates(frame)
        assert set(base)=={c["id"] for c in group} and len(group)==count
        for model in SMALL:
            tags=dict(project=frame,reader=model)
            records=verify_cache(frame,model,base)
            data["replay"].extend(reproduction(frame,model,base,records))
            for view in VIEWS:
                observed=[z[view,o] for z in records.values() for o in ALL]
                data["returns"].append(dict(**tags,view=view,**return_counts(observed)))
                for a,b in STAGES:
                    data["switches"].append(dict(**tags,view=view,first_rule=a,last_rule=b,**versions(observed,a,b)))
            valid={k:{i for i,z in records.items() if all(item[k]!="?" for item in z.values())} for k in RULES}
            common=set.intersection(*valid.values())
            for rule in RULES:
                pair=contrast(records,group,rule,SELECTED[model],frame!="pilot")
                data["contrasts"].append(dict(**tags,rule=rule,**pair))
                for sample,subset in (("within",valid[rule]),("common",common)):
                    z=variation(records,subset,rule)
                    data["variation"].append(dict(**tags,rule=rule,sample=sample,**z))
    assert {k:len(v) for k,v in data.items()}==dict(replay=12,returns=12,switches=60,contrasts=24,variation=48)
    assert sum(r["n"] for r in data["returns"])==23616
    disclosure(data)
    for name,rows in data.items():
        output(name,rows)
    print("Validated full-vocabulary leads, strict answers, order and evidence comparisons.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Keep validation enabled.")
    if sys.argv[1:]==["--bounds"]:
        verify()
        bounds_only()
    elif len(sys.argv)==1:
        main()
    else:
        raise SystemExit("Use --bounds on saved BF16 scores or no flag on completed verdicts.")
