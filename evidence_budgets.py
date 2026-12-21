"""Protocol 12. Budget accounting and exact set differences on recorded proposals."""
from collections import defaultdict
import csv
import hashlib
import itertools
from pathlib import Path
import sys

import govern as g
import govern_analysis as ga
from design import ci
from freeze import verify
from models import path
from monitor import bm25
from sources import P, load

CAPS = (None,64,128,256,512)
SIZES = dict(pi=65,mono=19,excel=103)
POLICIES = ("lexical","recency","newest")


def encoder():
    """Read only the already verified Qwen tokenizer files. No model or network calls."""
    from transformers import AutoTokenizer
    digests=load(P/"q1_verified.json")
    folder=path("q1")
    names=["tokenizer.json","tokenizer_config.json","config.json","merges.txt","vocab.json"]
    for name in names:
        raw=(folder/name).read_bytes()
        if len(digests[name])==64:
            actual=hashlib.sha256(raw).hexdigest()
        else:
            actual=hashlib.sha1(b"blob %d\0"%len(raw)+raw).hexdigest()
        if digests[name]!=actual:
            raise ValueError("Tokenizer file differs from the verified checkpoint.")
    return AutoTokenizer.from_pretrained(folder,local_files_only=True,trust_remote_code=False)


def select(order,lengths,cap):
    assert sorted(order)==list(range(len(lengths)))
    if cap is None:
        return frozenset(order[:2])
    left=cap
    picked=[]
    for i in order:
        if lengths[i]<=left:
            picked.append(i)
            left-=lengths[i]
    result=frozenset(picked)
    assert left>=0 and all(lengths[i]>left for i in range(len(lengths)) if i not in result)
    return result


def frame(records,token):
    out=defaultdict(list)
    for r in records:
        if r.kind!="tool" or not r.immediate or len(r.text)<3:
            continue
        lengths=[len(token.encode(s,add_special_tokens=False)) for s in r.text]
        assert all(lengths)
        latest=len(lengths)-1
        scores=bm25(r.text,r.query)
        order=sorted(range(latest+1),key=lambda i:(scores[i],i),reverse=True)
        orders=dict(lexical=order,recency=[latest]+[i for i in order if i!=latest],
                    newest=list(reversed(range(latest+1))))
        kept={cap:{k:select(o,lengths,cap) for k,o in orders.items()} for cap in CAPS}
        ref=ga.views(r)
        assert all(kept[None][k]==ref[v] for k,v in
                   zip(POLICIES,("bm2","latest_older","latest_two")))
        for cap in CAPS:
            b=kept[cap]["lexical"]
            a=kept[cap]["recency"]
            if latest in b:
                assert a==b
            if cap is not None:
                assert (latest in a)==(lengths[-1]<=cap)
                if lengths[-1]>cap:
                    assert a==b
                if sum(lengths)<=cap:
                    assert all(len(s)==len(lengths) for s in kept[cap].values())
        out[r.source].append(dict(record=r,cluster=r.cluster,session=r.session,
            lengths=lengths,latest=latest,options=kept))
    assert {k:len(s) for k,s in out.items()}==SIZES
    return out


def cost(d,turns):
    return sum(d["lengths"][i] for i in sorted(turns))


def fits(d,cap,turns):
    return len(turns)<=2 if cap is None else cost(d,turns)<=cap


def info(rows):
    return dict(n=len(rows),sessions=len({r["session"] for r in rows}),
                components=len({r["cluster"] for r in rows}))


def charges(rows,cap):
    for selector in POLICIES:
        pairs=[(r,r["options"][cap][selector]) for r in rows]
        yield dict(selector=selector,**info(rows),
            all_tokens=sum(sum(r["lengths"]) for r in rows),
            all_messages=sum(len(r["lengths"]) for r in rows),
            empty=sum(not s for r,s in pairs),
            latest=sum(r["latest"] in s for r,s in pairs),
            overlong_latest=sum(not fits(r,cap,{r["latest"]}) for r in rows),
            messages=sum(len(s) for r,s in pairs),
            tokens=sum(cost(r,s) for r,s in pairs),
            fits_full=sum(fits(r,cap,range(len(r["lengths"]))) for r in rows),
            selected_full=sum(len(r["lengths"])==len(s) for r,s in pairs),
            same_as_lexical=sum(s==r["options"][cap]["lexical"] for r,s in pairs))


def outcome(d,target,cap,selector):
    return int(d[target]<=d["options"][cap][selector])


