"""Protocol 12B. Enumerate intact-turn evidence sets on the same recorded proposals."""
import csv
from collections import Counter,defaultdict
from pathlib import Path

import evidence_budgets as eb

CAPS=(64,128,256,512)
POLICIES=(*eb.POLICIES,"prefix")


def ranking(r,policy):
    n=len(r.text)
    if policy=="newest":
        return list(range(n-1,-1,-1))
    scores=eb.bm25(r.text,r.query)
    assert policy in ("recency","lexical","prefix")
    rank=sorted(reversed(range(n)),key=lambda j:scores[j],reverse=True)
    if policy=="recency":
        rank.remove(n-1)
        rank.insert(0,n-1)
    return rank


def allocate(cost,rank,cap,prefix):
    kept=set()
    used=0
    for j in rank:
        if used+cost[j]<=cap:
            kept.add(j)
            used+=cost[j]
        elif prefix:
            break
    assert used<=cap
    return frozenset(kept),used


def audit(group,selector):
    totals=[Counter() for _ in range(513)]
    doubling=defaultdict(Counter)
    adjacent=Counter()
    for d in group:
        r=d["record"]
        lengths=d["lengths"]
        q=d["latest"]
        rank=ranking(r,selector)
        higher=frozenset(rank[:rank.index(q)])
        samples={}
        prior=None
        record=Counter()
        for cap in range(1,513):
            s,used=allocate(lengths,rank,cap,selector=="prefix")
            if selector in ("newest","recency"):
                assert (q in s)==(lengths[q]<=cap)
            if cap in CAPS:
                if selector!="prefix":
                    assert s==d["options"][cap][selector]
                samples[cap]=s
            t=totals[cap]
            t["tokens"]+=used
            t["messages"]+=len(s)
            t["any"]+=bool(s)
            t["latest"]+=q in s
            t["full"]+=len(s)==len(lengths)
            t["could_fit_latest"]+=lengths[q]<=cap
            if prior is not None:
                if selector=="prefix":
                    assert prior<=s
                record["lost_latest"]+=q in prior and q not in s
                record["lost_content"]+=not prior<=s
                record["fewer"]+=len(s)<len(prior)
                record["gained_latest"]+=q not in prior and q in s
                record["gained_content"]+=not s<=prior
                if q in prior and q not in s:
                    assert (s-prior)&higher
            prior=s
        for key,num in record.items():
            adjacent[key+"_steps"]+=num
            adjacent[key+"_proposals"]+=num>0
        for low,high in zip(CAPS,CAPS[1:]):
            a,b=samples[low],samples[high]
            c=doubling[low,high]
            c["low_latest"]+=q in a
            c["high_latest"]+=q in b
            c["gained_latest"]+=q not in a and q in b
            c["lost_latest"]+=q in a and q not in b
            c["lost_content"]+=not a<=b
            c["gained_content"]+=not b<=a
            c["fewer"]+=len(b)<len(a)
            c["same"]+=a==b
            c["fits_both"]+=lengths[q]<=low
            c["gain_fits"]+=q not in a and q in b and lengths[q]<=low
            c["loss_fits"]+=q in a and q not in b and lengths[q]<=low
            c["admitted_higher"]+=q in a and q not in b and bool((b-a)&higher)
            # As the cap grows the first differing accepted item cannot be a deletion.
            if a!=b:
                assert next(j for j in rank if (j in a)!=(j in b)) in b
    n=len(group)
    assert adjacent["gained_latest_steps"]-adjacent["lost_latest_steps"]==totals[-1]["latest"]-totals[1]["latest"]
    for z in doubling.values():
        assert z["high_latest"]-z["low_latest"]==z["gained_latest"]-z["lost_latest"]
        assert z["admitted_higher"]==z["lost_latest"]==z["loss_fits"]
        assert z["same"]+z["gained_content"]==n
        assert z["lost_content"]<=z["gained_content"]
    return totals,doubling,adjacent


def main():
    eb.verify()
    frame=eb.frame(eb.g.observations(),eb.encoder())
    tables=defaultdict(list)
    for source,rows in frame.items():
        for selector in POLICIES:
            totals,pairs,steps=audit(rows,selector)
            tags=dict(source=source,selector=selector,n=len(rows))
            tables["adjacent"].append(dict(**tags,comparisons=511*len(rows),**steps))
            for (low,high),q in pairs.items():
                tables["doubling"].append(dict(**tags,low=low,high=high,**q))
            for cap,q in enumerate(totals[1:],1):
                tables["curve"].append(dict(**tags,cap=cap,**q))
    for name,rows in tables.items():
        with (Path("results")/("nest_"+name+".csv")).open("w",newline="",encoding="utf8") as f:
            writer=csv.DictWriter(f,fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    print("Exact content-budget scans",{k:len(z) for k,z in tables.items()})


if __name__=="__main__":
    main()
