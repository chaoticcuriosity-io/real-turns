"""Protocol 41. Strictly bounded reconstruction and direct multiple-choice scoring.

No chat body or natural language answer is logged or written to disk.
"""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import gc
import itertools
import json
from pathlib import Path
import sys

import pyarrow.parquet as pq

from complete_menu import MAPPINGS,ALL,CYCLIC,MEANINGS,relabel
from completed import verify_weights
from direction_plan import FILE,digest
import direction_score as direction
from factorial import reader
from freeze import verify
from models import MODELS
from ranges import Remote
from sources import P,check,load,save,uid
import structure
import visibility
from wildchat import FIELDS

ROOT=P/"matched_chat"
ROOT.mkdir(exist_ok=True)
TASKS=("direction","other","structure")
READERS=("q1","phi")
VIEWS=("latest","earlier","full")
SIZES=(162,22,26)
DISPLAYS=tuple(itertools.product(MAPPINGS,ALL))
assert len(DISPLAYS)==576


def earlier():
    frames={task:load(mod.ROOT/"observations.json") for task,mod in
            zip(TASKS,(direction,visibility,structure),strict=True)}
    frames["other"]=[r for r in frames["other"] if r["kind"]=="direction"]
    assert tuple(map(len,frames.values()))==SIZES
    records=[r for frame in TASKS for r in frames[frame]]
    assert len(set(r["id"] for r in records))==len(records)
    assert len({(r["shard"],r["group"],r["row"]) for r in records})==len(records)
    assert not any(r.get("multiple_directives") for r in records)
    return frames


def identify():
    saved=load(FILE)
    disjoint=visibility.draw()
    assert digest(saved)==direction.PLAN and digest(disjoint)==visibility.PLAN
    work=defaultdict(lambda:defaultdict(list))
    for task,records in earlier().items():
        for r in records:
            k,g=r["shard"],r["group"]
            allowed=disjoint[k] if task=="other" else saved[k]["selected"]
            assert g in allowed and g not in saved[k]["pilot"]
            assert uid("group",k,g)==r["cluster"]
            work[k][g].append((task,r))
    reserve=sum(z["n_groups"]-len(z["pilot"])-len(z["selected"])-len(disjoint[k]) for k,z in saved.items())
    assert reserve==28
    return saved,work


def reread(job):
    k,f,items,size=job
    raw=Remote(f)
    parquet=pq.ParquetFile(raw,pre_buffer=False)
    assert parquet.num_row_groups==size
    selected={}
    for g in sorted(items):
        table=parquet.read_row_group(g,columns=FIELDS,use_threads=False)
        assert set(table.schema.field("conversation").type.value_type.names)=={"role","content","redacted","toxic"}
        assert table.num_rows==parquet.metadata.row_group(g).num_rows
        for task,r in items[g]:
            j=r["row"]
            row=table.column("conversation")[j].as_py()
            fn=structure.candidate if task=="structure" else direction.candidate
            result=fn(row,k,g,j,Counter())
            if result is None:
                raise ValueError("Recheck scope of prior sample")
            q,pair=result
            assert pair==[row[q["pos"]-2]["content"],row[q["pos"]]["content"]]
            if task=="other":
                q.update(kind="direction",ws_prev=len(row[q["pos"]-1]["content"].split()),
                         ws_next=len(row[q["pos"]+1]["content"].split()),
                         small_first=len(pair[0].split())<=8,small_last=len(pair[1].split())<=8)
            if json.loads(json.dumps(q))!=r:
                raise ValueError("Recheck prior measurement or eligibility")
            if visibility.CUE.search(pair[0]):
                assert task=="direction"
                continue
            assert task!="structure" or not structure.CUE.search(pair[0])
            selected[r["id"]]=pair
            del row
        del table
    return selected,len(items),raw.total


def prompt(task,r,texts):
    if task=="structure":
        q=next(s for k,s,letters in structure.prompts(texts,r["after"]) if k=="direct")
        payload=dict(chronological_users=texts,proposed_reply_sentences=r["after"]["sentence"][0],
                     proposed_reply_paragraphs=r["after"]["paragraph"][0])
    else:
        q=direction.prompt(texts,r["prev"],r["next"],"ABCD")
        payload=dict(chronological_users=texts,previous_reply_words=r["prev"],
                     proposed_reply_words=r["next"])
    assert json.loads(q.split("\n")[-2])==payload
    return q


def outcome(task,r):
    if task=="structure":
        check=[n==r["n"] for n in r["after"][r["unit"]]]
        assert len(check)==2 and check[0]==check[1]
        return check[0]
    assert r["correct"]==((r["next"]<r["prev"]) if r["mode"]=="shorter" else (r["next"]>r["prev"]))
    return r["correct"]


def meta(task,r):
    return dict(id=r["id"],frame=task,cluster=r["cluster"],met=outcome(task,r),
                kept=r["hit" if task=="structure" else "bm1_hit"])


def stable(file,data):
    if file.exists() and load(file)!=data:
        raise ValueError("Existing chat input or design changed")
    if not file.exists():
        save(file,data)


