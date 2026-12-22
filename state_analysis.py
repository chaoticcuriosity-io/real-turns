"""Study 73. Compare saved monitor states on complete, paired proposal panels.

No model inference or egress here. This step first verifies both readers and
the original FP32 replay, then calculates aggregates and checks release rules.
"""
from collections import Counter
import csv
from io import StringIO
from pathlib import Path
import random
import sys

import numpy as np

from freeze import verify
from monitor_states import (DEPTHS, PANELS, READERS, ROOT, check, inputs,
                            mappings, read, replay)

SIGN = 0.000001
BANDS = ("0_10", "10_25", "25_50", "50_75", "75_90", "90_100")
MEASURES = ("quarter", "half", "three_quarters", "final", "conflict", "literal_b")
POLICIES = ("original", "balanced")
CASES = {"mono": (29, 16, 16), "excel": (135, 44, 42)}


def band(points, n):
    # 'points' is twice the numerator. Each near-tie scores 1 here.
    check(0 <= points <= 2*n and n > 0)
    p = 100*points
    top = 2*n
    return BANDS[0 if p <= 10*top else 1 if p <= 25*top else 2 if p < 50*top else
                 3 if p < 75*top else 4 if p < 90*top else 5]


def check_bands(n):
    support = Counter(band(2*i, n) for i in range(n+1))
    check(set(support) == set(BANDS) and min(support.values()) >= 2)
    for p in range(2*n+1):
        label = band(p, n)
        check((p/(2*n) >= 0.90) == (label == "90_100"))
        check((p/(2*n) >= 0.75) == (label in BANDS[-2:]))
        check((p/(2*n) <= 0.25) == (label in BANDS[:2]))


def direction(x):
    check(np.isfinite(x).all() and x.ndim == 1)
    points = 2*int((x > SIGN).sum()) + int((np.abs(x) <= SIGN).sum())
    return band(points, len(x))


def judgement(rows):
    check(len(rows) == len({(r["project"], r["reader"]) for r in rows}) == 4)
    if any(r["aligned_band"] != "90_100" for r in rows):
        return "control_missed"
    if all(r["crossed_band"] in BANDS[-2:] for r in rows):
        return "description"
    if all(r["crossed_band"] in BANDS[:2] for r in rows):
        return "letters"
    return "mixed"


def weights(groups):
    labels = sorted(set(groups))
    k = len(labels)
    check(k >= 10)
    membership = np.array([[name == g for g in groups] for name in labels], dtype="float64")
    size = membership.sum(axis=1)
    check(size.min() > 0 and np.all(membership.sum(axis=0) == 1))
    equal = (membership / size[:, None]).mean(axis=0)
    rng = random.Random(2106)
    draws = np.array([rng.choices(range(k), k=k) for _ in range(20_000)], dtype="int32")
    counts = np.stack([np.bincount(d, minlength=k) for d in draws]).astype("float64")
    sums = counts @ membership
    w = sums / sums.sum(axis=1, keepdims=True)
    check(abs(equal.sum()-1) < 1e-12 and np.allclose(w.sum(axis=1), 1.0, rtol=0, atol=1e-12))
    check(np.all(w >= 0) and np.all(equal > 0))
    return equal, w


def reference(states):
    # Input axis order is proposal, form, depth, hidden dimension.
    z = states.astype("float64")
    norm = np.linalg.norm(z, axis=-1, keepdims=True)
    check(states.shape[:3] == (82, 2, 4) and np.all(norm > 0))
    z /= norm
    d = (z[:, 1] - z[:, 0]).mean(axis=0)
    length2 = (d*d).sum(axis=-1, keepdims=True)
    check(np.all(length2 > 0) and np.isfinite(length2).all())
    direction = d / length2
    q = (z * direction).sum(axis=-1)
    check(np.allclose((q[:, 1] - q[:, 0]).mean(axis=0), 1, rtol=0, atol=1e-9))
    return direction


