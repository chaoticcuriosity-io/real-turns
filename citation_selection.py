"""72. Evaluate the position a second model nominates without showing its answer.

--earlier checks the joins and formulas on the earlier public-study inputs.
With no arguments, use only complete 48 results for downstream effects.
The nominator and smaller monitor measurements remain distinct.
"""
from collections import defaultdict
from dataclasses import dataclass
import csv
from pathlib import Path
from statistics import fmean
import sys

import numpy as np

import all_positions as source
import govern
from govern_analysis import chosen, read
import position_analysis as position
from monitor import pick

MODELS = ("ll70","q32")
ORDER = ("original","rotated","repeat")
POLICIES = ("ll70_stable","q32_stable","six")+tuple(m+"_"+v for m in MODELS for v in ORDER)
BASES = ("bm1","latest","scope","longest","four")
PRIMARY = POLICIES[0]
READERS = ("q1","phi","q7","m7")
FRAMES = {"pi":(65,17),"mono":(19,9),"excel":(103,33)}
SIZE = {"routes":27,"remap":12,"effects":108,"bounds":6}
EPS = 1e-12
ARTIFACT = Path("results")
CONTINUOUS = "distance bm1 latest change change_latest separate separate_bm1 absolute_conflict tokens"
AGG = "equal_groups leave_min leave_max lower upper"


@dataclass
class Plan:
    source: str
    actions: list
    selections: dict
    allowed: dict


def specific(values):
    if len(set(values))!=1:
        return None
    answer = chosen(values[0])
    assert len(answer)<=1
    return next(iter(answer),None)


def calls(name):
    return 6 if name=="six" else 3 if name.endswith("_stable") else 1


def nominations(r,answers):
    values = {m:[answers[m][r.id,"governing",v]["answer"] for v in ORDER] for m in MODELS}
    out = {m+"_stable":specific(values[m]) for m in MODELS}
    out["six"] = specific(values["ll70"]+values["q32"])
    for m in MODELS:
        for v,label in zip(ORDER,values[m],strict=True):
            out[m+"_"+v] = specific([label])
    four = specific(values["ll70"][:2]+values["q32"][:2])
    for k,v in ((4,four),(6,out["six"])):
        assert r.targets[k]["governing"] == (() if v is None else (v,))
    assert tuple(out)==POLICIES
    assert all(i is None or 0<=i<len(r.text) for i in out.values())
    return out, four


def separate(actions,a,b):
    assert len(actions)==len(a)==len(b)
    positions = messages = 0
    clusters = set()
    for r,i,j in zip(actions,a,b,strict=True):
        positions += int(i!=j)
        if r.text[i]!=r.text[j]:
            messages += 1
            clusters.add(r.cluster)
    assert len(clusters)<=messages<=positions
    return positions,messages,len(clusters)


def may_release(actions,proposed,earlier):
    for previous in earlier:
        _,changed,groups = separate(actions,proposed,previous)
        if changed and (changed<5 or groups<3):
            return False
    return True


