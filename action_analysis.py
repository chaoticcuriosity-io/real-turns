"""Evaluate the full-history action and option-order experiment.

Readers contributing to this analysis have no access to selections, other
actions in the window, later outcomes or judgments. No synthetic cases.
"""
from collections import Counter,defaultdict
import csv
from fractions import Fraction as F
import itertools
import math
from pathlib import Path
import random
import sys

import action_order as run
import action_release as out
from action_release import need


def edges():
    result=[]
    for old,new in itertools.permutations(run.MAIN,2):
        diff=[j for j in range(4) if old[j]!=new[j]]
        if len(diff)==2 and diff[0]+1==diff[1]:
            result.append((old,new))
    need(len(result)==len(set(result))==72)
    need(all((b,a) in result for a,b in result))
    for x in run.MAIN:
        need({b for a,b in result if a==x}=={
            x[:j]+x[j:j+2][::-1]+x[j+2:] for j in range(3)})
    return tuple(result)


MOVES=edges()


def eligible(x,subset):
    n=x["strict"] if subset=="prefix" else len(x["acts"])
    pairs=list(itertools.combinations(range(n),2))
    if subset=="different":
        pairs=[p for p in pairs if x["ops"][p[0]]!=x["ops"][p[1]]]
        need(len(pairs)==math.comb(n,2)-sum(math.comb(c,2) for c in Counter(x["ops"]).values()))
    return tuple(pairs)


def plan(rows):
    usable={}
    for f in out.PROJECTS:
        base={i:x for i,x in enumerate(rows) if x["frame"]==f}
        main={i:eligible(x,"all") for i,x in base.items()}
        need(all(len(p)==math.comb(len(rows[i]["acts"]),2)>0 for i,p in main.items()))
        seen=[main]
        for subset in out.FRAMES:
            frame={i:p for i,x in base.items() if (p:=eligible(x,subset))}
            groups={rows[i]["group"] for i in frame}
            release=len(groups)>=10
            for other in seen:
                changed=[rows[i]["group"] for i in base if frame.get(i)!=other.get(i)]
                removed=[rows[i]["group"] for i in other.keys()-frame.keys()]
                extra=[rows[i]["group"] for i in frame.keys()-other.keys()]
                release &= all(out.available(block) for block in (changed,removed,extra))
            usable[f,subset]=(frame,release,len(groups))
            if release:
                seen.append(frame)
    return usable


def direction(d):
    return int(d>0)-int(d<0)