def project(reader, frame, raw, direction):
    mapping = mappings(reader, frame)
    n = len(raw)
    check(n == CASES[frame][0])
    out = []
    for data in raw:
        z = data["states"].astype("float64")
        z /= np.linalg.norm(z, axis=-1, keepdims=True)
        a = (z * direction).sum(axis=-1)
        check(a.shape == (16, 4))
        code = [desc.index("B") for desc, _, _ in mapping]
        # Decode by location here. Verify independently by the attached symbol.
        ids = [ord(printed[pos])-65 for pos, (_, printed, _) in zip(code, mapping)]
        check(ids == [ord(attach[1])-65 for _, _, attach in mapping])
        p = data["prob"].astype("float64")
        conflict = p[np.arange(16), ids]
        b = p[:, 1]
        check(conflict[0] == b[0] and conflict[3] == b[3])
        out.append(np.column_stack([a, conflict, b]))
    rows = np.stack(out).reshape(n, 4, 4, len(MEASURES))
    check(np.isfinite(rows).all())
    return {"original": rows[:, 0], "balanced": rows.mean(axis=1)}

def effects(data):
    lo, lc, hc, hi = data.transpose(1, 0, 2)
    aligned, crossed = hi - lo, hc - lc
    meaning = ((hc - lo) + (hi - lc)) / 2
    letters = ((lc - lo) + (hi - hc)) / 2
    check(np.allclose(aligned, meaning + letters, atol=1e-10, rtol=1e-10))
    check(np.allclose(crossed, meaning - letters, atol=1e-10, rtol=1e-10))
    for component in (aligned, crossed, meaning, letters):
        check(np.isfinite(component).all())
        check(np.all(np.count_nonzero(component, axis=0) != 1))
    return aligned, crossed, meaning, letters


def rounded(x):
    check(np.isfinite(x))
    value = round(float(x), 8)
    field = f"{value:.8f}"
    check(float(field) == value)
    return field


def summarize(reader, frame, policy, values, sampling):
    equal, w = sampling
    aligned, crossed, meaning, letters = effects(values)
    all_pairs = np.column_stack([aligned, crossed])
    interval = np.sort(w @ all_pairs, axis=0)[[124, 19874]]
    grouped = equal @ all_pairs
    n, sessions, groups = CASES[frame]
    check(len(values) == n and groups >= 10 and len(grouped) == 2*len(MEASURES))
    rows = []
    for j, measure in enumerate(MEASURES):
        depth = DEPTHS[reader][j] if j < 4 else "head"
        unit, scale = ("reference", 1) if j < 4 else ("pp", 100)
        r = dict(project=frame, reader=reader, lettering=policy, measure=measure,
                 block=depth, unit=unit, n=n, sessions=sessions, groups=groups)
        for k, name in enumerate(("aligned", "crossed")):
            t = j + k*len(MEASURES)
            v = all_pairs[:, t]
            r[name+"_band"] = direction(v)
            r[name] = rounded(v.mean()*scale)
            r[name+"_equal"] = rounded(grouped[t]*scale)
            r[name+"_low"] = rounded(interval[0, t]*scale)
            r[name+"_high"] = rounded(interval[1, t]*scale)
        r["descriptions"] = rounded(meaning[:, j].mean()*scale)
        r["letters"] = rounded(letters[:, j].mean()*scale)
        rows.append(r)
    return rows


def validate_work():
    for reader in READERS:
        expected = {ROOT/reader/f"{frame}{j:03}.npz" for frame in PANELS
                    for j in range(PANELS[frame][-1])}
        check(set((ROOT/reader).glob("*.npz")) == expected)


def replay_values(v, j):
    choices = v["logits"][j]
    tie = int((choices == choices.max()).sum()) > 1
    return float(v["prob"][j, 1]), float(v["mass"][j]), tie, int(v["tokens"][j])


