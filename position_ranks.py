"""48B. Exact list overlap across all independent choices of one original turn.

The unordered evidence positions are weighted equally for each action.
No random workloads, users, actions, prompts or counterfactual histories.
The DP counts integer multiplicities. Products are never approximated.
"""
from bisect import bisect_left, bisect_right
from collections import Counter,defaultdict
from itertools import product
import math
import sys

import position_analysis as study
import all_positions as source

BUDGETS=(10,20,50)
POLICIES=("bm1","latest","scope","longest")


def convolve(terms):
    # Every factor is (behind + ahead * z).
    coefficients=[1]
    for low,high in terms:
        assert min(low,high)>=0 and low+high>0
        current=[0]*(len(coefficients)+1)
        for j,c in enumerate(coefficients):
            current[j]+=low*c
            current[j+1]+=high*c
        coefficients=current
    return coefficients


def exact_ranks(options):
    """Smaller keys precede larger ones. Ties are impossible across proposals."""
    ordered=[sorted(row) for row in options]
    n=len(ordered)
    lengths=[len(z) for z in ordered]
    denominator=math.prod(lengths)
    ranks=[]
    ties=0
    for i,choices in enumerate(ordered):
        row=[0]*n
        for key,count in Counter(choices).items():
            terms=[]
            for j,others in enumerate(ordered):
                if i==j:
                    continue
                below=bisect_left(others,key)
                assert below==bisect_right(others,key)
                terms.append((len(others)-below,below))
            for j,x in enumerate(convolve(terms)):
                row[j]+=count*x
        assert sum(row)==denominator
        direct=0
        for j,others in enumerate(options):
            if i==j:
                continue
            mass=denominator//(len(options[i])*len(others))
            for a in options[i]:
                for b in others:
                    direct+=(a>b)*mass
                    ties+=int(i<j and a[0]==b[0])
        assert sum(j*x for j,x in enumerate(row))==direct
        ranks.append(row)
    assert all(sum(col)==denominator for col in zip(*ranks,strict=True))
    return ranks,denominator,ties


def brute(options):
    """Check the exact algorithm on an actual subset without exporting its results."""
    n=len(options)
    assert 2<=n and math.prod(map(len,options))<=80000
    counts=[[0]*n for _ in range(n)]
    for choice in product(*options):
        where=sorted(range(n),key=choice.__getitem__)
        for j,i in enumerate(where):
            counts[i][j]+=1
    assert counts==exact_ranks(options)[0]


def sort_keys(states,reverse):
    names=[s.action.id for s in states]
    order={k:j for j,k in enumerate(sorted(names,reverse=reverse))}
    assert len(order)==len(names)
    numbers=[study.distribution(s) for s in states]
    # Coerce to Python float, preserving the unrounded float64 value.
    keys=[[(-float(p[1]),order[k]) for p in row] for k,row in zip(names,numbers,strict=True)]
    return [z[0] for z in keys],[z[1:] for z in keys]


def top(items,k):
    ix=sorted(range(len(items)),key=items.__getitem__)
    return set(ix[:k]),int(items[ix[k-1]][0]==items[ix[k]][0])


def extremes(opts,reference,k):
    favorable=[(min if i in reference else max)(z) for i,z in enumerate(opts)]
    unfavorable=[(max if i in reference else min)(z) for i,z in enumerate(opts)]
    low=len(reference-top(favorable,k)[0])
    high=len(reference-top(unfavorable,k)[0])
    assert 0<=low<=high<=min(k,len(opts)-k)
    return low,high


def measures(states,meta,reverse,t):
    n=len(states)
    full,options=sort_keys(states,reverse)
    indices=sorted(range(n),key=lambda i:(len(options[i]),states[i].action.id))
    # Take a maximal prefix of the smallest histories for an independent check.
    check=[]
    size=1
    for i in indices:
        if len(check)==7 or size*len(options[i])>80000:
            break
        check.append(options[i])
        size*=len(options[i])
    brute(check)
    ranks,total,ties=exact_ranks(options)
    for budget in BUDGETS:
        k=(budget*n+99)//100
        assert min(k,n-k)>=2
        tags=dict(**meta,n=n,order=("descending" if reverse else "ascending"),budget=budget,slots=k)
        ref,cut=top(full,k)
        inclusion=[sum(r[:k]) for r in ranks]
        assert sum(inclusion)==k*total
        displaced=k*total-sum(inclusion[i] for i in ref)
        assert sum(x for i,x in enumerate(inclusion) if i not in ref)==displaced
        low,high=extremes(options,ref,k)
        assert low*total<=displaced<=high*total
        pair=sum(x*(total-x) for x in inclusion)
        assert 0<=pair<=min(k,n-k)*total*total
        t["quota"].append(dict(**tags,full_cut_tie=cut,cross_ties=ties,
            uniform=study.number(displaced/total),fraction=study.number(displaced/(k*total)),
            minimum=low,maximum=high,between=study.number(pair/(total*total)) if budget==20 else ""))
        for view in POLICIES:
            fixed=[keys[s.choices[view][0]] for s,keys in zip(states,options,strict=True)]
            alt,tied=top(fixed,k)
            loss=len(ref-alt)
            assert low<=loss<=high and len(alt-ref)==loss
            d=loss*total-displaced
            t["lists"].append(dict(**tags,view=view,cut_tie=tied,replaced=loss,overlap=k-loss,
                fraction=study.number(loss/k),change=study.number(d/total),delta_share=study.number(d/(k*total)),
                direction="lower" if d<0 else "higher" if d>0 else "equal"))

