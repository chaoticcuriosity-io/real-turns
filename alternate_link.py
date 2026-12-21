"""Protocol 09C. Check one alternative non-personal machine key on the original partitions."""
from collections import Counter
import csv
from dataclasses import dataclass,field
from pathlib import Path
import sys

import pyarrow.parquet as pq

from linkage import Block,EVENT_FIELDS,PARTS,STASH,check,leaves,opaque
from linkage_analysis import admission,validate_pairs
from ranges import Remote
from sources import load,save

EXTENDED=EVENT_FIELDS+("data.callId",)
ALTERNATE=STASH/"alternative"
ALTERNATE.mkdir(exist_ok=True)
METRICS=("n","original","original_tool","alternate","alternate_tool","both","neither",
         "original_before","alternate_before","alternate_repeated")


@dataclass
class CheckBlock:
    base:Block=field(default_factory=Block)
    before:set=field(default_factory=set)
    alt_before:set=field(default_factory=set)
    alt:int=0
    tool:int=0

    def update(self,row):
        data=row["data"] or {}
        key=opaque(data.get("callId"))
        if self.base.found is not None:
            if key and self.base.token==key:
                self.alt+=1
                self.tool+=data.get("role")=="tool"
        self.base.consume(row)
        if self.base.found is None:
            self.before.add(opaque(data.get("tool_call_id")))
            self.alt_before.add(key)

    def counts(self):
        assert self.base.found=="identified" and self.base.token
        a=self.base.later>0
        b=self.alt>0
        return Counter(n=1,original=int(a),original_tool=int(self.base.linked>0),alternate=int(b),
            alternate_tool=int(self.tool>0),both=int(a and b),neither=int(not a and not b),
            original_before=int(self.base.token in self.before),alternate_before=int(self.base.token in self.alt_before),
            alternate_repeated=int(self.alt>1))


def frame(pairs):
    items=[load(STASH/f"part_{i}.json") for i in PARTS]
    seen=Counter(key for r in items for key in r["blocks"])
    edge={key for r in items for k in ("boundary","repeated") for key in r[k]}
    relevant={k for k,pair in pairs.items() if "user_ordered_both" in admission(pair)}
    out={}
    for part in items:
        out[part["partition"]]={k:v for k,v in part["blocks"].items()
            if k in relevant and k not in edge and seen[k]==1 and v[0]==0 and not v[1]}
    assert sum(len(v) for v in out.values())==4798
    return out


def read_partition(i,source,expected):
    out=ALTERNATE/f"compare_{i}.json"
    if out.exists():
        return
    r=Remote(source)
    pf=pq.ParquetFile(r,pre_buffer=False)
    paths=set(pf.schema.column(j).path for j in range(pf.metadata.num_columns))
    assert paths.issuperset(EXTENDED)
    result={k:CheckBlock() for k in expected}
    for batch in pf.iter_batches(columns=list(EXTENDED),batch_size=8192,use_threads=False):
        assert sorted(x.replace(".list.item.",".list.element.") for f in batch.schema
                      for x in leaves(f))==sorted(EXTENDED)
        for row in batch.to_pylist():
            sid=opaque((row["session"] or {}).get("id"))
            if sid in result:
                result[sid].update(row)
    groups={s:Counter() for s in ("user_marker","no_marker")}
    for sid,x in result.items():
        assert expected[sid]==x.base.result()
        if x.base.found=="identified":
            groups["user_marker" if x.base.user_role else "no_marker"].update(x.counts())
    save(out,dict(part=i,validated=len(result),byte_count=r.total,counts=groups))
    print("Validated partition",i,"blocks",len(result),flush=True)


def role_breakdown():
    """Post hoc split of cached strict-frame records. No new data access."""
    population=frame(validate_pairs()[1])
    z=Counter((v[2],v[5]) for rows in population.values() for v in rows.values())
    from linkage_analysis import STATES,write
    write("role",[dict(state=k,user_marker=z[k,True],no_marker=z[k,False]) for k in STATES])


def analyze():
    totals={s:Counter() for s in ("all","user_marker","no_marker")}
    checked=0
    for i in PARTS:
        item=load(ALTERNATE/f"compare_{i}.json")
        assert item["part"]==i
        checked+=item["validated"]
        for group,tally in item["counts"].items():
            assert group in ("user_marker","no_marker")
            totals[group].update(tally)
            totals["all"].update(tally)
    assert checked==4798 and totals["all"]["n"]==4455 and totals["all"]["original_tool"]==1
    output=[]
    for name,z in totals.items():
        assert z["original"]+z["alternate"]-z["both"]+z["neither"]==z["n"]
        assert z["alternate_tool"]<=z["alternate"] and z["original_tool"]<=z["original"]
        output.append(dict(grouping=name,**{k:z[k] for k in METRICS}))
    with (Path("results")/"linkage_alternative.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=output[0])
        w.writeheader()
        w.writerows(output)
    role_breakdown()
    print("Validated blocks",checked,"identified",totals["all"]["n"])


def main():
    if sys.argv[1:]==["--compute"]:
        meta=check()
        target=frame(validate_pairs()[1])
        for i in PARTS:
            read_partition(i,meta["agent_session_logs",i],target[i])
    elif sys.argv[1:]:
        raise SystemExit("Use --compute for projection, or no arguments for summaries.")
    analyze()


if __name__=="__main__":
    main()
