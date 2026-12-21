"""Exact finite review yields from pooled counts, including a *common* tie order.

For two rankings, only one score group in each can be partially selected.
Their overlap is ordered identically in both. Each choice in the overlap is
a prefix of that order. Counts in the exclusive portions may vary separately.
No session data, ranking keys, packages, fitted model or network are needed.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from math import comb
import csv
from pathlib import Path
import sys


@dataclass(frozen=True)
class Cut:
    """One score cutoff. Quantities refer to the positive endpoint of interest."""
    fixed: int           # positives strictly above this score
    n: int               # tied subjects
    marked: int          # tied positives
    slots: int           # remaining places in the tie

    def __post_init__(self):
        assert self.fixed>=0 and 0<=self.marked<=self.n and 0<=self.slots<=self.n

    def mean(self):
        return self.fixed+(F(self.marked*self.slots,self.n) if self.n else F(0))

    def bounds(self):
        return (self.fixed+max(0,self.slots-(self.n-self.marked)),
                self.fixed+min(self.slots,self.marked))


def sharp(a: Cut,b: Cut,c: int,p: int):
    """Extrema of selected positives in A minus B with one common permutation.

    c records and p positives are tied at both cutoffs. If A and B choose x
    and y of these, only the segment between positions x and y contributes.
    Any two such prefix sizes, segment members, and independent exclusive
    subsets are feasible. Interleave each exclusive selection just before
    the end of its ranking's prefix, and place unselected records last.
    """
    assert 0<=p<=c<=min(a.n,b.n)
    pa,pb,z=a.marked-p,b.marked-p,c-p
    na,nb=a.n-c-pa,b.n-c-pb
    assert min(pa,pb,na,nb)>=0
    x0,x1=max(0,a.slots-a.n+c),min(a.slots,c)
    y0,y1=max(0,b.slots-b.n+c),min(b.slots,c)
    lo,hi=a.n+b.n,-a.n-b.n
    for x in range(x0,x1+1):
        # Given x, the extrema are piecewise linear in y. Check both ends
        # and every integer knot of either objective, including y=x.
        for y in {y0,y1,b.slots-nb,b.slots-pb,x,x-p,x-z,x+p,x+z}:
            if y0<=y<=y1:
                u,v=a.slots-x,b.slots-y
                d=x-y
                left=max(0,d-z) if d>=0 else max(-p,d)
                right=min(d,p) if d>=0 else min(0,d+z)
                lo=min(lo,max(0,u-na)-min(v,pb)+left)
                hi=max(hi,min(u,pa)-max(0,v-nb)+right)
    lo+=a.fixed-b.fixed
    hi+=a.fixed-b.fixed
    assert a.bounds()[0]-b.bounds()[1]<=lo<=a.mean()-b.mean()<=hi<=a.bounds()[1]-b.bounds()[0]
    return lo,hi


@lru_cache(None)
def both_probability(n,m,c,u,v):
    """Exact probability that one common tied point is selected by both.

    Restrict the uniform permutation to the n points tied in A and the m-c
    additional points tied just in B. For position r within A, k of the r-1
    earlier A positions can be shared. Independently j B-only points precede
    r when the two lists interleave. Count the choices with k+j < v.
    """
    assert 0<c<=min(n,m) and 0<=u<=n and 0<=v<=m
    if not u or not v:
        return F(0)
    if u==n:
        return F(v,m)
    if v==m:
        return F(u,n)
    if c==n==m:
        return F(min(u,v),n)
    if u>v:
        return both_probability(m,n,c,v,u)
    extra=m-c
    ways=n*comb(n-1,c-1)*comb(n+extra,extra)
    total=0
    for r in range(1,u+1):
        k0,k1=max(0,c-1-(n-r)),min(c-1,r-1,v-1)
        if k0>k1:
            continue
        # Cumulative counts of interleavings up to j. The first j B-only
        # points and first r-1 A points interleave before the specified point.
        j1=min(extra,v-1-k0)
        mix=comb(n-r+extra,extra)
        cumulative=[mix]
        for j in range(j1):
            mix=mix*(r+j)*(extra-j)//((j+1)*(n-r+extra-j))
            cumulative.append(cumulative[-1]+mix)
        ways_k=comb(r-1,k0)*comb(n-r,c-1-k0)
        for k in range(k0,k1+1):
            total+=ways_k*cumulative[min(v-1-k,j1)]
            if k<k1:
                ways_k=ways_k*(r-1-k)*(c-1-k)//((k+1)*(n-r-c+k+2))
    value=F(total,ways)
    assert max(0,F(u,n)+F(v,m)-1)<=value<=min(F(u,n),F(v,m))
    return value


def gains_losses(a,b,c,p,aa,at,ta):
    """Positive overlap counts above both, above A/tied B, tied A/above B."""
    common=F(aa)
    if at:
        common+=F(at*b.slots,b.n)
    if ta:
        common+=F(ta*a.slots,a.n)
    if p:
        common+=p*both_probability(a.n,b.n,c,a.slots,b.slots)
    assert 0<=common<=min(a.mean(),b.mean())
    return a.mean()-common,b.mean()-common


def value(x):
    return round(float(x),6)


def read_data(name):
    with (Path("results")/("forecast_"+name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def cut_from(r,mark="pos"):
    return Cut(int(r["above_"+mark]),int(r["tied"]),int(r["tied_"+mark]),int(r["open_slots"]))


def verify():
    ranks=read_data("rank")
    pairs=read_data("pairs")
    look={}
    for r in ranks:
        key=(r["frame"],r["percent"],r["policy"])
        assert key not in look
        look[key]=cut_from(r)
        a=look[key]
        assert int(r["total"])*int(r["percent"])//100==int(r["slots"])==int(r["above"])+a.slots
        assert float(r["mean"])==value(a.mean())
        assert (int(r["low"]),int(r["high"]))==a.bounds()
        assert float(r["new_mean"])==value(cut_from(r,"new").mean())
        assert float(r["coverage"])==value(a.mean()/int(r["positive"]))
    primary=0
    for r in pairs:
        key=(r["frame"],r["percent"])
        a,b=look[key+(r["policy"],)],look[key+(r["baseline"],)]
        c,p=int(r["shared"]),int(r["shared_pos"])
        assert sharp(a,b,c,p)==(int(r["low"]),int(r["high"]))
        assert a.bounds()[0]-b.bounds()[1]==int(r["independent_low"])
        assert a.bounds()[1]-b.bounds()[0]==int(r["independent_high"])
        assert value(a.mean()-b.mean())==float(r["net"])
        if key==("all","1") and (r["policy"],r["baseline"])==("error","recent"):
            primary+=1
            g,l=gains_losses(a,b,c,p,*(int(r[k]) for k in ("both_above","above_tied","tied_above")))
            assert (value(g),value(l))==(float(r["gains"]),float(r["losses"]))
            print("Primary contrast at 458 slots. Mean gains",value(g),"losses",value(l),
                  "net",value(g-l),"shared tie limits",sharp(a,b,c,p))
    assert primary==1 and len(look)==48 and len(pairs)==42
    print("Recalculated",len(look),"yields and",len(pairs),"common-order contrasts.")


if __name__=="__main__":
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use python -S tie_ranges.py with assertions enabled.")
    verify()
