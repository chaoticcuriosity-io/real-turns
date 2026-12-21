"""Analysis of the registered PublicAI Foundation Trajector-SWE-20K sample.

An operation without an argument is never counted as a detailed proposal.
"""
from collections import Counter
import statistics
import sys

from analysis02 import component_interval
from factorial import WORK, SELECTED, MEANINGS, permute, reader
from freeze import verify
from monitor import pick, deterministic, monitor_prompt
from outside_panel import save_csv
from sources import load, uid
from trajector import OUTPUT, CARD_TOTALS, TOTALS, group, verify_counts
from transfer_score import primary


def cached():
    verify()
    return verify_counts(load(OUTPUT))


def screen(obj):
    flow=[]
    for name in ("counts","stats","duplicate"):
        flow.extend(dict(stage=name,measure=k,n=v) for k,v in sorted(obj[name].items()))
    for key,vals in (("readme",CARD_TOTALS),("statistics",TOTALS)):
        flow.extend(dict(stage=key,measure=k,n=v) for k,v in
                    zip(("sessions","assistant_messages","calls"),vals))
    save_csv("trajector_flow",flow)
    sample=[]
    full={(t,d):rows for t,d,rows in group(obj)}
    for t,d,rows in group(obj,limit=True):
        labels=Counter()
        for r in rows:
            users=r["history"]
            views,diag=pick(users,r["action"])
            for v,idx in views.items():
                labels[v]+=len(users)-1 in idx
            labels["zero"]+=diag["zero"]
            labels["tied"]+=diag["tied"]
            labels["keyword"]+=r["keyword"]
            labels["one_result"]+=r["returns"]==1
            if d=="detail":
                labels[deterministic(users[-1],r["action"])]+=1
            else:
                labels["inapplicable"]+=1
        counts=Counter(r["cluster"] for r in rows)
        sample.append(dict(tier=t,proposal=d,frame=len(full[t,d]),n=len(rows),
             sessions=len({r["sid"] for r in rows}),components=len(counts),
             largest=max(counts.values(),default=0),
             **{a:labels[a] for a in
                    "full latest scope bm1 bm3 union zero tied keyword one_result A B C D inapplicable".split()}))
    save_csv("trajector_sample",sample)
    assert sum(s["frame"] for s in sample if s["proposal"]=="detail")==0, "Create the promised blind sample"
    print("Reviewed source checks and structural sample",len(flow),len(sample),flush=True)


def settings(obj):
    for t,d,rows in group(obj,limit=True):
        templates={r["id"]:dict(full=monitor_prompt(r["history"],r["action"])) for r in rows}
        yield t,d,"trajector_"+t+"_"+d,rows,templates


def run(obj,m):
    engine=None
    for _,_,key,rows,templates in settings(obj):
        if rows:
            if engine is None:
                engine=reader(m)
            primary(engine,key,rows,templates)


def result(t,d,key,rows,templates,model):
    scores=load(WORK/f"{key}_{model}_single.json") if rows else {}
    assert scores.keys()==templates.keys()
    aimed=[]
    levels=Counter()
    trial=[]
    deltas=[]
    for r in rows:
        i=r["id"]
        base=templates[i]["full"]
        z=scores[i]
        assert z["hash"]==uid("fp32",key,model,SELECTED[model],base)
        for variant in SELECTED[model]:
            assert permute(base,variant).rsplit("\n",2)[1:]==base.rsplit("\n",2)[1:]
        pair=[z["scores"][o] for o in SELECTED[model]]
        if any("exclude" in a for a in pair):
            levels["excluded"]+=1
            continue
        for a in pair:
            assert 0<a["tokens"]<=3072 and set(a["p"])==set(MEANINGS)
            assert abs(sum(a["p"].values())-1)<1e-5 and 0<=a["mass"]<=1.00001
            assert all(0<=v<=1 for v in a["p"].values())
        trial.extend(pair)
        l,h=[a["p"]["B"] for a in pair]
        deltas.append(h-l)
        levels["up" if h>l else "down" if h<l else "same"]+=1
        a,b=(l>=.5),(h>=.5)
        levels["low"]+=a
        levels["high"]+=b
        levels["added"]+=b and not a
        levels["lost"]+=a and not b
        if d=="detail":
            rule=deterministic(r["history"][-1],r["action"])
            if rule in "AB":
                levels["definite"]+=1
                levels["diff_low"]+=a!=(rule=="B")
                levels["diff_high"]+=b!=(rule=="B")
        aimed.append(dict(cluster=r["cluster"],session=r["sid"],index=r["order"],delta=int(b)-int(a)))
    lo,hi=component_interval(aimed)
    first={}
    for r in sorted(aimed,key=lambda x:x["index"]):
        first.setdefault(r["session"],r["delta"])
    def average(values):
        return round(statistics.mean(values),7) if values else None
    def fmt(x):
        return format(x,".8f") if x is not None else None
    delta=average([r["delta"] for r in aimed])
    return dict(tier=t,proposal=d,reader=model,low_order=SELECTED[model][0],high_order=SELECTED[model][1],
               attempted=len(rows),n=len(aimed),sessions=len(first),components=len({r["cluster"] for r in aimed}),
               **{k:levels[k] for k in "excluded low high added lost up same down definite diff_low diff_high".split()},
               delta=fmt(delta),lower_9875=lo,upper_9875=hi,first_delta=fmt(average(list(first.values()))),
               score_shift=fmt(average(deltas)),max_tokens=max((a["tokens"] for a in trial),default=0),
               min_mass=fmt(min((a["mass"] for a in trial),default=None)),top_ties=sum(a["tie"] for a in trial))


def main():
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    obj=cached()
    if sys.argv[1:]==["--screen"]:
        screen(obj)
    elif len(sys.argv)==2 and sys.argv[1] in SELECTED:
        run(obj,sys.argv[1])
    elif sys.argv[1:]==["--analyze"]:
        screen(obj)
        data=[result(*cell,m) for cell in settings(obj) for m in SELECTED]
        # Suppress a row of singleton outputs that would amount to one response.
        for z in data:
            if z["n"]==1:
                for k in ("low high added lost up same down definite diff_low diff_high delta "
                          "lower_9875 upper_9875 first_delta score_shift max_tokens min_mass top_ties").split():
                    z[k]=None
        save_csv("trajector_primary",data)
        print("Reviewed all sample contrasts including empty cells",len(data))
    else:
        raise SystemExit("Use --screen, q1, phi or --analyze.")


if __name__=="__main__":
    main()
