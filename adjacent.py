"""Secondary check 31. Exchange neighboring verdict lines at fixed evidence."""
from collections import defaultdict
import csv
from itertools import product
from pathlib import Path

import numpy as np

from complete_menu import ALL, MAPPINGS, PANELS
from freeze import verify
from interface_effects import interval, labeldata, number
from menu_analysis import materialize

DISPLAYS = list(product(MAPPINGS, ALL))
LOOKUP = {d: j for j, d in enumerate(DISPLAYS)}
assert len(LOOKUP) == 576 and DISPLAYS[0] == ("ABCD", "ABCD")


def swap(order, row):
    return order[:row] + order[row:row+2][::-1] + order[row+2:]


def edges():
    for k, (mapping, order) in enumerate(DISPLAYS):
        neighbors = set()
        for r in range(3):
            moved = "B" in order[r:r+2]
            after = swap(order, r)
            j = LOOKUP[mapping, after]
            assert swap(after, r) == order and j != k and (j < 96) == (k < 96)
            assert moved == (order.index("B") != after.index("B"))
            neighbors.add(j)
            yield k, j, r+1, moved
        assert len(neighbors) == 3


def counts(values, prefix):
    return {prefix + key: int((np.sign(values) == sign).sum())
            for key, sign in [("_higher", 1), ("_same", 0), ("_lower", -1)]}


def summarize(frame, reader, family, part, mask, index, starts, adj, ev, d_adj, d_ev):
    s = starts[mask]
    a, b = adj[mask], ev[mask]
    step = a.astype(int) - b
    by_point = step.sum(axis=0)
    by_start = np.zeros(len(DISPLAYS), dtype=int)
    np.add.at(by_start, s, step.sum(axis=1))
    by_start = by_start[np.unique(s)]
    assert int(by_start.sum()) == int(by_point.sum()) == int(a.sum()) - int(b.sum())
    delta = by_point / len(s)
    by_sid = defaultdict(list)
    for entry, value in zip(index, delta):
        by_sid[entry["sid"]].append(value)
    main = frame != "pilot" and family == "new" and part == "any"
    lo, hi = interval(index, delta) if main else (None, None)
    score_a = d_adj[mask].mean()
    score_b = d_ev[mask].mean()
    return dict(project=frame, reader=reader, family=family, part=part, primary=int(main),
                n=len(index), sessions=len(by_sid), components=len({r["cluster"] for r in index}),
                starts=len(by_start), edits=len(s), comparisons=a.size,
                swap_changes=int(a.sum()), evidence_changes=int(b.sum()),
                swap_only=int((a & ~b).sum()), both=int((a & b).sum()),
                evidence_only=int((b & ~a).sum()), neither=int((~(a | b)).sum()),
                swap_fraction=number(a.mean()), evidence_fraction=number(b.mean()),
                difference=number(delta.mean()), lower9875=lo, upper9875=hi,
                session_difference=number(np.mean([np.mean(v) for v in by_sid.values()])),
                **counts(by_point, "point"), **counts(by_start, "start"),
                swap_distance=number(score_a), evidence_distance=number(score_b),
                distance_difference=number(score_a-score_b))


def panel(frame, reader, inputs, index):
    n = len(index)
    assert n == PANELS[frame][-1]
    full, top = inputs["full"], inputs["bm1"]
    assert full.shape == top.shape == (576, n)
    assert all(0 <= v.min() <= v.max() <= 1 for v in (full, top))
    starts, ends, rows, moved = map(np.asarray, zip(*edges()))
    assert len(starts) == 1728 and moved.sum() == 864
    x, y, z = full[starts] >= .5, full[ends] >= .5, top[starts] >= .5
    adj, ev = x != y, x != z
    d_adj, d_ev = np.abs(full[starts]-full[ends]), np.abs(full[starts]-top[starts])
    rows_out = []
    for t, (k, j, position, moves) in enumerate(zip(starts, ends, rows, moved)):
        mapping, first = DISPLAYS[k]
        rows_out.append(dict(project=frame, reader=reader, n=n, assignment=mapping,
                             meanings=first, row=int(position), neighbor=DISPLAYS[j][1],
                             moves=int(moves), before=int(x[t].sum()), after=int(y[t].sum()),
                             top=int(z[t].sum()), both_alarms=int((x[t] & y[t]).sum()),
                             gained=int((~x[t] & y[t]).sum()), lost=int((x[t] & ~y[t]).sum()),
                             evidence_gained=int((~x[t] & z[t]).sum()),
                             evidence_lost=int((x[t] & ~z[t]).sum()),
                             both_changed=int((adj[t] & ev[t]).sum())))
    aggregate = []
    for family, mask in [("new", starts >= 96), ("all", starts >= 0), ("canonical", starts == 0)]:
        for label, part in [("any", mask), ("upper", rows == 1), ("middle", rows == 2),
                            ("lower", rows == 3), ("moves", moved), ("stays", ~moved)]:
            aggregate.append(summarize(frame, reader, family, label, mask & part, index,
                                       starts, adj, ev, d_adj, d_ev))
        for field in ("swap_changes", "evidence_changes", "comparisons"):
            cells = [r[field] for r in aggregate[-6:]]
            assert cells[0] == sum(cells[1:4]) == sum(cells[4:])
    return rows_out, aggregate


def main():
    verify()
    out = {"edges": [], "effects": []}
    for reader in ("q1", "phi"):
        for frame in PANELS:
            _, inputs, ids = materialize(frame, reader, with_ids=True)
            index = labeldata(frame, ids)
            raw, sums = panel(frame, reader, inputs, index)
            out["edges"].extend(raw)
            out["effects"].extend(sums)
            print("Adjacent verdicts", frame, reader, len(ids), flush=True)
    for name, rows in out.items():
        with (Path("results") / ("adjacent_" + name + ".csv")).open(
                "w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
