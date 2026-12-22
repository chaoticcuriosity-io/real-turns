"""45. Evaluate repeat-stable evidence changes and the paired interaction.

Before export suppress conditional outcomes of one-case comparisons. Numerical
bounds use logical compatibility only. They never fill in a missing response.
"""
from collections import Counter,defaultdict
import csv
from itertools import product
from pathlib import Path
import random

from freeze import verify
import larger
from release_cells import hide,omit
import word_evidence as exp
from word_service import MODES, load_checked


def fmt(x):
    if x is not None:
        return format(x,".9f")


def flag(a):
    return a if a=="?" else int(a=="B")


def definite(a):
    return a in ("A","B")


def bounds(pair):
    """Views are two repeats each. A conflict within either pair rules out stability."""
    left,right=pair[:2],pair[2:]
    assert len(left)==len(right)==2
    l,r=(set(view)-{"?"} for view in (left,right))
    possible=len(l)<=1 and len(r)<=1 and not (l and l==r)
    low=int(possible and "?" not in pair)
    if "?" not in pair:
        assert low==int(pair[0]==pair[1]!=pair[2]==pair[3])
    return low,int(possible)


def limited(n,value):
    return n==1 or value==1 or n-value==1


def answers(tags,obs,cache):
    a,b=zip(*[tuple(cache[r["keys"][tags["request"],tags["mode"],tags["view"],t]]
               for t in (0,1)) for r in obs])
    row=dict(**tags,n=len(a))
    for j,seq in enumerate((a,b)):
        c=Counter(r["answer"] for r in seq)
        row.update({f"{key}{j}":c[key] for key in "ABCD"})
        row.update({f"invalid{j}":c["?"],f"json{j}":sum(r["syntax"]=="json" for r in seq),
                    f"plain{j}":sum(r["syntax"]=="plain" for r in seq),
                    f"unparsed{j}":sum(r["syntax"]=="invalid" for r in seq)})
    pairs=[(x["answer"],y["answer"]) for x,y in zip(a,b,strict=True) if "?" not in (x["answer"],y["answer"])]
    row.update(valid_pairs=len(pairs),changed=sum(x!=y for x,y in pairs),
               alarm_change=sum(flag(x)!=flag(y) for x,y in pairs),withheld=0)
    if limited(len(a),len(pairs)):
        hide(row,"A0 B0 C0 D0 A1 B1 C1 D1 changed alarm_change")
    elif limited(len(pairs),row["changed"]):
        hide(row,"A1 B1 C1 D1 alarm_change")
    return row


def block_stats(items,bootstrap):
    by=defaultdict(list)
    for g,v in items:
        by[g].append(v)
    groups=[(len(values),sum(values)) for g,values in sorted(by.items())]
    n=len(items)
    total=sum(v for _,v in items)
    g=len(groups)
    value=total/n if n else None
    equal=sum(s/m for m,s in groups)/g if g else None
    lower=upper=small=large=None
    if g>=10 and bootstrap:
        rng=random.Random(2106)
        dist=[]
        for _ in range(20000):
            selected=rng.choices(groups,k=g)
            dist.append(sum(s for m,s in selected)/sum(m for m,s in selected))
        dist.sort()
        lower,upper=dist[249],dist[19749]
    if g>=3 and min(n-m for m,s in groups)>1:
        # Permit deletion limits only where no single case can be
        # identified by the remaining denominator and the range.
        drop=[(total-s)/(n-m) for m,s in groups]
        small,large=min(drop),max(drop)
    return dict(groups=g,delta=fmt(value),equal_group=fmt(equal),
                minimum=fmt(small),maximum=fmt(large),lower=fmt(lower),upper=fmt(upper))