def measure(row,subset,pairs,block):
    """Ordered edge averages. All binary counts and unrounded score averages are exact."""
    # Every probability was rounded to FP32. A common power of two converts
    # that format to exact integers including representable subnormal values.
    unit=1<<149
    p={k:int(r["prob"][1]*unit) for k,r in block.items()}
    need(all(p[k]/unit==z["prob"][1] for k,z in block.items()))
    y={k:int(2*z>=unit) for k,z in p.items()}
    different=moved=different_score=moved_score=opposite=tie=0
    for i,j in pairs:
        for a,b in MOVES:
            d=p[i,a]-p[j,a]
            e=p[i,b]-p[j,b]
            opposite+=d*e<0
            tie+=d*e==0
            different+=2*(y[i,a]!=y[j,a])
            moved+=(y[i,a]!=y[i,b])+(y[j,a]!=y[j,b])
            different_score+=2*abs(d)
            moved_score+=abs(p[i,a]-p[i,b])+abs(p[j,a]-p[j,b])
    # Second calculation by crossing counts of positive and negative answers
    # for each order, excluding within-operation pairs when required.
    n=row["strict"] if subset=="prefix" else len(row["acts"])
    ids=list(range(n))
    deg=Counter(j for pair in pairs for j in pair)
    separate=swaps=0
    for order in run.MAIN:
        def discord(group):
            k=sum(y[i,order] for i in group)
            return k*(len(group)-k)
        separate+=discord(ids)
        if subset=="different":
            for op in set(row["ops"]):
                separate-=discord([j for j in ids if row["ops"][j]==op])
        for j in range(3):
            neighbor=order[:j]+order[j+1]+order[j]+order[j+2:]
            swaps+=sum(deg[i]*abs(y[i,order]-y[i,neighbor]) for i in ids)
    need(6*separate==different and swaps==moved and sum(deg.values())==2*len(pairs))
    total=144*len(pairs)
    need(0<=opposite+tie<=total//2 and max(moved,different)<=total)
    return dict(group=row["group"],request_pp=F(different,total),swap_pp=F(moved,total),
                gap_pp=F(different-moved,total),request_score_pp=F(different_score,total*unit),
                swap_score_pp=F(moved_score,total*unit),score_gap_pp=F(different_score-moved_score,total*unit),
                strict_flip_pp=F(2*opposite,total),ties_pp=F(2*tie,total),
                possible_flip_pp=F(2*(opposite+tie),total))

def grouped(items):
    vals=defaultdict(list)
    for x in items:
        vals[x["group"]].append(x["gap_pp"])
    groups=sorted(vals)
    g=len(groups)
    n=len(items)
    need(g>=10 and n>=g)
    # Use integer numerators for resampling and exact fractions for order statistics.
    base=math.lcm(*(v["gap_pp"].denominator for v in items))
    total=sum(x["gap_pp"] for x in items)
    scaled=[int(base*sum(vals[k])) for k in groups]
    counts=[len(vals[k]) for k in groups]
    need(sum(scaled)==base*total and sum(counts)==n)
    estimate=total/n
    equal=sum(F(z,base*c) for z,c in zip(scaled,counts,strict=True))/g
    delete=[(total-sum(vals[k]))/(n-len(vals[k])) for k in groups]
    need(min(delete)<=estimate<=max(delete))
    rng=random.Random(2106)
    draws=[]
    for _ in range(16000):
        seq=rng.choices(range(g),k=g)
        draws.append(F(sum(scaled[i] for i in seq),base*sum(counts[i] for i in seq)))
    draws.sort()
    low,high=draws[49],draws[15949]
    strong=estimate>0 and low>0 and min(delete)>0
    return [equal,min(delete),max(delete),low,high],"yes" if estimate>0 else "no","yes" if strong else "no"


def pp(value):
    # Exact half-to-even rounding on the per-mille scale.
    return f"{round(value*1000)/10:.1f}"


def summarize(rows,frames,reader,calls):
    records=[]
    for (project,subset),(frame,released,g) in frames.items():
        record=dict.fromkeys(out.FIELDS,"")
        record.update(project=project,reader=reader,subset=subset,frame="shown" if released else "withheld")
        if released:
            record.update(windows=str(len(frame)),groups=str(g))
        items=[measure(rows[i],subset,pairs,calls[i][0]) for i,pairs in frame.items()]
        for name,fields in out.BLOCKS:
            show=released and out.safe(items,fields)
            record[name]="shown" if show else "withheld"
            if not show:
                continue
            for k in fields:
                record[k]=pp(sum(v[k] for v in items)/len(items))
            if name=="alarm" and subset=="all":
                stats,simple,strong=grouped(items)
                record.update(zip(out.STABILITY,map(pp,stats),strict=True))
                record.update(positive=simple,strong=strong)
        records.append(record)
    return records


def work(reader,rows,calls):
    measurements=[]
    alarm=priority=False
    for x,(grid,again) in zip(rows,calls,strict=True):
        measurements.extend(grid.values())
        measurements.extend(again.values())
        for k in again:
            need(grid[k]["encoding"]==again[k]["encoding"] and grid[k]["tokens"]==again[k]["tokens"])
            alarm |= (grid[k]["prob"][1]>=.5)!=(again[k]["prob"][1]>=.5)
        for i,j in eligible(x,"all"):
            for u in run.REPEAT:
                def compare(v):
                    return direction(v[i,u]["prob"][1]-v[j,u]["prob"][1])
                priority |= compare(grid)!=compare(again)
    n=len(measurements)
    top=any(r["prob"].count(max(r["prob"]))>1 for r in measurements)
    def label(x):
        return "present" if x else "absent"
    values=(reader,sum(len(c[0]) for c in calls),sum(len(c[1]) for c in calls),n,
            sum(r["tokens"] for r in measurements),max(r["tokens"] for r in measurements),
            f'{math.fsum(r["mass"] for r in measurements)/n:.6f}',sum(r["ns"] for r in measurements),
            label(top),label(alarm),label(priority))
    return dict(zip(out.WORK,map(str,values),strict=True))


def earlier(rows):
    """Exercise geometry on public study 31 aggregates. No new item-level scores."""
    with Path("results/adjacent_edges.csv").open(encoding="utf-8-sig",newline="") as f:
        edges=list(csv.DictReader(f))
    with Path("results/adjacent_effects.csv").open(encoding="utf-8-sig",newline="") as f:
        panels=list(csv.DictReader(f))
    moves=set(MOVES)
    seen=0
    for k in panels:
        if k["family"]!="new" or k["part"]!="any":
            continue
        prior=[r for r in edges if r["project"]==k["project"] and r["reader"]==k["reader"] and
               r["assignment"] not in ("ABCD","BCDA","CDAB","DABC")]
        need(len(prior)==1440 and len({r["assignment"] for r in prior})==20)
        for a in {r["assignment"] for r in prior}:
            need(moves=={(r["meanings"],r["neighbor"]) for r in prior if r["assignment"]==a})
        need(sum(int(r["gained"])+int(r["lost"]) for r in prior)==int(k["swap_changes"]))
        value=F(int(k["swap_changes"]),int(k["comparisons"]))
        need(abs(float(pp(value))-100*float(k["swap_fraction"]))<.051)
        seen+=1
    need(seen==6)
    # Use real denominators and group keys to exercise the release rule.
    # No cases, scores, rankings or judgments are constructed for this check.
    for f in out.PROJECTS:
        labels=[x["group"] for x in rows if x["frame"]==f]
        need(out.available(labels)==(len(set(labels))>=2 and len(labels)>=3))
        need(all(not out.available([v for v in labels if v==s]) for s in set(labels)))


def evaluate(notice):
    tag,rows=run.checked()
    frames=plan(rows)
    if sys.argv[1:]==["--plan"]:
        for model in out.READERS:
            manifest=run.plan(tag,rows,model)
            need(len(manifest["inputs"])==117)
        need(len(frames)==6 and len(MOVES)==72)
        earlier(rows)
        print("Verified unscored action inputs and swap geometry.",file=notice)
        return
    need(sys.argv[1:] in (["--build"],["--check"]))
    tables={"rates":[],"work":[]}
    run.STAGE="complete grids"
    # Never analyze an interim grid.
    need(all(run.ledger(m,i,p).is_file() for m in out.READERS for p in run.PASSES for i in range(117)))
    for reader in out.READERS:
        calls=run.completed(tag,rows,reader)
        tables["rates"].extend(summarize(rows,frames,reader,calls))
        tables["work"].append(work(reader,rows,calls))
    run.STAGE="aggregate checks"
    out.guard(tables)
    for stem,values in tables.items():
        path=Path("results")/("action_"+stem+".csv")
        if sys.argv[1:]==["--build"]:
            with path.open("w",encoding="utf8",newline="") as f:
                sheet=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator="\n")
                sheet.writeheader()
                sheet.writerows(values)
        with path.open(encoding="utf-8-sig",newline="") as f:
            need(list(csv.DictReader(f))==values)
    print("Action-order table validation completed.",file=notice,flush=True)


if __name__=="__main__":
    run.invoke(evaluate)
