"""Study 69. Changes in disagreement after restoring a retrieved turn.

Reconstruct only existing measured responses. All case information stays in
the local workspace. Only whole-reader, whole-project aggregates may leave it.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from math import fsum
from pathlib import Path
from random import Random
import sys

import numpy as np

from complete_menu import one_condition
from policy_bounds import ready, one
from restore_latest import (CHECKPOINTS, DISPLAY, EXPECTED, VIEWS, check_one,
                            location, panels)

ROOT = Path("results")
D = 480
STEMS = ("work","views","pairs","distinct","repeat")
PAIRS = (("bm1","latest"),("bm1","second"),("second","latest"))
assert len(DISPLAY)==D
FIELDS = ("project","reader","n","groups","sessions","different","comparisons")


def fmt(v):
    assert np.isfinite(float(v))
    return f"{float(v):.12f}"


def rate(k,n):
    return fmt(100*Fraction(int(k),int(n)))


def safe(n,*values):
    return all(0<=v<=n and v!=1 and n-v!=1 for v in values)


def release(n,cells):
    assert sum(cells)==n
    return safe(n,*cells)


def blank(ok,row):
    return {k:v if ok else None for k,v in row.items()}


def errors(a,b):
    assert a.shape==b.shape and a.shape[0]==D
    assert np.isfinite(a).all() and np.isfinite(b).all()
    return (a>=.5)!=(b>=.5)


def measured(panel,m):
    ids = list(panel.prompts)
    n = len(ids)
    fresh = {v:np.full((D,n),np.nan) for v in VIEWS}
    old = {v:np.full((D,n),np.nan) for v in ("full","bm1")}
    stats = {v:Counter() for v in VIEWS}
    costs = Counter()
    for j,(a,o) in enumerate(DISPLAY):
        trial,saved = check_one(panel,m,a,o)
        previous = one_condition(m,panel.name,a,o,panel.initial)
        costs["requests"] += len(saved)
        costs["charged"] += sum(b["tokens"] for b in saved.values())
        for v in VIEWS:
            for i,key in enumerate(ids):
                rec = trial[key,v]
                p = rec["p"]["B"]
                fresh[v][j,i] = p
                stats[v]["count"] += 1
                stats[v]["tokens"] += rec["tokens"]
                stats[v]["max_tokens"] = max(stats[v]["max_tokens"],rec["tokens"])
                stats[v]["ties"] += int(rec["tie"])
                stats[v]["cutoff"] += p==.5
                stats[v]["low_mass"] += rec["mass"]<.5
                stats[v]["sum_mass"] += rec["mass"]
                if v in old:
                    ref = previous[key,v]
                    assert ref["tokens"]==rec["tokens"] and ref["p"]
                    old[v][j,i] = ref["p"]["B"]
    assert all(np.isfinite(q).all() and q.min()>=0 and q.max()<=1
               for q in [*fresh.values(),*old.values()])
    assert costs["requests"]==EXPECTED[panel.name][-1]*D
    assert all(z["count"]==D*n for z in stats.values())
    different = np.asarray([i in panel.different for i in ids])
    assert np.array_equal(fresh["latest"][:,~different],fresh["second"][:,~different])
    assert stats["full"]["tokens"]>=stats["latest"]["tokens"]>=stats["bm1"]["tokens"]
    assert stats["full"]["tokens"]>=stats["second"]["tokens"]>=stats["bm1"]["tokens"]
    return fresh,old,stats,costs,different


def interval(group,net):
    assert net.shape==(len(group),)
    parts = [(sum(int(v) for g,v in zip(group,net) if g==k),group.count(k))
             for k in sorted(set(group))]
    g = len(parts)
    n = len(group)
    diff = int(net.sum())
    assert sum(v for v,c in parts)==diff and sum(c for v,c in parts)==n
    equal = sum(Fraction(v,c*D) for v,c in parts)/g
    omitted = [Fraction(diff-v,D*(n-c)) for v,c in parts]
    point = Fraction(diff,D*n)
    assert min(omitted)<=point<=max(omitted)
    # A second path recomputes each deletion from the surviving records.
    for k,v in zip(sorted(set(group)),omitted,strict=True):
        take = net[np.asarray([x!=k for x in group])]
        assert Fraction(int(take.sum()),D*len(take))==v
    low = high = None
    if g>=10:
        rng = Random(2106)
        draws = []
        for _ in range(20000):
            z = rng.choices(parts,k=g)
            draws.append(Fraction(sum(v for v,c in z),D*sum(c for v,c in z)))
        draws.sort()
        low,high = [fmt(100*draws[j]) for j in (124,19874)]
    return dict(equal_pp=fmt(100*equal),delete_low_pp=fmt(100*min(omitted)),
                delete_high_pp=fmt(100*max(omitted)),low9875_pp=low,high9875_pp=high)


def pair_counts(x,y):
    assert x.dtype==y.dtype==bool and x.shape==y.shape
    same = int((x & y).sum())
    counts = dict(both_miss=same,toward=int((x & ~y).sum()),
                  away=int((~x & y).sum()),neither_miss=int((~x & ~y).sum()))
    # Verify by the sizes of two error sets and their symmetric difference.
    d = int((x!=y).sum())
    assert 2*same==int(x.sum()+y.sum())-d
    assert 2*counts["toward"]==d+int(x.sum())-int(y.sum())
    assert 2*counts["away"]==d+int(y.sum())-int(x.sum())
    assert sum(counts.values())==x.size
    return counts


def all_cells(b):
    # Check all eight cells since three visible pair tables could be combined.
    v = [b[x].astype(np.int8) for x in VIEWS[1:]]
    k = v[0]+2*v[1]+4*v[2]
    return np.bincount(k.ravel(),minlength=8).tolist()


def assessment(frame,m,n):
    groups = list(frame.groups.values())
    assert n==len(groups)
    return dict(project=frame.name,reader=m,n=n,groups=len(set(groups)),
                sessions=len(set(frame.sessions.values())),different=len(frame.different),
                comparisons=D*n)


def summarize(frame,m,tables):
    fresh,old,counts,bill,diff = measured(frame,m)
    n = len(diff)
    meta = assessment(frame,m,n)
    group = list(frame.groups.values())
    assert n>=5 and meta["groups"]>=3 and meta["different"]>=5
    total = D*n
    tables["work"].append(dict(**meta,displays=D,logical=4*total,
        requests=bill["requests"],charged_tokens=bill["charged"],
        tokens=sum(t["tokens"] for t in counts.values()),overflow=0))
    wrong = {v:errors(fresh["full"],z) for v,z in fresh.items()}
    mean_wrong = {v:(fresh["full"].mean(0)>=.5)!=(z.mean(0)>=.5) for v,z in fresh.items()}
    view_totals = [int(b.sum()) for b in wrong.values()]
    allow = safe(total,*view_totals)
    disclose_joint = allow and release(total,all_cells(wrong))
    average = release(n,all_cells(mean_wrong))
    for v in VIEWS:
        data = counts[v]
        z = fresh[v]-fresh["full"]
        miss = int(wrong[v].sum())
        avg = int(mean_wrong[v].sum())
        assert avg==sum((fsum(fresh["full"][:,i])/D>=.5)!=(fsum(fresh[v][:,i])/D>=.5)
                        for i in range(n))
        values = {k:data[k] if safe(total,data[k]) else None for k in ("ties","cutoff","low_mass")}
        tables["views"].append(dict(**meta,view=v,**values,tokens=data["tokens"],
            max_tokens=data["max_tokens"],mean_tokens=fmt(data["tokens"]/total),
            mean_mass=fmt(data["sum_mass"]/total),mae=fmt(np.abs(z).mean()),
            mse=fmt((z*z).mean()),margins=int(allow),misses=miss if allow else None,
            average=int(average),after_average=avg if average else None))
    changes = []
    for before,after in PAIRS:
        x,y = wrong[before],wrong[after]
        joint = pair_counts(x,y)
        unit = x.sum(0)-y.sum(0)
        net = int(unit.sum())
        changes.append(net)
        assert net==joint["toward"]-joint["away"]
        display = x.sum(1)-y.sum(1)
        signs = dict(better=int((display>0).sum()),same=int((display==0).sum()),
                     worse=int((display<0).sum()))
        assert sum(display)==net
        show = allow and release(D,list(signs.values()))
        uncertainty = interval(group,unit)
        decisions = dict(net=net,reduction_pp=rate(net,total),**uncertainty)
        if frame.name=="excel" and after=="latest":
            decisions["criterion"] = int(net*50>=total) if before=="bm1" else int(net>0)
        else:
            decisions["criterion"] = None
        tables["pairs"].append(dict(**meta,before=before,after=after,margins=int(allow),
            **blank(allow,decisions),joint=int(disclose_joint),**blank(disclose_joint,joint),
            signs=int(show),**blank(show,signs)))
    assert changes[0]-changes[1]==changes[2]
    cols = {}
    for v in ("second","latest"):
        cols[v] = int(wrong[v][:,diff].sum())
    assert cols["second"]-cols["latest"]==changes[2]
    extra = int(wrong["latest"][:,~diff].sum())
    assert extra==int(wrong["second"][:,~diff].sum())
    same_total = int((~diff).sum())*D
    distinct_total = int(diff.sum())*D
    give = (allow and safe(distinct_total,*cols.values()) and safe(same_total,extra)
            and sum(~diff)>=2 and len({group[j] for j in range(n) if diff[j]})>=3)
    tables["distinct"].append(dict(**meta,restricted=distinct_total,visible=int(give),
        **blank(give,dict(**cols,shared=extra))))
    # Original comparison repeated with older full and top-one readings only.
    before = errors(old["full"],old["bm1"])
    after = errors(old["full"],fresh["latest"])
    earlier = int(before.sum())-int(after.sum())
    discrepancy = earlier-changes[0]
    flips = {v:int(errors(old[v],fresh[v]).sum()) for v in old}
    assert abs(discrepancy)<=2*flips["full"]+flips["bm1"]
    ok = (allow and safe(total,int(before.sum()),int(after.sum()),*flips.values())
          and release(total,list(pair_counts(before,after).values())))
    for v in old:
        dist = np.abs(old[v]-fresh[v])
        tables["repeat"].append(dict(**meta,view=v,total_absolute=fmt(dist.sum()),
            maximum=fmt(dist.max()),visible=int(ok),changed=flips[v] if ok else None,
            earlier_net=earlier if ok and v=="full" else None,
            shift_pp=rate(discrepancy,total) if ok and v=="full" else None))


def guard(tables):
    assert set(tables)==set(STEMS)
    fields = set(FIELDS)
    for name,multiplicity in zip(STEMS,(1,4,3,1,2),strict=True):
        rows = tables[name]
        assert len(rows)==12*multiplicity
        for r in rows:
            assert fields<=r.keys()
            assert not set(r)&{"id","prompt","text","session","cluster","group","hash","ordinal",
                                 "time","action","response","sid","item","display","turn","timestamp"}
            assert r["project"] in EXPECTED and r["reader"] in CHECKPOINTS
            n,d = EXPECTED[r["project"]][2:4]
            assert n==int(r["n"])>=5 and d==int(r["different"])>=5
            assert 3<=int(r["groups"])<=int(r["sessions"])<=n
            total = n*D
            assert int(r["comparisons"])==total
            def check(flag,words,count=None):
                assert int(r[flag]) in (0,1)
                for w in words.split():
                    assert (r[w] not in ("",None))==bool(int(r[flag]))
                    if count is not None and int(r[flag]):
                        assert safe(count,int(r[w]))
            if name=="views":
                check("margins","misses",total)
                check("average","after_average",n)
                for c in ("low_mass","ties","cutoff"):
                    if r[c] not in (None,""):
                        assert safe(total,int(r[c]))
            if name=="pairs":
                check("margins","net reduction_pp equal_pp delete_low_pp delete_high_pp")
                check("joint","toward away both_miss neither_miss",total)
                check("signs","better worse same",D)
                assert int(r["joint"])<=int(r["margins"])
            if name=="distinct":
                check("visible","latest second",D*d)
                check("visible","shared",D*(n-d))
                if int(r["visible"]):
                    assert n-d>=2
            if name=="repeat":
                check("visible","changed",total)
                if r["view"]=="full":
                    check("visible","earlier_net shift_pp")


def verify_parent(data):
    # A dry run on previously reported full vs top-one observations only.
    # No new intervention or user text is constructed as a test fixture.
    for frame,p in data.items():
        for m in CHECKPOINTS[:2]:
            ids = list(p.initial)
            pairs = []
            for a,o in DISPLAY:
                old = one_condition(m,frame,a,o,p.initial)
                pairs.append([[old[i,v]["p"]["B"] for i in ids] for v in ("full","bm1")])
            full,bm = np.stack(pairs).transpose(1,0,2)
            y = errors(full,bm)
            earlier = one("variation_fractions",project=frame,reader=m,view="full",family="new")
            assert y.sum()==int(earlier["evidence_changes"])
            cross = pair_counts(full>=.5,bm>=.5)
            assert cross["toward"]+cross["away"]==int(y.sum())
    print("Verified parent totals against the two original readers.")


def main():
    if not __debug__ or sys.argv[1:] not in ([],["--earlier"]):
        raise SystemExit("Use no flags or --earlier")
    data = panels()
    if sys.argv[1:]==["--earlier"]:
        verify_parent(data)
        return
    ready(True)
    assert all(location(f,m,a,o).is_file() for f in data for m in CHECKPOINTS for a,o in DISPLAY)
    tables = defaultdict(list)
    for f,p in data.items():
        for m in CHECKPOINTS:
            summarize(p,m,tables)
    guard(tables)
    for k in STEMS:
        rows = tables[k]
        with (ROOT/("restore_"+k+".csv")).open("w",encoding="utf8",newline="") as file:
            out = csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
    print("Verified all message restoration tables.")


if __name__=="__main__":
    main()
