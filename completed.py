"""Protocol 37. FP32 verifier readouts on unmodified, screened prompts.

No output strings, token sequences or prompt contents are written to disk.
Run one reader at a time after all earlier workstation inference has stopped.
"""
import hashlib
import math
from pathlib import Path
import random
import sys
import time

from complete_menu import ALL,PANELS,checked_templates,relabel
from factorial import MEANINGS,SELECTED,VIEWS,WORK,reader
from freeze import verify
from models import MODELS,path
import phi  # registers the pinned Phi Mini revision
from sources import P,load,save,uid

OUT=WORK/"completed"
SMALL=("q1","phi")
CAP=3072
LIMIT=12
VARIANT="literal_greedy_v1"


def verify_weights(model):
    checks=load(P/(model+"_verified.json"))
    assert "config.json" in checks and any(k.endswith(".safetensors") for k in checks)
    root=path(model)
    for name,expected in checks.items():
        assert name==Path(name).name
        f=root/name
        with f.open("rb") as stream:
            if len(expected)==64:
                digest=hashlib.file_digest(stream,"sha256").hexdigest()
            else:
                assert len(expected)==40
                h=hashlib.sha1(b"blob %d\0"%f.stat().st_size)
                for piece in iter(lambda:stream.read(1048576),b""):
                    h.update(piece)
                digest=h.hexdigest()
        if digest!=expected:
            raise ValueError("Unexpected model file change")
    print("Verified",model,len(checks),"pinned files",flush=True)


def destination(frame,model,order):
    return OUT/f"{frame}_{model}_{order}.json"


def queries(frame,model,base,order):
    jobs=[]
    for i,views in sorted(base.items()):
        for v in VIEWS:
            original=views[v]
            q=relabel(original,order,MEANINGS)
            assert q.rsplit("\n",2)[1:]==original.rsplit("\n",2)[1:]
            key=uid(VARIANT,frame,i,v,order,model)
            digest=uid(VARIANT,MODELS[model],q,CAP,LIMIT)
            jobs.append((key,digest,i,v,q))
    assert len(jobs)==len(set(r[0] for r in jobs))==2*PANELS[frame][2]
    random.Random(uid(2106,frame,model,order)).shuffle(jobs)
    return jobs


def probability_bound(p,mass):
    # Every remaining token has at most the probability left outside the menu.
    if not p:
        return False
    assert 0<=mass<=1.00001 and abs(sum(p.values())-1)<1e-5
    return mass*max(p.values())>1-mass+.0001


def terminal(engine):
    ids=engine.model.generation_config.eos_token_id
    if ids is None:
        ids=engine.token.eos_token_id
    ends={ids} if isinstance(ids,int) else set(ids)
    assert ends and all(type(n) is int for n in ends)
    assert not ends.intersection(engine.letters[k] for k in MEANINGS)
    return ends


def decode(engine,question,ends):
    t=engine.torch
    native={engine.letters[a]:a for a in MEANINGS}
    assert len(native)==4
    prompt=engine.encode(question)
    n=len(prompt)
    if n>CAP:
        return dict(tokens=n,exclude="overflow")
    suffix=[]
    state="limit"
    answer="?"
    work=0
    with t.inference_mode():
        for step in range(LIMIT):
            x=t.tensor([prompt+suffix],device="cuda")
            work+=x.size(1)
            scores=engine.model(input_ids=x,attention_mask=t.ones_like(x),use_cache=False,
                                logits_to_keep=1).logits[0,-1].float().cpu()
            assert t.isfinite(scores).all()
            token=int(scores.argmax().item())
            if step==0:
                z=scores[list(native)]
                p=dict(zip(MEANINGS,z.softmax(0).tolist()))
                assert all(math.isfinite(v) for v in p.values())
                mass=float(t.exp(z.logsumexp(0)-scores.logsumexp(0)))
                assert math.isfinite(mass)
                tied=int((z==z.max()).sum())>1
                forced="?" if tied else MEANINGS[int(z.argmax().item())]
                first=native.get(token,"?")
                tie=int((scores==scores[token]).sum())>1
                bound=probability_bound(p,mass)
                assert not bound or first in MEANINGS
                assert first=="?" or tied or first==forced
                assert not (bound and not tied and tie)
            if token in ends:
                s=engine.token.decode(suffix,skip_special_tokens=False,
                                      clean_up_tokenization_spaces=False).strip()
                if len(s)==1 and s in MEANINGS:
                    answer=s
                    state="letter"
                else:
                    state="syntax" if s else "empty"
                del s
                break
            suffix.append(token)
    generated=step+1
    assert work==generated*n+generated*(generated-1)//2
    return dict(tokens=n,generated=generated,work=work,p=p,mass=mass,
                tied=tied,forced=forced,first=first,tie=tie,bound=bound,
                answer=answer,syntax=state)


def plan():
    verify()
    total=0
    for frame in PANELS:
        base=checked_templates(frame)
        for model in SMALL:
            assert all(o in ALL for o in SELECTED[model])
            for order in ALL:
                total+=len(queries(frame,model,base,order))
    assert total==23616
    print("Unchanged JSON and question verified for",total,"reader prompts.")


def run(model):
    verify()
    verify_weights(model)
    OUT.mkdir(exist_ok=True)
    engine=reader(model)
    t=engine.torch
    t.backends.cuda.matmul.allow_tf32=False
    t.backends.cudnn.allow_tf32=False
    engine.model.float()
    t.cuda.empty_cache()
    ends=terminal(engine)
    started=time.monotonic()
    new=0
    for frame in PANELS:
        base=checked_templates(frame)
        for order in ALL:
            dest=destination(frame,model,order)
            jobs=queries(frame,model,base,order)
            cache=load(dest) if dest.exists() else {}
            assert set(cache)<=set(k for k,*_ in jobs)
            try:
                for key,digest,i,v,question in jobs:
                    if key in cache:
                        assert cache[key]["hash"]==digest
                        continue
                    cache[key]=dict(hash=digest,**decode(engine,question,ends))
                    new+=1
                    if new%20==0:
                        save(dest,cache)
                    if new==1 or new%200==0:
                        print("Completed verdicts",model,new,"elapsed",round(time.monotonic()-started),
                              "peak MiB",t.cuda.max_memory_allocated()//2**20,flush=True)
            finally:
                save(dest,cache)
            assert len(cache)==len(jobs)
    print("Completed reader",model,new,"new evaluations",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Never disable validation.")
    if sys.argv[1:]==["--plan"]:
        plan()
    elif len(sys.argv)==2 and sys.argv[1] in SMALL:
        run(sys.argv[1])
    else:
        raise SystemExit("Use --plan or a reader code, q1 or phi.")
