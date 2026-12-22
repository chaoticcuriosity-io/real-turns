"""One representative in each linked component, on actual scores only.

Count intersections of two top-k lists using a bivariate generating
function. Integer coefficients refer to shared choices of records. The
endpoint is a finite average, not an estimate for independent users.
"""
from functools import lru_cache
from itertools import product
from math import prod


@lru_cache(maxsize=50000)
def univariate(groups,k):
    """Choices with fewer than k *other* representatives ahead."""
    if k<=0:
        return 0
    counts=[1]+[0]*(k-1)
    for behind,ahead in groups:
        counts=[a*behind+b*ahead for a,b in zip(counts,[0]+counts[:-1],strict=True)]
    return sum(counts)


@lru_cache(maxsize=100000)
def bivariate(terms,k):
    """Sum coefficients of x^i y^j with i,j<k. No floating-point FFT.

    Encode each coefficient as a digit of a Python integer, wide enough to
    avoid carries even before truncation. x shifts one digit, y one row.
    Reserve a zeroed guard digit at the end of each row. A group increases
    either exponent by at most one, so overflow cannot cross the guard.
    """
    if not terms:
        return 1
    degree=prod(map(sum,terms))
    width=degree.bit_length()
    row=(k+1)*width
    mask=((1<<(k*width))-1)*sum(1<<(row*j) for j in range(k))
    z=1
    for a,b,c,d in terms:
        factor=a+(b<<width)+(c<<row)+(d<<(row+width))
        z=(z*factor)&mask
        if not z:
            return 0
    # Collapse y, then x. No sum exceeds the total number of selections.
    r=z%((1<<row)-1)
    if k==1:
        return r
    value=0
    block=(1<<width)-1
    while r:
        value+=r&block
        r>>=width
    assert value<=degree
    return value


class Choices:
    def __init__(self,groups,quota):
        self.groups=tuple(tuple(g) for g in groups)
        self.k=quota
        self.count=prod(map(len,self.groups))
        assert 1<=quota<len(groups)
        size={}
        for g in self.groups:
            for i in g:
                assert i not in size
                size[i]=len(g)
        assert min(size)==0 and max(size)==len(size)-1
        self.n=len(size)
        self.scale=[self.count//size[i] for i in range(self.n)]
        bits=[sum(1<<i for i in g) for g in self.groups]
        self.others=[[ (u,u.bit_count()) for u in bits if not (u>>i)&1 ] for i in range(self.n)]
        assert all(len(v)==len(self.groups)-1 for v in self.others)

    def order(self,order):
        """Bitsets of proposals ahead and exact marginal selection counts."""
        assert len(order)==self.n
        before=[0]*self.n
        weights=[0]*self.n
        sofar=0
        for i in order:
            assert type(i) is int and not sofar&(1<<i)
            before[i]=sofar
            sofar|=1<<i
            terms=[]
            for mask,size in self.others[i]:
                ahead=(before[i]&mask).bit_count()
                terms.append((size-ahead,ahead))
            weights[i]=univariate(tuple(sorted(terms)),self.k)
            assert 0<=weights[i]<=self.scale[i]
        assert sofar==(1<<self.n)-1
        assert sum(weights)==self.count*self.k
        return before,weights

    def overlap_item(self,i,left,right):
        if left==right:
            raise ValueError("Equal ranks should use marginal counts")
        fixed=1
        terms=[]
        for mask,size in self.others[i]:
            a=mask&left
            b=mask&right
            if not (a|b):
                fixed*=size
                continue
            both=(a&b).bit_count()
            terms.append((size-(a|b).bit_count(),a.bit_count()-both,b.bit_count()-both,both))
        return fixed*bivariate(tuple(sorted(terms)),self.k)

    def replacements(self,x,y):
        """Total number of displaced slots over every shared selection."""
        before,w=x
        after,v=y
        total=0
        for i,(u,z) in enumerate(zip(w,v,strict=True)):
            if not u or not z:
                continue
            m=self.scale[i]
            if u==m or z==m or before[i]==after[i]:
                joint=min(u,z)
            else:
                joint=self.overlap_item(i,before[i],after[i])
            assert max(0,u+z-m)<=joint<=min(u,z)
            total+=joint
        # Both lists have k slots for every selection.
        assert max(0,2*self.k-len(self.groups))*self.count<=total<=self.k*self.count
        return self.k*self.count-total


def brute(groups,orders,pairs,k):
    """Directly compare selections using the same observed rank orders."""
    scorer=Choices(groups,k)
    small=[scorer.order(o) for o in orders]
    assert scorer.count<=5000
    totals=[0]*len(pairs)
    for chosen in product(*groups):
        keep=set(chosen)
        lists=[set([i for i in order if i in keep][:k]) for order in orders]
        assert all(len(ll)==k for ll in lists)
        for t,(a,b) in enumerate(pairs):
            totals[t]+=len(lists[a]-lists[b])
    for (a,b),value in zip(pairs,totals,strict=True):
        assert scorer.replacements(small[a],small[b])==value
        assert scorer.replacements(small[b],small[a])==value


def check_subset(groups,orders,pairs):
    """Use an actual set of components whose product permits brute force."""
    groups=sorted(groups,key=lambda g:(len(g),g[0]))
    chosen=[]
    for g in sorted(groups,key=lambda g: (len(g)==1,len(g),g[0])):
        if prod(map(len,chosen))*len(g)<=2400 and len(chosen)<12:
            chosen.append(g)
    assert len(chosen)>=4 and prod(map(len,chosen))>1
    index={i:j for j,i in enumerate(sorted(i for g in chosen for i in g))}
    sample=[[index[i] for i in g] for g in chosen]
    which=sorted({o for p in pairs for o in p})
    ranking=[[index[i] for i in orders[o] if i in index] for o in which]
    tests=[(which.index(a),which.index(b)) for a,b in pairs]
    for k in sorted({1,(len(chosen)+4)//5,len(chosen)//2}):
        brute(sample,ranking,tests,k)
