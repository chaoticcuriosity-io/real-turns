"""Protocol 15. Reconstruct the split comparison from private counts and local scores."""
from collections import Counter,defaultdict
import csv
import math
from pathlib import Path
import statistics

from design import ci
from direction_analysis import size,truth,visible
from direction_score import READERS,VIEWS
from freeze import verify
from monitor import decide
from read_then_check import ROOTS,RULES,WORK,alphabet,layouts
from sources import load

DESIGNS=("direct","opposite","canonical","cyclic")


def rule_read(probabilities):
    if not probabilities:
        return "invalid"
    best=max(probabilities.values())
    winners=[k for k,p in probabilities.items() if p==best]
    if len(winners)!=1 or best<.5:
        return "unclear"
    return winners[0]


def evaluate(rule,sign):
    if rule=="invalid":
        return "?"
    if rule=="none":
        return "D"
    if rule=="unclear" or sign is None:
        return "C"
    assert sign in (-1,0,1)
    yes=dict(shorter=sign<0,longer=sign>0,le=sign<=0,lt=sign<0,ge=sign>=0,gt=sign>0,eq=sign==0)
    return "A" if yes[rule] else "B"


def merge(options):
    if not all(options):
        return "invalid"
    p={k:math.fsum(row[k] for row in options)/len(options) for k in options[0]}
    return rule_read(p)


def assemble(task,m):
    root=ROOTS[task]
    direct=load(root/(m+"_scores.json"))
    links=load(WORK/f"{task}_{m}_links.json")
    rows=load(root/"observations.json")
    def eligible(r):
        return not r["multiple_directives"] if task=="direction" else (r["op"]!="target" and not r["both_numeric"])
    sample=[r for r in rows if eligible(r)]
    assert set(links)==set(direct)=={r["id"] for r in sample}
    codes=alphabet(task)
    meanings=list(RULES[task])
    grid=layouts(task)
    if not sample:
        return [],[]
    file=[load(WORK/f"{task}_{m}_{j}.json") for j in range(len(grid))]
    for j,cache in enumerate(file):
        assert set(cache)=={v["keys"][j] for x in links.values() for v in x.values()}
        assert all(set(x["p"])==set(codes) and abs(sum(x["p"].values())-1)<1e-5 and x["tokens"]<=3072
                   if x["p"] else x["tokens"]>3072 for x in cache.values())
    out=[]
    quality=[]
    for r in sample:
        i=r["id"]
        assert set(links[i])==set(VIEWS)==set(direct[i])
        if r["bm1_hit"]:
            assert links[i]["bm1"]==links[i]["latest"]
        z=dict(**r,true_rule=r["mode"] if task=="direction" else r["op"],by_view={})
        for v in VIEWS:
            old=direct[i][v]
            assert old["prediction"]==decide(old["p"])
            link=links[i][v]
            assert set(link)=={"keys","sign"} and len(link["keys"])==len(grid)
            sign=link["sign"]
            if task=="direction" or visible(r,v):
                criterion=r["prev"] if task=="direction" else r["bound"]
                assert sign==int(r["next"]>criterion)-int(r["next"]<criterion)
                assert evaluate(z["true_rule"],sign)==truth(r)
            probs=[]
            raw=[]
            for key,(assignment,_),cache in zip(link["keys"],grid,file,strict=True):
                item=cache[key]
                raw.append(item)
                probs.append({label:item["p"][letter] for label,letter in zip(meanings,assignment)} if item["p"] else {})
            methods={"canonical":rule_read(probs[0]),"opposite":merge([probs[0],probs[-1]]),"cyclic":merge(probs[:-1])}
            decisions={k:evaluate(val,sign) for k,val in methods.items()}
            decisions["direct"]=old["prediction"]
            by_display=[evaluate(rule_read(p),sign) for p in probs[:-1]]
            changes=int(len({v=="B" for v in by_display})>1) if "?" not in by_display else None
            details=dict(rules=methods,verdicts=decisions,unstable=changes,sign=sign)
            z["by_view"][v]=details
            for k,idx in [("canonical",[0]),("opposite",[0,-1]),("cyclic",range(len(grid)-1))]:
                for j in idx:
                    x=raw[j]
                    quality.append((v,k,x["tokens"],x.get("mass"),x["abstain"]=="tie",bool(x["p"])))
            for j in range(2):
                quality.append((v,"direct",old["tokens"][j],old["mass"][j],
                    old["tie"][j] if task=="direction" else (old["ties"] if j==0 else 0),bool(old["p"])))
        out.append(z)
    return out,quality


def decision(row,v,k):
    return row["by_view"][v]["verdicts"][k]


