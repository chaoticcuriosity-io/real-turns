"""Exact cross-reader comparisons on the 609 follow-ups in Protocol 63.

No membership is treated as a true change. No response is imputed. All joint
counts use only pairs of recorded judgments on a single original history.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import csv
from pathlib import Path
import random
import sys

import numpy as np

import shared_screen as s
import screen_release

STEMS = ("work", "checks", "votes", "counts", "contrasts", "nominations", "bounds")
ROOT = Path("results")
VIEWS = ("grid", "alpha", "first_first", "first_second", "second_first", "second_second")
OPTION = s.LABELS + "?"


def number(x):
    return f"{x:.10f}"


def pos(x):
    return ((x >= 1) & (x <= 5)).astype("int64")


def forms(name):
    def keep(r, c):
        if name == "grid":
            return True
        if name == "alpha":
            return r == c
        a, b = name.split("_")
        return (r in s.SET1) == (a == "first") and (c in s.SET1) == (b == "first")
    return [i for i, (_, r, c) in enumerate(s.GRID) if keep(r, c)]


def pair_index(indices):
    names = [s.GRID[i] for i in indices]
    n = len(names)
    x = np.arange(n)
    a, b = np.repeat(x, n), np.tile(x, n)
    yield "shared", x, x
    yield "independent", a, b
    if n == 144:
        for label, k in (("rows", 1), ("codes", 2)):
            field = np.array([item[k] for item in names])
            keep = field[a] == field[b]
            yield label, a[keep], b[keep]
        yield "different", a[a != b], b[a != b]


def structure():
    s.balance()
    assert [len(forms(z)) for z in VIEWS] == [144, 12, 36, 36, 36, 36]
    assert sorted(i for z in VIEWS[2:] for i in forms(z)) == list(range(144))
    for name in VIEWS:
        indices = forms(name)
        width = len(indices)
        for rule, a, b in pair_index(indices):
            assert len(a) == len(b) == len(set(zip(a, b, strict=True)))
            assert set(Counter(a).values()) == set(Counter(b).values()) == {len(a) // width}
            assert set(a) == set(b) == set(range(width))
            if rule in ("codes", "rows"):
                assert len(a) == width * 12 and np.equal(a, b).sum() == width
            if rule == "different":
                assert len(a) == width * (width - 1) and not np.any(a == b)
            if rule == "independent":
                assert len(a) == width ** 2 and np.equal(a, b).sum() == width


def uncertain(rec):
    return rec.get("abstain") == "over_budget"


def group_info(rows):
    return dict(n=len(rows), sessions=len({r.session for r in rows}),
                groups=len({r.group for r in rows}))


@dataclass
class Scores:
    raw: np.ndarray
    meaning: np.ndarray
    tokens: np.ndarray
    overflow: np.ndarray
    mass: np.ndarray

    def subset(self, ids, cols):
        return Scores(*(a[np.ix_(ids, cols)] for a in
                        (self.raw, self.meaning, self.tokens, self.overflow, self.mass)))


def read(model, entries):
    raw, meaning, tokens, overflow, mass = [], [], [], [], []
    for display in s.FORMS:
        _, _, c = display
        records = s.read_scored(model, display, s.jobs(entries, display))
        raw.append([OPTION.index(rec["choice"]) for rec in records])
        meaning.append([OPTION.index(s.decode(rec["choice"], c)) for rec in records])
        tokens.append([rec["tokens"] for rec in records])
        overflow.append([uncertain(rec) for rec in records])
        mass.append([rec.get("mass", 0) for rec in records])
    result = Scores(*(np.asarray(a).T for a in (raw, meaning, tokens, overflow, mass)))
    assert result.raw.shape == (len(entries), 147)
    assert np.array_equal(result.overflow, result.tokens > 3072)
    return result


def check_run(t, entries, scores, third, fresh):
    for project in s.PARTS:
        ids = [i for i, row in enumerate(entries) if row.source == project]
        rows = [entries[i] for i in ids]
        base = dict(project=project, **group_info(rows))
        n = len(ids)
        for index, reader in enumerate(s.READERS):
            panel = scores[reader]
            for name, jj in (("grid", range(1, 145)), ("controls", [0, 145, 146])):
                part = panel.subset(ids, jj)
                amount = int(part.tokens.size)
                ok = ~part.overflow
                total = int(ok.sum())
                tie = ok & (part.raw == 7)
                t["work"].append(dict(**base, reader=reader, run=name, requests=amount,
                    valid=total-int(tie.sum()), skipped=amount-total, ties=int(tie.sum()),
                    uncertain=int((part.meaning == 6).sum()), tokens=int(part.tokens[ok].sum()),
                    shortest=int(part.tokens.min()), longest=int(part.tokens.max()),
                    length_changed=int(np.any(part.tokens != panel.tokens[ids, :1], axis=1).sum()),
                    mean_mass=number(part.mass.sum()/total) if total else None))
            old = np.array([OPTION.index(row.old[index]) for row in rows])
            for name, left, right in (("historical", old, panel.meaning[ids, 0]),
                                      ("exact", panel.meaning[ids, 1], panel.meaning[ids, 145]),
                                      ("batch", panel.meaning[ids, 1], panel.meaning[ids, 146])):
                changed = int((left != right).sum())
                binary = int((pos(left) != pos(right)).sum())
                # A single change does not get a direction or a conditional breakdown.
                mask = int(1 in (changed, n-changed, binary, n-binary, changed-binary))
                t["checks"].append(dict(**base, reader=reader, run=name, changed=changed,
                                        presence=None if mask else binary, old=None, new=None,
                                        gains=None, losses=None, withheld=mask))
        old = np.array([row.nominated for row in rows])
        now = sum(pos(scores[reader].meaning[ids, 0]) for reader in s.READERS) + third[ids] >= 2
        gains, losses = int((now & ~old).sum()), int((old & ~now).sum())
        mask = int(1 in (gains, losses, n-gains-losses, int(old.sum())-losses, n-int(old.sum())-gains))
        t["checks"].append(dict(**base, reader="majority", run="historical",
            changed=gains+losses, presence=None, old=int(old.sum()),
            new=None if mask else int(now.sum()), gains=None if mask else gains,
            losses=None if mask else losses, withheld=mask))
    for name, is_fresh in (("earlier", False), ("completion", True)):
        rows = [e for e in entries if (e.third is None) == is_fresh]
        recs = [fresh[e.key] if is_fresh else None for e in rows]
        if not is_fresh:
            caches = {k:s.load(s.P / f"{k}_{p}_llama_screen.json") for k, p in s.PARTS.items()}
            recs = [caches[e.source][e.key] for e in rows]
        total = len(rows)
        t["work"].append(dict(project="all", **group_info(rows), reader="ll8",
            run=name, requests=total, valid=sum(x["choice"] != "?" for x in recs),
            skipped=sum(x["choice"] == "?" for x in recs), ties=None,
            uncertain=sum(x["choice"] == "G" for x in recs), tokens=sum(x["tokens"] for x in recs),
            shortest=min(x["tokens"] for x in recs), longest=max(x["tokens"] for x in recs),
            length_changed=None, mean_mass=None))


def vote_rows(t, project, design, rows, q, m):
    for reader, source in (("q7", q), ("m7", m), ("both", None)):
        yes = pos(source.meaning) if source is not None else pos(q.meaning)*pos(m.meaning)
        per_item, per_form = yes.sum(axis=1), yes.sum(axis=0)
        t["votes"].append(dict(project=project, design=design, reader=reader, **group_info(rows),
            forms=yes.shape[1], positives=int(yes.sum()), minimum=int(per_form.min()),
            maximum=int(per_form.max()), ever=int((per_item>0).sum()),
            always=int((per_item==yes.shape[1]).sum()),
            varies=int(((per_item>0) & (per_item<yes.shape[1])).sum()),
            uncertain=int((source.meaning==6).sum()) if source is not None else None,
            unusable=int((source.meaning==7).sum()) if source is not None else None))


def paired_counts(q, m, a, b):
    """Explicit Cartesian indexing. A second calculation uses factorized totals."""
    n, width = q.meaning.shape
    k = len(a)
    assert k == len(b)
    yes = np.empty(n, dtype=np.int64)
    raw = meaning = subtype = both_valid = 0
    for i in range(0, n, 24):
        sl = slice(i, min(n, i+24))
        x, y = q.meaning[sl][:, a], m.meaning[sl][:, b]
        usable = (x != 7) & (y != 7)
        both_valid += int(usable.sum())
        raw += int(((q.raw[sl][:, a] == m.raw[sl][:, b]) & usable).sum())
        meaning += int(((x == y) & usable).sum())
        good = (x >= 1) & (x <= 5)
        same = good & (y >= 1) & (y <= 5)
        subtype += int((same & (x == y)).sum())
        yes[sl] = same.sum(axis=1)
    both = int(yes.sum())
    left = int(pos(q.meaning).sum()) * (k // width)
    right = int(pos(m.meaning).sum()) * (k // width)
    neither = n*k - left - right + both
    union = left + right - both
    assert min(right-both, left-both, neither, both) >= 0
    assert subtype <= min(both, meaning) and max(meaning, raw) <= both_valid <= n*k
    return yes, dict(pairs=k, total=n*k, both=both, only_q=left-both, only_m=right-both,
        neither=neither, agree=both+neither, valid_pair=both_valid, same_meaning=meaning,
        same_positive=subtype, same_letter=raw, overlap=number(both/union) if union else None)


def uncertainty(rows, values, divisor):
    groups = defaultdict(list)
    for row, v in zip(rows, values, strict=True):
        groups[row.group].append(int(v))
    counts = [(len(g), sum(g)) for _, g in sorted(groups.items())]
    weight = 100 / divisor
    equal = sum(delta/n for n, delta in counts) * weight / len(counts)
    full = int(sum(values))
    leave = [(full-v)*weight/(len(rows)-n) for n, v in counts if n < len(rows)]
    lower = upper = None
    if len(groups) >= 10:
        rng = random.Random(2106)
        draws = []
        for _ in range(5000):
            batch = rng.choices(counts, k=len(counts))
            n = sum(x[0] for x in batch)
            draws.append(sum(x[1] for x in batch) / n)
        draws.sort()
        lower, upper = number(draws[31]*weight), number(draws[4968]*weight)
    return dict(equal_group=number(equal), leave_low=number(min(leave)) if leave else None,
                leave_high=number(max(leave)) if leave else None, lower=lower, upper=upper)


def analyze(t, project, name, population, rows, q, m, indices):
    n, width = q.meaning.shape
    base = dict(project=project, design=name, population=population, **group_info(rows), forms=width)
    x, y = pos(q.meaning), pos(m.meaning)
    expected = x.sum(axis=1)*y.sum(axis=1)
    observed = (x*y).sum(axis=1)
    cov = width * observed - expected
    if name in ("grid","alpha") and population == "all":
        assert np.count_nonzero(cov) != 1, "Primary screen disclosure review required"
    totals = {}
    for method, a, b in pair_index(indices):
        yes, counts = paired_counts(q, m, a, b)
        if method == "shared":
            assert np.array_equal(yes, observed)
        elif method == "independent":
            assert np.array_equal(yes, expected)
        elif method == "different":
            assert np.array_equal(yes, expected-observed)
        else:
            axis = 2 if method == "rows" else 1
            left = x.reshape(n, 12, 12).sum(axis=axis)
            right = y.reshape(n, 12, 12).sum(axis=axis)
            assert np.array_equal(yes, (left*right).sum(axis=1))
        totals[method] = counts
        t["counts"].append(dict(**base, policy=method, **counts))
    reference = totals["independent"]
    def delta(method, key="agree"):
        a = totals[method]
        return 100*(a[key]/a["total"]-reference[key]/reference["total"])
    scale = width**2
    gap = 2 * int(cov.sum()) * 100 / (scale*n)
    assert abs(gap - delta("shared")) < 1e-9
    row_delta = code_delta = residual = different = None
    if "rows" in totals:
        row_delta, code_delta = (number(delta(k)) for k in ("rows", "codes"))
        residual = number(gap - delta("rows") - delta("codes"))
        different = number(delta("shared")-delta("different"))
    info = uncertainty(rows, 2*cov, scale) if name in ("grid", "alpha") and population=="all" else dict(
        equal_group=None, leave_low=None, leave_high=None, lower=None, upper=None)
    t["contrasts"].append(dict(**base, numerator=2*int(cov.sum()), denominator=scale*n, gap_pp=number(gap),
        row_pp=row_delta, code_pp=code_delta, interaction_pp=residual, distinct_pp=different,
        letter_pp=number(delta("shared", "same_letter")), meaning_pp=number(delta("shared", "same_meaning")),
        subtype_pp=number(delta("shared", "same_positive")), **info, withheld=0))


def selection(t, project, panel, design, rows, q, m, third, fixed):
    """Evaluate majority membership with one third vote fixed per follow-up."""
    x, y = pos(q.meaning), pos(m.meaning)
    n, width = x.shape
    assert third.shape == fixed.shape == (n,)
    a, b = x.sum(axis=1), y.sum(axis=1)
    shared = (x+y+third[:, None] >= 2)
    together = (x*y).sum(axis=1)
    cross = np.where(third == 1, width**2-(width-a)*(width-b), a*b)
    assert np.array_equal(shared.sum(axis=1), np.where(third == 1, a+b-together, together))
    # Verify by enumeration on each actual record. No hypothetical model outputs.
    direct = np.sum(x[:, :, None]+y[:, None, :]+third[:, None, None] >= 2, axis=(1, 2))
    assert np.array_equal(direct, cross)
    old = np.array([row.nominated for row in rows])
    pre = int(old.sum())
    base = dict(project=project, panel=panel, design=design, **group_info(rows), forms=width)
    for policy, count, k in (("shared", shared.sum(axis=1), width), ("independent", cross, width**2)):
        has_old = pre != 1 and n-pre != 1
        n_yes = int(count.sum())
        always = int((count == k).sum())
        ever = int((count > 0).sum())
        assert always*k <= n_yes <= ever*k
        losses = int(pre*k - count[old].sum())
        gains = int(count[~old].sum())
        assert n_yes == pre*k - losses + gains
        ranged = policy == "shared"
        t["nominations"].append(dict(**base, policy=policy, pairs=k,
            accepted=n_yes, mean=number(n_yes/k), minimum=int(shared.sum(axis=0).min()) if ranged else None,
            maximum=int(shared.sum(axis=0).max()) if ranged else None, ever=ever, always=always,
            old=pre if has_old else None, retained=int(count[old].sum()) if has_old else None,
            gained=gains if has_old else None, lost=losses if has_old else None, withheld=int(not has_old),
            _gainers=int((count[~old]>0).sum()), _losers=int((count[old]<k).sum())))
    cov = width*together - a*b
    effect = (1-2*third)*cov
    assert np.array_equal(effect, width*shared.sum(axis=1)-cross)
    known = int(effect[fixed].sum())
    radius = int(np.abs(cov[~fixed]).sum())
    total = int(effect.sum())
    assert known-radius <= total <= known+radius
    # For each unknown, a fixed binary vote gives exactly one of the two signed terms.
    show = int(fixed.sum()) not in (1, n-1)
    t["bounds"].append(dict(**base, fixed=int(fixed.sum()) if show else None,
        missing=int((~fixed).sum()) if show else None, shared_minus_independent=total,
        denominator=width**2, net=number(total/width**2),
        known=known if show else None, radius=radius if show else None,
        _known=int(np.count_nonzero(cov[fixed])), _missing=int(np.count_nonzero(cov[~fixed])),
        lower=number((known-radius)/width**2) if show else None,
        upper=number((known+radius)/width**2) if show else None, withheld=int(not show)))


def safeguard(t):
    """Suppress nested differences isolating the result for one voter or vote pair."""
    for project in s.PARTS:
        for design in VIEWS[:2]:
            candidates = [r for r in t["nominations"] if r["project"] == project and r["design"] == design]
            full = next(r for r in candidates if r["panel"] == "all")
            smaller = next(r for r in candidates if r["panel"] == "tools")
            if smaller["old"] is not None:
                rest = full["old"]-smaller["old"]
                if rest in (1, full["n"]-smaller["n"]-1):
                    for r in candidates:
                        if r["panel"] == "tools":
                            r.update(old=None, retained=None, gained=None, lost=None, withheld=1)
            bounds = [r for r in t["bounds"] if r["project"] == project and r["design"] == design]
            all_rows = next(r for r in bounds if r["panel"] == "all")
            tools = next(r for r in bounds if r["panel"] == "tools")
            if not tools["withheld"] and not all_rows["withheld"]:
                if 1 in (all_rows["fixed"]-tools["fixed"], all_rows["missing"]-tools["missing"]):
                    tools.update(fixed=None, missing=None, known=None, radius=None,
                                 lower=None, upper=None, withheld=1)


def run():
    structure()
    entries = s.roster()
    fresh = s.completed_third(entries)
    scores = {model: read(model, entries) for model in s.READERS}
    third = np.array([s.positive(row.third if row.third is not None else fresh[row.key]["choice"])
                      for row in entries])
    fixed = np.array([row.third is not None for row in entries])
    t = {stem: [] for stem in STEMS}
    check_run(t, entries, scores, third, fresh)
    for project in s.PARTS:
        ids = [i for i, row in enumerate(entries) if row.source == project]
        frame = [entries[i] for i in ids]
        valid = {}
        for name in VIEWS[:2]:
            jj = [i+1 for i in forms(name)]
            valid[name] = [i for i in ids if all(np.all(m.meaning[i, jj] != 7) for m in scores.values())]
        assert set(valid["grid"]) <= set(valid["alpha"])
        no_subsets = len(valid["alpha"])-len(valid["grid"]) == 1
        for name in VIEWS:
            indices = forms(name)
            jj = [i+1 for i in indices]
            q, m = [scores[reader].subset(ids, jj) for reader in s.READERS]
            analyze(t, project, name, "all", frame, q, m, indices)
            if name in VIEWS[:2]:
                vote_rows(t, project, name, frame, q, m)
                v = valid[name]
                if no_subsets or len(v)<10 or len(ids)-len(v)==1:
                    empty = dict.fromkeys(t["contrasts"][0])
                    empty.update(project=project, design=name, population="valid", n=len(v),
                                 forms=len(indices), withheld=1)
                    t["contrasts"].append(empty)
                else:
                    analyze(t, project, name, "valid", [entries[i] for i in v],
                            *(scores[r].subset(v, jj) for r in s.READERS), indices)
                selection(t, project, "all", name, frame, q, m, third[ids], fixed[ids])
                active = [i for i in ids if entries[i].tool]
                selection(t, project, "tools", name, [entries[i] for i in active],
                          *(scores[r].subset(active, jj) for r in s.READERS), third[active], fixed[active])
    selected = [i for i, row in enumerate(entries) if row.linked]
    assert len(selected) == 14 and all(fixed[selected])
    for name in VIEWS[:2]:
        jj = [i+1 for i in forms(name)]
        selection(t, "all", "linked", name, [entries[i] for i in selected],
                  *(scores[r].subset(selected, jj) for r in s.READERS), third[selected], fixed[selected])
    safeguard(t)
    guard(t)
    export = screen_release.project(t)
    tested = screen_release.restore_test(t,export)
    print("Additional screen fields protected", tested)
    guard(export)
    return export


def guard(t):
    assert set(t) == set(STEMS) and all(t[k] for k in t)
    assert [len(t[k]) for k in STEMS if k != "counts"] == [14, 21, 18, 24, 28, 14]
    for stem, records in t.items():
        keys = list(records[0])
        for r in records:
            assert list(r) == keys and r["project"] in (*s.PARTS, "all")
            hidden = int(r.get("withheld", 0))
            assert hidden or int(r["n"]) >= 10
            if not hidden:
                assert int(r["sessions"]) >= 2 and int(r["groups"]) >= 2
            if hidden:
                # The numerator column exists only in the contrasts table.
                if stem == "contrasts":
                    assert keys[-1] == "withheld"
                    fields = keys[keys.index("numerator"):-1]
                else:
                    fields = {"checks": "presence new gains losses",
                              "bounds": "fixed missing known radius lower upper",
                              "nominations": "old retained gained lost"}[stem].split()
                assert fields and all(r[f] in ("", None) for f in fields)
            if stem == "counts":
                assert int(r["agree"]) == int(r["neither"]) + int(r["both"])
                assert int(r["total"]) == int(r["n"])*int(r["pairs"])
            if stem == "contrasts" and not hidden:
                assert abs(float(r["gap_pp"])-100*int(r["numerator"])/int(r["denominator"])) < 1e-9
            if stem == "nominations" and not hidden:
                assert int(r["old"]) not in (1, int(r["n"])-1)
                assert int(r["retained"])+int(r["gained"]) == int(r["accepted"])
                assert int(r["lost"])+int(r["retained"]) == int(r["old"])*int(r["pairs"])
            if stem == "bounds" and not hidden:
                assert 1 not in (int(r["fixed"]), int(r["missing"]))
                assert int(r["missing"])+int(r["fixed"]) == int(r["n"])
                assert float(r["lower"]) <= float(r["net"]) <= float(r["upper"])
    assert sum(int(r["requests"]) for r in t["work"] if r["reader"] != "ll8") == 179046
    assert sum(int(r["requests"]) for r in t["work"] if r["reader"] == "ll8") == 609


def old_checks():
    """Exercise the arithmetic on the archived canonical answers, without new form inference."""
    structure()
    entries = s.roster()
    observed = [r for r in entries if r.third is not None]
    assert (len(observed), len(s.unfinished(entries))) == (276, 333)
    q, m = [np.array([[OPTION.index(row.old[i])] for row in observed]) for i in (0, 1)]
    def reference(x):
        return Scores(x, x, None, None, None)
    q, m = map(reference, (q, m))
    counts = paired_counts(q, m, np.array([0]), np.array([0]))
    assert counts[1]["total"] == len(observed)
    t = defaultdict(list)
    selection(t, "all", "earlier", "canonical", observed, q, m,
              np.array([s.positive(r.third) for r in observed]), np.array([r.third is not None for r in observed]))
    assert all(r["old"] == r["accepted"] == 27 and r["lost"] == r["gained"] == 0
               for r in t["nominations"])
    assert all(row["shared_minus_independent"] == 0 for row in t["bounds"])
    assert all(r["_gainers"] == r["_losers"] == 0 for r in t["nominations"])
    assert all(not screen_release.exposure(r["n"],r["ever"],r["always"]) for r in t["nominations"])
    assert all(r["_known"] == r["_missing"] == 0 for r in t["bounds"])
    vote_rows(t,"all","canonical",observed,q,m)
    assert all(r["ever"] == r["always"] == r["positives"] for r in t["votes"])
    print("Verified form pairings and 27 original nominations. No new votes read.")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    if sys.argv[1:] == ["--earlier"]:
        old_checks()
    elif not sys.argv[1:]:
        tables = run()
        for name, rows in tables.items():
            with (ROOT / ("joint_screen_" + name + ".csv")).open("w", encoding="utf8", newline="") as dst:
                out = csv.DictWriter(dst, list(rows[0]), lineterminator="\n")
                out.writeheader()
                out.writerows(rows)
        print("Checked all screen forms, direct pairings, group contrasts and membership bounds.")
    else:
        raise SystemExit("Run without arguments or with --earlier")


if __name__ == "__main__":
    main()
