"""What can a reader establish from the alarm counts for each form?

Public sensitivity analysis for 11 and 31. No imports from the inference
pipeline. No pairing of decisions or reconstruction of case-level answers.
See MARGINS.md for the proof and assumptions behind the integer bounds.
"""
import csv
import io
import itertools
from pathlib import Path
import sys


RESULTS = Path(__file__).resolve().parent / "results"
ORDERS = {"".join(p) for p in itertools.permutations("ABCD")}
CYCLIC = {"ABCD","BCDA","CDAB","DABC"}
FORMS = sorted(itertools.product(ORDERS-CYCLIC, ORDERS))
M = len(FORMS)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    with (RESULTS/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def panel(rows, project, reader, **where):
    return [r for r in rows if r["project"]==project and r["reader"]==reader
            and all(r[k]==v for k,v in where.items())]


def bundle(rows, n):
    items = {}
    for r in rows:
        key = r["assignment"], r["meanings"]
        require(key not in items and int(r["n"])==n and int(r["excluded"])==0,
                "A common denominator and unique conditions are required")
        items[key] = r
    require(set(items)==set(itertools.product(ORDERS,ORDERS)), "Display inventory")
    return [items[k] for k in FORMS]


def counts(rows, n):
    a = [int(r["alarms"]) for r in bundle(rows,n)]
    require(all(0<=x<=n for x in a), "Alarm count")
    return a


def parity(s):
    return sum(a>b for a,b in itertools.combinations(s,2))%2


def edges():
    ids = {k:i for i,k in enumerate(FORMS)}
    e = set()
    for i,(m,p) in enumerate(FORMS):
        for j in range(3):
            q=p[:j]+p[j+1]+p[j]+p[j+2:]
            require(parity(p)!=parity(q), "Swap partition")
            e.add((i,ids[m,q]))
    require(len(e)==3*M and all((j,i) in e for i,j in e), "Swap edges")
    return sorted(e)


def two(x, y, n):
    return abs(x-y), min(x+y,2*n-x-y)


def limits(a, b, n):
    """Only per-display unpaired counts. No paired figures read here."""
    require(len(a)==len(b)==M==480, "Input shape")
    low, high = map(sum,zip(*(two(x,y,n) for x,y in zip(a,b,strict=True))))
    # All ordered pairs of distinct displays. Sorted indices count the
    # number of times x would be the larger minus the smaller endpoint.
    all_low = 2*sum((2*j-M+1)*x for j,x in enumerate(sorted(a)))
    # Given the sum, distributing counts evenly maximizes the sum of
    # g(k) across the n proposals. We need only the quotient and remainder.
    q,r = divmod(sum(a),n)
    def g(k):
        return 2*k*(M-k)
    all_high = (n-r)*g(q)+r*g(q+1)
    adj_low,adj_high = map(sum,zip(*(two(a[i],a[j],n) for i,j in edges())))
    return (low,high), {"any":(M-1,all_low,all_high),"neighbor":(3,adj_low,adj_high)}


def paired_count(overlaps, a, b, n):
    """Add paired retrieval changes, still without cross-display linkage."""
    total = 0
    for z,x,y in zip(bundle(overlaps,n),a,b,strict=True):
        left,right,both,none = [int(z[k]) for k in ("full_only","top_only","both","neither")]
        require(min(left,right,both,none)>=0 and left+right+both+none==n and
                left+both==x and right+both==y, "Paired counts")
        total+=left+right
    return total


def direction(lo, hi):
    require(lo<=hi, "Invalid interval")
    return "display" if lo>0 else "retrieval" if hi<0 else "open"


def margins():
    sizes={"pilot":82, "mono":29, "excel":135}
    forms=read("menu_conditions")
    require(len(forms)==6912, "Condition inventory")
    pending={}
    for f,n in sizes.items():
        for m in ("q1","phi"):
            a,b=(counts(panel(forms,f,m,view=v),n) for v in ("full","bm1"))
            pending[f,m] = (n,a,b,*limits(a,b,n))
    return pending


def independent(overlap):
    """Read just menu_conditions.csv and, optionally, menu_changes.csv."""
    pending=margins()
    paired=read("menu_changes") if overlap else None
    print("Display minus retrieval in percentage points. Strict signs use integer endpoints.")
    print("project reader edit lower upper larger")
    for (f,m),(n,a,b,(lo,hi),edits) in pending.items():
        if paired is not None:
            lo=hi=paired_count(panel(paired,f,m),a,b,n)
        for edit,(factor,x,y) in edits.items():
            denom=n*M*factor
            lower,upper=x-factor*hi,y-factor*lo
            print(f,m,edit,f"{100*lower/denom:+.2f}",f"{100*upper/denom:+.2f}",direction(lower,upper))


def compute():
    pending=margins()
    paired=read("menu_changes")
    require(len(paired)==3456, "Overlap inventory")
    out=[]
    for (f,m),(n,a,b,(lo,hi),edits) in pending.items():
        actual=paired_count(panel(paired,f,m),a,b,n)
        require(0<=lo<=actual<=hi<=M*n, "Retrieval range")
        for edit,(factor,x,y) in edits.items():
            denom=n*M*factor
            require(0<=x<=y<=denom, "Display range")
            out.append(dict(project=f,reader=m,edit=edit,n=n,starts=M,per_start=factor,
                retrieval_pairs=n*M,retrieval_low=lo,retrieval_high=hi,retrieval_paired=actual,
                display_pairs=denom,display_low=x,display_high=y,
                gap_low=x-factor*hi,gap_high=y-factor*lo,
                counts_only=direction(x-factor*hi,y-factor*lo),
                paired_low=x-factor*actual,paired_high=y-factor*actual,
                with_retrieval=direction(x-factor*actual,y-factor*actual)))
    return out

def compare(rows):
    """Only now use the previously published changes between displays."""
    wide = read("variation_fractions")
    narrow = read("adjacent_effects")
    for r in rows:
        f,m = r["project"],r["reader"]
        if r["edit"]=="any":
            (s,) = panel(wide,f,m,family="new",view="full")
            shown = int(s["display_changes"])
            denom = int(s["display_pairs"])
            change = int(s["evidence_changes"])*r["per_start"]
        else:
            (s,) = panel(narrow,f,m,family="new",part="any")
            shown = int(s["swap_changes"])
            denom = int(s["comparisons"])
            change = int(s["evidence_changes"])
        net=shown-change
        require(denom==r["display_pairs"] and change==r["retrieval_paired"]*r["per_start"]
                and r["display_low"]<=shown<=r["display_high"]
                and r["gap_low"]<=r["paired_low"]<=net<=r["paired_high"]<=r["gap_high"],
                "Published counts outside the limits")
        r.update(display_paired=shown,gap_paired=net)


def build(check=True):
    rows=compute()
    compare(rows)
    dest=RESULTS/"menu_bounds.csv"
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    if check:
        require(dest.read_text(encoding="utf-8-sig")==buf.getvalue(), "Published table")
    else:
        dest.write_text(buf.getvalue(),encoding="utf8",newline="\n")
    print("Verified 12 display comparisons from the public alarm counts.")


if __name__=="__main__":
    if sys.argv[1:] in (["--counts-only"],["--with-overlap"]):
        independent(sys.argv[1:]==["--with-overlap"])
    elif sys.argv[1:] in (["--check"],["--build"]):
        build(sys.argv[1:]==["--check"])
    else:
        raise SystemExit("Use --counts-only, --with-overlap, --check or --build.")
