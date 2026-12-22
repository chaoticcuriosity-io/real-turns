"""Study 67. Report only checked aggregates; never print text or identifiers."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from math import fsum
from pathlib import Path
from random import Random
import sys

from script_query import (FRAMES, TOKENIZERS, FLOW, acquire, dominates, opposite,
                          read, validate)

STEMS = ("flow","frames","queries","paired","scripts")
TARGET = Path("results")
PREFIX = "query_script_"
ARRANGEMENTS = ("remain","lost","gain","never")


def fmt(x):
    return f"{float(x):.10f}"


def pct(num,den):
    return fmt(Fraction(num*100,den))


def valid(size, *counts):
    return all(0<=v<=size and v!=1 and size-v!=1 for v in counts)


def display(n):
    return "one_to_nine" if 0<n<10 else n


def comparison_role(rows,frame,k):
    return ("small" if len(rows)<30 or len({r["cluster"] for r in rows})<20 else
            "primary" if frame==FRAMES[0] and k==0 else "secondary")


def cluster_estimates(rows,delta):
    groups = defaultdict(list)
    for r,d in zip(rows,delta,strict=True):
        groups[r["cluster"]].append(d)
    pairs = [(sum(g),len(g)) for _,g in sorted(groups.items())]
    size = len(pairs)
    assert size>=5 and sum(n for _,n in pairs)==len(rows)
    equal = fsum(v/n for v,n in pairs)/size
    omit = [Fraction(sum(delta)-v,len(rows)-n) for v,n in pairs]
    # Use integers for paired numerators and denominators up to final division.
    draws = []
    rng = Random(2106)
    for _ in range(10000):
        sample = rng.choices(pairs,k=size)
        draws.append(Fraction(sum(r[0] for r in sample),sum(r[1] for r in sample)))
    draws.sort()
    return (equal,min(omit),max(omit),draws[249],draws[9749])


def details(rows,view,k):
    scores = [r[view][k] for r in rows]
    n = len(scores)
    kept = sum(z["hit"] for z in scores)
    top = sum(z["unique"] for z in scores)
    any_tie = sum(z["tied"] for z in scores)
    zero = sum(z["zero"] for z in scores)
    tied_kept = kept-top
    parts = (top,zero,tied_kept-zero,any_tie-tied_kept,n-any_tie-top)
    assert sum(parts)==n and min(parts)>=0
    # Do not disclose one-record differences between nested zero sets.
    prev_zero = sum(r[view][0]["zero"] for r in rows)
    assert prev_zero>=zero
    safe = valid(n,*parts,any_tie,kept,tied_kept,prev_zero-zero)
    return kept,dict(unique=top,tied=any_tie,tied_kept=tied_kept,zero=zero),safe


def pairs(out,frame,k,selected,rows,allow):
    tokenizer = TOKENIZERS[k]
    n = len(rows)
    pending = [r for r in selected if r["next"] is None]
    missed = len(pending)
    a,pre,pre_safe = details(rows,"prior",k)
    b,post,post_safe = details(rows,"next",k)
    before = [r["prior"][k]["hit"] for r in rows]
    after = [r["next"][k]["hit"] for r in rows]
    counts = Counter(zip(before,after))
    assert sum(before)==a and sum(after)==b
    joint = [counts[z] for z in ((1,1),(1,0),(0,1),(0,0))]
    delta = [j-i for i,j in zip(before,after)]
    assert sum(delta)==b-a==joint[2]-joint[1] and sum(joint)==n
    old_missing = sum(r["prior"][k]["hit"] for r in pending)
    lo = b-a-old_missing
    hi = lo+missed
    assert -len(selected)<=lo<=b-a<=hi<=len(selected)
    visible = allow and valid(n,a,b)
    both = visible and valid(n,*joint)
    safe_missing = visible and (not missed or (missed>=2 and valid(missed,old_missing)))
    both_detail = visible and pre_safe and post_safe
    common = dict(frame=frame,tokenizer=tokenizer)
    for view,kept,v in (("prior",a,pre),("next",b,post)):
        if not both_detail:
            v = {name:None for name in v}
        out["queries"].append(dict(**common,query=view,kept=kept if visible else None,**v,
                                    margins=int(visible),detail=int(both_detail)))
    raw = dict(zip(ARRANGEMENTS,joint if both else [None]*4))
    state = comparison_role(rows,frame,k)
    extra = dict.fromkeys(("equal_pp","delete_min","delete_max","low95","high95"))
    passed = None
    if both:
        values = cluster_estimates(rows,delta)
        extra = {name:fmt(100*v) for name,v in zip(extra,values,strict=True)}
        if state=="primary":
            passed = int(5*(b-a)>=n and values[3]>0)
    out["paired"].append(dict(**common,role=state,
        margins=int(visible),joint=int(both),bounds=int(safe_missing),**raw,
        delta=b-a if visible else None,gap_pp=pct(b-a,n) if visible else None,
        **extra,passed=passed,
        min_delta=lo if safe_missing else None,max_delta=hi if safe_missing else None,
        min_pp=pct(lo,len(selected)) if safe_missing else None,
        max_pp=pct(hi,len(selected)) if safe_missing else None,
        lower_twenty=int(5*lo>=len(selected)) if safe_missing else None))


def scripts(out,frame,rows,allow):
    n = len(rows)
    target = frame.split("_")[1]
    higher = None
    for cutoff in (90,80):
        same = sum(dominates(r["script"],target,cutoff) for r in rows)
        other = sum(dominates(r["script"],opposite(target),cutoff) for r in rows)
        all_counts = [same,other,n-same-other]
        assert min(all_counts)>=0
        safe = allow and valid(n,*all_counts)
        if higher is not None:
            assert higher[0]<=same and higher[1]<=other
            safe &= valid(n,same-higher[0],other-higher[1])
        higher = all_counts
        if not safe:
            all_counts = [None]*3
        out["scripts"].append(dict(frame=frame,cutoff=cutoff,visible=int(safe),
            **dict(zip(("requested","opposite","remaining"),all_counts))))


def summarize(records,flow):
    validate(records,flow)
    out = defaultdict(list)
    for measure,value in flow.items():
        out["flow"].append(dict(measure=measure,value=value))
    for frame in FRAMES:
        base = [r for r in records if r["frame"]==frame]
        obs = [r for r in base if r["next"] is not None]
        n = len(obs)
        groups = len({r["cluster"] for r in obs})
        allow = n>=10 and groups>=5
        missing = len(base)-n
        out["frames"].append(dict(frame=frame,prefixes=len(base) if allow else display(len(base)),
            pairs=n if allow else display(n),groups=groups if allow else display(groups),
            unavailable=missing if allow else display(missing),
            eligible=int(allow),large=int(n>=30 and groups>=20)))
        for k in range(3):
            pairs(out,frame,k,base,obs,allow)
        scripts(out,frame,obs,allow)
    guard(out)
    return out


def guard(out):
    assert set(out)==set(STEMS)
    assert tuple(len(out[k]) for k in STEMS)==(len(FLOW),4,24,12,8)
    assert tuple(r["measure"] for r in out["flow"])==FLOW
    for rows in out.values():
        for r in rows:
            assert not set(r)&{"uid","cluster","prompt","reply","correction","case","text","content",
                               "id","task","paths","status","offset","row","shard","position"}
            assert "frame" not in r or r["frame"] in FRAMES
            assert "tokenizer" not in r or r["tokenizer"] in TOKENIZERS
    def blank(r,cols,visible):
        assert all((r[k] not in (None,""))==visible for k in cols.split())
    for i,f in enumerate(out["frames"]):
        frame = f["frame"]
        assert frame==FRAMES[i]
        allow = int(f["eligible"])==1
        if allow:
            n = int(f["pairs"])
            assert n>=10 and int(f["groups"])>=5
            assert int(f["prefixes"])==n+int(f["unavailable"])
        for r in out["paired"]:
            if r["frame"]!=frame:
                continue
            vis = bool(int(r["margins"]))
            joint = bool(int(r["joint"]))
            bounds = bool(int(r["bounds"]))
            assert vis<=allow and joint<=vis and bounds<=vis
            blank(r,"min_delta max_delta min_pp max_pp lower_twenty",bounds)
            blank(r,"delta gap_pp",vis)
            blank(r,"remain lost gain never equal_pp delete_min delete_max low95 high95",joint)
            blank(r,"passed",joint and r["role"]=="primary")
            if joint:
                assert valid(n,*(int(r[k]) for k in ARRANGEMENTS))
            if bounds:
                assert int(f["unavailable"])!=1
            q = [s for s in out["queries"] if s["frame"]==frame and s["tokenizer"]==r["tokenizer"]]
            assert len(q)==2
            for s in q:
                assert int(s["margins"])==int(vis) and int(s["detail"])<=vis
                blank(s,"kept",vis)
                blank(s,"unique tied tied_kept zero",int(s["detail"])==1)
                if vis:
                    assert valid(n,int(s["kept"]))
                if int(s["detail"]):
                    assert valid(n,*[int(s[k]) for k in ("unique","tied","tied_kept","zero")])
        for s in out["scripts"]:
            if s["frame"]==frame:
                assert int(s["visible"])<=allow
                blank(s,"requested opposite remaining",int(s["visible"])==1)
                if int(s["visible"]):
                    assert valid(n,*(int(s[k]) for k in ("requested","opposite","remaining")))


def export(tables,check):
    for stem in STEMS:
        values = tables[stem]
        filename = TARGET/(PREFIX+stem+".csv")
        if check:
            with filename.open(encoding="utf-8-sig",newline="") as f:
                expected = list(csv.DictReader(f))
            actual = [{k:str(v) if v is not None else "" for k,v in r.items()} for r in values]
            assert actual==expected, "Public table mismatch"
        else:
            with filename.open("w",encoding="utf8",newline="") as f:
                writer = csv.DictWriter(f,fieldnames=list(values[0]),lineterminator="\n")
                writer.writeheader()
                writer.writerows(values)
    print("Verified the language request flow, matched comparisons and disclosure rules.")


def main():
    if not __debug__ or sys.argv[1:] not in ([],["--verify-source"],["--check"]):
        raise SystemExit("Use no flags, --check or --verify-source")
    records,flow = acquire(False) if sys.argv[1:]==["--verify-source"] else read()
    export(summarize(records,flow),bool(sys.argv[1:]))


if __name__=="__main__":
    main()
