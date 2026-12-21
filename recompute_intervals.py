"""Calculate the 02B intervals using only an aggregate histogram, with no packages.

Run python -S recompute_intervals.py. Public inputs are integer counts.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parent/"results"
FORMATS = ("original", "action", "request", "either")
TAGS = ("project","reader","grouping")


def records(name):
    with (ROOT/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        yield from csv.DictReader(f)


def frequencies():
    buckets = defaultdict(Counter)
    for r in records("threshold_frequencies"):
        tag = tuple(r[k] for k in TAGS)
        size, n, b = (int(r[k]) for k in ("actions_per_group","groups","changes"))
        assert size>=1 and n>=1 and size*n>=2 and 0<=b<=n*size
        freq = buckets[tag]
        if size==1:
            assert not any(x==1 for x,_ in freq)
            if b:
                freq[1,1] = b
            if n>b:
                freq[1,0] = n-b
        else:
            assert b%n==0 and (size,b//n) not in freq
            freq[size,b//n] = n
    assert set(buckets)=={(p,m,g) for p in ("mono","excel") for m in ("q1","phi") for g in FORMATS}
    return buckets


@lru_cache(maxsize=16)
def endpoints(entries):
    # Exponent encodes the total number of additions and unchanged observations.
    # No carries are possible through 'stride' for the prescribed number of draws.
    g = sum(n for _,n in entries)
    assert g>=10
    stride = 1+g*max(x-y for (x,y),_ in entries)
    polynomial = {y*stride+(x-y):n for (x,y),n in entries}
    assert sum(polynomial.values())==g and len(polynomial)==len(entries)
    terms = {0:1}
    for _ in range(g):
        next_terms = {}
        for exp, coeff in terms.items():
            for power, ways in polynomial.items():
                k = exp+power
                next_terms[k] = next_terms.get(k,0)+ways*coeff
        terms = next_terms
    assert sum(terms.values())==g**g
    rows=[]
    for code, n in terms.items():
        moved, same = divmod(code,stride)
        rows.append((Fraction(moved,moved+same),n))
    rows.sort()
    lo = (g**g+159)//160
    hi = (159*g**g+159)//160
    def order_statistic(rank):
        for value, repeats in rows:
            rank -= repeats
            if rank<=0:
                return value
        raise ArithmeticError("Insufficient bootstrap mass")
    return order_statistic(lo),order_statistic(hi)


def compute():
    for (p,m,k),freq in sorted(frequencies().items()):
        n = sum(x*f for (x,y),f in freq.items())
        total = sum(y*f for (x,y),f in freq.items())
        groups = sum(freq.values())
        low,high = endpoints(tuple(sorted(freq.items())))
        deletions = [Fraction(total-y,n-x) for x,y in freq]
        yield dict(project=p,reader=m,grouping=k,n=n,components=groups,largest=max(x for x,_ in freq),
                   delta=total,mean=Fraction(total,n),
                   equal_weight=sum(Fraction(y*f,x) for (x,y),f in freq.items())/groups,
                   one_low=Fraction(sum(f for (x,y),f in freq.items() if x==y),groups),
                   one_high=Fraction(sum(f for (x,y),f in freq.items() if y>0),groups),
                   delete_low=min(deletions),delete_high=max(deletions),exact_low=low,exact_high=high)


def check(verbose=False):
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    # First calculate every estimate without consulting the published endpoints.
    results = list(compute())
    ref = {tuple(r[k] for k in TAGS):r for r in records("threshold_grouping")}
    main = {(r["project"],r["reader"]):r for r in records("transfer_primary")}
    assert len(ref)==len(results)==16
    for r in results:
        tag = tuple(r[k] for k in TAGS)
        expected = ref[tag]
        base = main[tag[:2]]
        assert int(base["lost"])==0 and int(base["added"])==r["delta"] and int(base["n"])==r["n"]
        for field,x in r.items():
            shown = format(float(x),".8f") if isinstance(x,Fraction) else str(x)
            if expected[field]!=shown:
                raise ValueError("Aggregate mismatch in "+field)
        if verbose:
            print(*tag,"net",str(r["delta"])+"/"+str(r["n"]),"interval",r["exact_low"],"to",r["exact_high"])
    print("Recomputed all 16 exact change intervals and grouping checks from aggregate counts.")


if __name__=="__main__":
    check(True)
