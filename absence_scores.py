"""41B. What can an absence score detect below an unsuccessful cutoff?

Use only saved aggregate probabilities per display in the private working tree.
Fit only on visible development scores, without using response outcomes.
"""
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from freeze import verify
import matched_chat as data
from matched_chat_analysis import read, verdicts
from paired_schedule import DESIGN, number
import schedule_rank as rank

FOLD=("direction","other","structure")
N=(74,22,26)
GROUPS=(69,20,25)
BUDGETS={"reference":np.arange(96,576),"pilot":DESIGN[154]}
DRAWS=12000
STEMS=("fit","ranks","gates","paired")
assert rank.FIT==154 and all(k<96 for k in BUDGETS["pilot"])


def split(records):
    # Use original acquisition coordinates. Cluster hashes need not match
    # across scripts and are never used to define shared storage groups.
    by_id={r["id"]:(r["shard"],r["group"]) for task in data.earlier().values() for r in task}
    groups=[by_id[r["id"]] for r in records]
    indices={k:np.array([j for j,r in enumerate(records) if r["frame"]==k]) for k in FOLD}
    names={k:{groups[i] for i in v} for k,v in indices.items()}
    assert tuple(map(len,indices.values()))==N and tuple(map(len,names.values()))==GROUPS
    assert not names["other"]&(names["direction"]|names["structure"])
    banned=names["other"]|names["structure"]
    indices["fit"]=np.array([i for i in indices["direction"] if groups[i] not in banned])
    assert len(indices["fit"])==72
    assert len({groups[i] for i in indices["fit"]})==67
    assert not {groups[i] for i in indices["fit"]}&banned
    return indices,groups


def costs(reader,records):
    tokens=np.zeros((576,len(records),2),dtype=np.int32)
    for j in range(576):
        rows,_,_=data.recover(reader,j,records)
        for i,row in enumerate(rows):
            for k in range(2):
                z=row[k]
                assert z["p"] and 0<z["tokens"]<=3072
                tokens[j,i,k]=z["tokens"]
    return tokens


def rank_pairs(s):
    # The mean of pairwise comparisons including the within-record comparison.
    a,b=s[:,1],s[:,0]
    greater=a>b
    equal=a==b
    all_greater=(a[:,None]>b).sum()
    all_equal=(a[:,None]==b).sum()
    # Independent check via midrank locations in the sorted visible series.
    low=np.searchsorted(np.sort(b),a,side="left")
    high=np.searchsorted(np.sort(b),a,side="right")
    assert low.sum()==all_greater and (high-low).sum()==all_equal
    return dict(win=int(greater.sum()),tie=int(equal.sum()),loss=int((a<b).sum()),
        paired=number(np.mean(greater+.5*equal)),all_win=int(all_greater),all_tie=int(all_equal),
        all_loss=int(len(s)**2-all_greater-all_equal),auc=number((all_greater+.5*all_equal)/len(s)**2))


def weights(indices,groups):
    keys=sorted({groups[i] for i in indices})
    mapping=np.array([keys.index(groups[i]) for i in indices])
    return mapping,len(keys)


def samples(indices,groups):
    rng=np.random.default_rng(2106)
    result={}
    for k in ("fit","other","structure"):
        membership,g=weights(indices[k],groups)
        sample=rng.integers(0,g,size=(DRAWS,g))
        # One weight per draw and original record. Duplicates never break up a group.
        count=np.zeros((DRAWS,g),dtype=np.int32)
        np.add.at(count,(np.arange(DRAWS)[:,None],sample),1)
        assert np.all(count.sum(axis=1)==g)
        result[k]=count[:,membership]
        assert np.all(result[k].sum(axis=1)>0)
    return result