def metrics(rows,v,k):
    result=Counter()
    is_direct=k=="direct"
    for r in rows:
        z=decision(r,v,k)
        ref=truth(r)
        hit=visible(r,v)
        result["failures"]+=ref=="B"
        result["observed_matches"]+=ref=="A"
        result["correct"]+=z==ref
        result["correct_visible"]+=z==ref and hit
        result["eligible_rule"]+=hit
        result["unresolved"]+=z in "CD"
        result["detected"]+=ref=="B" and z=="B"
        result["false_alarms"]+=ref=="A" and z=="B"
        result["missing"]+=not hit
        if not hit:
            result["unsupported"]+=z in "AB"
            result["guess_correct"]+=z==ref
            result["guess_wrong"]+=z in "AB" and z!=ref
            result["missing_uncertain"]+=z=="C"
            result["missing_absent"]+=z=="D"
        if not is_direct:
            rule=r["by_view"][v]["rules"][k]
            assert rule!="invalid"
            if hit:
                result["rule_hit"]+=rule==r["true_rule"]
                result["right_on_wrong_rule"]+=z==ref and rule!=r["true_rule"]
                result["no_rule"]+=rule in ("none","unclear")
            if k=="cyclic":
                result["alarm_varies"]+=r["by_view"][v]["unstable"]
    c=result
    assert c["missing"]==c["unsupported"]+c["missing_uncertain"]+c["missing_absent"]
    assert c["unsupported"]==c["guess_correct"]+c["guess_wrong"]
    if not is_direct:
        assert c["correct_visible"]==c["rule_hit"]+c["right_on_wrong_rule"]
    return dict(**size(rows),
        **{key:c[key] for key in ("observed_matches failures eligible_rule correct correct_visible unresolved "
            "detected false_alarms missing unsupported guess_correct guess_wrong missing_uncertain missing_absent").split()},
        missed=c["failures"]-c["detected"],
        incorrect_definite=len(rows)-c["correct"]-c["unresolved"],
        **{key:None if is_direct else c[key] for key in ("rule_hit","right_on_wrong_rule","no_rule")},
        alarm_varies=c["alarm_varies"] if k=="cyclic" else None)


def paired(rows,task):
    def delta(r):
        return int(truth(r)==decision(r,"full","opposite"))-int(truth(r)==decision(r,"full","direct"))
    effects=list(map(delta,rows))
    base,alt=[metrics(rows,"full",k) for k in ("direct","opposite")]
    b0,b1=[metrics(rows,"bm1",k) for k in ("direct","opposite")]
    assert base["correct"]+sum(effects)==alt["correct"]
    possible=base["failures"]>0 and base["observed_matches"]>0 and b0["missing"]>0
    meets=sum(effects)>0 and b1["unsupported"]<b0["unsupported"] and alt["detected"]>=base["detected"]
    ok=task=="direction" or min(base["failures"],base["observed_matches"],base["groups"])>=10
    lo,hi=ci(rows,delta) if ok else (None,None)
    n=len(effects)
    return dict(**size(rows),failures=base["failures"],added=effects.count(1),lost=effects.count(-1),
        initial=base["correct"],extracted=alt["correct"],net=sum(effects),
        difference=round(sum(effects)/n,7) if n and ok else None,lower95=lo,upper95=hi,
        missing=b0["missing"],direct_unsupported=b0["unsupported"],extracted_unsupported=b1["unsupported"],
        direct_catches=base["detected"],extracted_catches=alt["detected"],
        criterion=("pass" if meets else "fail") if possible else "inconclusive")


def main():
    verify()
    tables=defaultdict(list)
    for task in ROOTS:
        for m in READERS:
            rows,log=assemble(task,m)
            tags=dict(task=task,reader=m)
            primary=[r for r in rows if all(decision(r,v,k)!="?" for v in VIEWS for k in ("direct","opposite"))]
            tables["paired"].append(dict(**tags,eligible=len(rows),excluded=len(rows)-len(primary),**paired(primary,task)))
            for k in DESIGNS:
                active=[r for r in primary if all(decision(r,v,k)!="?" for v in VIEWS)]
                for v in VIEWS:
                    fields=dict(**tags,design=k,view=v)
                    tables["outcomes"].append(dict(**fields,excluded=len(rows)-len(active),**metrics(active,v,k)))
                    cells=[r for r in log if r[:2]==(v,k)]
                    tokens=[r[2] for r in cells]
                    masses=[r[3] for r in cells if r[3] is not None]
                    tables["quality"].append(dict(**fields,eligible=len(rows),logical_calls=len(cells),
                        ties=sum(r[4] for r in cells),over_limit=sum(t>3072 for t in tokens),
                        median_tokens=statistics.median(tokens) if cells else None,
                        max_tokens=max(tokens,default=None),
                        min_mass=format(min(masses),".7f") if masses else None,
                        median_mass=format(statistics.median(masses),".7f") if masses else None))
                    if k=="direct":
                        continue
                    for actual in list(RULES[task])[:-2]+["omitted"]:
                        group=[r for r in active if (r["true_rule"] if visible(r,v) else "omitted")==actual]
                        if not group:
                            continue
                        counts=Counter(r["by_view"][v]["rules"][k] for r in group)
                        for predicted in RULES[task]:
                            tables["rules"].append(dict(**fields,target=actual,choice=predicted,
                                n=len(group),count=counts[predicted]))
    for k,rows in tables.items():
        with (Path("results")/("reading_"+k+".csv")).open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Rule-reading tables",{k:len(v) for k,v in tables.items()})


if __name__=="__main__":
    main()