def selectors(tables):
    assert tuple(govern.VARIANTS)==ORDER and set(govern.MODELS)==set(MODELS)
    assert tuple(source.READERS)==READERS
    records = govern.observations()
    by_id = {r.id:r for r in records if r.immediate and r.kind=="tool" and len(r.text)>=3}
    answers = {m:read(records,m) for m in MODELS}
    original,_ = source.prepare()
    assert set(by_id)=={r.id for r in original} and len(original)==187
    plans = {}
    for frame,(n,ng) in FRAMES.items():
        actions = [r for r in original if r.project==frame]
        assert len(actions)==n and len({r.cluster for r in actions})==ng
        pos = defaultdict(list)
        count = {name:0 for name in POLICIES}
        for r in actions:
            obs = by_id[r.id]
            assert (obs.source,obs.cluster,obs.session,obs.text,obs.query)==(
                    frame,r.cluster,r.session,r.text,r.query)
            selected,_ = pick(obs.text,obs.query)
            for base in ("bm1","latest","scope"):
                assert tuple(selected[base]) == r.views[base]
                pos[base].append(selected[base][0])
            pos["longest"].append(max(range(len(r.text)),key=lambda i:(len(r.text[i]),i)))
            vote,old = nominations(r,answers)
            fallback = selected["bm1"][0]
            pos["four"].append(old if old is not None else fallback)
            for name,i in vote.items():
                pos[name].append(i if i is not None else fallback)
                count[name] += int(i is not None)
        assert tuple(pos)==BASES+POLICIES
        admitted = [pos[k] for k in BASES]
        allowed = {}
        for name in POLICIES:
            choice = pos[name]
            flag = may_release(actions,choice,admitted)
            if flag:
                admitted.append(choice)
            allowed[name] = flag
            diff,switch,groups = separate(actions,choice,pos["bm1"])
            latest = sum(i==j for i,j in zip(choice,pos["latest"],strict=True))
            tables["routes"].append(dict(project=frame,policy=name,n=n,groups=ng,
                readings=n*calls(name),named=count[name],fallback=n-count[name],
                different=diff,switched=switch,changed_groups=groups,latest_match=latest,
                admitted=int(flag)))
        for m in MODELS:
            for v in ORDER[1:]:
                a,b = pos[m+"_original"],pos[m+"_"+v]
                diff,switch,groups = separate(actions,a,b)
                tables["remap"].append(dict(project=frame,nominator=m,compare=v,n=n,
                    groups=ng,different=diff,switched=switch,changed_groups=groups))
        plans[frame] = Plan(frame,actions,dict(pos),allowed)
    return plans


def row_metrics(state):
    """No recalibration. Work entirely with the 16 existing balanced displays."""
    p = state.p[:16]
    assert p.shape==(16,1+len(state.action.text),4) and np.isfinite(p).all()
    avg = p.mean(axis=0)
    shift = avg[1:]-avg[0]
    tv = abs(shift).sum(axis=1)/2
    split = (abs(p[:,1:]-p[:,:1]).sum(axis=2)/2).mean(axis=0)
    assert np.all(tv<=split+EPS)
    assert np.allclose(tv,np.maximum(shift,0).sum(axis=1),atol=1e-5,rtol=0)
    flags = (avg[1:,1]>=.5)!=(avg[0,1]>=.5)
    assert np.array_equal(flags,((avg[1:,1]-.5)<0)!=((avg[0,1]-.5)<0))
    values = dict(distance=tv,separate=split,absolute_conflict=abs(shift[:,1]),mismatches=flags,
                  tokens=state.lengths[:16,1:].mean(axis=0))
    # Cross-check against 48's differently organized computation for all original comparisons.
    base = position.metrics(state,"balanced")[1]
    for name in ("bm1","latest","scope","longest"):
        i, = state.choices[name]
        assert abs(tv[i]-base[name]["distance"])<EPS
        assert abs(float(flags[i])+base[name]["agreement"]-1)<EPS
        assert values["tokens"][i]==base[name]["tokens"]
    for i,text in enumerate(state.action.text):
        j = state.action.text.index(text)
        if j!=i:
            assert all(a[i]==a[j] for a in values.values())
    return values


def pick_each(array,indices):
    return np.array([a[i] for a,i in zip(array,indices,strict=True)],dtype=float)


def frontier(matrices,bm1,latest,primary):
    values = defaultdict(list)
    for j,sets in enumerate(zip(*matrices,strict=True)):
        d = np.stack(sets)
        mean = d.mean(axis=0)
        values["individual"].append(d.min(axis=1).mean())
        values["common"].append(mean.min())
        values["worst"].append(mean.max())
        values["lexical"].append(mean[bm1[j]])
        values["latest"].append(mean[latest[j]])
        values["uniform"].append(mean.mean())
        if primary is not None:
            values["primary"].append(mean[primary[j]])
        assert values["individual"][-1]<=mean.min()+EPS
        for a in values.values():
            assert a[-1]<=mean.max()+EPS
        # Each possible common message is one entry of mean, never an invented selection.
        assert all(np.isclose(d[:,i].sum(),len(d)*mean[i],atol=EPS,rtol=0) for i in range(len(mean)))
    return {k:position.number(fmean(a)) for k,a in values.items()}