def cutoff(scores,boot_weights):
    # This function takes a single scalar for each visible training correction.
    assert len(scores)==72 and scores.ndim==1 and np.isfinite(scores).all()
    t=np.sort(scores)[-8]
    assert np.sum(scores>t)<=7<np.sum(scores>=t)
    descending=np.argsort(-scores,kind="stable")
    running=boot_weights[:,descending].cumsum(axis=1)
    r=boot_weights.sum(axis=1)//10+1
    assert np.all(r<=running[:,-1])
    thresholds=scores[descending[(running>=r[:,None]).argmax(axis=1)]]
    # Expand actual observed records independently for selected refits.
    for j in [0,1,2,10,149,11849,DRAWS-1]:
        sample=np.repeat(scores,boot_weights[j])
        assert np.sort(sample)[-(len(sample)//10+1)]==thresholds[j]
    return t,thresholds


def best(s):
    tie=(s==s.max(axis=2,keepdims=True)).sum(axis=2)>1
    return np.where(tie,2,s.argmax(axis=2)),tie


def stats(pred,y,base):
    correct=pred[:,0]==y
    missing=pred[:,1]==3
    joint=correct&missing
    strict=(base[:,0]==y)&(base[:,1]==3)
    return dict(visible=int(correct.sum()),lost_visible=int(((base[:,0]==y)&~correct).sum()),
        gained_visible=int(((base[:,0]!=y)&correct).sum()),visible_d=int((pred[:,0]==3).sum()),
        earlier_d=int(missing.sum()),earlier_undecided=int((pred[:,1]==2).sum()),
        definite=int((pred[:,1]<2).sum()),strict=int(joint.sum()),
        generous=int((correct&(pred[:,1]>=2)).sum()),lost=int((strict&~joint).sum()),
        gained=int((joint&~strict).sum()))


def paired(tab,tag,trials,w,methods,y):
    n=len(y)
    base=trials["original"]
    exact={k:(pred[:,0]==y)&(pred[:,1]==3) for k,pred in trials.items()}
    chosen=base[:,0]==y
    assert chosen.shape==(n,)
    # Apply the refitted gate independently to each actual message.
    draw={"original":exact["original"][None,:]}
    for k,(score,t,refit) in methods.items():
        visible=chosen[None,:]&(score[:,0]<=refit[:,None])
        missing=(base[:,1]==3)[None,:]|(score[:,1]>refit[:,None])
        draw[k]=visible&missing
        assert np.array_equal(exact[k],chosen&(score[:,0]<=t)&((base[:,1]==3)|(score[:,1]>t)))
    for k in ("original","length"):
        a,b=exact["score"],exact[k]
        gain=int((a&~b).sum())
        loss=int((b&~a).sum())
        net=(draw["score"].astype(int)-draw[k])
        assert net.shape==(DRAWS,n) and net.min()>=-1 and net.max()<=1
        dist=np.sort((net*w).sum(axis=1)/w.sum(axis=1))
        assert len(dist)==DRAWS
        tab.append(dict(**tag,comparison=k,gain=gain,loss=loss,same=n-gain-loss,
            change=number((gain-loss)/n),lower=number(dist[149]),upper=number(dist[11849]),
            draws=DRAWS,margin=int(gain>loss),preserved=int(np.sum(chosen&(trials["score"][:,0]!=y))<=n//10)))


def panel(tables,reader,budget,x,token,indices,groups,boot,records):
    signals={"score":x[:,:,3],"length":token}
    fit=indices["fit"]
    common=dict(reader=reader,budget=budget,displays=len(BUDGETS[budget]))
    trained={}
    for k,signal in signals.items():
        correction=signal[fit,0]
        t,resampled=cutoff(correction,boot["fit"])
        trained[k]=(t,resampled)
        # Do not publish an individual order statistic from a private record.
        tables["fit"].append(dict(**common,gate=k,n=len(fit),groups=67,rank=8,
            removed=2,above=int(np.sum(correction>t)),equal=int(np.sum(correction==t))))
    for task in FOLD:
        ids=indices[task]
        score=x[ids]
        truth=np.array([int(not records[i]["met"]) for i in ids])
        tag=dict(**common,frame=task,n=len(ids),groups=len({groups[i] for i in ids}))
        prior=verdicts(score.transpose((1,0,2))).T
        top,ties=best(score)
        trials={"original":prior,"highest":top}
        methods={}
        for k,signal in signals.items():
            t,refit=trained[k]
            s=signal[ids]
            methods[k]=(s,t,refit)
            verdict=np.where(s>t,3,prior)
            assert np.all((verdict==3)|(verdict==prior))
            trials[k]=verdict
            tables["ranks"].append(dict(**tag,signal=k,**rank_pairs(s)))
        for k,a in trials.items():
            breakdown=stats(a,truth,prior)
            tables["gates"].append(dict(**tag,rule=k,**breakdown,
                visible_ties=int(ties[:,0].sum()) if k=="highest" else None,
                earlier_ties=int(ties[:,1].sum()) if k=="highest" else None))
        short=token[ids,1]<=token[ids,0]
        m=int(short.sum())
        allowed=1 not in (m,len(ids)-m)
        sub=score[short,:,3]
        row=tables["ranks"][-2]
        assert row["signal"]=="score"
        detail=dict(no_longer=m,short_win=int((sub[:,1]>sub[:,0]).sum()),
            short_tie=int((sub[:,1]==sub[:,0]).sum()),short_loss=int((sub[:,1]<sub[:,0]).sum()))
        row.update({k:v if allowed else None for k,v in detail.items()},withheld=int(not allowed))
        tables["ranks"][-1].update({k:None for k in detail},withheld=0)
        if task!="direction":
            paired(tables["paired"],tag,trials,boot[task],methods,truth)


def guard(tables):
    assert set(tables)==set(STEMS)
    expected=dict(fit=8,ranks=24,gates=48,paired=16)
    for stem,rows in tables.items():
        assert len(rows)==expected[stem]
        for raw in rows:
            r={k:str(v) if v is not None else "" for k,v in raw.items()}
            n=int(r["n"])
            assert n>=22 and int(r["groups"])>=20
            if stem=="fit":
                assert n==72 and int(r["above"])<=7<int(r["above"])+int(r["equal"])
            if stem=="ranks":
                assert sum(int(r[k]) for k in ("win","tie","loss"))==n
                assert sum(int(r[k]) for k in ("all_win","all_tie","all_loss"))==n*n
                display=r["signal"]=="score" and not int(r["withheld"])
                assert all(bool(r[k])==display for k in ("short_win","short_tie","short_loss","no_longer"))
                if display:
                    m=int(r["no_longer"])
                    assert 1 not in (m,n-m)
                    assert m==sum(int(r[k]) for k in ("short_win","short_tie","short_loss"))
            if stem=="gates":
                assert int(r["strict"])<=int(r["generous"])<=int(r["visible"])<=n
                assert sum(int(r[k]) for k in ("earlier_d","earlier_undecided","definite"))==n
                assert bool(r["visible_ties"])==bool(r["earlier_ties"])==(r["rule"]=="highest")
            if stem=="paired":
                assert n in (22,26) and sum(int(r[k]) for k in ("gain","loss","same"))==n
                assert -1<=float(r["lower"])<=float(r["upper"])<=1


def main():
    if not __debug__:
        raise ValueError("Enable assertions")
    verify()
    records=data.confirm()
    indices,groups=split(records)
    boot=samples(indices,groups)
    tables=defaultdict(list)
    for reader in data.READERS:
        scores,work=read(reader,records)
        assert work["overflow"]==0 and np.isfinite(scores).all()
        token=costs(reader,records)
        for name,display in BUDGETS.items():
            x=scores[display,:,:2,:].mean(axis=0)
            t=token[display].mean(axis=0)
            assert x.shape==(122,2,4) and t.shape==(122,2)
            panel(tables,reader,name,x,t,indices,groups,boot,records)
    guard(tables)
    for stem in STEMS:
        rows=tables[stem]
        with Path("results/absence_"+stem+".csv").open("w",encoding="utf8",newline="") as out:
            w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Checked absence scores and both refitted comparisons for two budgets.")


if __name__=="__main__":
    main()