def evidence(tags,quads):
    n=len(quads)
    valid=[q for q in quads if "?" not in q]
    single=[(q[0],q[2]) for q in quads if "?" not in (q[0],q[2])]
    stable=[(a,c) for a,b,c,d in valid if a==b and c==d]
    events=[(x,y) for x,y in stable if x!=y]
    confirmed=len(events)
    low=sum(bounds(q)[0] for q in quads)
    high=sum(bounds(q)[1] for q in quads)
    assert low==confirmed and low<=high<=low+n-len(valid)
    row=dict(**tags,n=n,valid=len(valid),missing=n-len(valid),first_valid=len(single),
        first_change=sum(a!=b for a,b in single),first_flags=sum(flag(a)!=flag(b) for a,b in single),
        unstable=len(valid)-len(stable),confirmed=confirmed,possible=high,
        alarm_stable=sum(bounds(tuple(map(flag,q)))[0] for q in valid),
        definite=sum(definite(a) and definite(b) for a,b in events),
        outside_unclear=sum(not definite(a) and not definite(b) for a,b in events),
        other=sum(definite(a)!=definite(b) for a,b in events),
        gained=sum(b=="B" for a,b in events),lost=sum(a=="B" for a,b in events),
        withheld=0)
    assert row["definite"]+row["outside_unclear"]+row["other"]==confirmed
    assert row["gained"]+row["lost"]<=row["alarm_stable"]
    if limited(n,len(valid)) or limited(n,len(single)):
        omit(row,"first_change")
    else:
        if limited(len(single),row["first_change"]):
            hide(row,"first_flags")
        if limited(len(valid),confirmed) or limited(len(stable),confirmed):
            hide(row,"first_flags")
            omit(row,"alarm_stable")
    return row


def contrast(tags,obs,quads,mode):
    use=[mode] if mode!="interaction" else ["enum","free"]
    complete=[]
    base=new=0
    lo=hi=0
    for j,r in enumerate(obs):
        low=up=0
        ok=True
        for step,k in enumerate(use):
            x=quads["original",k][j]
            y=quads["explicit",k][j]
            if "?" in x or "?" in y:
                ok=False
            a,b=bounds(x)
            c,d=bounds(y)
            if step==0:
                low+=c-b
                up+=d-a
            else:
                low+=a-d
                up+=b-c
        assert low<=up
        lo+=low
        hi+=up
        if ok:
            assert low==up
            if len(use)==1:
                base+=a
                new+=c
            complete.append((r["group"],low))
    n=len(obs)
    count=len(complete)
    interaction=mode=="interaction"
    stats=block_stats(complete,tags["view"]=="bm1" and mode=="enum")
    r=dict(**tags,mode=mode,n=n,complete=count,invalid=n-count,
           least=lo,most=hi,original=None if interaction else base,
           explicit=None if interaction else new,
           improved=sum(v>0 for _,v in complete),lowered=sum(v<0 for _,v in complete),
           same=sum(v==0 for _,v in complete),**stats,withheld=0)
    if not interaction:
        assert new-base==r["improved"]-r["lowered"]
    if limited(n,count):
        omit(r,"least")
    elif not interaction and (limited(count,base) or limited(count,new)):
        hide(r,"improved lowered same")
    return r


def earlier(tags,obs,cache,reference,w,m,v,t):
    pairs=[(r["links"][reference,w,m,v,t],cache[r["keys"][w,m,v,t]]["answer"]) for r in obs]
    valid=[(a,b) for a,b in pairs if "?" not in (a,b)]
    n=len(obs)
    row=dict(**tags,reference=reference,request=w,mode=m,view=v,copy=t,n=n,valid=len(valid),
             changed=sum(a!=b for a,b in valid),alarm_changed=sum(flag(a)!=flag(b) for a,b in valid),withheld=0)
    if limited(n,len(valid)):
        omit(row,"changed")
    elif limited(len(valid),row["changed"]) or any(limited(len(valid),sum(t[j]=="B" for t in valid)) for j in (0,1)):
        hide(row,"alarm_changed")
    return row