def paired(rows,cap,target,stratum):
    usable=[r for r in rows if r[target] and (stratum=="all" or
             (stratum=="latest")== (r["latest"] in r["governing"]))]
    def effect(r):
        return outcome(r,target,cap,"recency")-outcome(r,target,cap,"lexical")
    diffs=list(map(effect,usable))
    hits={k:sum(outcome(r,target,cap,k) for r in usable) for k in POLICIES}
    possible=sum(fits(r,cap,r[target]) for r in usable)
    assert all(i<=possible for i in hits.values())
    for r in usable:
        if fits(r,cap,range(len(r["lengths"]))):
            assert all(outcome(r,target,cap,k) for k in POLICIES)
    primary=cap==128 and target=="governing" and stratum=="all"
    lo,hi=ci(usable,effect) if primary else (None,None)
    return dict(target=target,stratum=stratum,primary=int(primary),
        frame=len(rows),**info(usable),possible=possible,**hits,added=diffs.count(1),
        lost=diffs.count(-1),net=sum(diffs),
        difference=round(sum(diffs)/len(usable),7) if usable else None,lower95=lo,upper95=hi)


def fragile(gap,capacity):
    """How many accepted nominations would have to be wrong to remove the sign?"""
    if gap==0:
        return 0
    reductions=sorted(capacity,reverse=True)
    assert all(c in (0,1,2) for c in reductions) and sum(reductions)>=abs(gap)
    needed=next(j for j,s in enumerate(itertools.accumulate(reductions),1) if s>=abs(gap))
    twos=reductions.count(2)
    formula=(abs(gap)+1)//2 if 2*twos>=abs(gap) else abs(gap)-twos
    assert needed==formula
    return needed


def bounds(rows,cap):
    gap=0
    known=[]
    lower=upper=open_lo=open_hi=0
    for r in rows:
        a,b=(r["options"][cap][k] for k in ("recency","lexical"))
        lo=-int(bool(b-a))
        hi=int(bool(a-b))
        open_lo+=lo
        open_hi+=hi
        if r["governing"]:
            assert len(r["governing"])==1
            z=outcome(r,"governing",cap,"recency")-outcome(r,"governing",cap,"lexical")
            assert lo<=z<=hi
            known.append((z,lo,hi))
            gap+=z
        else:
            lower+=lo
            upper+=hi
    sizes=[z-lo if gap>=0 else hi-z for z,lo,hi in known]
    assert open_lo<=lower+gap<=gap<=upper+gap<=open_hi
    assert open_lo<=0<=open_hi
    return dict(frame=len(rows),fixed=len(known),unresolved=len(rows)-len(known),net=gap,
        unresolved_lexical_only=-lower,unresolved_recency_only=upper,
        lower_fixed=lower+gap,upper_fixed=upper+gap,lower_free=open_lo,upper_free=open_hi,
        one_unit=sizes.count(1),two_units=sizes.count(2),changes_to_tie_or_reverse=fragile(gap,sizes))


def annotate(panel,results):
    for rows in panel.values():
        ref=ga.decisions([r["record"] for r in rows],results,4)
        for r,t in zip(rows,ref,strict=True):
            assert r["session"]==t["session"] and r["cluster"]==t["cluster"]
            for k in ("governing","joint"):
                r[k]=t[k]


def analyze(costs_only=False):
    verify()
    records=g.observations()
    panel=frame(records,encoder())
    tables=defaultdict(list)
    if not costs_only:
        annotate(panel,{m:ga.read(records,m) for m in g.MODELS})
    for source in g.PARTS:
        rows=panel[source]
        for cap in CAPS:
            tags=dict(source=source,budget=cap if cap is not None else "two")
            for x in charges(rows,cap):
                tables["costs"].append(dict(**tags,**x))
            if costs_only:
                continue
            for target,group in itertools.product(("governing","joint"),("all","latest","older")):
                tables["paired"].append(dict(**tags,**paired(rows,cap,target,group)))
            tables["bounds"].append(dict(**tags,**bounds(rows,cap)))
    from release_cells import release
    if not costs_only:
        tables=release("evidence",tables)
    for name,rows in tables.items():
        with (Path("results")/f"evidence_{name}.csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Evidence selection summaries", {k:len(v) for k,v in tables.items()})


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--costs"]):
        raise SystemExit("No arguments for full results. Use --costs for budget accounting only.")
    analyze(bool(sys.argv[1:]))
