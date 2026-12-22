"""Study 61. Publish pre-specified aggregate outcomes only."""
from collections import defaultdict
import random

from freeze import verify
from lexical_change import FRAMES,STAGES,selected
from list_counts import write,score,groups


STEMS=("flow","frames","replacement","selection","contrast")
PRIMARY=("disappeared recurred unknown worst best majority lower upper previous_user "
         "previous_disagreement missing unreadable disagreement").split()
SWAP="replace groups observed added absent new_disagreement both incomplete unknown".split()
SEL=("observed groups current_top current_three current_unique current_tied current_zero "
     "prior_top prior_three prior_unique prior_tied prior_zero gained lost").split()
COMPARE="gone_top recurring_top difference lower upper".split()


def sufficient(rows):
    return len(rows)>=10 and groups(rows)>=5


def split_ok(*parts):
    return all(not part or sufficient(part) for part in parts)


def status(r):
    return None if r["old"] is None else int(not r["old"])


def boot(rows,contrast):
    # One draw selects entire file groups, including both outcomes when present.
    cells=defaultdict(lambda:[0,0,0,0])
    for r in rows:
        if status(r) is None:
            continue
        i=0 if status(r) else 2
        c=cells[r["cluster"]]
        c[i]+=1
        c[i+1]+=int(r["current"][0])
    if len(cells)<10:
        return None,None
    vectors=[cells[k] for k in sorted(cells)]
    values=[]
    rng=random.Random(2106)
    for _ in range(5000):
        a,x,b,y=map(sum,zip(*rng.choices(vectors,k=len(vectors))))
        if contrast and min(a,b)==0:
            return None,None
        values.append(x/a-y/b if contrast else a/(a+b))
    values.sort()
    return score(values[124]),score(values[4874])


def frame_tables(frame,rows):
    n=len(rows)
    def record(keys,details=None):
        values={k:None for k in keys}
        if details is not None:
            assert set(details)==set(values)
            values.update(details)
        return dict(frame=frame,n=n,**values,withheld=int(details is None))
    gone=[r for r in rows if r["old"] is False]
    still=[r for r in rows if r["old"] is True]
    unknown=[r for r in rows if r["old"] is None]
    observed=[r for r in rows if r["state"]=="observed"]
    missing=sum(r["state"]=="missing" for r in rows)
    unreadable=n-len(observed)-missing
    disagreement=len(unknown)-missing-unreadable
    assert disagreement==sum(r["old"] is None for r in observed)
    basic=record(PRIMARY)
    basic["groups"]=groups(rows)
    if sufficient(rows):
        lo,hi=boot(rows,False) if min(len(gone),len(still))>=10 else (None,None)
        # No breakdown by reason if there is a single unresolved reply.
        reasons=(missing,unreadable,disagreement) if len(unknown)!=1 else (None,)*3
        basic=record(PRIMARY,dict(disappeared=len(gone),recurred=len(still),unknown=len(unknown),
                    worst=score(len(gone)/n),best=score((len(gone)+len(unknown))/n),
                    majority=int(len(gone)>n/2),lower=lo,upper=hi,
                    previous_user=sum(r["previous_user"] is True for r in rows),
                    previous_disagreement=sum(r["previous_user"] is None for r in rows),
                    missing=reasons[0],unreadable=reasons[1],disagreement=reasons[2]))
        basic["groups"]=groups(rows)

    replacements=record(SWAP)
    subset=[r for r in rows if r["replace"]]
    removal=[r for r in rows if not r["replace"]]
    observed_new=[r for r in subset if r["state"]=="observed"]
    # Report outcomes per eligible request, including non-observation.
    # Suppress splits when a single reply could be recovered by subtraction.
    safe=sufficient(rows) and 1 not in (len(gone),len(still),len(unknown),len(observed),n-len(observed))
    if safe and sufficient(subset) and split_ok(removal):
        both=sum(r["old"] is False and r["new"] is True for r in subset)
        incomplete=sum(r["old"] is True or r["new"] is False for r in subset)
        replacements=record(SWAP,dict(replace=len(subset),groups=groups(subset),observed=len(observed_new),
                    added=sum(r["new"] is True for r in subset),absent=sum(r["new"] is False for r in subset),
                    new_disagreement=sum(r["new"] is None for r in observed_new),
                    both=both,incomplete=incomplete,unknown=len(subset)-both-incomplete))

    sel=record(SEL)
    contrast=record(COMPARE)
    if safe and sufficient(observed):
        def hits(batch,query="current"):
            return sum(r[query][0] for r in batch)
        measures=dict(observed=len(observed),groups=groups(observed))
        for q in ("current","prior"):
            measures[q+"_top"]=hits(observed,q)
            measures[q+"_three"]=sum(r[q][1] for r in observed)
            measures[q+"_unique"]=sum(r[q][0] and not r[q][2] for r in observed)
            measures[q+"_tied"]=sum(r[q][2] for r in observed)
            measures[q+"_zero"]=sum(r[q][3] for r in observed)
        measures["gained"]=sum(r["current"][0] and not r["prior"][0] for r in observed)
        measures["lost"]=sum(r["prior"][0] and not r["current"][0] for r in observed)
        sel=record(SEL,measures)
        if sufficient(gone) and sufficient(still) and disagreement!=1:
            low,high=boot(rows,True)
            contrast=record(COMPARE,dict(gone_top=hits(gone),recurring_top=hits(still),
                            difference=score(hits(gone)/len(gone)-hits(still)/len(still)),lower=low,upper=high))
    return basic,replacements,sel,contrast


