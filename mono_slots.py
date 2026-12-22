"""Study 50B. Exhaustive paired choice-by-capacity comparison on Mono."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys

import numpy as np

from alarm_volume import read
from freeze import verify
from joint_ranks import Choices
import representatives as rep

GROUPS=("original","action")
SIGN=("neg","tie","pos")
LABELS=tuple(a+"_"+b for a,b in product(SIGN,repeat=2))


def movements(arr,groups):
    """Explicitly sort only retained proposals, independently for each choice."""
    ordered=np.asarray(arr)
    assert ordered.shape==(960,29)
    values={}
    for k in (3,4):
        values[k]=[]
    # Permutation inverses in the published ID order.
    positions=np.argsort(ordered,axis=1)
    for sample in product(*groups):
        within=np.argsort(positions[:,sample],axis=1)
        rank=np.argsort(within,axis=1)
        for k in values:
            current=rank<k
            assert (current.sum(axis=1)==k).all()
            swap=int((current[rep.START]&~current[rep.END]).sum())
            evidence=int((current[:480]&~current[480:]).sum())
            values[k].append((swap,evidence))
    for k,rows in values.items():
        # Verify both averages against the joint polynomial calculation.
        calc=Choices(groups,k)
        assert len(rows)==calc.count
        scores=[calc.order(x) for x in arr]
        for num,pairs in enumerate([rep.EDGES,rep.EVIDENCE]):
            assert sum(calc.replacements(scores[a],scores[b]) for a,b in pairs)==sum(z[num] for z in rows)
    return values


def sign(v):
    return SIGN[(v>0)-(v<0)+1]


def gap_list(rows,k):
    return [Fraction(a-3*b,1440*k) for a,b in rows]


def means(rows,k):
    n=len(rows)
    a=Fraction(sum(r[0] for r in rows),1440*k*n)
    b=Fraction(sum(r[1] for r in rows),480*k*n)
    diffs=gap_list(rows,k)
    assert a-b==sum(diffs)/n
    return dict(**rep.encode(a,b),low=rep.value(min(diffs)),high=rep.value(max(diffs)))


def table(deltas,meta):
    cnt=Counter(sign(a)+"_"+sign(b) for a,b in zip(deltas[4],deltas[3],strict=True))
    assert sum(cnt.values())==meta["choices"]
    # Joint sign table with four slots as rows and three as columns.
    suppress=int(min(cnt.values())<5)
    data={k:None if suppress else cnt[k] for k in LABELS}
    return dict(**meta,withheld=suppress,**data)


def decompose(grid,model,tie):
    u4,u3=grid["original",4],grid["original",3]
    a4,a3=grid["action",4],grid["action",3]
    slots=(u3-u4+a3-a4)/2
    groups=(a4-u4+a3-u3)/2
    assert slots+groups==a3-u4
    # Total changes are within [-2,2], with fraction denominators fixed.
    def fraction(v):
        assert abs(v)<=2
        return format(round(v*1000)/1000,".3f")
    return dict(reader=model,tie=tie,slots_original=fraction(u3-u4),slots_action=fraction(a3-a4),
                merge_four=fraction(a4-u4),merge_three=fraction(a3-u3),slots_mean=fraction(slots),
                merge_mean=fraction(groups),diagonal=fraction(a3-u4))


def calculate(data,ids,index,model,previous):
    plans=rep.plan("mono",ids,index)
    assert plans["original"]==plans["request"] and plans["action"]==plans["either"]
    result=defaultdict(list)
    for reverse,tie in zip((False,True),("asc","desc"),strict=True):
        rankings=rep.orders(data["full"],data["bm1"],reverse)
        grid={}
        for mode in GROUPS:
            groups=plans[mode]
            units=len(groups)
            assert units in (13,16)
            values=movements(rankings,groups)
            meta=dict(reader=model,tie=tie,grouping=mode,groups=units,choices=len(values[4]))
            changes={}
            for k,rows in values.items():
                output=means(rows,k)
                changes[k]=gap_list(rows,k)
                grid[mode,k]=sum(changes[k])/len(rows)
                if k==rep.capacity.quota(units):
                    prior,=[r for r in previous if r["reader"]==model and r["frame"]=="mono"
                            and r["grouping"]==mode and r["tie"]==tie]
                    assert all(prior[j]==str(output[j]) for j in rep.encode(Fraction(),Fraction()))
                result["cells"].append(dict(**meta,slots=k,**output))
            result["signs"].append(table(changes,meta))
        result["paths"].append(decompose(grid,model,tie))
    return result


def guard(tables):
    assert set(tables)=={"cells","signs","paths"}
    assert [len(tables[k]) for k in ("cells","signs","paths")]==[16,8,4]
    for r in tables["cells"]+tables["signs"]:
        assert int(r["groups"]) in (13,16) and int(r["choices"]) in (352,480)
    for r in tables["signs"]:
        vals=[r[k] for k in LABELS]
        if int(r["withheld"]):
            assert all(x in ("",None) for x in vals)
        else:
            assert sum(map(int,vals))==int(r["choices"])
            assert all(int(x)==0 or int(x)>=5 for x in vals)


def main(later):
    verify()
    models=rep.READERS if later else ("q1","phi")
    suffix="extra_" if later else ""
    full=rep.templates()
    if not all(rep.path(f,m,a,o).is_file() for m in models for f in full for a,o in rep.DISPLAY):
        raise ValueError("Missing paired grids")
    prev={k:read("representatives_"+suffix+k) for k in ("alarms","lists")}
    rep.guard(prev)
    tables=defaultdict(list)
    for model in models:
        data,ids,index=rep.collect("mono",model,full["mono"],defaultdict(list))
        for key,results in calculate(data,ids,index,model,prev["lists"]).items():
            tables[key].extend(results)
        print("Representative sets verified at both budgets",model,flush=True)
    guard(tables)
    for name,rows in tables.items():
        target=Path("results","mono_slots_"+suffix+name+".csv")
        with target.open("w",encoding="utf8",newline="") as fh:
            w=csv.DictWriter(fh,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__=="__main__":
    assert sys.argv[1:] in (["--earlier"],["--additional"])
    main(sys.argv[1]=="--additional")
