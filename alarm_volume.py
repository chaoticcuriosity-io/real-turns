"""Protocol 43B, part 1. No private records, inference or third-party packages."""
from collections import Counter,defaultdict
import csv
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent/"results"
KEYS=("swap","evidence")
MEASURES=("gained","lost","movement","both_ways","flips")
CYCLIC={"ABCD","BCDA","CDAB","DABC"}


def read(stem):
    with (HERE/(stem+".csv")).open("r",encoding="utf8",newline="") as src:
        return list(csv.DictReader(src))


def totals(gain,loss):
    assert gain>=0 and loss>=0
    movement=abs(gain-loss)
    both_ways=2*min(gain,loss)
    assert gain+loss==movement+both_ways
    return dict(gained=gain,lost=loss,movement=movement,both_ways=both_ways,flips=gain+loss)


def calculate():
    effects={(r["project"],r["reader"]):r for r in read("adjacent_effects")
             if r["part"]=="any" and r["family"]=="new"}
    pooled=defaultdict(Counter)
    groups=defaultdict(Counter)
    for row in read("adjacent_edges"):
        if row["assignment"] in CYCLIC:
            continue
        key=(row["project"],row["reader"])
        idx=(row["assignment"],row["meanings"])
        groups[key][idx]+=1
        target=pooled[key]
        target["edges"]+=1
        for col,prefix,column in (("swap","","after"),("evidence","evidence_","top")):
            a=int(row[prefix+"gained"])
            b=int(row[prefix+"lost"])
            assert a-b==int(row[column])-int(row["before"])
            assert 0<=b<=int(row["before"]) and 0<=a<=int(row[column])
            if col=="swap":
                assert int(row["both_alarms"])==int(row["before"])-b
            for k,v in totals(a,b).items():
                target[col+"_"+k]+=v
    assert len(effects)==len(pooled)==6 and set(effects)==set(pooled)
    data=[]
    for pair in sorted(effects):
        source=effects[pair]
        assert len(groups[pair])==480 and set(groups[pair].values())=={3}
        v=pooled[pair]
        assert v["edges"]==1440
        assert int(source["swap_changes"])==v["swap_flips"]
        assert int(source["evidence_changes"])==v["evidence_flips"]
        n=int(source["n"])
        assert n*v["edges"]==int(source["comparisons"])
        assert v["swap_gained"]==v["swap_lost"]
        data.append(dict(frame=pair[0],reader=pair[1],n=n,edges=v["edges"],
            **{f"{head}_{name}":v[f"{head}_{name}"] for head in KEYS for name in MEASURES}))
    return data


def check(write=False):
    data=calculate()
    if write:
        with (HERE/"capacity_volume.csv").open("w",encoding="utf8",newline="") as dst:
            w=csv.DictWriter(dst,fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    assert [{k:str(v) for k,v in r.items()} for r in data]==read("capacity_volume")
    print("Rebuilt every 0.50 alarm decomposition from public swap counts.")


if __name__=="__main__":
    assert sys.argv[1:] in ([],["--write"])
    check(sys.argv[1:]==["--write"])
