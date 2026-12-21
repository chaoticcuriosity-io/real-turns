"""Protocol 35B. Reuse only the stored count-task responses and measurements."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import csv

from freeze import verify
from sources import load,save
from structure import CHECKPOINTS,ROOT,SUBJECTS
from structure_analysis import average,measure,reader_data,read,SELECTORS,WH

BUDGET=6
PAIRS={"any":(),"unit":("unit",),"target":("unit","n")}


def comparisons(rows,values):
    positives=[i for i,r in enumerate(rows) if r["agreed"]=="fail"]
    negatives=[i for i,r in enumerate(rows) if r["agreed"]=="meet"]
    assert len(positives)==7 and len(negatives)==19 and len(rows)==len(values)==26
    result=[]
    for kind,keys in PAIRS.items():
        pairs=[(i,j) for i,j in product(positives,negatives) if all(rows[i][k]==rows[j][k] for k in keys)]
        yes=sum(values[i]>values[j] for i,j in pairs)
        no=sum(values[i]<values[j] for i,j in pairs)
        ties=sum(values[i]==values[j] for i,j in pairs)
        assert yes+no+ties==len(pairs)
        f,m=len({i for i,j in pairs}),len({j for i,j in pairs})
        safe=min(f,m)>1
        result.append(dict(subset=kind,failures=f,matches=m,pairs=len(pairs),wins=yes if safe else None,
            ties=ties if safe else None,losses=no if safe else None,
            concordance=round((yes+.5*ties)/len(pairs),7) if safe else None))
    assert result[0]["pairs"]==133
    return result


def rank(rows,values):
    cutoff=sorted(values,reverse=True)[BUDGET-1]
    fixed=sum(z>cutoff for z in values)
    tied=values.count(cutoff)
    need=BUDGET-fixed
    base=sum(z>cutoff and r["agreed"]=="fail" for z,r in zip(values,rows))
    more=sum(z==cutoff and r["agreed"]=="fail" for z,r in zip(values,rows))
    x=base+more*need/tied
    low=base+max(0,need-(tied-more))
    high=base+min(need,more)
    assert 0<=low<=x<=high<=BUDGET
    # Check both extremal orders by sorting the same observations.
    points=[(z,r["agreed"]=="fail") for z,r in zip(values,rows)]
    for sign,target in ((1,high),(-1,low)):
        top=sorted(points,key=lambda p:(p[0],sign*p[1]),reverse=True)[:BUDGET]
        assert sum(a[1] for a in top)==target
    return dict(n=len(rows),budget=BUDGET,cutoff_tie=tied,minimum=low,expected=round(x,7),maximum=high)


def record(data,rows,reader,view,order,values,verdicts=None):
    tag=dict(reader=reader,view=view,display=order)
    flags,hits=None,None
    if verdicts:
        flags=verdicts.count("fail")
        hits=sum(a==r["agreed"]=="fail" for a,r in zip(verdicts,rows))
    data["rank"].append(dict(**tag,**rank(rows,values),flags=flags,hits=hits))
    for part in comparisons(rows,values):
        data["pairs"].append(dict(**tag,**part))


def controls(data,rows):
    record(data,rows,"control","uniform","fixed",[0]*len(rows))
    for unit in ("sentence","paragraph"):
        for trend,sign in (("ascending",-1),("descending",1)):
            values=[sign*r["after"][unit][0] for r in rows]
            record(data,rows,"control",unit+"_"+trend,"fixed",values)
    dist=[abs(r["after"][r["unit"]][0]-1) for r in rows]
    for name,values in (("unit_one",[int(z>0) for z in dist]),("unit_distance",dist),
                        ("definition",[int(r["agreed"]=="fail") for r in rows])):
        record(data,rows,"control",name,"fixed",values)


def compare_methods(rows,model):
    cache=load(ROOT/("structure_"+model+"_cache.json"))
    ids=load(ROOT/(model+"_links.json"))
    for r in rows:
        for view in SUBJECTS:
            raw={k:[cache[q] for q in keys] for k,keys in ids[r["id"]][view].items()}
            current=r["answers"][view]
            assert read(r,raw,current["visible"])==current
            tests={"average":current.copy()}
            for i,j in product(range(2),repeat=2):
                group=dict(direct=raw["direct"],unit=[raw["unit"][i]],number=[raw["number"][j]])
                tests[f"unit{i}_count{j}"]=read(r,group,current["visible"])
            z=list(tests.values())[1:]
            decisions={d["read_first"] for d in z}
            tests["unanimous"]=dict(read_first=next(iter(decisions)) if len(decisions)==1 else WH,
                visible=current["visible"],both=all(d["both"] for d in z))
            current["tests"]=tests
            singles=[]
            for item in raw["direct"]:
                a,p=average([item])
                singles.append((p["B"],{"A":"meet","B":"fail"}.get(a,WH)))
            current["single"]=singles
            assert current["prob"]==sum(p for p,v in singles)/4
        assert r["answers"]["bm1"] is r["answers"]["latest" if r["hit"] else "earlier"]


def parsed(rows,view,mode):
    c=Counter()
    for r in rows:
        v=r["answers"][view]["tests"][mode]
        a=v["read_first"]
        target=r["agreed"]
        c["detected"]+=a==target=="fail"
        c["false_alarm"]+=a=="fail" and target=="meet"
        c["accepted_miss"]+=a=="meet" and target=="fail"
        c["withheld"]+=a==WH
        c["correct"]+=a==target
        if v["visible"]:
            c["visible"]+=1
            c["fields"]+=v["both"]
            c["exact"]+=a==target and v["both"]
            c["other_correct"]+=a==target and not v["both"]
            if mode!="unanimous":
                assert not v["both"] or a==target
    assert c["visible"]!=1
    assert sum(c[k] for k in ("correct","false_alarm","accepted_miss","withheld"))==len(rows)
    return dict(n=len(rows),**{k:c[k] for k in "detected false_alarm accepted_miss withheld correct visible".split()},
                **{k:c[k] if c["visible"] else None for k in ("fields","exact","other_correct")})


def main():
    verify()
    rows,flow=measure()
    assert len(rows)==26 and all(r["agreed"] in ("meet","fail") for r in rows)
    data=defaultdict(list)
    controls(data,rows)
    for model in CHECKPOINTS:
        frame,_=reader_data(rows,model)
        assert len(frame)==len(rows)
        compare_methods(frame,model)
        for view in SELECTORS:
            entries=[r["answers"][view] for r in frame]
            probs=[r["prob"] for r in entries]
            record(data,frame,model,view,"average",probs,[r["direct"] for r in entries])
            for mode in entries[0]["tests"]:
                data["fields"].append(dict(reader=model,view=view,display=mode,**parsed(frame,view,mode)))
            if view=="latest":
                for j in range(4):
                    scores,verdicts=zip(*(v["single"][j] for v in entries))
                    record(data,frame,model,view,"cycle"+str(j),scores,verdicts)
    assert {k:len(v) for k,v in data.items()}==dict(rank=40,pairs=120,fields=96)
    save(ROOT/"controls.json",dict(data))
    for name,group in data.items():
        with Path("results","shape_"+name+".csv").open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=group[0],lineterminator="\n")
            w.writeheader()
            w.writerows(group)
    print("Checked control rankings, both tie extremes, pair coverage and single-order choices.")


if __name__=="__main__":
    main()
