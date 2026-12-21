"""Recover conditional recording fractions and fixed-list bounds from pooled counts."""
from collections import Counter
import csv
from fractions import Fraction as F
from pathlib import Path

from tie_ranges import Cut, gains_losses

KINDS = ("marked", "other", "clear", "unknown")
PARTS = ("above", "tied", "below")


def data(key):
    with (Path("results")/(key+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def close(given,calc):
    assert (not given) if calc is None else abs(float(given)-float(calc))<1e-8


def check():
    pooled={r["frame"]:r for r in data("flags_frame")}
    assert len(pooled)==2
    for name,r in pooled.items():
        assert sum(int(r[c]) for c in KINDS)==int(r["n"])
        assert (int(r["n"]),int(r["marked"]))==((45811,142) if name=="all" else (15682,40))
    intake,=data("forecast_intake")
    assert int(pooled["all"]["marked"])+int(pooled["all"]["other"])==int(intake["error_points"])
    previous={(r["frame"],r["percent"],r.get("reader",r.get("policy"))):r for
              r in data("first_rank")+data("forecast_rank") if r["frame"] in pooled}
    info={}
    for r in data("flags_rank"):
        key=r["frame"],r["percent"],r["reader"]
        ref=previous[key]
        assert key not in info
        assert all(r[c]==ref[c] for c in ("above","tied","open_slots","slots"))
        assert all(sum(int(r[p+"_"+c]) for c in KINDS)==int(r[p]) for p in PARTS[:2])
        u,n=int(r["open_slots"]),int(r["tied"])
        k=int(r["slots"])
        mean={}
        for c in KINDS:
            above,tied=int(r["above_"+c]),int(r["tied_"+c])
            assert 0<=above+tied<=int(pooled[key[0]][c])
            mean[c]=above+F(tied*u,n)
            close(r[c],mean[c])
        assert sum(mean.values())==k and abs(float(ref["mean"])-float(mean["marked"]))<=5.01e-7
        errors=mean["marked"]+mean["other"]
        q=errors/k
        z=mean["marked"]/errors if errors else None
        close(r["flag_share"],q)
        close(r["marked_given_flag"],z)
        close(r["yield_per100"],100*mean["marked"]/k)
        info[key]=(r,mean,q,z,dict(above=F(1),tied=F(u,n),below=F(0)))
    assert len(info)==len(previous)==54
    checks=data("flags_comparison")
    assert len(checks)==3 and {r["baseline"] for r in checks}=={"recent","clock","transfer"}
    for r in checks:
        frame,pct,b=r["frame"],r["percent"],r["baseline"]
        a,ma,qa,za,x=info[frame,pct,"error"]
        d,mb,qb,zb,y=info[frame,pct,b]
        k=int(r["slots"])
        margin=ma["marked"]-mb["marked"]
        close(r["margin"],margin)
        close(r["per100"],margin*100/k)
        # Average both orders of replacing one factor, leaving the other fixed.
        if za is not None and zb is not None:
            flag=((qa*za-qb*za)+(qa*zb-qb*zb))/2
            marker=((qa*za-qa*zb)+(qb*za-qb*zb))/2
            close(r["flag_component"],100*flag)
            close(r["marker_component"],100*marker)
            assert flag+marker==margin/k
        else:
            assert r["flag_component"]==r["marker_component"]==""
        grid={(t["error_part"],t["control_part"]):t for t in data("flags_joint")
              if (t["frame"],t["percent"],t["baseline"])==(frame,pct,b)}
        assert len(grid)==9
        for c in KINDS:
            assert sum(int(t[c]) for t in grid.values())==int(pooled[frame][c])
            for p in PARTS[:2]:
                assert sum(int(grid[p,j][c]) for j in PARTS)==int(a[p+"_"+c])
                assert sum(int(grid[i,p][c]) for i in PARTS)==int(d[p+"_"+c])
        for tag,kinds in (("unmarked",KINDS[1:]),("unknown",("unknown",))):
            impact=Counter()
            for (i,j),t in grid.items():
                if y[j]>x[i]:
                    impact[y[j]-x[i]]+=sum(int(t[c]) for c in kinds)
            close(r[tag+"_limit"],sum(w*n for w,n in impact.items()))
            # For a claimed bound, verify sufficiency and failure one case earlier.
            claimed=r[tag+"_needed"]
            def best(n):
                total=F(0)
                for w in sorted(impact,reverse=True):
                    use=min(n,impact[w])
                    total+=use*w
                    n-=use
                return total
            if not claimed:
                assert best(sum(impact.values()))<margin
            elif int(claimed)==0:
                assert margin<=0
            else:
                assert best(int(claimed)-1)<margin<=best(int(claimed))
        if b=="transfer":
            fixed,=data("flags_fixed")
            def overlap(fields):
                return {(i,j):sum(int(t[c]) for c in fields) for (i,j),t in grid.items()}
            all_cases=overlap(KINDS)
            for tag,counts in [("marked",overlap(("marked",))),("all",all_cases)]:
                cuts=[]
                for rr in (a,d):
                    tied,slots=int(rr["tied"]),int(rr["open_slots"])
                    cuts.append(Cut(int(rr["above_marked"] if tag=="marked" else rr["above"]),tied,
                                    int(rr["tied_marked"]) if tag=="marked" else tied,slots))
                up,down=gains_losses(*cuts,all_cases["tied","tied"],counts["tied","tied"],
                     counts["above","above"],counts["above","tied"],counts["tied","above"])
                if tag=="marked":
                    assert up-down==margin
                    close(fixed["gained"],up)
                    close(fixed["lost"],down)
                    close(fixed["difference"],margin)
                else:
                    assert up==down
                    close(fixed["replacements"],up)
            assert 0<=int(fixed["changed_scores"])<=int(fixed["changed_inputs"])<=int(fixed["n"])
            assert int(fixed["draws"])==5000 and int(fixed["groups"])==529
            assert abs(float(fixed["per100"])-float(100*margin/k))<=5.01e-7
    print("Verified 54 outcome partitions, three decompositions, six recording bounds and fixed-reader turnover.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    check()
