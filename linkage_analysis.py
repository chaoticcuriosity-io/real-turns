"""Offline Protocol 09. Check task counts, endpoint and censoring from stripped structural joins."""
from collections import Counter,defaultdict
import csv
from pathlib import Path
import random
import re

from linkage import STASH,PARTS
from sources import load

STATES=("unparsed","absent","multiple","missing_id","unclear_role","identified")
FRAMES=("all_pairs","both","ordered_both","user_ordered_both","other_ordered_both","excluded_time")
WHO=("user","other","unknown")
TIMES=("ordered","overlap","missing","reversed")
LOGS=("both","only_prior","only_current","neither")


def write(name,rows):
    with (Path("results")/("linkage_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        out=csv.DictWriter(f,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)


def validate_pairs():
    base=Counter(load(STASH/"session_flow.json"))
    pairs=load(STASH/"pairs.json")
    assert len(pairs)==base["followups"] and base["sessions"]==635886
    assert base["session_origin"] in (0,1) and base["log_found"]<=base["sessions"]
    assert base["tasks"]==sum(base[k] for k in ("task_duplicate","task_gap","singleton","followups"))
    assert sum(base["account_"+k] for k in WHO)==base["sessions"]
    assert all(re.fullmatch(r"[a-f0-9]{32}",sid) and time in TIMES and who in WHO and logs in LOGS
        for sid,(time,who,logs) in pairs.items())
    for group,labels,pos in (("time",TIMES,0),("pair",WHO,1),("logs",LOGS,2)):
        sums=Counter(r[pos] for r in pairs.values())
        for label in labels:
            k=group+"_"+label
            assert base[k]==sums[label]
            base.setdefault(k,0)
    for label in WHO:
        ordered=[logs for t,who,logs in pairs.values() if t=="ordered" and who==label]
        assert base["ordered_"+label]==len(ordered) and base["valid_"+label]==ordered.count("both")
        base.setdefault("ordered_"+label,0)
        base.setdefault("valid_"+label,0)
        base.setdefault("account_"+label,0)
    for k in ("missing_key","task_duplicate","task_gap"):
        base.setdefault(k,0)
    return base,pairs


def admission(record):
    when,who,logs=record
    yield "all_pairs"
    if logs!="both":
        return
    yield "both"
    if when!="ordered":
        yield "excluded_time"
        return
    yield "ordered_both"
    yield "user_ordered_both" if who=="user" else "other_ordered_both"


def interval(groups):
    parts=[(v["n"],v["identified"]) for v in groups.values() if v["n"]]
    if len(parts)<10:
        return None,None
    rng=random.Random(2106)
    vals=[]
    for _ in range(5000):
        chosen=rng.choices(parts,k=len(parts))
        vals.append(sum(t for n,t in chosen)/sum(n for n,t in chosen))
    vals.sort()
    return round(vals[124],7),round(vals[4874],7)


def summarize(name,groups):
    agg=Counter()
    for g in groups.values():
        agg.update(g)
    n,k=agg["n"],agg["identified"]
    assert n==sum(agg[z] for z in STATES)
    assert 0<=agg["tool_link"]<=agg["id_link"]<=k
    assert agg["repeated_link"]<=agg["tool_link"]
    assert n==agg["candidate"]-sum(agg[z] for z in ("boundary","repeated","bad_start","gap"))
    lo,hi=interval(groups)
    return dict(frame=name,partitions=sum(g["n"]>0 for g in groups.values()),
        **{z:agg[z] for z in ("candidate","boundary","repeated","bad_start","gap","n",*STATES,
            "user_before_or_at","id_link","tool_link","repeated_link")},
        fraction=round(k/n,7) if n else None,lower95=lo,upper95=hi)


def blocks(pairs):
    records=[load(STASH/f"part_{i}.json") for i in PARTS]
    assert [r["partition"] for r in records]==list(PARTS)
    origin=min(r["origin"] for r in records)
    assert origin in (0,1)
    seen=Counter(key for r in records for key in r["blocks"])
    boundary={sid for r in records for sid in r["boundary"]}
    repeated={sid for r in records for sid in r["repeated"]}|{sid for sid,n in seen.items() if n>1}
    visited=set()
    flow=Counter(event_origin=origin,partitions=len(records),distinct_sessions=len(seen))
    by_frame={name:defaultdict(Counter) for name in FRAMES}
    for part in records:
        flow.update(part["counts"])
        for sid,(first,gap,kind,later,linked,user) in part["blocks"].items():
            assert re.fullmatch("[a-f0-9]{32}",sid) and kind in STATES
            assert 0<=linked<=later and (kind=="identified" or later==0)
            if sid in visited:
                continue
            visited.add(sid)
            why=("boundary" if sid in boundary else "repeated" if sid in repeated else "bad_start" if
                 first!=origin else "gap" if gap else "n")
            flow[why]+=1
            if sid not in pairs:
                continue
            for frame in admission(pairs[sid]):
                tally=by_frame[frame][part["partition"]]
                tally["candidate"]+=1
                tally[why]+=1
                if why!="n":
                    continue
                tally[kind]+=1
                tally["user_before_or_at"]+=int(user)
                tally["id_link"]+=later>0
                tally["tool_link"]+=linked>0
                tally["repeated_link"]+=linked>1
    assert sum(flow[k] for k in ("boundary","repeated","bad_start","gap","n"))==flow["distinct_sessions"]
    results=[summarize(name,by_frame[name]) for name in FRAMES]
    for field in ("candidate","n",*STATES,"id_link","tool_link","user_before_or_at"):
        assert results[1][field]==results[2][field]+results[5][field]
        assert results[2][field]==results[3][field]+results[4][field]
    return flow,results


def main():
    base,pairs=validate_pairs()
    flow,results=blocks(pairs)
    write("inventory",[dict(stage=k,n=v) for k,v in sorted(base.items())])
    write("coverage",[dict(stage=k,n=v) for k,v in sorted(flow.items())])
    write("proposals",results)
    print("Follow-up audit",base["followups"],"eligible frame",results[3]["n"],
          "identified",results[3]["identified"])


if __name__=="__main__":
    main()
