"""Retrospective sensitivity of the 02 results to withholding the first proposal.

This is arithmetic over public totals from 02, 02B and 71. A wider frame
requires the extra assumption that each withheld request could be assessed
comparably. No assignment of a prediction or judgment to a missing case.
"""
import csv
from fractions import Fraction
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "results"


def need(ok):
    if not ok:
        raise ValueError("Check the public counts and frame definitions")


def read(stem):
    with (TABLES / (stem+".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def one(rows, **fields):
    item, = (r for r in rows if all(r[k] == v for k,v in fields.items()))
    return item


def values(row, names):
    return tuple(int(row[k]) for k in names.split())


def percent(value, denominator):
    return f"{float(100*Fraction(value,denominator)):.2f}"


def measure():
    frames = read("review_census_frames")
    pairs = read("transfer_primary")
    three = read("transfer_thresholds")
    grid = read("threshold_grid")
    scores = read("threshold_integral")
    keep = read("transfer_recency")
    need((len(frames),len(pairs),len(three),len(grid),len(scores)) == (2,4,8,404,4))
    totals = [0]*4
    alarms, retained, thresholds = [], [], []
    for project in ("mono", "excel"):
        count,n,m,absent = values(one(frames,frame=project), "n shown censored absent")
        observed = count-absent
        need(observed == n+m and min(n,m,absent) > 0)
        totals = [a+b for a,b in zip(totals,(count,n,m,absent),strict=True)]
        base = dict(project=project,shown=n,withheld=m,observed=observed)
        for reader in ("q1","phi"):
            keys = dict(project=project,reader=reader)
            primary = one(pairs,**keys)
            need(values(primary, "n excluded") == (n,0))
            # A stronger score on every visible pair makes the observed net
            # gain also the number with a documented change, at each cutoff.
            integral = one(scores,**keys)
            need(values(integral,"n increased unchanged decreased") == (n,n,0,0))
            orders = [one(three,**keys,order=primary[k+"_order"]) for k in ("low","high")]
            need(all(int(r["n"]) == n for r in orders))
            points = {int(r["cutoff_pct"]):r for r in grid
                      if r["project"]==project and r["reader"]==reader}
            need(set(points)==set(range(101)))
            certified = []
            for cutoff,r in sorted(points.items()):
                size,low,high,add,drop,d = values(r,"n low high added lost delta")
                need(size==n and high-low==add-drop==d and 0<=low<=high<=n and drop==0)
                if cutoff == 50:
                    need((low,high,add,drop) == values(primary,"low_flags high_flags added lost"))
                if cutoff in (25,50,75):
                    need((low,high) == tuple(int(o["p"+str(cutoff)]) for o in orders))
                    # Each further signed binary difference lies in [-1,1].
                    # Use the *same* enlarged denominator at both endpoints.
                    alarms.append(dict(**base,reader=reader,cutoff_pct=cutoff,net_shown=d,
                        shown_pp=percent(d,n),documented_pct=percent(add,observed),
                        lower_net=d-m,upper_net=d+m,lower_pp=percent(d-m,observed),
                        upper_pp=percent(d+m,observed),positive_guaranteed=int(d>m)))
                if 0 < cutoff < 100 and d > m:
                    certified.append(cutoff)
            # These happen to be contiguous runs on the observed integer
            # grid. Do not interpolate to untested cutoffs.
            if certified:
                need(certified == list(range(certified[0],certified[-1]+1)))
            thresholds.append(dict(**base,reader=reader,interior_grid=99,
                positive_grid=len(certified),first_pct=certified[0] if certified else "",
                last_pct=certified[-1] if certified else ""))
        for selector in ("bm1", "bm3"):
            r = one(keep,project=project,kind="tool",view=selector)
            size, k = values(r,"n retained")
            need(size == n and 0<=k<=n)
            # Retention itself is binary, so each unmeasured contribution
            # lies in [0,1] rather than the range for a difference.
            retained.append(dict(**base,view=selector,retained_shown=k,shown_pct=percent(k,n),
                lower=k,upper=k+m,lower_pct=percent(k,observed),upper_pct=percent(k+m,observed),
                majority_guaranteed=int(2*k>observed)))
    need(totals==[413,164,159,90])
    return {"frame_alarm_limits":alarms,"frame_latest_limits":retained,"frame_grid_limits":thresholds}


def build(check=True):
    for name, rows in measure().items():
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        dest = TABLES/(name+".csv")
        if check:
            need(dest.read_text(encoding="utf-8-sig")==out.getvalue())
        else:
            dest.write_text(out.getvalue(), encoding="utf8", newline="\n")
    print("Verified visibility limits from public totals for 323 observed first requests.")


if __name__=="__main__":
    if sys.argv[1:] not in (["--check"],["--build"]):
        raise SystemExit("Use --check to verify the public tables, or --build to regenerate.")
    build(sys.argv[1:] == ["--check"])
