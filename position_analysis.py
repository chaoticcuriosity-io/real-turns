"""Study 48. Compare a fixed one-turn selector to all original positions.

A case is a proposal, not a prompt. Each compression baseline averages
distances within a proposal before averaging over proposals. No strings or
case identifiers are released. One-dimensional positions stay private.
"""
from collections import defaultdict
from dataclasses import dataclass
import csv
import math
from pathlib import Path
from statistics import fmean

import numpy as np

import all_positions as source
from factorial import letters

MODES=("balanced","canonical","opposite","separate")
VIEWS=("uniform","bm1","latest","scope","longest","distinct","nearest")
EPS=1e-12
MEANINGS="ABCD"


@dataclass
class State:
    action:object
    p:np.ndarray           # original display, evidence position, remapped probabilities
    lengths:np.ndarray
    prior:np.ndarray
    prior_keys:tuple
    choices:dict


def number(x):
    if x is None:
        return ""
    assert math.isfinite(x)
    return format(x,".10f")


def unpack(scored,j):
    if not scored["p"]:
        return [math.nan]*4
    return [float(scored["p"][k]) for k in letters(source.DISPLAYS[j][0])]


def choose(r,counts):
    n=len(r.text)
    original=tuple(range(n))
    fixed={k:r.views[k] for k in ("bm1","latest","scope")}
    top,=fixed["bm1"]
    longest=max(original,key=lambda i:(len(r.text[i]),i))
    distinct=tuple(j for j,s in enumerate(r.text) if r.text.index(s)==j)
    # Count 16 input lengths as integers to preserve all exact distance ties.
    seconds={i:abs(int(counts[i])-int(counts[top])) for i in original if i!=top}
    near=min(seconds.values())
    nearest=tuple(i for i,v in seconds.items() if v==near)
    choices={"uniform":original,**fixed,"longest":(longest,),"distinct":distinct,"nearest":nearest}
    assert tuple(choices)==VIEWS and len(set(r.text))==len(distinct)
    assert all(0<=j<n for view in choices.values() for j in view)
    assert fixed["latest"]==(n-1,) and nearest and top not in nearest
    return choices


def contrast_support(actions):
    """Minimum distinct records and groups over the six fixed policy pairs.

    This uses original text equality in memory, without model responses.
    Three groups and five distinct inputs are the release checks also
    applied to model-derived selectors in Protocol 72.
    """
    from itertools import combinations
    policies=("bm1","latest","scope","longest")
    changed={p:[] for p in combinations(policies,2)}
    for a in actions:
        picks={k:a.views[k][0] for k in policies[:3]}
        picks["longest"]=max(range(len(a.text)),key=lambda i:(len(a.text[i]),i))
        for x,y in changed:
            if a.text[picks[x]]!=a.text[picks[y]]:
                changed[x,y].append(a.cluster)
    rows=min(map(len,changed.values()))
    groups=min(len(set(clusters)) for clusters in changed.values())
    if rows<5 or groups<3:
        raise ValueError("Review linked single-message tables before release")
    return rows,groups


