"""Protocol 02, locked full-history FP32 contrast plus secondary BF16 ranks."""
import math
import sys
from functools import partial

from factorial import WORK, VIEWS, MEANINGS, SELECTED, batch_score, permute, reader, prompts
from freeze import verify
from sources import P, load, save, uid
from supplement import structural
from transfer import PROJECTS


def primary(engine, key, cases, templates):
    t = engine.torch
    model = engine.k
    t.backends.cuda.matmul.allow_tf32 = False
    t.backends.cudnn.allow_tf32 = False
    engine.model.float()
    t.cuda.empty_cache()
    dst = WORK / f"{key}_{model}_single.json"
    existing = load(dst) if dst.exists() else {}
    vals = {}
    for j, c in enumerate(cases):
        i = c["id"]
        base = templates[i]["full"]
        expect = uid("fp32", key, model, SELECTED[model], base)
        if i in existing and existing[i].get("hash") == expect:
            vals[i] = existing[i]
            continue
        pair = {}
        for order in SELECTED[model]:
            tokens = engine.encode(permute(base, order))
            n = len(tokens)
            if n > 3072:
                pair[order] = {"tokens": n, "exclude": "overflow"}
                continue
            with t.inference_mode():
                x = t.tensor([tokens], device="cuda")
                scores = engine.model(input_ids=x, attention_mask=t.ones_like(x),
                                      use_cache=False, logits_to_keep=1).logits[0, -1].float().cpu()
                z = scores[[engine.letters[a] for a in MEANINGS]]
                p = dict(zip(MEANINGS, z.softmax(0).tolist()))
                mass = float(t.exp(z.logsumexp(0) - scores.logsumexp(0)))
                if not all(map(math.isfinite, [mass, *p.values()])):
                    pair[order] = {"tokens": n, "exclude": "nonfinite"}
                else:
                    pair[order] = {"tokens": n, "mass": mass, "p": p,
                                   "tie": list(p.values()).count(max(p.values())) > 1}
        vals[i] = {"hash": expect, "scores": pair}
        if j % 20 == 0:
            save(dst, {**existing, **vals})
            print(key, model, "single", j + 1, len(cases), "peak MiB",
                  t.cuda.max_memory_allocated() // 2**20, flush=True)
    save(dst, vals)
    print(key, model, "FP32 complete", len(vals), flush=True)


def run(model):
    verify()
    engine = reader(model)
    groups = {}
    for k in PROJECTS:
        idx, eligible = structural(k, "transfer")
        cases = [c for c in eligible if c["kind"] == "tool" and c["tier"] == "clean"]
        templates = {c["id"]: prompts(idx, c) for c in cases}
        groups[k] = cases, templates
        orders = SELECTED[model] + ["ABCD"]
        result = batch_score(engine, cases, templates, orders, [0], f"{k}_{model}_quota")
        save(WORK / f"{k}_{model}_quota.json", result)
    for k, (cases, templates) in groups.items():
        primary(engine, k, cases, templates)


if __name__ == "__main__":
    run(sys.argv[1])
