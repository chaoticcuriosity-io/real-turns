"""Study 64. Pair two readers on the same historical requests and reply measurements.

This requires only protected caches and already reported Study 41 values.
Never disclose the case keys or condition estimates on correctness.
"""
from collections import defaultdict
import csv
from pathlib import Path
import random
import sys

import numpy as np

from freeze import verify
import matched_chat as d
import matched_chat_analysis as prior
from paired_schedule import DESIGN

ROOT = Path("results")
FAMILIES = ("single", "alphabetical", "cyclic", "balanced")
N = {"direction": (74, 69), "other": (22, 20), "structure": (26, 25)}
STEMS = ("counts", "contrasts", "persistence")


def fmt(x):
    return f"{x:.10f}"


def earlier():
    verify()
    records = d.confirm()
    assert len(records) == len({r["id"] for r in records}) == 122
    assert d.VIEWS == ("latest", "earlier", "full") and tuple(N) == d.TASKS
    for frame in d.TASKS:
        panel = [r for r in records if r["frame"] == frame]
        assert (len(panel), len({r["cluster"] for r in panel})) == N[frame]
    assert len(set(d.DISPLAYS)) == 576 and DESIGN.shape == (576, 4)
    assert np.array_equal(np.bincount(DESIGN.ravel()), np.full(96, 24))
    tables, arrays = defaultdict(list), {}
    for reader in d.READERS:
        arrays[reader], work = prior.read(reader, records)
        assert arrays[reader].shape == (576, 122, 3, 4)
        assert np.isfinite(arrays[reader]).all() and work["overflow"] == 0
        tables["work"].append(work)
    prior.frames(tables, records, arrays)
    prior.guard(tables)
    for stem, rows in tables.items():
        with (ROOT / ("coupling_" + stem + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            actual = list(csv.DictReader(f))
        fresh = [{k: str(v) if v is not None else "" for k, v in row.items()} for row in rows]
        assert actual == fresh, "Check earlier aggregate " + stem
    return records, arrays


def alphabetical():
    keep = []
    for i, (assignment, order) in enumerate(d.DISPLAYS):
        visible = "".join(assignment[d.MEANINGS.index(k)] for k in order)
        if visible == d.MEANINGS:
            keep.append(i)
    assert len(keep) == 24 and keep[0] == 0
    return keep


def decisions(scores):
    raw = prior.verdicts(scores)
    four = prior.verdicts(scores[DESIGN].mean(axis=1))
    return {key: a.T for key, a in zip(FAMILIES, (raw, raw[alphabetical()], raw[:96], four), strict=True)}


def matrix_counts(x, y):
    """For each history retain a private four by four joint count over the form pairs."""
    n, k = x.shape
    assert x.shape == y.shape and min(x.min(), y.min()) >= 0 and max(x.max(), y.max()) < 4
    one_x, one_y = (np.eye(4, dtype="int64")[z] for z in (x, y))
    same = np.einsum("nki,nkj->nij", one_x, one_y)
    left, right = one_x.sum(axis=1), one_y.sum(axis=1)
    crossed = left[:, :, None]*right[:, None, :]
    # Direct enumeration of both counts for every observation, separately from the factorization.
    for i in range(n):
        direct = np.bincount(4*x[i]+y[i], minlength=16).reshape(4, 4)
        grid = np.bincount((4*x[i, :, None]+y[i, None, :]).ravel(), minlength=16).reshape(4, 4)
        assert np.array_equal(direct, same[i]) and np.array_equal(grid, crossed[i])
    out = dict(shared=(k, same), independent=(k*k, crossed))
    return out, one_x, one_y


def factors(out, one_x, one_y):
    n, k, _ = one_x.shape
    assert k == 576
    assert all(d.DISPLAYS[24*i+j] == (d.MAPPINGS[i], d.ALL[j])
               for i in range(24) for j in range(24))
    for key, axis in (("rows", 1), ("codes", 2)):
        # The original order nests 24 row orders inside each of 24 assignments.
        a, b = (v.reshape(n, 24, 24, 4).sum(axis=axis) for v in (one_x, one_y))
        paired = np.einsum("nki,nkj->nij", a, b)
        out[key] = k*24, paired
    out["different"] = k*(k-1), out["independent"][1]-out["shared"][1]


def counts(tag, policy, pairs, joint, left, right):
    n, k = tag["n"], tag["forms"]
    assert joint.shape == (n, 4, 4) and np.all(joint >= 0)
    assert np.all(joint.sum(axis=(1, 2)) == pairs)
    assert np.array_equal(k*joint.sum(axis=2), pairs*left.sum(axis=1))
    assert np.array_equal(k*joint.sum(axis=1), pairs*right.sum(axis=1))
    totals = joint.sum(axis=0)
    marginal = [int(totals[:2].sum()), int(totals[:, :2].sum())]
    both = int(totals[:2, :2].sum())
    definite = int(np.trace(totals[:2, :2]))
    all_equal = int(np.trace(totals))
    withheld = int(totals[2:, 2:].sum())
    recognize = int(totals[3, 3])
    assert withheld + sum(marginal) - both == pairs*n
    assert recognize <= all_equal-definite <= withheld
    assert np.all(joint[:, 0, 0]+joint[:, 1, 1] <= pairs)
    return dict(**tag, policy=policy, pairs=pairs, total=n*pairs, q_definite=marginal[0],
                phi_definite=marginal[1], same_definite=definite, opposite=both-definite,
                same_category=all_equal, both_withhold=withheld, both_absent=recognize)


def intervals(obs, effect, divisor):
    groups = defaultdict(list)
    for row, v in zip(obs, effect, strict=True):
        groups[row["cluster"]].append(int(v))
    parts = [(len(z), sum(z)) for _, z in sorted(groups.items())]
    assert len(parts) >= 10
    total = int(effect.sum())
    equal = sum(v / n for n, v in parts) / len(parts)
    leave = [(total-v)/(len(obs)-n) for n, v in parts]
    rng = random.Random(2106)
    draws = []
    for _ in range(5000):
        sample = rng.choices(parts, k=len(parts))
        draws.append(sum(x[1] for x in sample)/sum(x[0] for x in sample))
    draws.sort()
    values = equal, min(leave), max(leave), draws[41], draws[4958]
    return [fmt(value*100/divisor) for value in values]


def evaluate(out, obs, view, family, x, y):
    n, k = x.shape
    tag = dict(frame=obs[0]["frame"], view=view, design=family, n=n,
               groups=len({r["cluster"] for r in obs}), forms=k)
    joint, left, right = matrix_counts(x, y)
    if family == "single":
        factors(joint, left, right)
    records = {key: counts(tag, key, size, matrix, left, right)
               for key, (size, matrix) in joint.items()}
    out["counts"].extend(records.values())
    def level(key):
        row = records[key]
        return 100*row["same_definite"]/row["total"]
    def delta(key):
        return level(key)-level("independent")
    gap = delta("shared")
    # Integer numerator of the sum of the two empirical covariances.
    both = ((x == y) & (x < 2)).sum(axis=1)
    all_pairs = sum((x == i).sum(axis=1)*(y == i).sum(axis=1) for i in (0, 1))
    effect = k*both - all_pairs
    assert int(both.sum()) == records["shared"]["same_definite"]
    assert int(all_pairs.sum()) == records["independent"]["same_definite"]
    assert abs(gap - 100*int(effect.sum())/(k*k*n)) < 1e-10
    limits = [None]*5
    row = code = interaction = different = None
    if family == "single":
        row, code = fmt(delta("rows")), fmt(delta("codes"))
        interaction = fmt(gap-delta("rows")-delta("codes"))
        different = fmt(level("shared")-level("different"))
        if view == "earlier":
            limits = intervals(obs, effect, k*k)
    out["contrasts"].append(dict(**tag, numerator=int(effect.sum()), denominator=n*k*k,
         shared_pct=fmt(level("shared")), independent_pct=fmt(level("independent")),
         gap_pp=fmt(gap), rows_pp=row, codes_pp=code, interaction_pp=interaction,
         distinct_pp=different, equal_group=limits[0], leave_low=limits[1], leave_high=limits[2],
         lower=limits[3], upper=limits[4]))
    if view == "earlier":
        both_always = int(((x < 2).all(axis=1) & (y < 2).all(axis=1)).sum())
        always_equal = int((all_pairs == k*k).sum())
        assert always_equal == sum(int(len(set(a)|set(b)) == 1 and a[0] < 2)
                                   for a, b in zip(x, y, strict=True))
        assert always_equal <= both_always <= n
        out["persistence"].append(dict(**tag, both_always_definite=both_always,
            always_same=always_equal, shared_always_same=int((both == k).sum())))


def guard(t):
    assert set(t) == set(STEMS)
    assert [len(t[name]) for name in STEMS] == [99, 36, 12]
    covered = defaultdict(set)
    for stem, records in t.items():
        fields = list(records[0])
        for r in records:
            assert list(r) == fields and not set(fields) & {"id", "cluster", "met", "missed", "kept"}
            assert (int(r["n"]), int(r["groups"])) == N[r["frame"]]
            assert int(r["forms"]) == dict(single=576, alphabetical=24,
                                           cyclic=96, balanced=576)[r["design"]]
            tag = (r["frame"], r["view"], r["design"], r.get("policy"))
            assert tag not in covered[stem]
            covered[stem].add(tag)
            if stem == "counts":
                assert int(r["total"]) == int(r["n"])*int(r["pairs"])
                assert 0 <= int(r["same_definite"]) <= int(r["same_category"]) <= int(r["total"])
            elif stem == "contrasts":
                assert abs(float(r["gap_pp"])-100*int(r["numerator"])/int(r["denominator"]))<1e-9
                primary = r["view"] == "earlier" and r["design"] == "single"
                assert (r["lower"] not in ("", None)) == primary
            else:
                assert r["view"] == "earlier"
                assert 0 <= int(r["always_same"]) <= int(r["both_always_definite"]) <= int(r["n"])


def run():
    records, arrays = earlier()
    out = {k: [] for k in STEMS}
    for frame in d.TASKS:
        ids = [i for i, row in enumerate(records) if row["frame"] == frame]
        obs = [records[i] for i in ids]
        for i, view in enumerate(d.VIEWS):
            q, m = [decisions(arrays[reader][:, ids, i]) for reader in ("q1", "phi")]
            for family in FAMILIES:
                evaluate(out, obs, view, family, q[family], m[family])
    guard(out)
    return out


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--earlier"]):
        raise SystemExit("Use --earlier for input checks or no argument for cross-reader comparisons")
    if sys.argv[1:]:
        earlier()
        alphabetical()
        print("Validated both archives and all six prior tables, no new pairings counted.")
    else:
        for name, rows in run().items():
            with (ROOT / ("unsupported_" + name + ".csv")).open("w", encoding="utf8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        print("Cross-reader comparisons verified for all 122 prior chat observations.")