def collect(m):
    old,rows=source.prepare()
    packets=[]
    calls=logical=replays=invalid=ties=charged=total=longest=0
    least=math.inf
    for j in range(17):
        cache,links,prior=source.condition(old,rows,m,j)
        packets.append((cache,links,prior))
        calls+=len(cache)
        logical+=len(links)
        replays+=len(set(cache)&set(prior))
        for value in cache.values():
            if value["p"]:
                charged+=value["tokens"]
                ties+=int(value["abstain"]=="tie")
                least=min(least,value["mass"])
            else:
                invalid+=1
            longest=max(longest,value["tokens"])
        total+=sum(cache[k]["tokens"] for k in links.values())
    assert logical==24378 and calls==19601 and replays==8789
    out=defaultdict(list)
    for r in old:
        n=len(r.text)
        # Row zero within each display is full history. Remaining rows
        # enumerate original positions. The old arrays contain four views.
        p=np.zeros((17,n+1,4),dtype=float)
        lengths=np.zeros((17,n+1),dtype=np.int64)
        back=np.zeros((17,len(source.PREVIOUS),4),dtype=float)
        index=tuple(0 if v=="full" else r.views[v][0]+1 for v in source.PREVIOUS)
        for j,(cache,links,prior) in enumerate(packets):
            keys=[links[r.id,z] for z in ("full",*range(n))]
            for i,k in enumerate(keys):
                p[j,i]=unpack(cache[k],j)
                lengths[j,i]=cache[k]["tokens"]
            for i,k in enumerate(index):
                back[j,i]=unpack(prior[keys[k]],j)
        if not np.isfinite(p).all():
            continue
        assert np.isfinite(back).all()
        assert np.allclose(p.sum(axis=-1),1,atol=1e-5,rtol=0)
        assert int(lengths.max())<=3072 and int(lengths.min())>0
        choices=choose(r,lengths[:16,1:].sum(axis=0))
        for k in range(n):
            t=r.text.index(r.text[k])
            assert np.array_equal(p[:,k+1],p[:,t+1])
        out[r.project].append(State(r,p,lengths,back,index,choices))
    complete=sum(len(v) for v in out.values())
    # Stop before publishing any cross-frame outcome when a frame or
    # complement is a singleton. Keep the structural counts available.
    for f,frame in out.items():
        assert len(frame)>1 and source.base.COUNTS[f][0]-len(frame)!=1
    assert set(out)==set(source.COUNTS)
    work=dict(reader=m,observations=len(rows),complete=complete,positions=sum(source.COUNTS.values()),
              presentations=logical,requests=calls,old_inputs=replays,invalid=invalid,
              top_ties=ties,max_length=longest,min_mass=number(least),
              logical_tokens=total,evaluated_tokens=charged)
    return out,work


def distribution(state):
    return state.p[:16].mean(axis=0)


def by_mode(state,mode):
    if mode=="canonical":
        return state.p[[0]],state.lengths[[0]]
    if mode=="opposite":
        return state.p[[0,16]],state.lengths[[0,16]]
    return state.p[:16],state.lengths[:16]


def metrics(s,mode):
    grid,sizes=by_mode(s,mode)
    pooled=mode!="separate"
    a=grid.mean(axis=0,keepdims=True) if pooled else grid
    b=a[:,1:]
    x=a[:,:1]
    delta=b-x
    d=np.abs(delta).sum(axis=2).mean(axis=0)/2
    # Direct decomposition into excess and deficit mass.
    assert np.allclose(d,((np.maximum(delta,0).sum(axis=2)-np.minimum(delta,0).sum(axis=2))/2).mean(axis=0),
                       rtol=0,atol=1e-12)
    low=float(d.min())
    high=float(d.max())
    lower=float(np.abs(b.mean(axis=1)-x[:,0]).sum(axis=1).mean()/2)
    assert lower<=float(d.mean())+EPS and 0<=low<=high<=1.00001
    alarm_x=x[:,:,1]>=.50
    alarm_b=b[:,:,1]>=.50
    other=d[:,None]-d[None,:]
    # Row i counts other positions with lower distance; equal distances
    # get half credit. Exclude self when computing the fractional rank.
    ranks=((other>EPS).sum(axis=1)+.5*((np.abs(other)<=EPS).sum(axis=1)-1))/(len(d)-1)
    assert abs(float(ranks.mean())-.5)<EPS
    cost=sizes[:,1:].mean(axis=0)
    diff=np.abs(cost-cost[s.choices["bm1"][0]])
    arrays=dict(distance=d,abs_b=np.abs(delta[:,:,1]).mean(axis=0),rank=ranks,
                alarms=alarm_b.mean(axis=0),added=(alarm_b&~alarm_x).mean(axis=0),
                lost=(~alarm_b&alarm_x).mean(axis=0),agreement=(alarm_b==alarm_x).mean(axis=0),
                tokens=cost,gap_tokens=diff)
    values={key:{k:float(a[list(pos)].mean()) for k,a in arrays.items()}
            for key,pos in s.choices.items()}
    assert all(abs(v["agreement"]+v["added"]+v["lost"]-1)<EPS and
               abs(v["alarms"]-alarm_x.mean()-v["added"]+v["lost"])<EPS for v in values.values())
    return dict(best=low,worst=high,mixture=lower,full_alarms=float(alarm_x.mean()),
                full_tokens=float(sizes[:,0].mean())),values


