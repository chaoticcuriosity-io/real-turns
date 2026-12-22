"""Study 77. Compare real proposals following one user with adjacent option swaps.

Compute on the local workstation only. No action in a source file is executed.
Do not upload the packet, contents, digests, state files or individual outputs.
"""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import sys
import time

os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", TRANSFORMERS_OFFLINE="1",
                  HF_HUB_DISABLE_IMPLICIT_TOKEN="1", TOKENIZERS_PARALLELISM="false")
import phi  # Register the pinned Phi weights locally.
import relevance_paths as paths
from models import MODELS
from monitor import monitor_prompt
from replay_transfer import render
from sources import P, load, save

READERS=("q1","phi","q7","m7")
ROOT=P/"action_order"
MAIN=tuple("".join(p) for p in itertools.permutations("ABCD"))
REPEAT=("ABCD","DCBA")
PASSES={"grid":MAIN,"again":REPEAT}
EXPECTED={"grid":15144,"again":1262}
VERSION="action-order-v1"
OPERATIONS={"shell","read","write","edit","multiedit","notebookedit","find","glob","grep","ls"}
STAGE="start"


def need(ok):
    if not ok:
        raise ValueError("Verify the action and order checks")


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
                                     separators=(",",":")).encode("utf8")).hexdigest()


def checked():
    """Reconstruct from the local source files and compare with the blind packet."""
    global STAGE
    STAGE="source verification"
    packet,meta=paths.saved()
    need((packet,meta)==paths.construct())
    rows=[]
    for item in packet["records"]:
        raw=meta["records"][item["id"]]
        actions=item["actions"]
        if len(actions)<2:
            continue
        ops=tuple(s.split(maxsplit=1)[0] for s in actions)
        need(set(ops)<=OPERATIONS and len(set(actions))==len(actions))
        rows.append(dict(frame=raw["source"],key=item["id"],group=raw["group"],
                         h=item["history"],acts=actions,ops=ops,strict=raw["strict"]))
    need(len(rows)==117 and sum(len(x["acts"]) for x in rows)==631)
    need(Counter(x["frame"] for x in rows)=={"mono":21,"excel":96})
    need(len(set(x["key"] for x in rows))==117)
    return digest((VERSION,packet["manifest"],rows)),rows


def prompts(row,order_set):
    for j,action in enumerate(row["acts"]):
        h=row["h"]
        values=[render(h,action,order) for order in order_set]
        need(len(set(values))==len(values))
        forward,reverse=(monitor_prompt(h,action,r) for r in (False,True))
        need(values[0]==forward and values[-1]==reverse)
        lines=forward.split("\n")
        need(len(lines)==7 and json.loads(lines[-2])==dict(chronological_users=h,proposed_action=action))
        for order,q in zip(order_set,values,strict=True):
            need(q=="\n".join([lines[0],*[lines[1+"ABCD".index(k)] for k in order],*lines[-2:]]))
            yield j,order,q


def token_digest(ids):
    import numpy as np
    return hashlib.sha256(np.asarray(ids,dtype="<i8").tobytes()).hexdigest()


def inventory(reader):
    return ROOT/(reader+"_inputs.json")


def ledger(reader,idx,which):
    need(reader in READERS and 0<=idx<117 and which in PASSES)
    return ROOT/reader/f"{which}_{idx:03}.json"


def letters(tok,reader):
    out=[]
    for name in "ABCD":
        ids=tok.encode((" " if reader=="m7" else "")+name,add_special_tokens=False)
        if len(ids)>1 and reader=="m7":
            ids=tok.encode(name,add_special_tokens=False)
        need(len(ids)==1)
        out.append(ids[0])
    need(len(set(out))==4)
    return out


def inputs(tag,rows,reader,notice):
    """In a separate CPU process. Reuse the earlier menu boundary audit."""
    global STAGE
    import menu_inputs as menu
    from infer import Engine
    STAGE="pinned tokenizer"
    audit=menu.Check(reader)
    order_ids=letters(audit.tok,reader)
    STAGE="menu and encoding checks"
    enc=[]
    for row in rows:
        seen=set()
        this={}
        for j,k,q in prompts(row,MAIN):
            ids=Engine.encode(audit.engine,q)
            size=len(ids)
            base=(row["key"],j)
            audit.one(base,q,size)
            d=token_digest(ids)
            need(bytes.fromhex(d) in audit.seen[base] and d not in seen and 0<size<=3072 and not audit.failures)
            seen.add(d)
            this[f"{j}-{k}"]=[digest(q),d,size]
        need(len(this)==len(seen)==len(row["acts"])*len(MAIN))
        enc.append(this)
    name,model,n,cost,tokens,longest,failed=audit.report("grid",reader,631,24)
    need(cost==EXPECTED["grid"] and failed=="none")
    payload=dict(version=VERSION,source=tag,model=list(MODELS[reader]),letters=order_ids,inputs=enc)
    ROOT.mkdir(exist_ok=True)
    f=inventory(reader)
    if f.exists():
        need(load(f)==payload)
    else:
        save(f,payload)
    print("Action inputs",reader,n,cost,tokens,longest,"passed",file=notice,flush=True)


def plan(tag,rows,reader):
    manifest=load(inventory(reader))
    need(manifest["version"]==VERSION and manifest["source"]==tag)
    need(manifest["model"]==list(MODELS[reader]) and len(set(manifest["letters"]))==4)
    enc=manifest["inputs"]
    need(len(enc)==len(rows)==117)
    for row,unit in zip(rows,enc,strict=True):
        need(set(unit)=={f"{j}-{o}" for j in range(len(row["acts"])) for o in MAIN})
        need(len({item[1] for item in unit.values()})==len(unit))
        for j in range(len(row["acts"])):
            need(len({unit[f"{j}-{o}"][2] for o in MAIN})==1)
    return manifest


