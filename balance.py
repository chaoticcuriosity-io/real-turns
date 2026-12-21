"""Exact finite population comparison for protocol 04. No generated dialogue."""
from collections import defaultdict
from itertools import combinations, permutations, product
import math
from pathlib import Path
import csv
import sys
import time

import numpy as np

from factorial import WORK, ALL, VIEWS, SELECTED
from freeze import verify
from sources import load

FRAMES = {"pilot": 82, "mono": 29, "excel": 135}
DISPLAY = list(product(range(4), ALL))
INDEX = {v:i for i,v in enumerate(DISPLAY)}
POLICIES = ("canonical", "reverse_pair", "uniform_one", "balanced_four", "uniform_four")
BATCH = 4096


def balanced():
    cells = {(r,p):[INDEX[r,o] for o in ALL if o.index("B") == p]
             for r,p in product(range(4), repeat=2)}
    assert len(cells) == 16 and all(len(x) == 6 for x in cells.values())
    for perm in permutations(range(4)):
        yield from product(*(cells[r,p] for r,p in enumerate(perm)))


def plans():
    uniform = np.fromiter(combinations(range(96), 4), dtype=np.dtype((np.uint8,(4,))))
    blocks = np.asarray(list(balanced()), dtype=np.uint8)
    assert uniform.shape == (math.comb(96,4),4)
    assert blocks.shape == (math.factorial(4)*6**4,4)
    assert len(np.unique(blocks, axis=0)) == len(blocks)
    assert np.all(blocks[:, 1:] > blocks[:, :-1])
    return dict(canonical=np.array([[INDEX[0,"ABCD"]]]),
                reverse_pair=np.array([[INDEX[0,"ABCD"], INDEX[0,"DCBA"]]]),
                uniform_one=np.arange(96)[:,None], balanced_four=blocks, uniform_four=uniform)


def panels(frame, model):
    stem = f"pilot_{model}" if frame == "pilot" else f"balance_{frame}_{model}"
    d = load(WORK / (stem + ".json"))
    assert len(d) == FRAMES[frame]
    # Stable sort on descending value preserves this ascending opaque identifier order on ties.
    keys = sorted(i for i,z in d.items() if all(z[f"{v}_{r}_{o}"]["p"]
                  for v in VIEWS for r,o in DISPLAY))
    for v in VIEWS:
        a = np.array([[d[k][f"{v}_{r}_{o}"]["p"]["B"] for k in keys] for r,o in DISPLAY],
                     dtype=np.float64)
        assert np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1
        yield v, a


def selected(a, q):
    order = np.argsort(-a, axis=1, kind="stable")
    v = order[:,:q]
    mask = np.zeros_like(a, dtype=bool)
    np.put_along_axis(mask, v, True, axis=1)
    rows = np.arange(len(a))
    ties = a[rows,order[:,q-1]] == a[rows,order[:,q]] if q < a.shape[1] else np.zeros(len(a), dtype=bool)
    return mask, ties


def round7(v):
    return format(float(v), ".7f")


def describe(a, reference, target, q, policy):
    n, k = policy.shape
    hist = np.zeros(q+1, dtype=np.int64)
    tied, changes, total_error = 0, 0, 0.0
    for start in range(0,n,BATCH):
        p = policy[start:start+BATCH]
        # Explicit float64 addition, fixed display order.
        scores = a[p[:,0]].copy()
        for j in range(1,k):
            scores += a[p[:,j]]
        scores /= k
        votes, ties = selected(scores, q)
        replaced = q - votes[:,target].sum(axis=1)
        hist += np.bincount(replaced, minlength=q+1)
        tied += int(ties.sum())
        changes += int(np.count_nonzero((scores >= .5) != (reference >= .5)))
        total_error += float(np.square(scores-reference).sum(dtype=np.float64))
    assert hist.sum() == n
    total = int(np.dot(np.arange(q+1),hist))
    f = hist.cumsum()
    quantile = lambda u:int(np.searchsorted(f, math.ceil(n*u)))
    mean_error = total_error/(n*len(reference))
    if n == math.comb(len(a), k):
        # Exact variance of a simple random sample mean without replacement.
        expected = float(np.var(a,axis=0).mean()) * (len(a)-k)/(k*(len(a)-1))
        # Add the squared offset when the reference is a separate format panel (Protocol 06).
        expected += float(np.square(a.mean(axis=0)-reference).mean())
        assert math.isclose(mean_error,expected,rel_tol=1e-9,abs_tol=1e-12)
    info = dict(calls=k, policies=n, total_replaced=total, mean_slots=round7(total/n),
                median_slots=quantile(.5), p90_slots=quantile(.9), mean_fraction=round7(total/(q*n)),
                boundary_ties=tied, decision_changes=changes, decision_fraction=round7(changes/(n*len(reference))),
                score_mse=round7(mean_error))
    return info, hist