def groups(states,values,interval):
    groups=defaultdict(list)
    for s,v in zip(states,values,strict=True):
        groups[s.action.cluster].append(v)
    ordered=[groups[k] for k in sorted(groups)]
    g=len(ordered)
    assert g>=2
    leave=[fmean(z for j,row in enumerate(ordered) if skip!=j for z in row) for skip in range(g)]
    lo=hi=None
    if interval and g>=10:
        counts=np.array([len(row) for row in ordered],dtype=np.int64)
        sums=np.array([math.fsum(row) for row in ordered])
        draws=np.random.default_rng(2106).integers(g,size=(20000,g))
        sample=np.sort(sums[draws].sum(axis=1)/counts[draws].sum(axis=1))
        lo,hi=sample[124],sample[19874]
    return dict(equal_groups=number(fmean(map(fmean,ordered))),leave_min=number(min(leave)),
                leave_max=number(max(leave)),lower=number(lo),upper=number(hi))


def repeat(s):
    fresh=s.p[:16,s.prior_keys,:]
    old=s.prior[:16]
    assert fresh.shape==old.shape==(16,4,4)
    first=fresh.mean(axis=0)
    second=old.mean(axis=0)
    tv=np.abs(first-second).sum(axis=1)/2
    flags=(first[:,1]>=.5)!=(second[:,1]>=.5)
    d=lambda q:np.abs(q-q[:1]).sum(axis=1)/2
    # Preserve proposal-level magnitudes when averaging. Use the
    # triangle inequality to bound the discrepancy of the paired distances.
    shift=np.abs(d(first)-d(second))
    assert np.all(shift<=tv+tv[0]+EPS)
    return tv,flags,shift,np.all(fresh==old,axis=(0,2)),d(second)

def analyze(m,f,states,t):
    import position_release
    contrast_support([s.action for s in states])
    n=len(states)
    group_count=len({s.action.cluster for s in states})
    meta=dict(project=f,reader=m,n=n,sessions=len({s.action.session for s in states}),groups=group_count,
              positions=sum(len(s.action.text) for s in states),
              distinct=sum(len(s.choices["distinct"]) for s in states))
    repeated=sum(len(s.action.text)>len(s.choices["distinct"]) for s in states)
    assert min(repeated,n-repeated)>=2 or repeated in (0,n)
    # Link the replay to the existing released table without unblinding
    # any selection or response for an individual proposal.
    with Path("results/fidelity_views.csv").open(encoding="utf-8-sig",newline="") as stream:
        released={r["view"]:r for r in csv.DictReader(stream)
                  if r["project"]==f and r["reader"]==m and r["display"]=="balanced"}
    old,changed,shift,same,baseline=[np.stack(z) for z in zip(*(repeat(s) for s in states))]
    for j,name in enumerate(source.PREVIOUS):
        r=released[name]
        if int(r["n"])==n:
            assert abs(baseline[:,j].mean()-float(r["distance"]))<=1e-8
        t["replay"].append(dict(**meta,view=name,old_distance=number(baseline[:,j].mean()),
            exact=int(same[:,j].sum()),mean_tv=number(old[:,j].mean()),max_tv=number(old[:,j].max()),
            flag_changes=int(changed[:,j].sum()),abs_movement=number(shift[:,j].mean())))
    for mode in MODES:
        spans,views=zip(*(metrics(s,mode) for s in states))
        def d(label):
            return [r[label]["distance"] for r in views]
        tags=dict(**meta,interface=mode)
        t["limits"].append(dict(**tags,repeated=repeated,**position_release.flags(spans,views),**{k:number(fmean(r[k] for r in spans)) for k in spans[0]}))
        for v in VIEWS:
            stats={k:number(fmean(a[v][k] for a in views)) for k in views[0][v]}
            t["views"].append(dict(**tags,view=v,**stats))
        for a,b in (("bm1","uniform"),("latest","uniform"),("scope","uniform"),("longest","uniform"),
                    ("bm1","distinct"),("bm1","nearest")):
            x,y=d(a),d(b)
            z=[i-j for i,j in zip(x,y,strict=True)]
            t["pairs"].append(dict(**tags,first=a,second=b,first_tv=number(fmean(x)),second_tv=number(fmean(y)),
                change=number(fmean(z)),closer=sum(v< -EPS for v in z),tied=sum(abs(v)<=EPS for v in z),
                farther=sum(v>EPS for v in z),**groups(states,z,mode=="balanced")))


