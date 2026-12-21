"""Supplement to Protocol 27. Conditional distribution under uniform common ties.

Reads only the public cutoff counts for the primary contrast. No simulations.
This simplification applies when every member of A's tie is also tied in B.
"""
from collections import Counter
from fractions import Fraction
from math import comb
import sys

from tie_ranges import cut_from, read_data, sharp


def distribution(a,b):
    """Full exact signed difference distribution under nesting of the two ties."""
    other=b.n-a.n
    marked=b.marked-a.marked
    assert 0<=marked<=other
    counts=Counter()
    # x elements of the smaller tie come before the cutoff in the larger tie.
    # Only |x-a.slots| of those positions contribute to the difference.
    for x in range(max(0,b.slots-other),min(a.n,b.slots)+1):
        width=abs(a.slots-x)
        sign=1 if a.slots>=x else -1
        outside=b.slots-x
        factor=comb(a.n,x)
        for j in range(max(0,a.marked-a.n+width),min(width,a.marked)+1):
            part=factor*comb(width,j)*comb(a.n-width,a.marked-j)
            for h in range(max(0,outside-other+marked),min(marked,outside)+1):
                weight=part*comb(marked,h)*comb(other-marked,outside-h)
                contrast=a.fixed-b.fixed+sign*j-h
                counts[contrast]+=weight
    total=comb(b.n,b.slots)*comb(a.n,a.marked)
    assert sum(counts.values())==total
    assert (min(counts),max(counts))==sharp(a,b,a.n,a.marked)
    assert sum(k*n for k,n in counts.items())==(a.mean()-b.mean())*total
    return counts,total


def quantile(counts,total,p,q):
    mass=0
    for key in sorted(counts):
        mass+=counts[key]
        if mass*q>=total*p:
            return key
    raise AssertionError("Quantile outside support.")


def primary():
    def relevant(r):
        return r["frame"]=="all" and r["percent"]=="1"
    ranks={r["policy"]:cut_from(r) for r in read_data("rank") if relevant(r)}
    a,b=ranks["error"],ranks["recent"]
    pair,=[r for r in read_data("pairs") if relevant(r) and r["policy"]=="error" and r["baseline"]=="recent"]
    assert int(pair["shared"])==a.n and int(pair["shared_pos"])==a.marked
    counts,total=distribution(a,b)
    loss=Fraction(sum(v for d,v in counts.items() if d<0),total)
    tie=Fraction(counts[0],total)
    upper=Fraction(sum(comb(b.marked,k)*comb(b.n-b.marked,b.slots-k)
                   for k in range(a.bounds()[0]-b.fixed,min(b.slots,b.marked)+1)),comb(b.n,b.slots))
    assert 0<loss<loss+tie<=upper
    limits=[quantile(counts,total,p,40) for p in (1,20,39)]
    print("Signed gain at 2.5%, median and 97.5% of uniform common orders",*limits)
    print("Probability of a tie",format(float(tie),".9g"))
    print("Probability of losing",format(float(loss),".9g"))
    print("Probability of no gain",format(float(tie+loss),".9g"))
    print("Check using only the marginal tail of Recent",format(float(upper),".9g"))
    return limits,tie,loss


if __name__=="__main__":
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use python -S forecast_distribution.py with checks enabled.")
    primary()