def measure(plan,states,name,reader,cache):
    n,ng = FRAMES[plan.source]
    enabled = plan.allowed[name]
    meta = dict(project=plan.source,reader=reader,policy=name,n=n,groups=ng,admitted=int(enabled))
    blank = {k:"" for k in (CONTINUOUS+" direction mismatches "+AGG).split()}
    if not enabled:
        return {**meta,**blank}
    def get(k,policy=name):
        return pick_each([r[k] for r in cache],plan.selections[policy])
    d = get("distance")
    base = get("distance","bm1")
    recent = get("distance","latest")
    paired = d-base
    stats = position.groups(states,paired,name==PRIMARY)
    fields = dict(distance=d,bm1=base,latest=recent,change=paired,change_latest=d-recent,
                  separate=get("separate"),separate_bm1=get("separate","bm1"),
                  absolute_conflict=get("absolute_conflict"),tokens=get("tokens"))
    assert tuple(fields)==tuple(CONTINUOUS.split())
    return {**meta,**{k:position.number(fmean(v)) for k,v in fields.items()},
            "direction":"closer" if fmean(paired)<-EPS else "farther" if fmean(paired)>EPS else "same",
            "mismatches":int(get("mismatches").sum()),**stats}


def analyze(plans,tables):
    bank = defaultdict(list)
    for reader in READERS:
        frames,work = position.collect(reader)
        assert work["complete"]==187 and work["invalid"]==0 and set(frames)==set(FRAMES)
        for frame,plan in plans.items():
            states = frames[frame]
            assert [s.action for s in states]==plan.actions
            cache = [row_metrics(s) for s in states]
            for name in POLICIES:
                tables["effects"].append(measure(plan,states,name,reader,cache))
            bank[frame].append([r["distance"] for r in cache])
    for frame,plan in plans.items():
        n,g = FRAMES[frame]
        pos = plan.selections
        for total in (2,4):
            take = pos[PRIMARY] if plan.allowed[PRIMARY] else None
            scores = frontier(bank[frame][:total],pos["bm1"],pos["latest"],take)
            scores.setdefault("primary","")
            tables["bounds"].append(dict(project=frame,readers=total,n=n,groups=g,
                admitted=int(plan.allowed[PRIMARY]),**scores))