def guard(t):
    assert set(t)=={"work","replay","limits","views","pairs"}
    panels=len(source.COUNTS)*len(source.READERS)
    for k,n in (("work",4),("replay",panels*4),("limits",panels*4),("views",panels*4*len(VIEWS)),("pairs",panels*4*6)):
        assert len(t[k])==n
    for z in t["work"]:
        assert int(z["observations"])==187 and int(z["positions"])==1247
        assert int(z["presentations"])==24378 and int(z["requests"])==19601 and int(z["old_inputs"])==8789
    for k in ("replay","limits","views","pairs"):
        for r in t[k]:
            n=int(r["n"])
            assert n>=2 and int(r["groups"])>=2 and source.base.COUNTS[r["project"]][0]-n!=1
            if k=="limits":
                assert int(r["repeated"]) not in (1,n-1)
            if k=="pairs":
                assert sum(int(r[v]) for v in ("closer","tied","farther"))==n
                assert abs(float(r["change"])-float(r["first_tv"])+float(r["second_tv"]))<2e-10
                assert bool(r["lower"])==bool(r["upper"])==(int(r["groups"])>=10 and r["interface"]=="balanced")
    for r in t["limits"]:
        panel=[q for q in t["views"] if all(q[k]==r[k] for k in ("project","reader","interface"))]
        assert len(panel)==7
        for v in panel:
            assert float(r["best"])<=float(v["distance"])<=float(r["worst"])
            assert abs(float(v["alarms"])-float(r["full_alarms"])-float(v["added"])+float(v["lost"]))<3e-10
            if v["view"]=="uniform":
                assert float(v["rank"])==.5 and float(r["mixture"])<=float(v["distance"])
            if v["interface"]=="balanced":
                other,=[q for q in t["views"] if q["project"]==r["project"] and q["reader"]==r["reader"]
                        and q["interface"]=="separate" and q["view"]==v["view"]]
                assert float(v["distance"])<=float(other["distance"])+1e-10


def write(t):
    for k,rows in t.items():
        with Path("results","positions_"+k+".csv").open("w",encoding="utf8",newline="") as output:
            w=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def main():
    if not __debug__:
        raise SystemExit("Require enabled assertions.")
    t=defaultdict(list)
    for m in source.READERS:
        frames,work=collect(m)
        t["work"].append(work)
        for f,states in frames.items():
            analyze(m,f,states,t)
    guard(t)
    import position_release
    write(position_release.checked_copy(t))
    print("Checked all original positions, overlapping views, ranks and paired changes.")


if __name__=="__main__":
    main()
