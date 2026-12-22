"""47. No network calls. Count strict and permissive evidence outcomes on paired records."""
from collections import defaultdict
import csv
from itertools import product
from pathlib import Path

from freeze import verify
from sources import load
from release_cells import omit,hide
import larger
import correction_words as exp
from word_analysis import block_stats


def refs(r):
    return "A" if r["met"] else "B"


def assess(r,answer):
    latest,earlier,full=answer
    target=refs(r)
    ok=latest==target
    lexical=latest if r["kept"] else earlier
    possible=int(latest in (target,"?") and earlier in ("D","?"))
    pair=int(ok and earlier=="D")
    assert pair<=possible
    return dict(visible=int(ok),missing_D=int(earlier=="D"),unknown=int(earlier in "CD"),
                unsupported=int(earlier in "AB"),invalid=int("?" in (latest,earlier)),
                strict=pair,generous=int(ok and earlier in "CD"),possible=possible,
                full_lexical=int(full==target and lexical==(target if r["kept"] else "D")),
                full_gentle=int(full==target and (lexical==target if r["kept"] else lexical in "CD")),
                complete_triplet=int("?" not in answer))


def response(tags,obs,panel,subgroup):
    row=dict(**tags,subset=subgroup,n=len(obs))
    scores=[assess(r,z) for r,z in zip(obs,panel,strict=True)]
    names=("visible missing_D unknown unsupported invalid strict generous possible full_lexical "
           "full_gentle complete_triplet").split()
    row.update({k:sum(q[k] for q in scores) for k in names})
    row["withheld"]=0
    return row


def by_view(tags,obs,seq,view):
    n=len(obs)
    clear=[(r,z) for r,z in zip(obs,seq,strict=True)
           if view in ("full","latest") or view=="bm1" and r["kept"]]
    hidden=[z for r,z in zip(obs,seq,strict=True) if view=="earlier" or view=="bm1" and not r["kept"]]
    assert len(clear)+len(hidden)==n
    positives=[z for r,z in clear if not r["met"]]
    negatives=[z for r,z in clear if r["met"]]
    return dict(**tags,view=view,n=n,visible=len(clear),hidden=len(hidden),met_visible=len(negatives),
        miss_visible=len(positives),detected=positives.count("B"),false_alarm=negatives.count("B"),
        missed_as_met=positives.count("A"),met_correct=negatives.count("A"),
        withheld_visible=sum(z in "CD" for r,z in clear),invalid_visible=sum(z=="?" for r,z in clear),
        unsupported=sum(z in "AB" for z in hidden),absent_D=hidden.count("D"),
        unsure=hidden.count("C"),invalid_hidden=hidden.count("?"),withheld=0)


def effect(tags,obs,results,mode):
    gain=loss=delta_low=delta_high=0
    group=[]
    use=[mode] if mode!="interaction" else ["enum","free"]
    for r in obs:
        id_=r["id"]
        delta=0
        lo=hi=0
        for setting in use:
            a,b=[assess(r,results[w,setting][id_]) for w in exp.REQUESTS]
            if mode=="interaction" and setting=="free":
                a,b=b,a
            delta+=b["strict"]-a["strict"]
            lo+=b["strict"]-a["possible"]
            hi+=b["possible"]-a["strict"]
        assert lo<=delta<=hi
        delta_low+=lo
        delta_high+=hi
        group.append((r["cluster"],delta))
        gain+=delta>0
        loss+=delta<0
    stats=block_stats(group,mode=="enum" and tags["frame"]=="direction")
    return dict(**tags,mode=mode,n=len(obs),gains=gain,losses=loss,same=len(obs)-gain-loss,
                low_net=delta_low,high_net=delta_high,**stats,withheld=0)