def guard(t):
    nsets=2*len(source.COUNTS)*len(source.READERS)*len(BUDGETS)
    assert set(t)=={"quota","lists"} and len(t["quota"])==nsets and len(t["lists"])==nsets*4
    for h in t["quota"]:
        k=int(h["slots"])
        assert k==(int(h["n"])*int(h["budget"])+99)//100 and min(k,int(h["n"])-k)>=2
        assert int(h["minimum"])<=float(h["uniform"])<=int(h["maximum"])<=min(k,int(h["n"])-k)
        assert bool(h["between"])==(int(h["budget"])==20)
        panel=[r for r in t["lists"] if all(r[z]==h[z] for z in "project reader order budget n slots".split())]
        assert {r["view"] for r in panel}==set(POLICIES)
        for r in panel:
            assert int(r["overlap"])+int(r["replaced"])==k
            assert int(h["minimum"])<=int(r["replaced"])<=int(h["maximum"])
            assert abs(int(r["replaced"])-float(h["uniform"])-float(r["change"]))<2e-10
            assert abs(float(r["fraction"])-float(h["fraction"])-float(r["delta_share"]))<2e-10
    for a in t["quota"]:
        if a["order"]=="ascending":
            b,=[r for r in t["quota"] if r["order"]=="descending" and
                all(r[k]==a[k] for k in ("reader","project","budget"))]
            assert (a["cross_ties"],a["full_cut_tie"])==(b["cross_ties"],b["full_cut_tie"])
            if int(a["cross_ties"])==int(a["full_cut_tie"])==0:
                assert all(a[k]==b[k] for k in ("uniform","minimum","maximum","between"))


def existing():
    """Exercise the checks on already stored inputs from 22, without scoring."""
    original,rows=source.prepare()
    cases=[r for r in original if len(set(v for v in r.views.values() if len(v)==1))==len(r.text)]
    assert len(cases)==2
    np=study.np
    for m in source.READERS:
        kept=defaultdict(list)
        short=defaultdict(list)
        for j in range(17):
            _,links,old,_=source.packets(original,rows,m,j)
            for r in original:
                if j<16:
                    paired=tuple(links[r.id,v] for v in range(len(r.text)))
                    if j==0:
                        kept[r.id]=[k for k in paired if k in old]
                    a=[study.unpack(old[k],j)[1] for k in paired if k in old]
                    assert len(a)==len(kept[r.id])
                    short[r.id].append(a)
        real=[[(-float(x),i) for x in np.mean(short[r.id],axis=0)]
              for i,r in enumerate(original)]
        # Only real options whose input was measured in 22 are present.
        # Permit repeated original positions, and unused options.
        exact_ranks(real)
        brute(sorted(real,key=len,reverse=True)[:4])
        for r in cases:
            p=[]
            lengths=[]
            for j in range(17):
                old=source.load(source.base.path(m,j))
                _,links=source.base.messages([next(s for s in rows if s.id==r.id)],m,j)
                scores=[old[links[r.id,v]] for v in ("full",*range(len(r.text)))]
                p.append([study.unpack(x,j) for x in scores])
                lengths.append([x["tokens"] for x in scores])
            p=np.array(p)
            lengths=np.array(lengths)
            index=tuple(0 if v=="full" else r.views[v][0]+1 for v in source.PREVIOUS)
            obs=study.State(r,p,lengths,p[:,index,:],index,study.choose(r,lengths[:16,1:].sum(axis=0)))
            for mode in study.MODES:
                study.metrics(obs,mode)
            assert study.repeat(obs)[3].all()
    print("Checked exact ranks, permutations, existing coverage and count invariants.")


def main():
    if not __debug__ or sys.argv[1:] not in ([],["--earlier"]):
        raise SystemExit("Use --earlier for existing 22 checks, or no arguments for 48B.")
    if sys.argv[1:]:
        existing()
        return
    t=defaultdict(list)
    for m in source.READERS:
        frames,_=study.collect(m)
        for f,states in frames.items():
            for reverse in (False,True):
                measures(states,dict(project=f,reader=m),reverse,t)
    guard(t)
    study.write(t)
    print("Verified every rank mass, inclusion, pairwise expectation and extreme.")


if __name__=="__main__":
    main()
