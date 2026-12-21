"""Protocol 27. Rank historical points with earlier structural signals only.

No raw files on disk, no case exports, no model and no action replay.
All returned tables are pooled counts. Snapshots contain no text or keys.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
import gzip
import io
from itertools import permutations
import json
import random
import sys

import feedback_slots as f
from evidence_slots import EvidenceSlots
from error_expiry import verify_data
from outside_panel import save_csv
from role_windows import project
from sources import P, get, load, save, valid
from tie_ranges import Cut, gains_losses, sharp, value
from trajector import inventory

DEST=P/"phase2"/"forecast.json"
POLICIES=("recent","pinned","error","boundary","full","any_error","other_error","constant")
COMPARISONS=[(p,"recent") for p in POLICIES[1:-1]]+[("boundary","error")]
BUDGETS=(1,5,10)
VIEW=("recent","pinned","error","boundary")
GROUPS=(5,4,3,2,1,0)


@dataclass(frozen=True)
class Point:
    session: int
    scores: tuple
    positive: int
    single: bool

    def score(self,policy):
        return self.scores[POLICIES.index(policy)]

    @property
    def new(self):
        return int(self.positive and self.score("full")==0)


def bucket(d):
    assert d>0
    return 5 if d==1 else 4 if d==2 else 3 if d<=4 else 2 if d<=8 else 1


def check_prefix(users,texts,flags,marks,possible,earlier):
    """Calculate the same scores backward using only strictly earlier positions."""
    last=earlier[-1] if earlier else -1
    pinned=users[-2:]
    if texts and users[-1]!=texts[-1]:
        pinned=[texts[-1],users[-1]]
    error=[texts[-1],flags[-1]] if texts and flags else pinned
    limit=possible[-1] if possible else -1
    active=flags and (flags[-1]>last or flags[-1]>limit)
    boundary=error if active else pinned
    def age(place):
        d=1+sum(p>place for p in reversed(earlier))
        return 5-bisect_left([1,2,4,8],d)
    def read(positions,kind):
        return next((age(p) for p in reversed(positions) if p in kind),0)
    return (read(users[-2:],marks),read(pinned,marks),read(error,marks),
            read(boundary,marks),read(users,marks),read(users,flags),
            read(flags,set(flags)-marks),0)


def forward(timeline,messages,s):
    """Return frozen scores before any join to the current message's result.

    Read only user messages on arrival. Any eligible error flag can determine
    selection, but the attribution test is used only by the reader.
    """
    slots=EvidenceSlots()
    users,texts,flags,possible,earlier=[],[],[],[],[]
    marks=set()
    clock={}
    latest=[None,None,None]
    pending={}
    for i,(role,kind) in enumerate(timeline):
        if role=="user":
            users.append(i)
            if kind=="text":
                texts.append(i)
            if kind!="result":
                possible.append(i)
            errors=[b for b in f.parts(messages[i]) if b.get("type")=="tool_result"
                    and b.get("is_error") is True]
            flagged=bool(errors)
            if flagged:
                flags.append(i)
                latest[1]=len(earlier)
                if any(f.classify(b)["attributed"] for b in errors):
                    marks.add(i)
                    clock[i]=len(earlier)
                    latest[0]=len(earlier)
                else:
                    latest[2]=len(earlier)
            slots.observe_user(i,pure_result=kind=="result",pure_text=kind=="text",flagged=flagged)
        elif kind:
            selected=f.policies(users,texts,flags)
            selected["boundary"]=slots.proposal(i)
            assert all(p<i for v in selected.values() for p in v)
            values=[]
            for name in VIEW:
                group=selected[name]
                s[name]+=int(any(p in flags for p in group))
                values.append(max((bucket(len(earlier)+1-clock[p]) for p in group if p in marks),default=0))
            values.extend(bucket(len(earlier)+1-j) if j is not None else 0 for j in latest)
            values.append(0)
            assert tuple(values)==check_prefix(users,texts,flags,marks,possible,earlier)
            assert max(values[:4])<=values[4]
            pending[i]=tuple(values)
            earlier.append(i)
    return pending,set(flags),marks


def responses(messages,s):
    """Only the evaluation step links calls and later recorded responses."""
    owners={}
    joined=set()
    annotations=defaultdict(list)
    for i,msg in enumerate(messages):
        for b in f.parts(msg):
            if b.get("type")=="tool_use":
                key=f.nonempty(b.get("id"))
                assert key and key not in owners
                owners[key]=i
            if b.get("type")=="tool_result":
                key=f.nonempty(b.get("tool_use_id"))
                assert key and key in owners and owners[key]<i and key not in joined
                joined.add(key)
                flag=b.get("is_error")
                status="flagged" if flag is True else "clear" if flag is False else "unknown"
                marked=bool(flag is True and f.classify(b)["attributed"])
                annotations[owners[key]].append((i,status,marked))
                s[status]+=1
                s["attributed"]+=marked
    assert set(owners)==joined
    return annotations


def session(row,number,s):
    frame,timeline=project(row)
    if frame!="alternating":
        s["excluded"]+=1
        return []
    messages=row["messages"]
    scores,flags,marked=forward(timeline,messages,s)
    outcomes=responses(messages,s)
    assert scores.keys()==outcomes.keys()
    # Verify the original complete-bijection marker scan independently.
    check=Counter()
    assert (flags,marked)==f.label(messages,check)
    s["marker_messages"]+=len(marked)
    s["sessions"]+=1
    points=[]
    for i,values in scores.items():
        group=outcomes[i]
        assert len(group)==timeline[i][1]
        calls=len(group)
        matches=sum(int(z[2]) for z in group)
        positive=int(matches>0)
        immediate=all(j==i+1 for j,_,_ in group)
        s["windows"]+=1
        s["calls"]+=calls
        s["parallel"]+=int(calls>1)
        s["nonadjacent"]+=int(not immediate)
        s["nonadjacent_calls"]+=sum(j!=i+1 for j,_,_ in group)
        s["multiple"]+=int(matches>1)
        s["known"]+=int(all(flag!="unknown" for _,flag,_ in group))
        s["error_points"]+=int(any(flag=="flagged" for _,flag,_ in group))
        points.append(Point(number,values,positive,calls==1 and immediate))
    return points


def read_source():
    media=inventory()
    s=Counter()
    points=[]
    number=0
    for j,meta in enumerate(media):
        archive=get(meta["url"])
        if not valid(archive,meta):
            raise ValueError("Unexpected public object.")
        with gzip.GzipFile(fileobj=io.BytesIO(archive)) as stream:
            for line in stream:
                if line.strip():
                    number+=1
                    points.extend(session(json.loads(line),number,s))
        del archive,line
        print("Files checked",j+1,len(media),flush=True)
    assert inventory()==media and number==2000
    expected=dict(sessions=1433,excluded=567,windows=45811,calls=54582,parallel=5376,
                  flagged=1700,clear=11421,unknown=41461,attributed=144,marker_messages=142,
                  recent=2621,pinned=1526,error=20567,boundary=7987)
    assert all(s[k]==v for k,v in expected.items())
    return points,dict(s)


def flow(frame,rows):
    affected=Counter(r.session for r in rows if r.positive)
    base=Counter(r.session for r in rows)
    return dict(frame=frame,points=len(rows),sessions=len(base),positive=sum(affected.values()),
                positive_sessions=len(affected),largest=max(affected.values(),default=0),
                new=sum(r.new for r in rows),immediate=sum(int(r.positive and r.score("full")==5) for r in rows),
                later=sum(int(r.positive and 0<r.score("full")<5) for r in rows),
                multiple_points=sum(v>1 for v in affected.values()))


def cutoff(data,policy,k):
    above=pos=new=0
    for g in GROUPS:
        total,tpos,tnew=data[policy][g]
        if above+total>=k:
            assert total>0
            slots=k-above
            return g,Cut(pos,total,tpos,slots),Cut(new,total,tnew,slots)
        above+=total
        pos+=tpos
        new+=tnew
    raise AssertionError("Missing cutoff.")


def marginal(rows,policy):
    counts=Counter(r.score(policy) for r in rows)
    positive=Counter(r.score(policy) for r in rows if r.positive)
    new=Counter(r.score(policy) for r in rows if r.new)
    return {g:(counts[g],positive[g],new[g]) for g in GROUPS}


def rank(frame,rows,info,pct,policy,data):
    k=len(rows)*pct//100
    g,a,first=cutoff(data,policy,k)
    lo,hi=a.bounds()
    pos=info["positive"]
    assert 0<=first.mean()<=a.mean()<=pos
    row=dict(frame=frame,percent=pct,policy=policy,total=len(rows),positive=pos,slots=k,cut=g,
             above=k-a.slots,tied=a.n,open_slots=a.slots,above_pos=a.fixed,tied_pos=a.marked,
             above_new=first.fixed,tied_new=first.marked,mean=value(a.mean()),new_mean=value(first.mean()),
             low=lo,high=hi,coverage=value(a.mean()/pos) if pos else None,
             signal=len(rows)-data[policy][0][0],signal_pos=pos-data[policy][0][1])
    return (g,a),row


def cross(rows,policy,baseline,ga,gb):
    above=tied_a=tied_b=both=pos=0
    for r in rows:
        x,y=r.score(policy),r.score(baseline)
        if x==ga and y==gb:
            both+=1
            pos+=r.positive
        elif r.positive:
            if x>ga and y>gb:
                above+=1
            elif x==ga and y>gb:
                tied_a+=1
            elif x>ga and y==gb:
                tied_b+=1
    return both,pos,above,tied_b,tied_a


def pair(frame,rows,pct,policy,baseline,cuts):
    ga,a=cuts[policy]
    gb,b=cuts[baseline]
    c,p,aa,at,ta=cross(rows,policy,baseline,ga,gb)
    lo,hi=sharp(a,b,c,p)
    primary=(frame,pct,policy,baseline)==("all",1,"error","recent")
    g,l=None,None
    if primary:
        g,l=gains_losses(a,b,c,p,aa,at,ta)
        assert g-l==a.mean()-b.mean()
        g,l=value(g),value(l)
    return dict(frame=frame,percent=pct,policy=policy,baseline=baseline,shared=c,shared_pos=p,
                both_above=aa if primary else None,above_tied=at if primary else None,
                tied_above=ta if primary else None,gains=g,losses=l,net=value(a.mean()-b.mean()),
                low=lo,high=hi,independent_low=a.bounds()[0]-b.bounds()[1],
                independent_high=a.bounds()[1]-b.bounds()[0])

def primary_bootstrap(rows,primary):
    # Each row group contributes one histogram pair. The numerator is a
    # difference of tied means. The denominator is recomputed in each draw.
    counts=defaultdict(lambda:[0]*24)
    for r in rows:
        a=counts[r.session]
        for offset,p in ((0,"error"),(12,"recent")):
            g=5-r.score(p)
            a[offset+g]+=1
            a[offset+g+6]+=r.positive
    def calc(hist):
        k=sum(hist[:6])//100
        def mean(offset):
            left=k
            n=0
            for j in range(offset,offset+6):
                if hist[j]>=left:
                    return n+F(left*hist[j+6],hist[j])
                n+=hist[j+6]
                left-=hist[j]
            raise AssertionError("Missing score.")
        return mean(0)-mean(12),k
    groups=list(counts.values())
    assert len(groups)==1433 and sum(sum(g[:6]) for g in groups)==len(rows)
    point,k=calc(list(map(sum,zip(*groups))))
    assert k==458 and value(point)==primary["net"]
    rng=random.Random(2106)
    sample=[]
    for _ in range(5000):
        diff,size=calc(list(map(sum,zip(*rng.choices(groups,k=len(groups))))))
        sample.append(100*diff/size)
    sample.sort()
    low,high=sample[124],sample[4874]
    return dict(sessions=len(groups),positive_sessions=len({r.session for r in rows if r.positive}),
                seed=2106,draws=len(sample),percent=1,slots=k,per100=value(100*point/k),
                low95=value(low),high95=value(high),criterion="pass" if point>0 and low>0 else "fail",
                robust=int(primary["low"]>0))


def exhaust(sub,p,q,k):
    """Verify the sharp interval, gains and losses by enumerating actual rank ties."""
    data={name:marginal(sub,name) for name in (p,q)}
    ga,a,_=cutoff(data,p,k)
    gb,b,_=cutoff(data,q,k)
    c,t,aa,at,ta=cross(sub,p,q,ga,gb)
    g,l=gains_losses(a,b,c,t,aa,at,ta)
    pos={i for i,r in enumerate(sub) if r.positive}
    scores=[[r.score(name) for r in sub] for name in (p,q)]
    draws=won=lost=0
    extremes=set()
    for order in permutations(range(len(sub))):
        left,right=[set(sorted(order,key=values.__getitem__,reverse=True)[:k])&pos for values in scores]
        won+=len(left-right)
        lost+=len(right-left)
        draws+=1
        extremes.add(len(left)-len(right))
    assert (F(won,draws),F(lost,draws))==(g,l)
    actual=(min(extremes),max(extremes))
    assert actual==sharp(a,b,c,t)
    return draws,int(bool(c)),int(bool(t)),int(actual[0]<actual[1])


def tests(points):
    # Deterministic six-point slices from this release only, for testing the
    # finite arithmetic. Do not interpret these as further outcome studies.
    tests=orders=shared=positive=variable=0
    for p,q in COMPARISONS:
        # Include the first seven marked positions and the first seven
        # disagreements, with their neighbors in the ordered input.
        for locations in ([i for i,r in enumerate(points) if r.positive],
                          [i for i,r in enumerate(points) if r.score(p)!=r.score(q)]):
            for i in locations[:7]:
                start=min(len(points)-6,max(i-2,0))
                for k in (1,3,5):
                    draws,common,marked,varies=exhaust(points[start:start+6],p,q,k)
                    tests+=1
                    orders+=draws
                    shared+=common
                    positive+=marked
                    variable+=varies
    assert tests and orders==720*tests
    return dict(prefixes=len(points),subsets_at_cut=tests,permutations=orders,
                with_shared=shared,with_shared_positive=positive,variable=variable)


def scan():
    points,counts=read_source()
    tables=dict(intake=[counts],flow=[],rank=[],pairs=[],bootstrap=[],checks=[tests(points)])
    for frame,rows in (("all",points),("single",[r for r in points if r.single])):
        info=flow(frame,rows)
        tables["flow"].append(info)
        assert info["positive"]==info["new"]+info["immediate"]+info["later"]
        data={p:marginal(rows,p) for p in POLICIES}
        for pct in BUDGETS:
            cuts={}
            for p in POLICIES:
                cuts[p],r=rank(frame,rows,info,pct,p,data)
                tables["rank"].append(r)
            for p,q in COMPARISONS:
                contrast=pair(frame,rows,pct,p,q,cuts)
                tables["pairs"].append(contrast)
                if (frame,pct,p,q)==("all",1,"error","recent"):
                    tables["bootstrap"].append(primary_bootstrap(rows,contrast))
    return tables


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source or no arguments with checks enabled.")
    tables=scan() if args else load(DEST)
    if args==["--compute"]:
        DEST.parent.mkdir(exist_ok=True,parents=True)
        if DEST.exists():
            assert load(DEST)==tables
        save(DEST,tables)
    for key,rows in tables.items():
        if args==["--verify-source"]:
            verify_data("forecast_"+key,rows)
        else:
            save_csv("forecast_"+key,rows)
    print("Forward comparisons verified",sum(map(len,tables.values())))
