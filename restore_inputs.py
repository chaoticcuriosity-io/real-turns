"""Local preflight for the 69 prompts. No model load and no outcome lookup.

The archived content must remain inside the user message. Check the actual
tokenization of each of the four view grids. Retain only workload totals.
"""
import hashlib
import itertools
import os
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import sys
from types import SimpleNamespace

os.environ.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                  TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                  HF_HUB_DISABLE_IMPLICIT_TOKEN="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
STAGE = "startup"


def check(test):
    if not test:
        raise ValueError("Preflight check")


def compare(panels, model, notice):
    global STAGE
    from restore_latest import CHECKPOINTS, blocks, requests, verify_weights
    from transformers import AutoTokenizer
    from infer import Engine
    from models import path
    import numpy as np
    check(model in CHECKPOINTS)
    STAGE = "checkpoint integrity"
    verify_weights(model)
    tok = AutoTokenizer.from_pretrained(path(model), local_files_only=True, trust_remote_code=False)
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    bound = SimpleNamespace(token=tok)
    controls = set(tok.all_special_ids)
    controls.discard(tok.unk_token_id)
    by_project = {key:dict(requests=0, tokens=0, longest=0) for key in panels}
    seen = {key:set() for key in panels}
    STAGE = "prompt and token checks"
    unrecognized = False
    for number, (assignment, order) in enumerate(itertools.chain.from_iterable(blocks()), 1):
        for key, panel in panels.items():
            jobs, links = requests(panel, model, assignment, order)
            # Tie each request back to the original selected messages and query.
            for (candidate, view), digest in links.items():
                old = panel.prompts[candidate][view]
                check(old.rsplit("\n", 2)[1:] == jobs[digest].rsplit("\n", 2)[1:])
            cost = by_project[key]
            for prompt in jobs.values():
                ids = Engine.encode(bound, prompt)
                check(0 < len(ids) <= 3072)
                wrapper = tok.apply_chat_template([{"role":"user","content":prompt}], tokenize=False,
                                                  add_generation_prompt=True)
                # The exact JSON and question occur literally, with no changes
                # to line endings or concatenation with another role.
                check(wrapper.count(prompt) == 1)
                check(ids == tok.encode(wrapper, add_special_tokens=False))
                inner = tok.encode(prompt, add_special_tokens=False)
                check(not controls.intersection(inner))
                if tok.unk_token_id is not None and tok.unk_token_id in inner:
                    unrecognized = True
                fingerprint = hashlib.sha256(np.asarray(ids,dtype="<i8").tobytes()).digest()
                # All 480 encodings of each distinct original request within
                # a project must remain distinguishable to that tokenizer.
                check(fingerprint not in seen[key])
                seen[key].add(fingerprint)
                cost["requests"] += 1
                cost["tokens"] += len(ids)
                cost["longest"] = max(cost["longest"], len(ids))
        if number % 96 == 0:
            print("Checked",model,number,"displays",file=notice,flush=True)
    check(number == 480 and sum(r["requests"] for r in by_project.values()) == 158880)
    return {"projects":by_project, "unknown_token_present":unrecognized}


def main():
    global STAGE
    if not __debug__:
        raise SystemExit("Enable assertions")
    if sys.argv[1:] not in (["--check"], ["--compare"]):
        raise SystemExit("Use --check before scoring, --compare only with complete published summaries.")
    notice = sys.stdout
    with open(os.devnull,"w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        STAGE = "existing selections"
        import restore_latest as study
        data = study.panels()
        report = {model:compare(data, model, notice) for model in study.CHECKPOINTS}
        # The check mode never opens the current study's scores or summaries.
        if sys.argv[1:] == ["--compare"]:
            import csv
            STAGE = "workload comparison"
            with Path("results/restore_work.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            check(len(rows)==12)
            for m, info in report.items():
                for project, z in info["projects"].items():
                    r, = [b for b in rows if b["project"]==project and b["reader"]==m]
                    check((int(r["requests"]),int(r["charged_tokens"])) == (z["requests"],z["tokens"]))
    for m,info in report.items():
        totals = info["projects"].values()
        print("Verified reader",m,"charged tokens",sum(z["tokens"] for z in totals),
              "longest",max(z["longest"] for z in totals),"unknown token present",info["unknown_token_present"])
    print("Verified 635520 inputs without running inference.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Input check stopped during",STAGE,type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