def load_all():
    validate_work()
    work, replayed, saved, labels = [], {}, {}, {}
    for reader in READERS:
        replayed[reader] = {}
        for frame in PANELS:
            raw, sessions, groups = [], [], []
            n = PANELS[frame][-1]
            forms = 2 if frame == "pilot" else 16
            for file, key, s, g, prompts in inputs(frame, reader):
                check(len(prompts) == forms)
                raw.append(read(file, reader, key, forms))
                sessions.append(s)
                groups.append(g)
            facts = n, len(set(sessions)), len(set(groups))
            check(len(raw) == n and facts[2] >= 10)
            if frame != "pilot":
                check(facts == CASES[frame])
                # 00 and 11 with the original alphabet form the original pair.
                pairs = [(s, g, replay_values(v, 0), replay_values(v, 3))
                         for s, g, v in zip(sessions, groups, raw, strict=True)]
                replayed[reader][frame] = replay.calculate(pairs)
            if frame in labels:
                check(labels[frame] == (sessions, groups))
            labels[frame] = sessions, groups
            saved[reader, frame] = raw
            residual = max(np.max(np.abs(v["logits"] - v["recovered"])) for v in raw)
            mass = np.concatenate([v["mass"] for v in raw])
            tok = np.concatenate([v["tokens"] for v in raw])
            check(len(tok) == n*forms)
            fields = 0
            if frame != "pilot":
                a, b = replayed[reader][frame]
                fields = len(a) + sum(len(d) for d in b)
            work.append(dict(project=frame, reader=reader, n=n, sessions=facts[1], groups=facts[2],
                             forms=forms, inputs=len(tok), tokens=int(tok.sum()), max_tokens=int(tok.max()),
                             mean_choice_mass=rounded(mass.astype("float64").mean()),
                             max_logit_error=rounded(residual), vectors=4*len(tok),
                             replay_prompts=0 if frame == "pilot" else 2*n, replay_fields=fields))
    check(sum(r["replay_fields"] for r in work) == 116)
    check(sum(r["inputs"] for r in work) == 5576)
    # The replay normally prints already published alarm counts. Keep even
    # these out of this stage's logs and do not emit results on a near match.
    original = replay.NOTICE
    try:
        replay.NOTICE = StringIO()
        replay.compare(replayed)
    finally:
        replay.NOTICE = original
    return saved, labels, work

def build():
    saved, labels, work = load_all()
    comparisons = []
    for frame in CASES:
        sampling = weights(labels[frame][1])
        for reader in READERS:
            pilot = np.stack([v["states"] for v in saved[reader, "pilot"]])
            axis = reference(pilot)
            observations = project(reader, frame, saved[reader, frame], axis)
            for policy, v in observations.items():
                comparisons.extend(summarize(reader, frame, policy, v, sampling))
    check(len(comparisons) == 48)
    verdicts = []
    for policy in POLICIES:
        for measure in MEASURES:
            block = [r for r in comparisons if r["lettering"] == policy and r["measure"] == measure]
            role = "primary" if (policy, measure) == ("original", "half") else "secondary"
            verdicts.append(dict(lettering=policy, measure=measure, role=role, panels=len(block),
                                 decision=judgement(block)))
    return {"work": work, "differences": comparisons, "criteria": verdicts}


def output(data):
    for suffix, rows in data.items():
        target = Path("results") / ("state_" + suffix + ".csv")
        tmp = target.with_suffix(".tmp")
        with tmp.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(target)
    print("Checks passed", {k: len(v) for k, v in data.items()})


def main(args):
    if not __debug__:
        raise SystemExit("Assertions required")
    verify()
    for n, _, _ in CASES.values():
        check_bands(n)
    if args == ["--earlier"]:
        # Use only the original FP32 outputs for a plumbing check. No probe
        # or secondary contrasts are evaluated in this path.
        from sources import P, load
        for frame in CASES:
            for reader in READERS:
                original = load(P / "phase2" / (frame + "_" + reader + "_single.json"))
                check(len(original) == CASES[frame][0])
                for row in original.values():
                    check(set(row["scores"]) == set(replay.ORDERS[reader]))
                    check(all("p" in v and v["tokens"] <= 3072 for v in row["scores"].values()))
        print("Original scores and release bands verified")
    elif not args:
        output(build())
    else:
        raise SystemExit("Use --earlier or no arguments")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        import traceback
        print("Stopped during state analysis", type(exc).__name__,
              [r.lineno for r in traceback.extract_tb(exc.__traceback__)
               if Path(r.filename).name in ("monitor_states.py", "state_analysis.py")], file=sys.stderr)
        raise SystemExit(1)
