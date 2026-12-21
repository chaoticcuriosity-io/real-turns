"""Protocol 05 paired analysis using counts and scores only."""
import csv
from collections import Counter
from pathlib import Path
import statistics

from design import ci
from direction_plan import ROOT, FILE, digest
from direction_score import PLAN, READERS, VIEWS
from freeze import verify
from sources import load


def write(name, records):
    assert records
    with (Path("results") / ("direction_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        w = csv.DictWriter(f, fieldnames=records[0])
        w.writeheader()
        w.writerows(records)


def size(cases):
    return dict(n=len(cases),groups=len({r["cluster"] for r in cases}),shards=len({r["shard"] for r in cases}))


def visible(r,v):
    return v!="bm1" or r["bm1_hit"]


def truth(r):
    return "A" if r["correct"] else "B"


def value(r, scores, v, reader):
    if reader=="constant":
        return "A"
    if reader=="grammar":
        return truth(r) if visible(r,v) else "C"
    return scores[reader][r["id"]][v]["prediction"]


def record_counts(cases, scores, view, reader):
    rows = [(truth(r), value(r,scores,view,reader), visible(r,view)) for r in cases]
    cf = Counter((t,p) for t,p,hit in rows)
    return dict(reader=reader,view=view,**size(cases), observed_failures=sum(t=="B" for t,p,h in rows),
        observed_matches=sum(t=="A" for t,p,h in rows), retained=sum(h for t,p,h in rows),
        definite=sum(p in "AB" for t,p,h in rows), correct=sum(t==p for t,p,h in rows),
        incorrect_definite=sum(t!=p and p in "AB" for t,p,h in rows),
        unresolved=sum(p in "CD" for t,p,h in rows),
        missed_failures=sum(t=="B" and p!="B" for t,p,h in rows),
        false_alarms=cf["A","B"], detected_failures=cf["B","B"],
        correct_and_visible=sum(t==p and h for t,p,h in rows),
        correct_missing=sum(t==p and not h for t,p,h in rows),
        missing_unresolved=sum(p in "CD" and not h for t,p,h in rows),
        **{i+j:cf[i,j] for i in "AB" for j in "ABCD"})


def changes(rows, scores, reader, baseline, v, grounded):
    def is_correct(r,view):
        return int((not grounded or visible(r,view)) and truth(r)==value(r,scores,view,reader))
    def delta(r):
        return is_correct(r,v)-is_correct(r,baseline)
    lo,hi = ci(rows,delta)
    vals = [delta(r) for r in rows]
    return dict(reader=reader,baseline=baseline,alternative=v,require_evidence=int(grounded),
        **size(rows),added=vals.count(1),lost=vals.count(-1),
        delta=round(statistics.mean(vals),7) if vals else None,lower_95=lo,upper_95=hi)


def main():
    verify()
    assert digest(load(FILE)) == PLAN
    records = load(ROOT/"observations.json")
    flow = load(ROOT/"flow.json")
    assert flow["retained"]==len(records)
    assert flow["matched"] == sum(flow.get(k,0) for k in (
        "missing_next","irregular","excluded","tiny","pilot_duplicate","exact_duplicate","near_duplicate","retained"))
    descriptions = []
    for mode in ("shorter","longer"):
        sub = [r for r in records if r["mode"] == mode]
        success = sum(r["correct"] for r in sub)
        descriptions.append(dict(direction=mode,**size(sub),follows=success,
            ties=sum(r["prev"]==r["next"] for r in sub),strict20=sum(r["strict"] for r in sub),
            median_ratio=round(statistics.median(r["next"]/r["prev"] for r in sub),5) if sub else None))
    write("observed",descriptions)
    pool = [r for r in records if not r["multiple_directives"]]
    scores = {m:load(ROOT / (m+"_scores.json")) for m in READERS}
    ids = {r["id"] for r in pool}
    common = [r for r in pool if all(scores[m][r["id"]][v]["p"] for m in READERS for v in VIEWS)]
    flow["common"] = len(common)
    flow["excluded_for_reader"] = len(pool)-len(common)
    quality = []
    for m,z in scores.items():
        assert set(z)==ids
        for v in VIEWS:
            group = [x[v] for x in z.values()]
            complete = [r for r in group if r["p"]]
            masses = [a for r in complete for a in r["mass"]]
            all_tokens = [a for r in group for a in r["tokens"]]
            quality.append(dict(reader=m,view=v,eligible=len(pool),included=len(complete),
                over_budget=len(group)-len(complete),median_tokens=statistics.median(all_tokens),
                max_tokens=max(all_tokens),ties=sum(sum(r["tie"]) for r in complete),
                mass_min=format(min(masses),".7f"),mass_median=format(statistics.median(masses),".7f"),
                unstable_choice=sum(len(set(r["choices"]))>1 for r in complete),
                unstable_alarm=sum((r["choices"][0]=="B")!=(r["choices"][1]=="B") for r in complete)))
    write("quality",quality)
    write("flow",[dict(stage=k,n=v) for k,v in sorted(flow.items())])
    retention = []
    for name, group in (("eligible",pool),("paired",common)):
        for category in ("both","shorter","longer"):
            sub = [r for r in group if category=="both" or r["mode"]==category]
            retention.append(dict(pool=name,direction=category,**size(sub),
                bm1_retained=sum(r["bm1_hit"] for r in sub),bm1_omitted=sum(not r["bm1_hit"] for r in sub),
                no_overlap=sum(r["zero"] for r in sub),ties=sum(r["tied"] for r in sub),
                with_match_retained=sum(r["bm1_hit"] and not r["zero"] for r in sub)))
    write("retrieval",retention)
    counts, pairs = [], []
    for reader in (*READERS,"grammar","constant"):
        for v in VIEWS:
            counts.append(record_counts(common,scores,v,reader))
        with_correction = [r for r in common if r["bm1_hit"]]
        for grounded in (True,False):
            pairs.append(dict(pool="paired",**changes(common,scores,reader,"full","bm1",grounded)))
        pairs.append(dict(pool="paired",**changes(common,scores,reader,"full","latest",True)))
        pairs.append(dict(pool="bm1_retained",**changes(with_correction,scores,reader,"full","bm1",True)))
    write("readers",counts)
    write("paired",pairs)
    print("Direction study",len(records),"observations",len(common),"common for all views and readers")


if __name__=="__main__":
    main()
