"""Retrospective input audit for the selected orders and 480-display experiments.

Offline CPU only. No new model scores or review data. Keep the input records,
cached hashes and token sequences private. Only whole-panel checks leave memory.
"""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import json
import os
import sys
import time
from types import SimpleNamespace

os.environ.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                  HF_HUB_DISABLE_IMPLICIT_TOKEN="1", TRANSFORMERS_OFFLINE="1",
                  TOKENIZERS_PARALLELISM="false", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
STAGE = "imports"
FLAGS = ("control","unknown","boundary","prefix","suffix","length","multiplicities","collision")


def check(ok):
    if not ok:
        raise ValueError("Recheck menu audit")


def independent(base, order, assignment):
    from replay_transfer import render
    payload = json.loads(base.rsplit("\n",2)[1])
    original = render(payload["chronological_users"], payload["proposed_action"], order)
    words = original.split("\n")
    check(len(words)==7 and len(assignment)==len(order)==4)
    lookup = dict(zip("ABCD",assignment,strict=True))
    for pos in range(1,5):
        check(words[pos][0]==order[pos-1])
        words[pos]=lookup[words[pos][0]]+words[pos][1:]
    return "\n".join(words)


class Check:
    def __init__(self, model):
        from completed import verify_weights
        from models import path
        from transformers import AutoTokenizer
        global STAGE
        STAGE="checkpoint integrity"
        verify_weights(model)
        STAGE="tokenizer"
        self.tok = tok = AutoTokenizer.from_pretrained(path(model),local_files_only=True,trust_remote_code=False)
        tok.padding_side = "left"
        if tok.pad_token_id is None:
            tok.pad_token = tok.eos_token
        self.engine = SimpleNamespace(token=tok)
        self.control = set(tok.all_special_ids)-{tok.unk_token_id}
        self.bases = {}
        self.seen = {}
        self.count = 0
        self.tokens = 0
        self.longest = 0
        self.failures = set()

    def one(self, key, prompt, recorded_length):
        from infer import Engine
        import numpy as np
        global STAGE
        STAGE="original encoding"
        tok=self.tok
        ids = Engine.encode(self.engine,prompt)
        wrapper = tok.apply_chat_template([{"role":"user","content":prompt}],tokenize=False,
                                          add_generation_prompt=True)
        check(0 < len(ids) == recorded_length <= 3072 and wrapper.count(prompt)==1)
        STAGE="offset mapping"
        encoded=tok.backend_tokenizer.encode(wrapper,add_special_tokens=False)
        check(ids == encoded.ids and len(encoded.offsets)==len(ids))
        check(all(encoded.attention_mask))
        inner=tok.encode(prompt,add_special_tokens=False)
        if self.control.intersection(inner):
            self.failures.add("control")
        if tok.unk_token_id is not None and tok.unk_token_id in inner:
            self.failures.add("unknown")
        # Include each final newline with its menu row. A token crossing any
        # outside boundary is itself a failure, even if the sequence matches.
        start=wrapper.index(prompt)
        a=start+prompt.index("\n")+1
        b=start+len(prompt.rsplit("\n",2)[0])+1
        check(start < a < b < start+len(prompt) and wrapper[b]=="{")
        offsets=encoded.offsets
        lo=next(i for i,(u,v) in enumerate(offsets) if v>a)
        hi=next(i for i,(u,v) in enumerate(offsets) if v>b)
        check(0<lo<hi<len(ids))
        if (offsets[lo][0] < a or offsets[hi][0] < b or
            any(u<a<v or u<b<v for u,v in offsets)):
            self.failures.add("boundary")
        signature = (ids[:lo],ids[hi:],len(ids),Counter(ids[lo:hi]))
        if key not in self.bases:
            self.bases[key] = signature
            self.seen[key] = set()
        for field,val,original in zip(("prefix","suffix","length","multiplicities"),
                                      signature,self.bases[key],strict=True):
            if original!=val:
                self.failures.add(field)
        fingerprint=hashlib.sha256(np.asarray(ids,dtype="<i8").tobytes()).digest()
        if fingerprint in self.seen[key]:
            self.failures.add("collision")
        self.seen[key].add(fingerprint)
        self.count+=1
        self.tokens+=len(ids)
        self.longest=max(self.longest,len(ids))

    def report(self,name,model,roots,per_input):
        check(len(self.bases)==roots and self.count==roots*per_input)
        check(self.failures<=set(FLAGS))
        return name,model,roots,self.count,self.tokens,self.longest,",".join(sorted(self.failures)) or "none"


