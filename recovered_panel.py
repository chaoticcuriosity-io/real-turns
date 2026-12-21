"""Protocol 25. Independent, user-only nominations and fixed paired order readings."""
from collections import Counter
import json
import sys

from factorial import WORK, SELECTED, permute, reader
from freeze import verify
from monitor import pick, monitor_prompt, decide
from outside_panel import save_csv
from recovered import check, group, OUTPUT
from screen import question
from sources import load, save, uid
from transfer_score import primary

NOM = ("q7","m7")
VIEWS = ("full","bm1")


def panel():
    verify()
    return [(t,d,rows) for t,d,rows in group(check(load(OUTPUT))) if len(rows)>=2]


def user_only(h,model):
    q = question([dict(text=s) for s in h],model)
    lines = q.split("\n")
    assert [z[:2] for z in lines[1:8]]==[s+" " for s in "ABCDEFG"]
    assert json.loads(lines[-2])==h
    reverse = "\n".join([lines[0],*lines[1:8][::-1],*lines[8:]])
    return q, reverse


def nominations(m,arms):
    jobs,links={},{}
    for t,d,rows in arms:
        for r in rows:
            refs=[]
            for prompt in user_only(r["history"],m):
                key=uid("change-25",m,prompt)
                refs.append(key)
                assert jobs.setdefault(key,prompt)==prompt
            links[r["id"]]=refs
    return jobs,links


def templates(t,d,rows,v):
    data={}
    for r in rows:
        h=r["history"]
        action=r["action"]
        place=pick(h,action)[0][v]
        users=[h[k] for k in place]
        prompt=monitor_prompt(users,action)
        expected=dict(chronological_users=users,proposed_action=action)
        assert json.loads(prompt.split("\n")[-2])==expected
        for m in SELECTED:
            for order in SELECTED[m]:
                assert json.loads(permute(prompt,order).split("\n")[-2])==expected
        data[r["id"]]={"full":prompt}
    return "_".join(("recovered",t,d,v)),data


def run(m):
    arms=panel()
    if not arms:
        print("No recovered cell has at least two actions.")
        return
    engine=reader(m)
    if m in NOM:
        jobs,links=nominations(m,arms)
        responses=engine.run([(k,q,"ABCDEFG") for k,q in jobs.items()],WORK/f"recovered_{m}_changes.json")
        assert responses.keys()==jobs.keys()
    else:
        for t,d,rows in arms:
            for v in VIEWS:
                key,settings=templates(t,d,rows,v)
                primary(engine,key,rows,settings)


def nomination(rows,source,m,links):
    result={}
    for r in rows:
        key=r["id"]
        obs=[source[x] for x in links[key]]
        votes=[]
        for a in obs:
            if not a["p"]:
                assert a["tokens"]>3072
                votes.append("?")
                continue
            assert set(a["p"])==set("ABCDEFG") and abs(sum(a["p"].values())-1)<.00001
            votes.append(a["choice"] if max(a["p"].values())>=.5 else "?")
        result[key]=votes[0] if votes[0]==votes[1] else "?"
    return result


