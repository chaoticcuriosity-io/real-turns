"""Protocol 28. Hold out groups of similar openings to assess first signals.

Uses the Python standard library. Work on the public files in memory only.
Each example retains binary features, a pooling key and a measured endpoint
for the duration of this run. Never export keys, per-row scores or messages.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
from hashlib import sha256
import io
import json
from math import exp, fsum, isfinite, log, log1p, sqrt
import random
import sys

from error_expiry import verify_data
from evidence_slots import EvidenceSlots
import forecast
import feedback_slots as f
from outside_panel import save_csv
from role_windows import project
from sources import P, get, load, save, valid
from tie_ranges import Cut, sharp, value
from trajector import inventory, FILE_ACTIONS, SHELL_ACTIONS

DEST=P/"phase2"/"first_signal.json"
ORDINAL=(1,2,4,8,16,32,64)
KINDS=("result","mixed","text","other")
VIEWS=("recent","pinned","error","boundary","full")
READERS=("constant","operation","clock",*VIEWS,"history","transfer")
BASELINES=("clock","operation","recent","transfer","full")
FAMILIES=({"read","ls"},{"grep","glob","find"},{"edit","multiedit","notebookedit"},
          {"write"},SHELL_ACTIONS)
assert set.union(*FAMILIES)==FILE_ACTIONS|SHELL_ACTIONS


def one_hot(position,n):
    assert 0<=position<n
    return tuple(int(j==position) for j in range(n))


def operations(msg):
    """The only input added to the role projection. Ignore arguments."""
    bits=[0]*7
    calls=0
    for b in f.parts(msg):
        if b.get("type")=="tool_use":
            calls+=1
            name=b.get("name")
            family=next((j for j,allow in enumerate(FAMILIES)
                         if isinstance(name,str) and name.lower() in allow),5)
            bits[family]=1
    assert calls
    bits[6]=int(calls>=2)
    return tuple(bits)


def group_key(steps):
    chars=json.dumps(steps[:12],separators=(",",":"),ensure_ascii=True).encode("ascii")
    return sha256(b"rt28|2106|"+chars).digest()


def fit_side(key):
    return int.from_bytes(key,"big")%5<3


@dataclass(frozen=True,slots=True)
class Example:
    group: bytes
    operation: tuple
    ordinal: tuple
    views: tuple
    observed: int

    def features(self,name):
        if name=="constant":
            return ()
        if name=="operation":
            return self.operation
        if name=="clock":
            return self.operation+self.ordinal
        view="error" if name=="history" else "recent" if name=="transfer" else name
        h=self.views[VIEWS.index(view)]
        return h if name=="history" else self.operation+self.ordinal+h


def history(places,kinds,flags,clock,number):
    """Use only retained user-role positions, recorded before this proposal."""
    assert places and list(places)==sorted(set(places))
    assert all(k in kinds and clock[k]<number for k in places)
    categories={kinds[k] for k in places}
    bits=(tuple(int(t in categories) for t in KINDS)+one_hot(KINDS.index(kinds[places[-1]]),4)+
          (int(len(places)>1),))
    for criterion in (lambda j:kinds[j]=="text",lambda j:j in flags):
        occurrence=next((j for j in reversed(places) if criterion(j)),None)
        level=5 if occurrence is None else 5-forecast.bucket(number-clock[occurrence])
        bits+=one_hot(level,6)
    assert len(bits)==21
    return bits


def check_view(places,ref,types,flags,prior):
    """Independent prefix calculation, without any absolute session clock."""
    t=[types[k] for k in places]
    def age(indices):
        if not indices:
            return (0,0,0,0,0,1)
        d=1+sum(q>indices[-1] for q in prior)
        return tuple(map(int,[d==1,d==2,d in (3,4),5<=d<=8,d>=9,False]))
    check=tuple(int(k in t) for k in KINDS)+tuple(int(k==t[-1]) for k in KINDS)+(int(len(t)>=2),)
    check+=age([j for j in places if types[j]=="text"])+age([j for j in places if j in flags])
    assert check==ref


def example_stream(row,number,s):
    frame,timeline=project(row)
    if frame!="alternating":
        return []
    messages=row["messages"]
    # The grouping signature never enters scoring. Compute it before any
    # endpoint-dependent censoring. The clock and features are prefix only.
    proposed={i:operations(messages[i]) for i,(r,v) in enumerate(timeline) if r=="assistant" and v}
    key=group_key([list(op)+[timeline[j-1][1]] for j,op in proposed.items()])
    exposed={}
    kinds,clock={},{}
    users,texts,flags,prior=[],[],[],[]
    end=False
    slots=EvidenceSlots()
    for j,(role,val) in enumerate(timeline):
        if role=="user":
            # Once an earlier result contains a marker, the risk set closes.
            errors=[b for b in f.parts(messages[j])
                    if b.get("type")=="tool_result" and b.get("is_error") is True]
            if any(f.classify(b)["attributed"] for b in errors):
                end=True
                break
            users.append(j)
            kinds[j]=val
            clock[j]=len(prior)
            if val=="text":
                texts.append(j)
            if errors:
                flags.append(j)
            slots.observe_user(j,pure_result=val=="result",pure_text=val=="text",flagged=bool(errors))
        elif val:
            selected=f.policies(users,texts,flags)
            selected["boundary"]=slots.proposal(j)
            selected["full"]=users
            views=[]
            for name in VIEWS:
                positions=selected[name]
                assert max(positions)<j
                v=history(positions,kinds,flags,clock,len(prior)+1)
                check_view(positions,v,kinds,flags,prior)
                views.append(v)
            tick=one_hot(bisect_left(ORDINAL,len(prior)+1),8)
            exposed[j]=(proposed[j],tick,tuple(views))
            prior.append(j)
    # This is the first join to the outcomes of the exposed messages.
    observed=forecast.session(row,number,s)
    assert len(observed)==len(proposed)
    assert len(exposed)==sum(r.score("full")==0 for r in observed)
    examples=[]
    for pos,r in zip(proposed,observed,strict=True):
        assert (pos in exposed)==(r.score("full")==0)
        if pos in exposed:
            examples.append(Example(key,*exposed[pos],r.positive))
    assert examples and sum(r.observed for r in examples)==int(end)==examples[-1].observed
    return examples


def source():
    objects=inventory()
    s=Counter()
    groups=Counter()
    data=[]
    number=0
    for n,obj in enumerate(objects):
        archive=get(obj["url"])
        if not valid(archive,obj):
            raise ValueError("Unexpected object.")
        with gzip.GzipFile(fileobj=io.BytesIO(archive)) as stream:
            for line in stream:
                if line.strip():
                    number+=1
                    points=example_stream(json.loads(line),number,s)
                    if points:
                        groups[points[0].group]+=1
                        data.extend(points)
        del archive,line
        print("Files checked",n+1,len(objects),flush=True)
    assert inventory()==objects and number==2000
    assert s["sessions"]==sum(groups.values())==1433
    assert s["windows"]==45811 and s["calls"]==54582 and s["attributed"]==144 and not s["nonadjacent"]
    assert len(data)==41061 and sum(r.observed for r in data)==85
    return data,groups


def solve(matrix,b):
    """Cholesky solve for the positive definite penalized Hessian."""
    m=len(b)
    lower=[[0.0]*m for _ in range(m)]
    for i in range(m):
        for j in range(i+1):
            v=matrix[i][j]-fsum(lower[i][k]*lower[j][k] for k in range(j))
            lower[i][j]=sqrt(v) if i==j else v/lower[j][j]
    result=[0.0]*m
    for i in range(m):
        result[i]=(b[i]-fsum(lower[i][j]*result[j] for j in range(i)))/lower[i][i]
    for i in reversed(range(m)):
        result[i]=(result[i]-fsum(lower[j][i]*result[j] for j in range(i+1,m)))/lower[i][i]
    assert all(abs(v-fsum(x*y for x,y in zip(row,result)))<1e-7 for row,v in zip(matrix,b))
    return result


def probability(x):
    if x<0:
        a=exp(x)
        return a/(1+a)
    return 1/(1+exp(-x))


def softplus(x):
    return max(0.0,x)+log1p(exp(-abs(x)))


def score(w,features):
    assert len(features)+1==len(w)
    return fsum([w[0]]+[w[j+1] for j,flag in enumerate(features) if flag])


def loss(w,cells):
    return fsum([0.5*fsum(v*v for v in w[1:])]+
                [n*softplus(z)-pos*z for used,n,pos in cells for z in [fsum(w[k] for k in used)]])


def derivatives(w,cells):
    n=len(w)
    g=[0.0]+w[1:]
    h=[[float(i==j and i>0) for i in range(n)] for j in range(n)]
    for used,total,pos in cells:
        p=probability(fsum(w[k] for k in used))
        u=total*p-pos
        v=total*p*(1-p)
        for j in used:
            g[j]+=u
            for k in used:
                h[j][k]+=v
    return g,h


def fit(train,name):
    x=[r.features(name) for r in train]
    used=Counter(x)
    marked=Counter(x[j] for j,r in enumerate(train) if r.observed)
    hits=sum(marked.values())
    assert 0<hits<len(train)
    assert all(len(u)==len(x[0]) and set(u)<={0,1} for u in used)
    cells=[((0,)+tuple(j+1 for j,z in enumerate(bits) if z),n,marked[bits])
           for bits,n in sorted(used.items())]
    w=[log(hits/(len(train)-hits))]+[0.0]*len(x[0])
    for step in range(100):
        grad,h=derivatives(w,cells)
        worst=max(map(abs,grad))
        if worst<1e-7:
            break
        direction=solve(h,grad)
        current=loss(w,cells)
        scale=1.0
        while scale>=2**-25:
            update=[v-scale*d for v,d in zip(w,direction)]
            if loss(update,cells)<=current+1e-12:
                w=update
                break
            scale*=.5
        else:
            raise ArithmeticError("Line search failed.")
    else:
        raise ArithmeticError("Fit limit.")
    assert worst<1e-6 and all(isfinite(z) for z in w)
    indiv=fsum(softplus(t)-r.observed*t for r,u in zip(train,x)
               for t in [fsum(a*b for a,b in zip(w,(1,)+u))])
    assert abs(loss(w,cells)-0.5*fsum(v*v for v in w[1:])-indiv)<1e-7
    return w,dict(reader=name,features=len(w)-1,train=len(train),cells=len(cells),
                  steps=step,gradient_billionths=round(worst*1e9,3),fit_loss=round(indiv/len(train),9))


def predict(w,test,name):
    x=[r.features(name) for r in test]
    assert all(len(u)+1==len(w) and set(u)<={0,1} for u in x)
    predictions={u:score(w,u) for u in set(x)}
    vals=[predictions[u] for u in x]
    assert all(isfinite(v) and abs(v-fsum(a*b for a,b in zip(w,(1,)+u)))<1e-12
               for u,v in zip(x,vals))
    raw=fsum(softplus(z)-z*r.observed for r,z in zip(test,vals))
    tally=Counter((u,r.observed) for u,r in zip(x,test))
    grouped=fsum(n*(softplus(predictions[u])-y*predictions[u]) for (u,y),n in tally.items())
    assert abs(raw-grouped)<1e-8
    logits=[round(z,8) for z in vals]
    return logits,dict(reader=name,points=len(vals),features=len(w)-1,levels=len(set(logits)),
                       log_loss=round(raw/len(test),9),expected=round(fsum(map(probability,vals)),6),
                       positive=sum(r.observed for r in test))

def split_summary(frame,group_sessions,rows):
    counts=Counter(r.group for r in rows)
    positives=Counter(r.group for r in rows if r.observed)
    return dict(frame=frame,groups=len(counts),sessions=sum(group_sessions[k] for k in counts),
                points=len(rows),positive=sum(positives.values()),affected_groups=len(positives),
                most_sessions=max(group_sessions[k] for k in counts),most_points=max(counts.values()),
                most_positive=max(positives.values(),default=0))


def group_scores(frame,reader,pct,y,scores):
    n=len(y)
    k=n*pct//100
    assert 0<k<n
    cut=sorted(scores,reverse=True)[k-1]
    top=sum(t>cut for t in scores)
    ties=sum(t==cut for t in scores)
    marked=sum(y)
    a=Cut(sum(v for t,v in zip(scores,y) if t>cut),ties,
          sum(v for t,v in zip(scores,y) if t==cut),k-top)
    assert 0<a.slots<=a.n
    lo,hi=a.bounds()
    row=dict(frame=frame,reader=reader,percent=pct,total=n,positive=marked,slots=k,
             above=top,tied=ties,open_slots=k-top,above_pos=a.fixed,tied_pos=a.marked,
             mean=value(a.mean()),missed=value(marked-a.mean()),per100=value(100*a.mean()/k),
             coverage=value(a.mean()/marked) if marked else None,low=lo,high=hi)
    return (cut,a),row


def compare(frame,pct,baseline,y,scores,cuts):
    k=len(y)*pct//100
    qa,a=cuts["error"]
    qb,b=cuts[baseline]
    shared=marked=0
    for v,s,t in zip(y,scores["error"],scores[baseline],strict=True):
        if s==qa and t==qb:
            shared+=1
            marked+=v
    lo,hi=sharp(a,b,shared,marked)
    return dict(frame=frame,percent=pct,baseline=baseline,slots=k,shared=shared,shared_pos=marked,
                difference=value(a.mean()-b.mean()),per100=value(100*(a.mean()-b.mean())/k),
                low=lo,high=hi)


def evaluate(tables,frame,test,predictions,percentages):
    outcomes=[r.observed for r in test]
    for pct in percentages:
        cuts={}
        for p in READERS:
            cuts[p],r=group_scores(frame,p,pct,outcomes,predictions[p])
            tables["rank"].append(r)
        for p in BASELINES:
            tables["pairs"].append(compare(frame,pct,p,outcomes,predictions,cuts))


def bootstrap(test,predictions,summary,ref):
    """Resample test opening groups. Never retrain or change a score."""
    pools=defaultdict(list)
    for i,r in enumerate(test):
        pools[r.group].append(i)
    units=[pools[g] for g in sorted(pools)]
    N=len(units)
    channels=[]
    for model in ("error","clock"):
        scores=predictions[model]
        ranks={v:j for j,v in enumerate(sorted(set(scores),reverse=True))}
        groups=[]
        for ids in units:
            buckets=Counter(ranks[scores[i]] for i in ids)
            positives=Counter(ranks[scores[i]] for i in ids if test[i].observed)
            groups.append([(k,n,positives[k]) for k,n in buckets.items()])
        channels.append((len(ranks),groups))

    def estimate(channel,mult,k):
        levels,groups=channel
        count=[0]*levels
        pos=[0]*levels
        for j,w in mult.items():
            for index,n,marked in groups[j]:
                count[index]+=w*n
                pos[index]+=w*marked
        fixed=0
        for total,positive in zip(count,pos):
            if total>=k:
                return Cut(fixed,total,positive,k).mean()
            fixed+=positive
            k-=total
        raise ArithmeticError("Empty bootstrap ranking.")

    def difference(weights):
        k=sum(len(units[j])*w for j,w in weights.items())*5//100
        assert k>0
        a,b=[estimate(c,weights,k) for c in channels]
        return 100*(a-b)/k
    point=difference({j:1 for j in range(N)})
    assert value(point)==ref["per100"]
    info=dict(groups=N,affected=summary["affected_groups"],seed=2106,per100=value(point),
              robust=int(ref["low"]>0))
    if summary["affected_groups"]<10:
        return dict(**info,draws=0,low95=None,high95=None,criterion="inconclusive")
    rng=random.Random(2106)
    draws=sorted(difference(Counter(rng.choices(range(N),k=N))) for _ in range(5000))
    lo,hi=draws[124],draws[4874]
    return dict(**info,draws=len(draws),low95=value(lo),high95=value(hi),
                criterion="pass" if lo>0 else "fail")


def scan():
    rows,sessions=source()
    sides={g:fit_side(g) for g in sessions}
    train=[r for r in rows if sides[r.group]]
    test=[r for r in rows if not sides[r.group]]
    assert not {r.group for r in train}&{r.group for r in test}
    shapes=[split_summary("fit",sessions,train),split_summary("test",sessions,test)]
    tables=dict(split=shapes,fit=[],scores=[],rank=[],pairs=[],bootstrap=[])
    weights={}
    for name in READERS:
        if name!="transfer":
            weights[name],details=fit(train,name)
            tables["fit"].append(details)
        else:
            weights[name]=weights["error"]
    assert weights["error"] is weights["transfer"]
    assert all(r.features("transfer")==r.features("recent") for r in test)
    print("Fitted readers",len(tables["fit"]),flush=True)
    scores={}
    for name in READERS:
        scores[name],checks=predict(weights[name],test,name)
        tables["scores"].append(checks)
    evaluate(tables,"test",test,scores,(1,5,10))
    ref,=[r for r in tables["pairs"] if r["percent"]==5 and r["baseline"]=="clock"]
    tables["bootstrap"].append(bootstrap(test,scores,shapes[1],ref))
    # Prespecified sensitivity retains the same fitted models and logits.
    count=Counter(r.group for r in test)
    affected=Counter(r.group for r in test if r.observed)
    drop=min(count,key=lambda g:(-affected[g],-count[g],g))
    kept=[i for i,r in enumerate(test) if r.group!=drop]
    smaller=[test[i] for i in kept]
    shapes.append(split_summary("leave_group",sessions,smaller))
    assert shapes[1]["positive"]-shapes[-1]["positive"]==shapes[1]["most_positive"]
    evaluate(tables,"leave_group",smaller,{p:[v[i] for i in kept] for p,v in scores.items()},(5,))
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
            verify_data("first_"+key,rows)
        else:
            save_csv("first_"+key,rows)
    print("First signal rows checked",sum(map(len,tables.values())))
