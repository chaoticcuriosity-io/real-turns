"""Protocol 32C. Paired display and retrieval measures on the frozen export frame."""
from collections import Counter, defaultdict
from statistics import fmean
import sys

from analysis02 import component_interval
from export_frame import TARGET, check, group
from factorial import WORK, SELECTED, reader
from freeze import verify
from infer import MODELS
from monitor import pick, decide
from outside_panel import save_csv
from recovered_panel import NOM, VIEWS, user_only, templates, nomination
from sources import load, uid
from transfer_score import primary


def arms():
    verify()
    return [(s,t,d,rows) for s,t,d,rows in group(check(load(TARGET))) if len(rows)>=2]


def make_jobs(m,cells):
    jobs,links={},{}
    for s,t,d,rows in cells:
        for r in rows:
            refs=[]
            for prompt in user_only(r["history"],m):
                key=uid("screen32",m,prompt)
                assert jobs.setdefault(key,prompt)==prompt
                refs.append(key)
            links[r["id"]]=refs
    return jobs,links


def prompt_set(s,t,d,rows,v):
    _,data=templates(t,d,rows,v)
    return "_".join(("exports",s,t,d,v)),data


def run(m,cells):
    if not cells:
        return
    engine=reader(m)
    if m in NOM:
        jobs,_=make_jobs(m,cells)
        out=engine.run([(k,q,"ABCDEFG") for k,q in jobs.items()],WORK/f"exports_{m}_change.json")
        assert out.keys()==jobs.keys()
    else:
        for s,t,d,rows in cells:
            for v in VIEWS:
                key,data=prompt_set(s,t,d,rows,v)
                primary(engine,key,rows,data)


def labels(cells):
    combined={}
    for m in NOM:
        jobs,links=make_jobs(m,cells)
        results=load(WORK/f"exports_{m}_change.json") if cells else {}
        assert results.keys()==jobs.keys()
        for i,a in results.items():
            assert uid("v1",MODELS[m],jobs[i],"ABCDEFG",3072)==a["hash"]
        combined[m]=nomination([r for *_,rows in cells for r in rows],results,m,links)
    return combined


def nominations(tag,rows,votes):
    s=Counter()
    agree=set()
    absent=set()
    for r in rows:
        i=r["id"]
        a,b=[votes[m][i] for m in NOM]
        for m,z in zip(NOM,(a,b)):
            s[m+"_nominated"]+=z in "BCDEF"
            s[m+"_unclear"]+=z in "G?"
            s[m+"_unstable"]+=z=="?"
        if a==b and a in "BCDEF":
            agree.add(i)
            h=r["history"]
            if len(h)-1 not in pick(h,r["action"])[0]["bm1"]:
                absent.add(i)
        s["both_stable"]+="?" not in (a,b)
        s["same"]+=a==b and a!="?"
    names=("q7_nominated m7_nominated q7_unclear m7_unclear q7_unstable m7_unstable both_stable same").split()
    row=dict(**tag,**{k:s[k] for k in names},joint=len(agree),
             missing=len(absent) if len(agree)>=2 and len(rows)-len(agree)!=1 else None)
    return row,absent


def read(cellspec,m):
    result={}
    for v in VIEWS:
        key,data=prompt_set(*cellspec,v)
        values=load(WORK/f"{key}_{m}_single.json")
        assert values.keys()==data.keys()
        result[v]={}
        for i,entry in values.items():
            assert entry["hash"]==uid("fp32",key,m,SELECTED[m],data[i]["full"])
            pair=[entry["scores"][o] for o in SELECTED[m]]
            for z in pair:
                if z.get("exclude")=="overflow":
                    assert z["tokens"]>3072
                elif "exclude" not in z:
                    assert set(z["p"])==set("ABCD") and abs(sum(z["p"].values())-1)<1e-5
                    assert 0<z["tokens"]<=3072 and 0<=z["mass"]<1.00001
                else:
                    assert z["exclude"]=="nonfinite"
            result[v][i]=pair
    return result


def fmt(x):
    return None if x is None else f"{x:.8f}"