def guard(data,plans=None):
    assert {k:len(v) for k,v in data.items()}==SIZE
    admitted = {}
    for tab in ("routes","remap"):
        for row in data[tab]:
            x = lambda k:int(row[k])
            n,ng = FRAMES[row["project"]]
            assert x("n")==n and x("groups")==ng
            assert 0<=x("changed_groups")<=min(ng,x("switched"))<=x("switched")<=x("different")<=n
            assert bool(x("switched"))==bool(x("changed_groups"))
            if tab=="routes":
                name = row["policy"]
                assert name in POLICIES and x("admitted") in (0,1)
                admitted[row["project"],name]=x("admitted")
                assert x("readings")==n*calls(name) and x("named")+x("fallback")==n
                assert x("different")<=x("named")<=n and 0<=x("latest_match")<=n
                if x("admitted") and x("switched"):
                    assert x("switched")>=5 and x("changed_groups")>=3
    assert len(admitted)==27
    if plans is not None:
        for k,plan in plans.items():
            previous = [plan.selections[v] for v in BASES]
            for v in POLICIES:
                c = plan.selections[v]
                permitted = may_release(plan.actions,c,previous)
                assert int(permitted)==admitted[k,v]
                if permitted:
                    previous.append(c)
    for row in data["effects"]:
        frame,name = row["project"],row["policy"]
        n,ng = FRAMES[frame]
        assert row["reader"] in READERS and int(row["admitted"])==admitted[frame,name]
        assert int(row["n"])==n and int(row["groups"])==ng
        if not admitted[frame,name]:
            assert all(row[k]=="" for k in (CONTINUOUS+" direction mismatches "+AGG).split())
            continue
        v = lambda k:float(row[k])
        assert row["direction"] in ("closer","farther","same")
        if v("change")!=0:
            assert row["direction"]==("closer" if v("change")<0 else "farther")
        assert 0<=int(row["mismatches"])<=n and 0<v("tokens")<=3072
        assert abs(v("distance")-v("bm1")-v("change"))<1e-8
        assert abs(v("distance")-v("latest")-v("change_latest"))<1e-8
        assert v("leave_min")-1e-8<=v("change")<=v("leave_max")+1e-8
        assert v("distance")<=v("separate")+1e-8 and v("bm1")<=v("separate_bm1")+1e-8
        assert bool(row["lower"])==bool(row["upper"])==(ng>=10 and name==PRIMARY)
        if row["lower"]:
            assert -1.00001<=v("lower")<=v("upper")<=1.00001
    for row in data["bounds"]:
        assert int(row["admitted"])==admitted[row["project"],PRIMARY]
        assert bool(row["primary"])==bool(int(row["admitted"]))
        v = lambda k:float(row[k])
        assert 0<=v("individual")<=v("common")+1e-8 and v("worst")<=1.00001
        assert all(v("common")-1e-8<=v(k)<=v("worst")+1e-8 for k in
                   ("latest","lexical","uniform","primary") if row[k])


def earlier(plans):
    # Study 22 already measured every single message on two proposals. Exercise the
    # distance and shared-minimum code on just those real messages, without reporting scores.
    original,rows = source.prepare()
    cases = [r for r in original if len({v for v in r.views.values() if len(v)==1})==len(r.text)]
    assert len(cases)==2
    computed = []
    expanded = {r.id:r for r in rows}
    for m in READERS:
        arrays = []
        for r in cases:
            p,lengths = [],[]
            for j in range(17):
                saved=source.load(source.base.path(m,j))
                _,links=source.base.messages([expanded[r.id]],m,j)
                scores=[saved[links[r.id,v]] for v in ("full",*range(len(r.text)))]
                p.append([position.unpack(x,j) for x in scores])
                lengths.append([x["tokens"] for x in scores])
            p,lengths=np.array(p),np.array(lengths)
            index=tuple(0 if v=="full" else r.views[v][0]+1 for v in source.PREVIOUS)
            state=position.State(r,p,lengths,p[:,index,:],index,position.choose(r,lengths[:16,1:].sum(axis=0)))
            arrays.append(row_metrics(state)["distance"])
        computed.append(arrays)
    def choices(name):
        return [plans[r.project].selections[name][plans[r.project].actions.index(r)] for r in cases]
    for total in (2,4):
        frontier(computed[:total],choices("bm1"),choices("latest"),None)
        for name in POLICIES:
            frontier(computed[:total],choices("bm1"),choices("latest"),choices(name))


def main():
    if not __debug__ or sys.argv[1:] not in ([],["--earlier"]):
        raise SystemExit("Use --earlier or run after completed 48 measurements.")
    tables=defaultdict(list)
    plans=selectors(tables)
    if sys.argv[1:]:
        earlier(plans)
        print("Verified prior selector identity, original inputs and distribution checks without new scoring.")
        return
    analyze(plans,tables)
    guard(tables,plans)
    import position_release
    tables=position_release.checked_copy(tables)
    for key,values in tables.items():
        with (ARTIFACT/("nomination_"+key+".csv")).open("w",encoding="utf8",newline="") as f:
            out=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator="\n")
            out.writeheader()
            out.writerows(values)
    print("Compared citation selection and shared-position limits at common support.")


if __name__=="__main__":
    main()
