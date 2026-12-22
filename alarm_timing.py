"""70 • Alarms by a marker, on its proposal and first on that proposal.

Uses the PublicAI Foundation Trajector-SWE-20K open sample. Retain the same
censored prefixes and fixed grouping as 28 and 62. Only aggregates persist.
"""
from collections import Counter
from fractions import Fraction
from math import comb
import sys
from unittest.mock import patch

import proposal_threshold as base
import first_signal as original
from sources import P,load,save
from outside_panel import save_csv
from error_expiry import verify_data


STORE=P/"phase2"/"alarm_timing.json"
CAPS=(1,5,10,20)
VIEWS=("clock","full","recent","error")
POLICIES=(("clock","clock"),("full","full"),("recent","recent"),("error","error"),
          ("recent","full"),("error","full"))


def segmented():
    # Capture one sequence for each actual session. Do not infer boundaries
    # from the opening group or generate permutations of the messages.
    episodes=[]
    stream=original.example_stream

    def trace(row,number,counters):
        seq=stream(row,number,counters)
        if seq:
            assert all(x.group==seq[0].group for x in seq)
            assert sum(x.observed for x in seq)==seq[-1].observed
            episodes.append(seq)
        return seq

    with patch.object(original,"example_stream",trace):
        rows,sessions=original.source()
    assert Counter(g[0].group for g in episodes)==sessions
    assert all(a is b for a,b in zip(rows,(z for g in episodes for z in g),strict=True))
    train,cal,test,_=base.parts(rows,sessions)
    spans=[g for g in episodes if not original.fit_side(g[0].group)]
    assert len(spans)==569 and len(test)==15682 and len({r.group for r in test})==529
    assert sum(g[-1].observed for g in spans)==len({g[0].group for g in spans if g[-1].observed})==40
    assert all(a is b for a,b in zip(test,(z for g in spans for z in g),strict=True))
    return train,cal,test,spans


def thresholds(scores):
    result={}
    uses=[]
    for view in VIEWS:
        values=scores[view]
        total=len(values)
        ordered=sorted(values,reverse=True)
        for pct in CAPS:
            cap=total*pct//100
            cut=ordered[cap]
            # Independent search over distinct scores including whole ties.
            used=0
            for score,count in sorted(Counter(values).items(),reverse=True):
                if used+count>cap:
                    assert score==cut and used==sum(z>cut for z in values)
                    break
                used+=count
            assert 0<=used<=cap<total and sum(z>=cut for z in values)>cap
            result[pct,view]=cut
            uses.append(dict(view=view,pct=pct,calibration=total,cap=cap,flagged=used,unused=cap-used))
    return result,uses


def quantile(s,n,num):
    # In n draws with replacement from n affected groups, s of which
    # have earlier alarms only, the number sampled has this exact law.
    cumulative=0
    for k in range(n+1):
        cumulative+=comb(n,k)*s**k*(n-s)**(n-k)
        if cumulative*40>=num*n**n:
            return k
    raise AssertionError


def locations(spans,flags):
    offset=0
    marked=unmarked=by=at=first=0
    for g in spans:
        chunk=flags[offset:offset+len(g)]
        offset+=len(g)
        assert len(chunk)==len(g)
        if g[-1].observed:
            marked+=1
            by+=any(chunk)
            at+=chunk[-1]
            first+=bool(chunk[-1] and not any(chunk[:-1]))
        else:
            unmarked+=any(chunk)
    assert offset==len(flags) and marked==40
    # Cross-check using sets of proposal indices and recorded endpoints.
    marked_last=set()
    seen=set()
    hits={i for i,x in enumerate(flags) if x}
    earliest=set()
    unmarked_hits=set()
    i=0
    for g in spans:
        indices=set(range(i,i+len(g)))&hits
        i+=len(g)
        if indices:
            earliest.add(min(indices))
            (seen if g[-1].observed else unmarked_hits).add(i-1)
        if g[-1].observed:
            marked_last.add(i-1)
    assert (by,at,first,unmarked)==(len(seen),len(marked_last&hits),len(marked_last&earliest),len(unmarked_hits))
    gap=by-at
    # A marginal count can also be a denominator for a stricter endpoint.
    protect=1 in (at,marked-at)
    return dict(points=len(flags),flagged=sum(flags),sessions=len(spans),affected=marked,
                by_marker=by,on_marker=at,first_on_marker=None if protect else first,
                earlier_only=gap,earlier_and_on=None if protect else at-first,unmarked_reached=unmarked,
                low=None if 1 in (gap,marked-gap) else quantile(gap,marked,1),
                high=None if 1 in (gap,marked-gap) else quantile(gap,marked,39))


