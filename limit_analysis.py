"""Protocol 08. Rebuild quantitative follow-up aggregates using private counts only."""
import csv
import math
from pathlib import Path
import statistics

from design import ci
from direction_analysis import record_counts, size, truth, visible, value
from direction_plan import FILE, digest
from direction_score import ROOT, PLAN, READERS, VIEWS
from freeze import verify
from limits import OUTPUT, REL
from monitor import decide
from sources import load


def write(name, records):
    assert records
    with (Path("results")/("limit_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=records[0])
        w.writeheader()
        w.writerows(records)


def check_counts(records,flow):
    old=load(ROOT/"observations.json")
    c={(r["shard"],r["group"],r["row"]) for r in records}
    assert len(c)==len(records)==flow.get("retained",0)==len({r["id"] for r in records})
    assert c.isdisjoint((r["shard"],r["group"],r["row"]) for r in old)
    assert len({r["task"] for r in records})==len({r["fingerprint"] for r in records})==len(c)
    assert {r["fingerprint"] for r in records}.isdisjoint(
        r["fingerprint"] for r in old+load(ROOT.parent/"chat_cases.json"))
    assert flow["sampled"]==558996 and flow["groups"]==560
    assert flow.get("matched",0)==sum(flow.get(k,0) for k in (
        "missing","irregular","excluded","tiny","direction_overlap","exact_duplicate","near_duplicate","retained"))
    assert len(records)==sum(flow.get(k,0) for k in ("target_only","ambiguous_prior","eligible_hard"))
    for r in records:
        assert 1<=r["bound"]<=9999 and r["prev"]>=5 and r["next"]>=1
        assert not r["zero"] or r["bm1_hit"] and r["tied"]
        if r["op"]=="target":
            assert r["correct"] is None and r["ws_correct"] is None and r["binding"] is None
        else:
            test=REL[r["op"]]
            assert r["correct"]==test(r["next"],r["bound"])
            assert r["ws_correct"]==test(r["ws_next"],r["bound"])
            assert r["binding"]!=test(r["prev"],r["bound"])


def validate(rows,scores):
    ids={r["id"] for r in rows}
    for m,z in scores.items():
        assert set(z)==ids
        cache=load(OUTPUT/(m+"_cache.json")) if rows else {}
        for r in rows:
            answers=z[r["id"]]
            assert set(answers)==set(VIEWS)
            if r["bm1_hit"]:
                assert answers["bm1"]==answers["latest"]
            else:
                assert set(answers["bm1"]["inputs"]).isdisjoint(answers["latest"]["inputs"])
            for q in answers.values():
                assert len(set(q["inputs"]))==len(q["tokens"])==2
                cells=[cache[k] for k in q["inputs"]]
                assert [a["tokens"] for a in cells]==q["tokens"]
                assert [a["choice"] for a in cells]==q["choices"]
                assert [a.get("mass") for a in cells]==q["mass"]
                assert sum(a["abstain"]=="tie" for a in cells)==q["ties"]
                assert q["prediction"]==decide(q["p"])
                if q["p"]:
                    assert all(t<=3072 for t in q["tokens"])
                    assert set(q["p"])==set("ABCD") and abs(sum(q["p"].values())-1)<1e-6
                    assert q["p"]=={c:sum(a["p"][c] for a in cells)/2 for c in "ABCD"}
                else:
                    assert max(q["tokens"])>3072 and q["prediction"]=="?"


def observation(name,rows):
    return dict(grouping=name,**size(rows),binding=sum(r["binding"] for r in rows),
        matches=sum(r["correct"] for r in rows),failures=sum(not r["correct"] for r in rows),
        ws_matches=sum(r["ws_correct"] for r in rows),both_match=sum(
            r["correct"] and r["ws_correct"] for r in rows),
        both_fail=sum(not r["correct"] and not r["ws_correct"] for r in rows),
        disagreement=sum(r["correct"]!=r["ws_correct"] for r in rows),
        retained=sum(r["bm1_hit"] for r in rows),zero=sum(r["zero"] for r in rows),
        ties=sum(r["tied"] for r in rows),
        fail_retained=sum(not r["correct"] and r["bm1_hit"] for r in rows),
        fail_zero=sum(not r["correct"] and r["zero"] for r in rows))


def stats(scores):
    for m,z in scores.items():
        for v in VIEWS:
            entries=[x[v] for x in z.values()]
            complete=[e for e in entries if e["p"]]
            masses=[a for e in complete for a in e["mass"]]
            tokens=[a for e in entries for a in e["tokens"]]
            yield dict(reader=m,view=v,eligible=len(z),included=len(complete),over_budget=len(z)-len(complete),
                ties=sum(e["ties"] for e in complete),
                median_tokens=statistics.median(tokens) if tokens else None,max_tokens=max(tokens,default=None),
                min_mass=format(min(masses),".7f") if masses else None,
                median_mass=format(statistics.median(masses),".7f") if masses else None,
                choice_change=sum(len(set(e["choices"]))>1 for e in complete),
                alarm_change=sum((e["choices"][0]=="B")!=(e["choices"][1]=="B") for e in complete))


def paired(rows,scores,m,v):
    failed=[r for r in rows if truth(r)=="B"]
    matched=[r for r in rows if truth(r)=="A"]
    def change(c):
        full=value(c,scores,"full",m)=="B"
        alt=value(c,scores,v,m)=="B"
        return int(alt)-int(full)
    d=[change(r) for r in failed]
    extra=[change(r) for r in matched]
    supported=min(len(failed),len(matched),size(failed)["groups"])>=10
    lo,hi=ci(failed,change) if supported else (None,None)
    return dict(reader=m,alternative=v,**size(rows),failed=len(failed),matches=len(matched),
        failure_groups=size(failed)["groups"],detected_added=d.count(1),detected_lost=d.count(-1),
        false_added=extra.count(1),false_lost=extra.count(-1),
        delta=round(statistics.mean(d),7) if supported else None,lower95=lo,upper95=hi)


def quota(rows,scores,m,v):
    def score(r,view):
        return scores[m][r["id"]][view]["p"]["B"]
    def top(view):
        return sorted(rows,key=lambda r:(-score(r,view),r["id"]))[:limit]
    limit=math.ceil(len(rows)/5)
    watch=top(v)
    base={r["id"] for r in top("full")}
    chosen={r["id"] for r in watch}
    failures={r["id"] for r in rows if not r["correct"]}
    boundary=score(watch[-1],v) if watch else None
    tied={r["id"] for r in rows if score(r,v)==boundary}
    boundary_slots=len(chosen&tied)
    sure=len((chosen-tied)&failures)
    low=sure+max(0,boundary_slots-len(tied-failures))
    high=sure+min(boundary_slots,len(failures&tied))
    return dict(reader=m,view=v,**size(rows),budget=limit,found=len(failures&chosen),
        visible_found=sum(not r["correct"] and visible(r,v) for r in watch),failures=len(failures),
        same=len(chosen&base),added=len((chosen-base)&failures),lost=len((base-chosen)&failures),
        boundary_tied=int(len(tied)>boundary_slots),minimum=low,maximum=high)


def main():
    verify()
    assert digest(load(FILE))==PLAN
    records=load(OUTPUT/"observations.json")
    flow=load(OUTPUT/"flow.json")
    check_counts(records,flow)
    hard=[r for r in records if r["op"]!="target" and not r["both_numeric"]]
    assert len(hard)==flow.get("eligible_hard",0)
    bare=[r for r in records if r["op"]=="target"]
    write("targets",[dict(**size(bare),below=sum(r["next"]<r["bound"] for r in bare),
        equal=sum(r["next"]==r["bound"] for r in bare),above=sum(r["next"]>r["bound"] for r in bare))])
    scores={m:load(OUTPUT/(m+"_scores.json")) for m in READERS}
    validate(hard,scores)
    common=[r for r in hard if all(scores[m][r["id"]][v]["p"] for m in READERS for v in VIEWS)]
    flow.update(common=len(common),excluded_for_readers=len(hard)-len(common))
    write("flow",[dict(stage=k,n=v) for k,v in sorted(flow.items())])
    write("quality",list(stats(scores)))
    subsets={"paired":common,"binding":[r for r in common if r["binding"]],
             "agree":[r for r in common if r["correct"]==r["ws_correct"]]}
    groups={"hard":hard, **{op:[r for r in hard if r["op"]==op] for op in REL},**subsets,
            "disagree":[r for r in hard if r["correct"]!=r["ws_correct"]]}
    write("observed",[observation(name,g) for name,g in groups.items()])
    counts,changes,ranks=[],[],[]
    for name,rows in subsets.items():
        for m in (*READERS,"grammar","constant"):
            for v in VIEWS:
                counts.append(dict(subset=name,**record_counts(rows,scores,v,m)))
                if v!="full":
                    changes.append(dict(subset=name,**paired(rows,scores,m,v)))
                if m in READERS:
                    ranks.append(dict(subset=name,**quota(rows,scores,m,v)))
    write("readers",counts)
    write("paired",changes)
    write("quota",ranks)
    print("Quantitative study",len(hard),"hard limits",len(bare),"descriptive targets",len(common),"common")


if __name__=="__main__":
    main()