def calculate():
    rows,flow=selected()
    tabs={s:[] for s in STEMS}
    tabs["flow"].append(flow)
    for f in FRAMES:
        batch=frame_tables(f,[r for r in rows if r["frame"]==f])
        for key,t in zip(STEMS[1:],batch,strict=True):
            tabs[key].append(t)
    return tabs


def guard(tables):
    assert set(tables)==set(STEMS)
    flow,=tables["flow"]
    assert set(flow)==set(STAGES)
    assert int(flow["rows"])==558996 and int(flow["groups"])==560
    assert int(flow["rows"])>=int(flow["long_enough"])>=int(flow["matches"])
    assert int(flow["matches"])==sum(int(flow[k]) for k in STAGES[4:])
    assert int(flow["eligible"])==sum(int(r["n"]) for r in tables["frames"])
    for k in STEMS[1:]:
        assert tuple(r["frame"] for r in tables[k])==FRAMES
    for a,b,c,d in zip(*(tables[s] for s in STEMS[1:]),strict=True):
        n=int(a["n"])
        for r,fields in zip((a,b,c,d),(PRIMARY,SWAP,SEL,COMPARE),strict=True):
            assert int(r["n"])==n and int(r["withheld"]) in (0,1)
            assert set(r)==set(fields)|{"n","frame","withheld"}|({"groups"} if r is a else set())
            if int(r["withheld"]):
                assert all(r[k] in ("",None) for k in fields)
            else:
                assert n>=10 and int(a["groups"])>=5
                for k in fields:
                    if r[k] in ("",None):
                        assert k in ("lower","upper","missing","unreadable","disagreement")
                    elif k in ("worst","best","lower","upper","difference"):
                        assert -1<=float(r[k])<=1
                    else:
                        assert 0<=int(r[k])<=n
        if int(a["withheld"]):
            assert all(int(r["withheld"]) for r in (b,c,d))
            continue
        g,h,u=(int(a[k]) for k in ("disappeared","recurred","unknown"))
        assert n==g+h+u and int(a["majority"])==int(2*g>n)
        assert abs(float(a["worst"])-g/n)<1e-9 and abs(float(a["best"])-(g+u)/n)<1e-9
        if u!=1:
            assert u==sum(int(a[k]) for k in ("missing","unreadable","disagreement"))
        if 1 in (g,h,u) or (u!=1 and int(a["missing"])+int(a["unreadable"]) in (1,n-1)):
            assert all(int(r["withheld"]) for r in (b,c,d))
        if not int(b["withheld"]):
            m=int(b["replace"])
            assert m>=10 and int(b["groups"])>=5 and (m==n or n-m>=10)
            assert m==sum(int(b[k]) for k in ("both","incomplete","unknown"))
            assert int(b["observed"])==sum(int(b[k]) for k in ("added","absent","new_disagreement"))<=m
            assert int(b["both"])<=min(g,int(b["added"]))
        if not int(c["withheld"]):
            m=int(c["observed"])
            assert m>=10 and int(c["groups"])>=5 and m==g+h+int(a["disagreement"])
            for q in ("current","prior"):
                top,three,unique,tied,zero=(int(c[q+"_"+k]) for k in ("top","three","unique","tied","zero"))
                assert zero<=top<=three<=m and zero<=top-unique<=tied<=m-unique
            assert int(c["current_top"])-int(c["prior_top"])==int(c["gained"])-int(c["lost"])
        if not int(d["withheld"]):
            assert min(g,h)>=10 and not int(c["withheld"]) and int(a["disagreement"])!=1
            x,y=int(d["gone_top"]),int(d["recurring_top"])
            assert x<=g and y<=h and 0<=int(c["current_top"])-x-y<=int(a["disagreement"])
            assert abs(float(d["difference"])-(x/g-y/h))<1e-9


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify()
    tables=calculate()
    guard(tables)
    write("lexical_",tables)
    print("Verified lexical frame thresholds, paired queries and uncertainty.")