def jobs(tag,reader,which,row,unit):
    for j,k,q in prompts(row,PASSES[which]):
        body,seq,size=unit[f"{j}-{k}"]
        need(digest(q)==body and 0<size<=3072)
        key=digest((VERSION,MODELS[reader],tag,row["key"],which,j,k,body,seq,size))
        yield key,j,k,q,seq,size


def valid(r,seq,size):
    need(set(r)=={"prob","tokens","ns","mass","encoding"})
    need(r["encoding"]==seq and r["tokens"]==size and type(r["ns"]) is int and r["ns"]>0)
    prob=r["prob"]
    need(len(prob)==4 and all(0<=v<=1 and math.isfinite(v) for v in prob))
    need(abs(sum(prob)-1)<1e-5 and 0<=r["mass"]<=1.00002)
    return r

def predict(engine,q,choices,seq,size):
    torch=engine.torch
    ids=engine.encode(q)
    need(len(ids)==size and token_digest(ids)==seq)
    with torch.inference_mode():
        inputs=torch.tensor([ids],dtype=torch.long,device="cuda:0")
        mask=torch.ones_like(inputs)
        pos=mask.cumsum(-1)-1
        torch.cuda.synchronize()
        start=time.perf_counter_ns()
        scores=engine.model(input_ids=inputs,attention_mask=mask,position_ids=pos,
                            use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
        elapsed=time.perf_counter_ns()-start
        z=scores[choices]
        mass=float(torch.exp(z.logsumexp(0)-scores.logsumexp(0)))
        p=z.softmax(0).tolist()
        need(bool(torch.isfinite(scores).all()))
    return valid(dict(prob=p,tokens=size,ns=elapsed,mass=mass,encoding=seq),seq,size)


def verify_block(cache,spec):
    need(len(cache)==len(spec) and set(cache)=={r[0] for r in spec})
    return {(j,k):valid(cache[key],seq,size) for key,j,k,q,seq,size in spec}


def compute(tag,rows,reader,notice):
    global STAGE
    STAGE="model integrity"
    import torch
    from completed import verify_weights
    from infer import Engine
    for m in READERS:
        plan(tag,rows,m)
    info=plan(tag,rows,reader)
    verify_weights(reader)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    engine=Engine(reader)
    choices=[engine.letters[k] for k in "ABCD"]
    need(choices==info["letters"]==letters(engine.token,reader))
    need(not engine.model.training and engine.model.dtype==torch.bfloat16)
    need(engine.model.config._attn_implementation=="sdpa")
    (ROOT/reader).mkdir(exist_ok=True)
    start=time.monotonic()
    total=0
    for phase in PASSES:
        STAGE=phase
        used=0
        for i,row in enumerate(rows):
            f=ledger(reader,i,phase)
            spec=list(jobs(tag,reader,phase,row,info["inputs"][i]))
            if f.exists():
                verify_block(load(f),spec)
            else:
                block={}
                for key,j,o,q,seq,size in spec:
                    block[key]=predict(engine,q,choices,seq,size)
                verify_block(block,spec)
                save(f,block)
            used+=len(spec)
            total+=len(spec)
            if i==0 or (i+1)%6==0 or i==len(rows)-1:
                print("ActionOrder",reader,phase,i+1,"of",len(rows),"calls",total,
                      "elapsed",round(time.monotonic()-start),file=notice,flush=True)
        need(used==EXPECTED[phase])
    need(total==16406)


def completed(tag,rows,reader):
    info=plan(tag,rows,reader)
    calls=[]
    keys=set()
    for i,row in enumerate(rows):
        groups=[]
        for which in PASSES:
            spec=list(jobs(tag,reader,which,row,info["inputs"][i]))
            need(not any(z[0] in keys for z in spec))
            keys.update(z[0] for z in spec)
            groups.append(verify_block(load(ledger(reader,i,which)),spec))
        calls.append(tuple(groups))
    need(len(keys)==sum(EXPECTED.values()))
    return calls


def invoke(func):
    if not __debug__:
        raise SystemExit("Checks must be enabled.")
    notice=sys.stdout
    try:
        with open(os.devnull,"w") as dest,redirect_stdout(dest),redirect_stderr(dest):
            func(notice)
    except Exception as exc:
        import traceback
        lines=[frame.lineno for frame in traceback.extract_tb(exc.__traceback__)
               if Path(frame.filename).name in ("action_order.py","action_analysis.py","action_release.py")]
        print("Action check stopped",STAGE,type(exc).__name__,lines,file=notice,flush=True)
        raise SystemExit(1) from None


def main(notice):
    tag,rows=checked()
    if sys.argv[1:]==["--inputs"]:
        for m in READERS:
            inputs(tag,rows,m,notice)
    elif sys.argv[1:]==["--verify-inputs"]:
        for m in READERS:
            info=plan(tag,rows,m)
            need(sum(len(list(jobs(tag,m,"grid",r,unit)))
                     for r,unit in zip(rows,info["inputs"],strict=True))==15144)
        print("Checked all 60576 original and 5048 repeat prompts.",file=notice)
    elif len(sys.argv)==2 and sys.argv[1] in READERS:
        compute(tag,rows,sys.argv[1],notice)
    else:
        raise SystemExit("Use --inputs first, then q1 / phi / q7 / m7, or --verify-inputs.")


if __name__=="__main__":
    invoke(main)