def main_orders(model,packets):
    from factorial import SELECTED, WORK, permute
    from replay_transfer import ORDERS
    from sources import load,uid
    global STAGE
    audit=Check(model)
    check(tuple(SELECTED[model])==tuple(ORDERS[model]))
    for frame in ("mono","excel"):
        STAGE="primary input inventory"
        saved=load(WORK/(frame+"_"+model+"_single.json"))
        check(set(saved)==set(packets[frame]))
        for i,arms in packets[frame].items():
            STAGE="primary input identity"
            base=arms["full"]
            entry=saved[i]
            check(entry["hash"]==uid("fp32",frame,model,SELECTED[model],base))
            check(set(entry["scores"])==set(SELECTED[model]))
            for order in SELECTED[model]:
                q=independent(base,order,"ABCD")
                check(q==permute(base,order))
                audit.one((frame,i),q,entry["scores"][order]["tokens"])
    return audit.report("primary",model,164,2)


def menu(model,packets,notice):
    from complete_menu import relabel,path
    from review_readers import DISPLAY,N_WORK
    from models import MODELS
    from sources import uid,load
    global STAGE
    t=time.monotonic()
    audit=Check(model)
    logical=0
    check(len(DISPLAY)==len(set(DISPLAY))==480)
    roots={}
    for f,packet in packets.items():
        roots[f]=list(dict.fromkeys(p for arm in packet.values() for p in arm.values()))
        check(len(roots[f])==N_WORK[f])
    for j,(assignment,order) in enumerate(DISPLAY,1):
        for frame,items in roots.items():
            STAGE="grid inventory"
            saved=load(path(frame,model,assignment,order))
            check(len(saved)==N_WORK[frame])
            original=set()
            logical+=2*len(packets[frame])
            for index,base in enumerate(items):
                STAGE="grid identity"
                q=independent(base,order,assignment)
                check(q==relabel(base,order,assignment))
                k=uid("unseen-v1",model,frame,q)
                check(saved[k]["hash"]==uid("v1",MODELS[model],q,"ABCD",3072))
                original.add(k)
                audit.one((frame,index),q,saved[k]["tokens"])
            check(original==set(saved))
        if j==1 or j%48==0:
            print("Menu audit",model,j,"of",len(DISPLAY),"elapsed",round(time.monotonic()-t),
                  file=notice,flush=True)
    check(logical==236160)
    return audit.report("additional",model,469,480)

def run(notice):
    global STAGE
    from review_readers import templates
    from freeze import verify
    STAGE="screened proposals"
    verify()
    packets=templates()
    rows=[main_orders(m,packets) for m in ("q1","phi")]
    for model in ("q1","phi","q7","m7"):
        rows.append(menu(model,packets,notice))
    check(sum(r[3] for r in rows)==901136)
    return rows


if __name__=="__main__":
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Use python -B menu_inputs.py without arguments")
    notice=sys.stdout
    try:
        with open(os.devnull,"w") as sink, redirect_stdout(sink), redirect_stderr(sink):
            report=run(notice)
    except Exception as e:
        import traceback
        lines=[r.lineno for r in traceback.extract_tb(e.__traceback__) if r.filename==__file__]
        print("Stopped menu audit",STAGE,type(e).__name__,lines,flush=True)
        raise SystemExit(1) from None
    print("Stage reader inputs presentations tokens longest failures")
    for row in report:
        print(*row,flush=True)
    if any(row[-1]!="none" for row in report):
        raise SystemExit(2)
    print("Completed 901136 presentation checks")