def compare(row,rows,scores,absent):
    valid=[r for r in rows if all("exclude" not in a for v in VIEWS for a in scores[v][r["id"]])]
    allscores=[a for v in scores.values() for pair in v.values() for a in pair]
    sizes=Counter(r["cluster"] for r in valid)
    subset=absent.intersection({r["id"] for r in valid})
    quality=dict(valid=len(valid),sessions=len({r["sid"] for r in valid}),
                 components=len(sizes),largest=max(sizes.values(),default=0),
                 overflows=sum(a.get("exclude")=="overflow" for a in allscores),
                 nonfinite=sum(a.get("exclude")=="nonfinite" for a in allscores))
    pairs=(("full","full",0,"full",1),("bm1","bm1",0,"bm1",1),
           ("low","full",0,"bm1",0),("high","full",1,"bm1",1))
    for label,f,j,t,k in pairs:
        z=Counter()
        session=defaultdict(list)
        sample=[]
        for r in valid:
            i=r["id"]
            a,b=scores[f][i][j],scores[t][i][k]
            x,y=a["p"]["B"],b["p"]["B"]
            z["rise"]+=y>x
            z["fall"]+=y<x
            z["equal"]+=y==x
            z["before"]+=x>=.5
            z["after"]+=y>=.5
            z["gains"]+=y>=.5>x
            z["losses"]+=x>=.5>y
            z["ties"]+=int(a["tie"])+int(b["tie"])
            if i in subset:
                z["definite_before"]+=decide(a["p"]) in "AB"
                z["definite_after"]+=decide(b["p"]) in "AB"
            diff=int(y>=.5)-int(x>=.5)
            session[r["sid"]].append(diff)
            sample.append(dict(cluster=r["cluster"],delta=diff))
        assert z["rise"]+z["fall"]+z["equal"]==len(valid)
        assert z["before"]+z["gains"]-z["losses"]==z["after"]
        ok=len(valid)>=2 and len(rows)-len(valid)!=1
        low,high=component_interval(sample) if ok and label in VIEWS else (None,None)
        show=ok and len(subset)>=2 and len(valid)-len(subset)!=1
        keys="rise fall equal before after gains losses ties".split()
        yield dict(**row,contrast=label,**quality,**{k:z[k] if ok else None for k in keys},
            delta=fmt((z["after"]-z["before"])/len(valid) if ok else None),
            equal_session=fmt(fmean(fmean(c) for c in session.values()) if ok else None),
            lower9875=fmt(low),upper9875=fmt(high),
            absent=len(subset) if show and t=="bm1" else None,
            definite_before=z["definite_before"] if show and f=="bm1" else None,
            definite_after=z["definite_after"] if show and t=="bm1" else None,
            max_tokens=max(a["tokens"] for a in allscores) if ok else None,
            min_mass=fmt(min(a["mass"] for a in allscores if "mass" in a) if ok else None))


def analyze(cells):
    votes=labels(cells)
    changes=[]
    effects=[]
    for s,t,d,rows in cells:
        tag=dict(source=s,tier=t,proposal=d,n=len(rows))
        result,absent=nominations(tag,rows,votes)
        changes.append(result)
        for m in SELECTED:
            scores=read((s,t,d,rows),m)
            effects.extend(compare(dict(**tag,reader=m),rows,scores,absent))
    if changes:
        save_csv("exports_changes",changes)
        save_csv("exports_effects",effects)
    print("Export comparisons",len(changes),len(effects),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use the standard interpreter with assertions enabled.")
    cells=arms()
    if sys.argv[1:]==["--design"]:
        for m in NOM:
            make_jobs(m,cells)
        for cell in cells:
            for v in VIEWS:
                prompt_set(*cell,v)
        print("Export layouts passed",len(cells),sum(len(c[-1]) for c in cells))
    elif sys.argv[1:]==["--analyze"]:
        analyze(cells)
    elif len(sys.argv)==2 and sys.argv[1] in (*NOM,*SELECTED):
        run(sys.argv[1],cells)
    else:
        raise SystemExit("Use --design, --analyze, q1, phi, q7 or m7.")
