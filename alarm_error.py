"""Study 65. Necessary alarm error on a fixed subset of assessable proposals.

The tool calculation never reads or generates any proposal verdicts as
reference answers. A separate validation uses observed structural counts in
26 original conversations. Keep the two data paths distinct.
"""
from collections import defaultdict
import csv
from math import isqrt
from pathlib import Path
import sys

import numpy as np

from capacity import neighbors
from capacity_policy import MAP, START, END
from freeze import verify
from policy_bounds import OLD, NEW, one, ready
from reader_transfer import collect, templates

D = 480
SIZES = {"mono": 29, "excel": 135}
LEVELS = (25, 50, 80, 100)
VIEWS = ("full", "bm1", "both")
OUT = Path("results")


def smallest(values, m):
    """Check the prefix sum by optimizing a scalar integer threshold."""
    costs = tuple(map(int, values))
    assert 1 <= m <= len(costs) and all(0 <= v <= 2*D for v in costs)
    exact = sum(sorted(costs)[:m])
    # The expression below is never larger than any size-m sum.
    # At the mth smallest breakpoint it attains that sum, ties included.
    dual = max(m*t - sum(max(0, t-v) for v in costs) for t in set(costs))
    assert exact == dual
    return exact


def extrema(counts, d, m):
    u = np.minimum(counts, d-counts)
    assert u.shape == counts.shape and 0 <= u.min() <= u.max() <= d//2
    total = smallest(u, m)
    assert 2*total == m*d - sum(sorted(map(int, abs(2*counts-d)), reverse=True)[:m])
    return total


def diameter(a, pairs):
    d, n = a.shape
    assert d == D and len(pairs) == 3*D and a.dtype == bool
    packed = np.packbits(a, axis=1, bitorder="little")
    forms = [int.from_bytes(z.tobytes(), "little") for z in packed]
    wide = [(x ^ y).bit_count() for i, x in enumerate(forms) for y in forms[:i]]
    near = [(forms[i] ^ forms[j]).bit_count() for i, j in pairs]
    # Separately compute Hamming distances via a Gram matrix.
    signed = 2*a.astype(np.int32)-1
    distance = (n-signed @ signed.T)//2
    assert distance.min() == 0 and distance.max() == max(wide)
    assert distance.sum() == 2*sum(wide) == int((2*a.sum(0)*(D-a.sum(0))).sum())
    assert np.array_equal(distance[START, END], near)
    return dict(wide=2*sum(wide), adjacent=sum(near),
                max_wide=max(wide), max_adjacent=max(near))


def compare(project, reader, stats, changed):
    keys = dict(project=project, reader=reader, family="new")
    if reader in OLD:
        for view in VIEWS[:2]:
            ref = one("variation_fractions", **keys, view=view)
            assert int(ref["display_changes"]) == stats[view]["wide"]
            assert int(ref["evidence_changes"]) == changed
        ref = one("adjacent_effects", **keys, part="any")
        assert int(ref["swap_changes"]) == stats["full"]["adjacent"]
        assert int(ref["evidence_changes"]) == 3*changed
    else:
        ref = one("readers_alarms", frame=project, reader=reader)
        for key in ("wide", "adjacent"):
            assert stats["full"][key] == int(ref[key])
        assert changed == int(ref["evidence"])