def opportunities(spans,flags):
    """Count placement opportunities exactly, never sample an alarm list."""
    counts=Counter((len(g),int(g[-1].observed)) for g in spans)
    m=len(flags)
    k=sum(flags)
    last=Fraction(k,m)
    touched=aligned=unmarked=0
    maximum=max(n for n,hit in counts)
    # A single exact recurrence gives the numerator C(m-n,k) throughout.
    ways=comb(m,k)
    remaining=ways
    for n in range(1,maximum+1):
        old=remaining
        size=m+1-n
        remaining=(remaining*max(size-k,0))//size
        if not counts[n,0]+counts[n,1]:
            continue
        reached=1-Fraction(remaining,ways)
        first=Fraction(old-remaining,ways)
        # Equivalent counting with the prefix positions as the subset.
        assert reached==1-Fraction(comb(m-k,n),comb(m,n))
        assert first==last*Fraction(comb(m-k,n-1),comb(m-1,n-1))
        assert 0<=first<=last<=reached<=1
        touched+=counts[n,1]*reached
        aligned+=counts[n,1]*first
        unmarked+=counts[n,0]*reached
    def show(x):
        return format(float(x),".5f")
    return dict(points=m,flagged=k,affected=40,unmarked=529,
                by_marker=show(touched),on_marker=show(40*last),
                first_on_marker=show(aligned),unmarked_reached=show(unmarked))


def compute():
    train,cal,test,spans=segmented()
    weights,_=base.learn(train)
    cuts,limits=thresholds(base.read(weights,cal))
    scores=base.read(weights,test)
    observed=[]
    exposure=[]
    for pct in CAPS:
        for view,cut in POLICIES:
            common=dict(pct=pct,view=view,cutoff=cut)
            flags=[s>cuts[pct,cut] for s in scores[view]]
            observed.append(dict(**common,**locations(spans,flags)))
            exposure.append(dict(**common,**opportunities(spans,flags)))
    return dict(cutoffs=limits,locations=observed,exposure=exposure)

def guard(tabs):
    assert set(tabs)=={"cutoffs","locations","exposure"}
    assert len(tabs["cutoffs"])==16 and len(tabs["locations"])==len(tabs["exposure"])==24
    keys=set()
    for r in tabs["cutoffs"]:
        assert set(r) == set("view pct calibration cap flagged unused".split())
        pct,n,cap,used,unused=[int(r[x]) for x in "pct calibration cap flagged unused".split()]
        assert n>1000 and cap==pct*n//100 and used+unused==cap and min(used,unused)>=0
        keys.add((r["view"],pct))
    assert keys=={(v,p) for v in VIEWS for p in CAPS}
    last={}
    keys=set()
    for a,b in zip(tabs["locations"],tabs["exposure"],strict=True):
        assert set(a)==set("pct view cutoff points flagged sessions affected by_marker on_marker first_on_marker earlier_only earlier_and_on unmarked_reached low high".split())
        assert set(b)==set("pct view cutoff points flagged affected unmarked by_marker on_marker first_on_marker unmarked_reached".split())
        assert all(a[k]==b[k] for k in "pct view cutoff points flagged affected".split())
        v,c,p=a["view"],a["cutoff"],int(a["pct"])
        keys.add((p,v,c))
        n,k,s,m,reach,hit,d,u=map(int,(a[t] for t in
             "points flagged sessions affected by_marker on_marker earlier_only unmarked_reached".split()))
        assert (n,s,m,int(b["unmarked"]))==(15682,569,40,529)
        assert 0<=hit<=reach<=m and d==reach-hit
        if 1 in (hit,m-hit):
            assert all(a[t] in ("",None) for t in ("first_on_marker","earlier_and_on"))
            minimum=reach
        else:
            first,both=int(a["first_on_marker"]),int(a["earlier_and_on"])
            assert 0<=first<=hit and both==hit-first
            minimum=reach+both
        assert 0<=u<=s-m and u+minimum<=k<=n and k>=last.get((v,c),0)
        last[v,c]=k
        if 1 in (d,m-d):
            assert all(a[t] in ("",None) for t in ("low","high"))
        else:
            assert (int(a["low"]),int(a["high"]))==(quantile(d,m,1),quantile(d,m,39))
        e,f,g,h=[float(b[x]) for x in ("by_marker","on_marker","first_on_marker","unmarked_reached")]
        assert 0<=g<=f<=e<=m and 0<=h<=s-m and e+h<=k+1e-5
        assert abs(f-k*m/n)<5.1e-6
    assert keys=={(p,v,c) for p in CAPS for v,c in POLICIES}


def protect_timing(tables):
    # Backward compatibility with the local aggregate cache from 149a209.
    for row in tables["locations"]:
        if 1 in (row["on_marker"],row["affected"]-row["on_marker"]):
            for k in ("first_on_marker","earlier_and_on"):
                row[k]=None


def main():
    opts=sys.argv[1:]
    if not __debug__ or opts not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source, or no option for an offline reconstruction.")
    tables=compute() if opts else load(STORE)
    if not opts:
        protect_timing(tables)
    guard(tables)
    if opts==["--compute"]:
        STORE.parent.mkdir(exist_ok=True,parents=True)
        if STORE.exists():
            previous=load(STORE)
            protect_timing(previous)
            assert previous==tables
        save(STORE,tables)
    for name,rows in tables.items():
        if opts==["--verify-source"]:
            verify_data("timing_"+name,rows)
        else:
            save_csv("timing_"+name,rows)
    print("Verified recorded session boundaries, calibration, timing and opportunity counts.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("Timing check failed",type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