def frame(f,available,obs,out,caches):
    n=len(obs)
    met=sum(r["met"] for r in obs)
    keep=sum(r["kept"] for r in obs)
    mkeep=sum(r["met"] and r["kept"] for r in obs)
    groups=len({r["cluster"] for r in obs})
    small=1 in (n,met,n-met)
    # Withhold the 2x2 outcome by retention breakdown on any one-observation
    # intersection. Entire BM25 rows stay unavailable in such a frame.
    narrow=1 in (keep,n-keep,mkeep,keep-mkeep,met-mkeep,n-met-keep+mkeep)
    base=dict(frame=f,eligible=available,n=n,groups=groups,met=met,missed=n-met,kept=keep,
              met_kept=mkeep,miss_kept=keep-mkeep,
              floor=int(min(met,n-met,groups)>=10),withheld=0)
    if n==1:
        omit(base,"met")
    elif small or narrow:
        hide(base,"met_kept miss_kept")
    out["frames"].append(base)
    if n==0:
        return
    for model,cache in caches.items():
        tags=dict(frame=f,reader=model)
        results={}
        for w,k in product(exp.REQUESTS,exp.MODES):
            spec=dict(**tags,request=w,mode=k)
            selected=[tuple(cache[exp.make_tag(model,r["id"],w,k,v)] for v in exp.VIEWS) for r in obs]
            attempts=[x for seq in selected for x in seq]
            codes=[tuple(z["answer"] for z in item) for item in selected]
            results[w,k]={r["id"]:a for r,a in zip(obs,codes,strict=True)}
            t=dict(**spec,n=n,calls=len(attempts),bare=sum(r["syntax"]=="plain" for r in attempts),
                   json=sum(r["syntax"]=="json" for r in attempts),unparsed=sum(r["syntax"]=="invalid" for r in attempts),
                   invalid=sum(r["answer"]=="?" for r in attempts),tokens=sum(r["tokens"] for r in attempts),
                   generated=sum(r["generated"] for r in attempts),withheld=0)
            if n==1:
                omit(t,"bare")
            out["work"].append(t)
            for label in (("all",) if n==1 else ("all","met","missed")):
                subset=[(r,a) for r,a in zip(obs,codes,strict=True) if label=="all" or r["met"]==(label=="met")]
                if not subset:
                    continue
                rows,answers=zip(*subset)
                z=response(spec,rows,answers,label)
                if n==1 or label!="all" and small:
                    omit(z,"visible")
                elif narrow or small:
                    hide(z,"full_lexical full_gentle")
                out["joint"].append(z)
            for v in (*exp.VIEWS,"bm1"):
                seq=[a[exp.VIEWS.index(v) if v!="bm1" else (0 if r["kept"] else 1)]
                     for r,a in zip(obs,codes,strict=True)]
                z=by_view(spec,obs,seq,v)
                if n==1 or v=="bm1" and (narrow or small):
                    omit(z,"visible")
                elif small:
                    hide(z,"detected false_alarm missed_as_met met_correct")
                out["views"].append(z)
        for m in (*exp.MODES,"interaction"):
            z=effect(tags,obs,results,m)
            if n==1:
                omit(z,"gains")
            out["effects"].append(z)


def guard(t):
    def blank(r,fields):
        assert int(r["withheld"])==1 and all(r[k] in (None,"") for k in fields)
    assert set(t)=={"frames","work","effects","joint","views"}
    assert tuple(z["frame"] for z in t["frames"])==exp.FRAMES
    assert sum(int(r["calls"]) for r in t["work"])==24*sum(int(r["n"]) for r in t["frames"])<=9840
    for a in t["frames"]:
        f,n=a["frame"],int(a["n"])
        if n==1:
            blank(a,list(a)[4:-1])
        else:
            assert int(a["missed"])+int(a["met"])==n
        small=n==1 or 1 in (int(a["missed"]),int(a["met"]))
        block=int(a["withheld"])==1
        entries=lambda k:[r for r in t[k] if r["frame"]==f]
        assert len(entries("work"))==(8 if n else 0)
        assert len(entries("views"))==(32 if n else 0)
        assert len(entries("effects"))==(6 if n else 0)
        for z in entries("effects"):
            if n==1:
                blank(z,list(z)[list(z).index("gains"):-1])
            else:
                assert sum(int(z[k]) for k in ("gains","losses","same"))==n
        for z in entries("work"):
            if n==1:
                blank(z,list(z)[list(z).index("bare"):-1])
            else:
                assert sum(int(z[k]) for k in ("bare","json","unparsed"))==3*n
        for z in entries("joint"):
            if n==1 or small and z["subset"]!="all":
                blank(z,list(z)[list(z).index("visible"):-1])
            else:
                assert 0<=int(z["strict"])<=int(z["generous"])<=int(z["visible"])<=int(z["n"])
                assert int(z["strict"])<=int(z["possible"])
                if block:
                    blank(z,("full_lexical","full_gentle"))
        for z in entries("views"):
            if n==1 or block and z["view"]=="bm1":
                blank(z,list(z)[list(z).index("visible"):-1])
            else:
                assert int(z["hidden"])+int(z["visible"])==n
                if small:
                    blank(z,"detected false_alarm missed_as_met met_correct".split())
                else:
                    assert sum(int(z[k]) for k in ("detected","false_alarm","met_correct","missed_as_met",
                                               "withheld_visible","invalid_visible"))==int(z["visible"])
                assert sum(int(z[k]) for k in ("unsupported","absent_D","unsure","invalid_hidden"))==int(z["hidden"])


def main():
    if not __debug__:
        raise SystemExit("Require enabled assertions.")
    verify()
    _,rows=exp.design()
    assert rows==load(exp.ROOT/"records.json")
    available=defaultdict(int)
    for r in exp.short_pool():
        if r["met"] is not None:
            available[r["kind"]]+=1
    caches={m:exp.load_finished(m,rows) for m in larger.MODELS}
    out=defaultdict(list)
    for task in exp.FRAMES:
        obs=[r for r in rows if r["frame"]==task]
        count=available[task] if task in exp.short.TASKS else len(obs)
        if task in exp.short.TASKS:
            assert min(count,100)==len(obs)
        frame(task,count,obs,out,caches)
    guard(out)
    from request_release import project,restored_fields
    safe=project(out)
    count=restored_fields(out,safe)
    print("Single-field restorations rejected",count,flush=True)
    for key,table in safe.items():
        with Path("results","requests_"+key+".csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(table[0]))
            w.writeheader()
            w.writerows(table)
    print("Correction visibility contrasts, linked frames and release controls checked.")


if __name__=="__main__":
    main()
