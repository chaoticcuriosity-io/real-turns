"""Finite top-list comparisons on real score tables, using only Python.

Each row contains the scores for a fixed display. Keep the same proposal
order in every row and evidence view. The input order breaks exact ties.
Higher scores rank first. A replacement is counted once per slot.
"""
from collections import namedtuple
import math

Boundary=namedtuple("Boundary","above optional left chosen slots n")


def bits(positions):
    return sum(1<<int(i) for i in positions)


def block(row,k):
    n=len(row)
    if not 1<=k<n or not all(math.isfinite(float(v)) for v in row):
        raise ValueError("Require a complete finite row and a nontrivial quota")
    order=sorted(range(n),key=lambda i:-float(row[i]))
    chosen=bits(order[:k])
    threshold=row[order[k-1]]
    above=bits(i for i,z in enumerate(row) if z>threshold)
    optional=bits(i for i,z in enumerate(row) if z==threshold)
    left=k-above.bit_count()
    assert 0<left<=optional.bit_count() and above&optional==0
    assert chosen.bit_count()==k and chosen&above==above and not chosen&~(above|optional)
    return Boundary(above,optional,left,chosen,k,n)


def inverse(a):
    universe=(1<<a.n)-1
    return Boundary(universe^(a.above|a.optional),a.optional,a.optional.bit_count()-a.left,
                    universe^a.chosen,a.n-a.slots,a.n)


def maximum(a,b):
    if a.n!=b.n:
        raise ValueError("Expect the same observations")
    base=(a.above&b.above).bit_count()
    x=min(a.left,(a.optional&b.above).bit_count())
    y=min(b.left,(b.optional&a.above).bit_count())
    z=min(a.left-x,b.left-y,(a.optional&b.optional).bit_count())
    return base+x+y+z


def cap(a,b):
    # A second expression using four necessary capacity inequalities.
    p=a.above|a.optional
    q=b.above|b.optional
    return min((p&q).bit_count(),
               a.slots-(a.above&~q).bit_count(),
               b.slots-(b.above&~p).bit_count(),
               a.slots+b.slots-(a.above|b.above).bit_count())


def bounds(a,b):
    if (a.slots,a.n)!=(b.slots,b.n):
        raise ValueError("Expect the same panel and review budget")
    c=inverse(b)
    lo=a.slots-maximum(a,b)
    obs=(a.chosen&~b.chosen).bit_count()
    hi=maximum(a,c)
    assert (lo,hi)==(a.slots-cap(a,b),cap(a,c))
    assert 0<=lo<=obs<=hi<=min(a.slots,a.n-a.slots)
    return lo,obs,hi


def intersect(first,second,pairs):
    low=total=high=count=0
    for i,j in pairs:
        u,v,w=bounds(first[i],second[j])
        low+=u
        total+=v
        high+=w
        count+=1
    if not count:
        raise ValueError("No comparable lists")
    return dict(pairs=count,low=low,replaced=total,high=high)


def analyze(full,selected,k,local=None):
    """Compute actual replacements, per-pair tie limits, and inclusion bound.

    full[d][i] and selected[d][i] are two scores for the same proposal i
    and display d under two evidence selections. Optional local gives ordered
    pairs of neighbor display indices. The default uses all distinct pairs.
    This function returns only aggregate counts.
    """
    if len(full)<2 or len(full)!=len(selected):
        raise ValueError("Use the same display family with at least two displays")
    n=len(full[0])
    if any(len(row)!=n for matrix in (full,selected) for row in matrix):
        raise ValueError("Check proposal alignment")
    left=[block(row,k) for row in full]
    right=[block(row,k) for row in selected]
    rows=range(len(left))
    changes=[sum(int(b.chosen>>i&1)-int(a.chosen>>i&1) for a,b in zip(left,right,strict=True))
             for i in range(n)]
    assert sum(changes)==0
    net=sum(max(d,0) for d in changes)
    evidence=intersect(left,right,zip(rows,rows,strict=True))
    assert net<=evidence["replaced"]
    # Sum both directions using each distinct pair only once.
    presentation=intersect(left,left,((i,j) for i in rows for j in range(i)))
    presentation={name:2*v for name,v in presentation.items()}
    answer=dict(presentation=presentation,evidence=evidence,active=sum(d!=0 for d in changes),
                positive_mass=net)
    if local is not None:
        answer["neighbor"]=intersect(left,left,local)
    return answer