def aggregate_bound(H, n, d, m):
    """Lower root of 2p(1-p) = residual/(m*d*d), rounded DOWN in ppm."""
    den = m*d*d
    residual = max(0, H - (n-m)*(d*d//2))
    assert 0 <= 2*residual <= den
    scale = 10**6
    sq = (den-2*residual)*scale**2
    ceiling = isqrt(sq//den)
    if ceiling*ceiling*den < sq:
        ceiling += 1
    value = (scale-ceiling)//2
    assert 0 <= value <= scale//2
    assert (scale-2*value)**2*den >= sq
    assert value == scale//2 or (scale-2*value-2)**2*den < sq
    return residual, value


def panel(project, reader, scores, idx, out):
    n = SIZES[project]
    assert len(idx) == n and set(scores) == set(VIEWS[:2])
    assert all(s.shape == (D, n) and np.isfinite(s).all() for s in scores.values())
    pairs = neighbors("noncyclic")
    assert pairs == list(zip(START, END))
    a, b = (scores[k] >= .5 for k in VIEWS[:2])
    flips = (a ^ b).sum(0)
    changed = int(flips.sum())
    stats = {v: diameter(s, pairs) for v, s in zip(VIEWS, (a, b))}
    compare(project, reader, stats, changed)
    ids = dict(project=project, reader=reader, n=n,
               groups=len({r["cluster"] for r in idx}))
    for v, rec in stats.items():
        out["displays"].append(dict(**ids, view=v, displays=D, changed=changed, **rec))
    counts = dict(full=a.sum(0), bm1=b.sum(0), both=a.sum(0)+b.sum(0))
    difference = abs(counts["bm1"]-counts["full"])
    assert np.all(difference <= flips)
    for level in LEVELS:
        m = (level*n + 99)//100
        base = dict(**ids, coverage=level, assessable=m)
        lows = {}
        for name, k in counts.items():
            d = D*2 if name == "both" else D
            low = lows[name] = extrema(k, d, m)
            total = m*d
            wide = int((2*k*(d-k)).sum())
            residual, ppm = aggregate_bound(wide, n, d, m)
            assert 2*low*(total-low) >= m*residual
            edge = {}
            for type_ in ("wide", "adjacent"):
                if name == "both":
                    edge["worst_"+type_] = None
                else:
                    h = stats[name]["max_"+type_]
                    edge["worst_"+type_] = (max(0, h-(n-m)) + 1)//2
                    assert wide == stats[name]["wide"]
            out["coverage"].append(dict(**base, view=name, displays=d, disagreements=wide,
                residual=residual, lower_ppm=ppm, minimum=low, maximum=total-low, total=total,
                exceeds_tenth=int(10*low > total), **edge))
        # The status and subset are common to both views.
        assert lows["both"] >= lows["full"]+lows["bm1"]
        delta = int(difference.sum()) - (smallest(difference, n-m) if n > m else 0)
        assert delta == sum(sorted(map(int, difference), reverse=True)[:m])
        turn = sum(sorted(map(int, flips), reverse=True)[:m])
        assert delta <= turn
        extra = lows["both"] - lows["full"] - lows["bm1"]
        assert extra <= delta
        out["shift"].append(dict(**base, separate=lows["full"]+lows["bm1"],
            shared=lows["both"], penalty=extra, max_change=delta, max_flips=turn, total=m*D))


def chat(out):
    import unsupported_agreement as check
    records, arrays = check.earlier()
    assert list(check.d.DISPLAYS[96:]) == MAP
    select = np.array([r["frame"] == "structure" for r in records])
    group = [r for i, r in enumerate(records) if select[i]]
    assert len(group) == 26 and len(set(r["cluster"] for r in group)) == 25
    assert all(check.prior.safe_for(group))
    y = np.array([not r["met"] for r in group], dtype=bool)
    n, missed = len(y), int(y.sum())
    assert n == 26 and missed == 7
    for reader in OLD:
        for view in ("latest", "full"):
            alarm = arrays[reader][96:, select, check.d.VIEWS.index(view), 1] >= .5
            assert alarm.shape == (D, n)
            k = alarm.sum(0)
            floor = extrema(k, D, n)
            c = n-missed
            fixed = missed*D + 2*smallest(k, c) - int(k.sum())
            assert fixed == sum(sorted(map(int, k))[:c])+sum(sorted(map(int, D-k))[:missed])
            false = int(alarm[:, ~y].sum())
            misses = int((~alarm[:, y]).sum())
            errors = int((alarm ^ y[None, :]).sum())
            assert false+misses == errors and floor <= fixed <= errors <= n*D-floor
            out["chat"].append(dict(project="structure", reader=reader, view=view, n=n,
                groups=25, displays=D, failures=missed, minimum=floor, known_count=fixed,
                errors=errors, false_alarms=false, misses=misses, total=n*D))


def guard(out):
    assert set(out) in ({"coverage", "displays", "shift", "chat"},
                        {"coverage", "displays", "shift"})
    models = OLD if "chat" in out else NEW
    sizes = dict(displays=8, coverage=48, shift=16, chat=4)
    for stem, rows in out.items():
        assert len(rows) == sizes[stem]
        keys = set()
        for r in rows:
            name = r["project"]
            assert r["reader"] in models
            assert int(r["n"]) == (26 if stem == "chat" else SIZES[name])
            assert 10 <= int(r["groups"]) <= int(r["n"])
            v = r.get("view", "")
            assert v in (("latest", "full") if stem == "chat" else VIEWS+("",))
            assert "coverage" not in r or int(r["coverage"]) in LEVELS
            key = name, r["reader"], v, r.get("coverage")
            assert key not in keys
            keys.add(key)
            assert not set(r) & {"case", "score", "path", "text", "id", "action", "sid", "item"}
            assert all(x is None or str(x) == "" or str(x).isdigit()
                       for k, x in r.items() if k not in ("project", "reader", "view"))
            if "assessable" in r:
                assert int(r["assessable"]) >= 8
            if stem == "chat":
                assert int(r["failures"]) == 7


def calculate(extra):
    verify()
    ready(extra)
    base = templates()
    out = defaultdict(list)
    for project in SIZES:
        for reader in NEW if extra else OLD:
            scores, ids, idx = collect(project, reader, base[project], defaultdict(list))
            assert ids == sorted(base[project]) and len(ids) == len(set(ids))
            panel(project, reader, scores, idx, out)
    if not extra:
        chat(out)
    guard(out)
    return out


def main():
    if not __debug__ or sys.argv[1:] not in (["--earlier"], ["--additional"]):
        raise SystemExit("Specify --earlier or --additional with assertions enabled")
    extra = sys.argv[1] == "--additional"
    out = calculate(extra)
    prefix = "floor_extra_" if extra else "floor_"
    for stem, rows in out.items():
        with (OUT / (prefix+stem+".csv")).open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("Verified display counts, coverage bounds and available controls.")


if __name__ == "__main__":
    main()