def frame(out,frame,model,obs,cells,cache):
    tags=dict(frame=frame,reader=model)
    n=len(obs)
    assert all(len(r["keys"])==32 for r in obs)
    unique=len({key for r in obs for key in r["keys"].values()})
    raw=[cache[j.key] for j in cells]
    assert len(raw)==unique
    assert all(type(z["tokens"])==int and z["tokens"]>0 and type(z["generated"])==int for z in raw)
    out["work"].append(dict(**tags,n=n,groups=len({r["group"] for r in obs}),
        sessions=len({r["session"] for r in obs}),logical=n*32,evaluated=unique,
        reused=n*32-unique,tokens=sum(z["tokens"] for z in raw),
        generated=sum(z["generated"] for z in raw),unfinished=sum(not r["done"] for r in raw),
        invalid=sum(r["answer"]=="?" for r in raw),over_limit=sum(r["tokens"]>=4084 for r in raw),
        elapsed_service_sec=fmt(sum(r["ns"] for r in raw)/1e9) if all(r["ns"] for r in raw) else None,
        withheld=0))
    if model=="q32":
        def same(x,y):
            return sum(r["positions"][x]==r["positions"][y] for r in obs)
        out["selection"].append(dict(frame=frame,n=n,bm_latest=same("bm1","latest"),
            scope_latest=same("scope","latest"),bm_scope=same("bm1","scope"),
            all_agree=sum(r["latest"]["bm1"] and r["latest"]["scope"] for r in obs),
            tied=sum(r["tied"] for r in obs),zero=sum(r["zero"] for r in obs),withheld=0))
    for w,m,v in product(exp.REQUESTS,MODES,exp.VIEWS):
        out["answers"].append(answers(dict(**tags,request=w,mode=m,view=v),obs,cache))
    for v in exp.VIEWS[1:]:
        quads={}
        for w,m in product(exp.REQUESTS,MODES):
            q=[tuple(cache[r["keys"][w,m,u,t]]["answer"] for u in ("full",v) for t in (0,1))
               for r in obs]
            quads[w,m]=q
            out["sensitivity"].append(evidence(dict(**tags,view=v,request=w,mode=m),q))
        for m in (*MODES,"interaction"):
            out["effect"].append(contrast(dict(**tags,view=v),obs,quads,m))
    if frame!="pilot":
        for key in sorted(obs[0]["links"]):
            out["repeat"].append(earlier(tags,obs,cache,*key))


DETAIL="first_flags alarm_stable definite outside_unclear other gained lost"


def rare_margin(r):
    n=int(r["n"])
    return any(r[k+t] not in (None,"") and limited(n,int(r[k+t])) for k in "ABCD" for t in "01")


def release(tables,check=False):
    """Protect margins across paired fields. Never release a sum and a lone withheld addend."""
    def block(r,fields):
        if check:
            assert int(r["withheld"])==1 and all(r[k] in (None,"") for k in fields.split())
        else:
            hide(r,fields)
    def key(r):
        return tuple(r[k] for k in ("reader","frame","request","mode"))
    index={(*key(r),r["view"]):r for r in tables["answers"]}
    assert len(index)==96
    if not check:
        # Diagnostic only. The primary hypothesis always uses the two separate projects.
        for reader,request in product(larger.MODELS,exp.REQUESTS):
            pair=[r for r in tables["sensitivity"] if r["reader"]==reader and r["frame"]!="pilot"
                  and r["request"]==request and r["mode"]=="enum" and r["view"]=="bm1"]
            assert {r["frame"] for r in pair}=={"mono","excel"} and len(pair)==2
            # Release only a joint set of broad margins. No direction within an alarm subset.
            fields="n valid confirmed alarm_stable definite outside_unclear other".split()
            assert all(r[k] is not None for k in fields for r in pair)
            combined={k:sum(r[k] for r in pair) for k in fields}
            assert combined["valid"]==combined["n"]==164
            tables["pooled"].append(dict(frame="transfer",reader=reader,request=request,view="bm1",
                mode="enum",**combined,withheld=0))
    for r in tables["pooled"]:
        n=int(r["n"])
        assert n==int(r["valid"])==164 and r["frame"]=="transfer"
        assert int(r["confirmed"])==sum(int(t["confirmed"]) for t in tables["sensitivity"]
            if t["reader"]==r["reader"] and t["request"]==r["request"] and t["view"]=="bm1"
            and t["frame"]!="pilot" and t["mode"]=="enum")
        if limited(n,int(r["confirmed"])):
            block(r,"alarm_stable definite outside_unclear other")
        else:
            assert sum(int(r[k]) for k in ("definite","outside_unclear","other"))==int(r["confirmed"])
    for r in tables["answers"]:
        if rare_margin(r):
            block(r,"alarm_change")
    for r in tables["repeat"]:
        if rare_margin(index[(*key(r),r["view"])]):
            block(r,"alarm_changed")
    for r in tables["sensitivity"]:
        both=[index[(*key(r),v)] for v in ("full",r["view"])]
        n=int(r["n"])
        if ((r["frame"]!="pilot" and r["view"]=="bm1" and r["mode"]=="enum")
                or any(rare_margin(a) or int(a["withheld"]) for a in both)
                or r["unstable"] in ("",None) or limited(n,int(r["unstable"]))
                or r["first_change"] in ("",None) or limited(n,int(r["first_change"]))):
            block(r,DETAIL)
        elif r["alarm_stable"] not in ("",None) and limited(n,int(r["alarm_stable"])):
            block(r,"definite outside_unclear other gained lost")
        elif r["gained"] not in ("",None) and limited(n,int(r["gained"])+int(r["lost"])):
            block(r,"gained lost")
        if check and r["gained"] not in ("",None):
            assert r["lost"] not in ("",None) and r["alarm_stable"] not in ("",None)
            assert int(r["gained"])+int(r["lost"])<=int(r["alarm_stable"])