def acquire():
    saved,work=identify()
    source=check("wc")
    assert set(saved)==set(source)
    jobs=[(k,source[k],work[k],saved[k]["n_groups"]) for k in sorted(work)]
    pairs={}
    count=0
    size=0
    with ThreadPoolExecutor(3) as pool:
        for text_map,groups,n_bytes in pool.map(reread,jobs):
            pairs.update(text_map)
            count+=groups
            size+=n_bytes
            print("Checked chat groups",count,flush=True)
    records=[]
    bases={}
    for task,frame in earlier().items():
        for r in frame:
            if r["id"] not in pairs:
                assert task=="direction"
                continue
            pair=pairs[r["id"]]
            records.append(meta(task,r))
            bases[r["id"]]=[prompt(task,r,turns) for turns in ([pair[1]],[pair[0]],pair)]
    assert len(records)==len(bases)==len(pairs)
    assert len(records)<=sum(SIZES)
    stable(ROOT/"records.json",records)
    stable(ROOT/"groups.json",dict(groups=count,rows=sum(SIZES)))
    save(ROOT/"bytes.json",dict(fetched=size))
    return records,bases


def confirm():
    records=load(ROOT/"records.json")
    fixed=earlier()
    allow={r["id"] for r in records}
    expected=[meta(task,r) for task,frame in fixed.items() for r in frame
              if task!="direction" or r["id"] in allow]
    assert records==expected
    return records


def file(model,j,what):
    return ROOT/(model+"_"+str(j)+"_"+what+".json")


def prior(model,j):
    assignment,order=DISPLAYS[j]
    existing={}
    def add(frame,saved):
        for z in saved.values():
            key=(frame,z["hash"])
            if key in existing:
                assert existing[key]==z
            existing[key]=z
    if assignment in CYCLIC:
        r=CYCLIC.index(assignment)
        add("direction",load(direction.ROOT/f"menu_{model}_{r}_{order}.json"))
    if assignment=="ABCD":
        if order in ("ABCD","DCBA"):
            add("other",load(visibility.ROOT/f"{model}_cache.json"))
        if order in CYCLIC:
            add("structure",load(structure.ROOT/f"structure_{model}_cache.json"))
    return existing


def condition(model,j,records,bases,old):
    assignment,order=DISPLAYS[j]
    jobs={}
    keys=[]
    for r in records:
        task=r["frame"]
        record=[]
        for v,base in zip(VIEWS,bases[r["id"]],strict=True):
            text=relabel(base,order,assignment)
            assert base.rsplit("\n",2)[1:]==text.rsplit("\n",2)[1:]
            h=uid("v1",MODELS[model],text,MEANINGS,3072)
            record.append(h)
            if (task,h) in old:
                continue
            if task=="direction" and assignment in CYCLIC:
                assert v=="earlier" and r["kept"]
            elif task=="other":
                assert assignment!="ABCD" or order not in ("ABCD","DCBA")
            elif task=="structure":
                assert assignment!="ABCD" or order not in CYCLIC
            assert jobs.setdefault(h,text)==text
        assert len(set(record))==3
        keys.append(record)
    return jobs,keys


def recover(model,j,records,old=None):
    old=prior(model,j) if old is None else old
    keys=load(file(model,j,"links"))
    newly=load(file(model,j,"scores"))
    assert len(keys)==len(records)
    needed=set()
    found=[]
    for r,hashed in zip(records,keys,strict=True):
        assert len(hashed)==len(set(hashed))==3
        values=[]
        for h in hashed:
            if (r["frame"],h) in old:
                z=old[r["frame"],h]
            else:
                needed.add(h)
                z=newly[h]
            assert z["hash"]==h and not set(z)-set("hash tokens choice p abstain mass".split())
            assert not z["p"] or set(z["p"])==set(MEANINGS) and abs(sum(z["p"].values())-1)<1e-5
            values.append(z)
        found.append(values)
    assert needed==set(newly)
    return found,len(newly),sum((r["frame"],h) in old for r,row in zip(records,keys) for h in row)


def smoke(model,records,bases):
    # Confirm every comparable historical display, including those not used
    # for the actual four-call decision. No model runs in this check.
    total=0
    for j in range(96):
        old=prior(model,j)
        _,keys=condition(model,j,records,bases,old)
        total+=sum((r["frame"],h) in old for r,row in zip(records,keys) for h in row)
    assert total
    print("Verified historical input hashes",model,flush=True)


def run(model,records,bases):
    verify_weights(model)
    engine=reader(model)
    for j in range(len(DISPLAYS)):
        old=prior(model,j)
        jobs,links=condition(model,j,records,bases,old)
        stable(file(model,j,"links"),links)
        path=file(model,j,"scores")
        if jobs:
            engine.run([(h,text,MEANINGS) for h,text in jobs.items()],path)
        else:
            stable(path,{})
        recover(model,j,records,old)
        if j%12==11:
            print("Direction checks",model,j+1,"of",len(DISPLAYS),flush=True)
    torch=engine.torch
    del engine
    gc.collect()
    torch.cuda.empty_cache()


def main():
    verify()
    if sys.argv[1:]==["--plan"]:
        _,work=identify()
        print("Existing chat rows",sum(SIZES),"groups",sum(map(len,work.values())))
        for model in READERS:
            assert all(len(prior(model,j)) for j in range(96))
    elif sys.argv[1:] in (["--compute"],["--verify-source"]):
        records,bases=acquire()
        try:
            for model in READERS:
                smoke(model,records,bases)
            for model in READERS:
                if sys.argv[1]=="--compute":
                    run(model,records,bases)
                else:
                    for j in range(len(DISPLAYS)):
                        jobs,keys=condition(model,j,records,bases,prior(model,j))
                        if file(model,j,"links").exists():
                            assert load(file(model,j,"links"))==keys
                    print("Verified displays",model,flush=True)
        finally:
            bases.clear()
    else:
        raise SystemExit("Specify --plan, --compute or --verify-source")


if __name__=="__main__":
    main()
