"""Protocol 09B. Count machine keys only in event shards. No text or roles."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import sys

import pyarrow.compute as pc
import pyarrow.parquet as pq

from linkage import STASH,REV,check,leaves,opaque
from linkage_analysis import validate_pairs
from ranges import Remote
from sources import load,save

KEYS=STASH/"keys"
KEYS.mkdir(exist_ok=True)
METADATA=("id","session_index","task.id","log_found")
MARKER=("session.id",)


def columns(source,fields):
    """Enforce an allowlist before and after projection."""
    assert fields in (METADATA,MARKER)
    stream=Remote(source)
    pf=pq.ParquetFile(stream,pre_buffer=False)
    names=set(pf.schema.column(i).path for i in range(pf.metadata.num_columns))
    assert names.issuperset(fields)
    data=pf.read(columns=list(fields),use_threads=False)
    assert data.num_rows==pf.metadata.num_rows
    assert sorted(x for f in data.schema for x in leaves(f))==sorted(fields)
    return data,stream.total


def partition(item):
    i,source=item
    path=KEYS/f"keys_{i}.json"
    if path.exists():
        saved=load(path)
        assert saved["revision"]==REV and saved["sha256"]==source["digest"] and saved["part"]==i
        return
    data,nbytes=columns(source,MARKER)
    keys=pc.struct_field(data.column("session"),"id")
    distinct=pc.unique(keys).to_pylist()
    codes=sorted(opaque(x) for x in distinct if x)
    assert len(codes)==len(set(codes))
    invalid=keys.null_count+int(pc.sum(pc.equal(keys,"")).as_py() or 0)
    save(path,dict(revision=REV,sha256=source["digest"],part=i,rows=len(keys),nulls=invalid,
                   byte_count=nbytes,keys=codes))
    if i%10==0:
        print("Key projection",i,"of 505",flush=True)


def session_flags(meta):
    target=KEYS/"flags.json"
    if target.exists():
        return
    flags={}
    tasks=defaultdict(dict)
    byte_count=0
    for i in range(3):
        data,nbytes=columns(meta["agent_sessions",i],METADATA)
        byte_count+=nbytes
        for r in data.to_pylist():
            sid,task=opaque(r["id"]),opaque((r["task"] or {}).get("id"))
            assert sid and task and sid not in flags and r["session_index"] not in tasks[task]
            assert type(r["log_found"]) is bool
            flags[sid]=r["log_found"]
            tasks[task][r["session_index"]]=sid
    assert len(tasks)==353432 and len(flags)==635886
    links={v[1]:v[0] for v in tasks.values() if len(v)>1 and sorted(v)==list(range(len(v)))}
    save(target,dict(revision=REV,byte_count=byte_count,flags=flags,links=links))
    print("Metadata joins verified",len(links),flush=True)


def acquire():
    meta=check()
    session_flags(meta)
    jobs=[(i,meta["agent_session_logs",i]) for i in range(505)]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(partition,jobs))


def write(name,rows):
    with (Path("results")/("presence_"+name+".csv")).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def analysis():
    base,pairs=validate_pairs()
    facts=load(KEYS/"flags.json")
    links,flags=facts["links"],facts["flags"]
    assert facts["revision"]==REV and links.keys()==pairs.keys()
    assert len(flags)==base["sessions"] and sum(flags.values())==base["log_found"]
    assert all(re.fullmatch("[0-9a-f]{32}",k) for k in flags)
    coverage=Counter()
    stats=Counter(session_projection_bytes=facts["byte_count"])
    for i in range(505):
        r=load(KEYS/f"keys_{i}.json")
        assert r["revision"]==REV and r["part"]==i and 0<=r["nulls"]<=r["rows"]
        assert sorted(set(r["keys"]))==r["keys"] and all(re.fullmatch("[0-9a-f]{32}",k) for k in r["keys"])
        stats["event_rows"]+=r["rows"]
        stats["null_event_keys"]+=r["nulls"]
        stats["event_projection_bytes"]+=r["byte_count"]
        stats["partitions"]+=1
        coverage.update(r["keys"])
    assert stats["event_rows"]==75631136 and stats["partitions"]==505
    stats.update(distinct_event_keys=len(coverage),sessions=len(flags),reported_sessions_with_logs=624668,
        split_keys=sum(n>1 for n in coverage.values()),orphan_keys=len(coverage.keys()-flags.keys()),
        session_keys_with_rows=len(coverage.keys()&flags.keys()),flag_true=sum(flags.values()),
        duplicate_session_keys=base["repeated_session_keys"])
    found=Counter((v,k in coverage) for k,v in flags.items())
    write("inventory",[dict(stage=k,n=v) for k,v in sorted(stats.items())])
    write("flags",[dict(log_found=int(marked),has_rows=int(rows),sessions=found[marked,rows])
           for marked in (True,False) for rows in (True,False)])
    rows=[]
    for label in ("all_pairs","ordered_both","user_ordered_both"):
        histories=Counter()
        for sid,(when,who,status) in pairs.items():
            if label!="all_pairs" and (when!="ordered" or status!="both"):
                continue
            if label=="user_ordered_both" and who!="user":
                continue
            past=links[sid]
            assert past in flags and sid in flags and past!=sid
            assert (flags[sid] and flags[past])==(status=="both")
            histories[past in coverage,sid in coverage]+=1
        rows.append(dict(frame=label,n=sum(histories.values()),both=histories[True,True],
            only_prior=histories[True,False],only_current=histories[False,True],neither=histories[False,False]))
    write("pairs",rows)
    print("Complete event-key join",stats["session_keys_with_rows"],"of",len(flags),flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--compute"]:
        acquire()
    elif sys.argv[1:]:
        raise SystemExit("Use --compute to project. Without arguments, only rebuild counts.")
    analysis()