def evaluate(frame, model, policies):
    results = defaultdict(list)
    targets = {}
    for view, a in panels(frame, model):
        n = a.shape[1]
        q = math.ceil(.2*n)
        reference = a.mean(axis=0)
        mask, tie = selected(reference[None,:], q)
        target = targets[view] = mask[0]
        base = dict(project=frame, reader=model, view=view, n=n, excluded=FRAMES[frame]-n, slots=q)
        results["reference"].append(dict(**base, flags=int(np.count_nonzero(reference>=.5)),
            boundary_tie=int(tie[0]), mean_score=round7(reference.mean()),
            min_score=round7(reference.min()), max_score=round7(reference.max()),
            varies=int(np.count_nonzero((a.min(axis=0)<.5) & (a.max(axis=0)>=.5)))))
        by = {}
        for name, policy in policies.items():
            if len(policy) > 100000:
                print("Enumerating", frame, model, view, name, len(policy), flush=True)
            info, hist = describe(a,reference,target,q,policy)
            by[name] = info
            results["policies"].append(dict(**base, design=name, **info))
            for i,count in enumerate(hist):
                results["histogram"].append(dict(project=frame,reader=model,view=view,design=name,
                                                 replacements=i, policies=int(count)))
        b, u = (by[x] for x in ("balanced_four", "uniform_four"))
        gap = b["total_replaced"]/b["policies"] - u["total_replaced"]/u["policies"]
        results["contrast"].append(dict(**base, balanced_slots=b["mean_slots"], uniform_slots=u["mean_slots"],
            slot_difference=round7(gap), fraction_difference=round7(gap/q),
            decision_difference=round7((b["decision_changes"]/b["policies"] - u["decision_changes"]/u["policies"])/n)))
    results["views"].append(dict(project=frame, reader=model, n=n, slots=q,
                            shared=int(np.sum(targets["full"] & targets["bm1"])),
                            replacements=int(np.sum(targets["full"] & ~targets["bm1"]))))
    return results


def run():
    verify()
    begun = time.monotonic()
    policies = plans()
    if len(sys.argv)>1:
        frame, model = sys.argv[1:]
        assert frame in FRAMES and model in SELECTED
        part = evaluate(frame, model, policies)
        from sources import save
        save(WORK / f"exact_{frame}_{model}.json", part)
        print("completed",frame,model,round(time.monotonic()-begun),"seconds",flush=True)
        return
    results = defaultdict(list)
    for frame, m in product(FRAMES,SELECTED):
        # Compute directly to avoid any chance of resuming a stale aggregate.
        for name, rows in evaluate(frame, m, policies).items():
            results[name].extend(rows)
    for name, rows in results.items():
        with (Path("results") / f"balance_{name}.csv").open("w",encoding="utf8",newline="") as f:
            out = csv.DictWriter(f,fieldnames=rows[0])
            out.writeheader()
            out.writerows(rows)
    print("Protocol 04 complete",round(time.monotonic()-begun),"seconds",flush=True)


if __name__ == "__main__":
    run()