SIZE={"pooled":4,"work":6,"selection":3,"answers":96,"sensitivity":72,"effect":54,"repeat":40}


def guard(data):
    assert {k:len(rows) for k,rows in data.items()}==SIZE
    release(data,check=True)
    assert sum(int(r["evaluated"]) for r in data["work"])==11104
    assert sum(int(r["logical"]) for r in data["work"])==15744
    for name,rows in data.items():
        for r in rows:
            n=int(r["n"])
            assert n==(164 if name=="pooled" else exp.PANELS[r["frame"]][2]) and n>1
            assert str(r["withheld"]) in ("0","1")
            def blank(keys):
                assert int(r["withheld"])==1 and all(r[k] in (None,"") for k in keys.split())
            if name=="answers":
                if limited(n,int(r["valid_pairs"])):
                    blank("A0 B0 C0 D0 A1 B1 C1 D1 changed alarm_change")
                elif limited(int(r["valid_pairs"]),int(r["changed"])):
                    blank("A1 B1 C1 D1 alarm_change")
            if name=="effect" and limited(n,int(r["complete"])):
                blank("least most original explicit improved lowered same delta minimum maximum lower upper")
            if name=="effect" and r["mode"]!="interaction" and not limited(n,int(r["complete"])):
                if any(limited(int(r["complete"]),int(r[k])) for k in ("original","explicit")):
                    blank("improved lowered same")
            if name=="repeat":
                if limited(n,int(r["valid"])):
                    blank("changed alarm_changed")
                elif limited(int(r["valid"]),int(r["changed"])):
                    blank("alarm_changed")
            if name=="sensitivity":
                if limited(n,int(r["valid"])) or limited(n,int(r["first_valid"])):
                    blank("first_change first_flags unstable confirmed possible alarm_stable definite outside_unclear other gained lost")
                else:
                    if limited(int(r["valid"]),int(r["confirmed"])) or limited(
                            int(r["valid"])-int(r["unstable"]),int(r["confirmed"])):
                        blank("first_flags alarm_stable definite outside_unclear other gained lost")
                    if limited(int(r["first_valid"]),int(r["first_change"])):
                        blank("first_flags")


def main():
    if not __debug__:
        raise SystemExit("Require enabled checks.")
    verify()
    out=defaultdict(list)
    for m in larger.MODELS:
        rows,jobs=exp.design(m)
        cache=load_checked(exp.path(m),jobs,complete=True)
        for f in exp.PANELS:
            obs=[r for r in rows if r["frame"]==f]
            cells=[j for j in jobs if j.cell[0]==f]
            frame(out,f,m,obs,cells,cache)
    release(out)
    guard(out)
    for k,rows in out.items():
        with Path("results",f"wording_{k}.csv").open("w",encoding="utf8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print("Repeatable change checks passed on the full evidence panel.")


if __name__=="__main__":
    main()