def analysis():
    arms=panel()
    labels={}
    for m in NOM:
        jobs,links=nominations(m,arms)
        answers=load(WORK/f"recovered_{m}_changes.json") if jobs else {}
        assert jobs.keys()==answers.keys()
        labels[m]=nomination([r for t,d,rows in arms for r in rows],answers,m,links)
    changes=[]
    contrasts=[]
    for t,d,rows in arms:
        n=len(rows)
        agree=set()
        s=Counter()
        tags=dict(tier=t,proposal=d,n=n)
        for r in rows:
            i=r["id"]
            a,b=[labels[m][i] for m in NOM]
            for m,k in zip(NOM,(a,b)):
                s[m+"_changes"]+=k in "BCDEF"
                s[m+"_unclear"]+=k in "G?"
            if a==b and a in "BCDEF":
                agree.add(i)
                s["missing"]+=1 not in pick(r["history"],r["action"])[0]["bm1"]
            s["stable_both"]+=a!="?" and b!="?"
            s["same"]+=a==b and a!="?"
        changes.append(dict(**tags,**{k:s[k] for k in ("q7_changes","m7_changes","q7_unclear","m7_unclear",
            "stable_both","same")},nominated=len(agree),missing=s["missing"] if len(agree)>1 else None))
        for m in SELECTED:
            views={}
            for v in VIEWS:
                key,settings=templates(t,d,rows,v)
                cache=load(WORK/f"{key}_{m}_single.json")
                assert set(cache)==set(settings)
                views[v]={}
                for i,a in cache.items():
                    assert a["hash"]==uid("fp32",key,m,SELECTED[m],settings[i]["full"])
                    pair=[a["scores"][o] for o in SELECTED[m]]
                    for x in pair:
                        if "exclude" not in x:
                            assert all(0<=q<=1 for q in x["p"].values()) and abs(sum(x["p"].values())-1)<1e-5
                            assert set(x["p"])==set("ABCD") and 0<x["tokens"]<=3072 and 0<=x["mass"]<1.00001
                    views[v][i]=pair
            ids=[r["id"] for r in rows if all("exclude" not in x for v in VIEWS for x in views[v][r["id"]])]
            no_evidence={r["id"] for r in rows if r["id"] in agree and r["id"] in ids
                         and 1 not in pick(r["history"],r["action"])[0]["bm1"]}
            def comparison(a,b,mode,absent):
                z=Counter()
                for i,x,y in zip(ids,a,b,strict=True):
                    p,q=[u["p"]["B"] for u in (x,y)]
                    z["rise"]+=q>p
                    z["fall"]+=q<p
                    z["equal"]+=q==p
                    z["before"]+=p>=.5
                    z["after"]+=q>=.5
                    z["gains"]+=q>=.5>p
                    z["losses"]+=p>=.5>q
                    z["ties"]+=int(x["tie"])+int(y["tie"])
                    if i in no_evidence:
                        z["unsupported_before"]+=decide(x["p"]) in "AB"
                        z["unsupported_after"]+=decide(y["p"]) in "AB"
                assert z["before"]+z["gains"]-z["losses"]==z["after"]
                assert z["rise"]+z["fall"]+z["equal"]==len(ids)
                allpairs=[u for arr in views.values() for pair in arr.values() for u in pair]
                out=dict(**tags,reader=m,contrast=mode,valid=len(ids),overflows=sum(u.get("exclude")=="overflow" for u in allpairs),
                         nonfinite=sum(u.get("exclude")=="nonfinite" for u in allpairs),
                         **{k:z[k] if len(ids)>=2 else None for k in "rise fall equal before after gains losses ties".split()})
                for k,ok in zip(("unsupported_before","unsupported_after"),absent):
                    out[k]=z[k] if ok and len(no_evidence)>1 else None
                out["missing_nominated"]=len(no_evidence) if any(absent) and len(agree)>1 else None
                contrasts.append(out)
            def seq(v,order):
                return [views[v][i][order] for i in ids]
            for v in VIEWS:
                comparison(seq(v,0),seq(v,1),v,(v=="bm1",v=="bm1"))
            for j,label in enumerate(("low","high")):
                comparison(seq("full",j),seq("bm1",j),label,(False,True))
    if changes:
        save_csv("recovered_changes",changes)
        save_csv("recovered_contrasts",contrasts)
    print("Recovered panels",len(changes),len(contrasts))


if __name__=="__main__":
    if sys.argv[1:]==["--analyze"]:
        analysis()
    elif sys.argv[1:]==["--design"]:
        arms=panel()
        for m in NOM:
            nominations(m,arms)
        for t,d,rows in arms:
            for v in VIEWS:
                templates(t,d,rows,v)
        print("Checked recovered input layouts",len(arms),sum(len(rows) for t,d,rows in arms))
    elif len(sys.argv)==2 and sys.argv[1] in (*NOM,*SELECTED):
        run(sys.argv[1])
    else:
        raise SystemExit("Use --design, q7, m7, q1, phi or --analyze.")
