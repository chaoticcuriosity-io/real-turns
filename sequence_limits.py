"""Release rules and exact aggregate bounds for Protocol 74.

No annotations are needed. Structural requests are counted by user window.
The disclosure check operates on summary totals, never on invented cases.
"""
from collections import Counter
from itertools import product
import random
import statistics

import blind_monitor as prior
from independent_review import choose
from relevance_paths import STRICT, need, phase

FIRST = {"mono": 21, "excel": 78}
FRAMES = ("all", "before_bundle")


def windows(packet, meta, source, scores=None):
    values = []
    for x in packet["records"]:
        k = x["id"]
        m = meta["records"][k]
        if m["source"] != source or not x["actions"]:
            continue
        if scores is None:
            bit = tuple(int(len(x["history"]) in choose(dict(history=x["history"], action=a))["bm1"])
                        for a in x["actions"])
        else:
            # These are changes in the alarm, not in the four-way choice.
            bit = tuple(int((p["full"] == "B") != (p["bm1"] == "B")) for p in scores[k])
        need(len(x["actions"]) == len(bit) > 0)
        values.append((m["session"], m["group"], bit, bit[:m["strict"]]))
    need(len(values) == prior.EXPECTED[source][0])
    need(sum(bool(s) for _, _, _, s in values) == STRICT[source])
    return values


def summarize(values, j):
    rows = [(w[0], w[1], w[j]) for w in values if w[j]]
    n = len(rows)
    return dict(n=n, sessions=len({s for s, _, _ in rows}), groups=len({g for _, g, _ in rows}),
                opportunities=sum(len(x) for _, _, x in rows),
                multiple=sum(len(x)>1 for _, _, x in rows),
                initial=sum(x[0] for _, _, x in rows), lower=sum(min(x) for _, _, x in rows),
                upper=sum(max(x) for _, _, x in rows))


def support(values):
    whole, prefix = [summarize(values, j) for j in (2, 3)]
    need(whole["groups"] >= prefix["groups"] >= 10)
    def complements(a, b):
        # Suppress both members of a nested pair if a direct subtraction
        # identifies a single window.
        return 1 in (a, b, whole["n"]-a, prefix["n"]-b, a-b)
    hide_m = complements(whole["multiple"], prefix["multiple"])
    hide_volume = 1 in (whole["opportunities"]-whole["n"], prefix["opportunities"]-prefix["n"],
                        whole["opportunities"]-prefix["opportunities"],
                        (whole["opportunities"]-whole["n"])-(prefix["opportunities"]-prefix["n"]))
    return whole, prefix, hide_m, hide_volume


def coverage(source, values):
    whole, prefix, hide_m, hide_volume = support(values)
    return [dict(project=source, frame=frame, windows=z["n"], sessions=z["sessions"], groups=z["groups"],
                 multiple="" if hide_m else z["multiple"],
                 opportunities="" if hide_volume else z["opportunities"])
            for frame, z in zip(FRAMES, (whole, prefix), strict=True)]


def allowed_exact(values):
    cells = {(x, y): [] for x, y in product((0, 1), repeat=2)}
    multi = {0: [], 1: []}
    for _, group, z, _ in values:
        variable = max(z)-min(z)
        cells[z[0], variable].append(group)
        if len(z)>1:
            multi[variable].append(group)
    return all(not c or (len(c) >= 3 and len(set(c)) >= 2) for c in (*cells.values(), *multi.values()))


def interval(values):
    grouped = {}
    for _, g, z, _ in values:
        grouped.setdefault(g, []).append(max(z)-min(z))
    labels = sorted(grouped)
    k = len(labels)
    need(k >= 10)
    group_mean = statistics.mean(statistics.mean(x) for x in grouped.values())
    totals = {k: sum(v) for k, v in grouped.items()}
    sizes = {k: len(v) for k, v in grouped.items()}
    rng = random.Random(2106)
    draws = []
    for _ in range(5000):
        draw = rng.choices(labels, k=k)
        draws.append(sum(totals[g] for g in draw)/sum(sizes[g] for g in draw))
    draws.sort()
    return tuple(round(x, 8) for x in (group_mean, draws[124], draws[4874]))


def retained_metrics(z):
    return z["initial"], z["lower"], z["upper"]


def components(totals, structure, strict):
    """Sums visible or bounded by arithmetic on the two releases."""
    result = {}
    for tag, offset in (("all", 0), ("prefix", 3)):
        if tag == "prefix" and not strict:
            continue
        z = structure[offset//3]
        first, low, high = totals[offset:offset+3]
        n, m = z["n"], z["multiple"]
        need(0 <= low <= first <= high <= n and high-low <= m)
        fields = dict(initial=first, other_initial=n-first, always=low, never=n-high,
                      lost=first-low, gained=high-first, variable=high-low, same=n-high+low,
                      multiple_same=m-(high-low), either=high, absent_somewhere=n-low)
        result.update({tag+"_"+k: v for k, v in fields.items()})
    if strict:
        for k in ("initial", "other_initial", "lost", "gained", "variable", "either", "absent_somewhere"):
            delta = result["all_"+k] - result["prefix_"+k]
            need(delta >= 0)
            result["extra_"+k] = delta
    return result


def shape_counts(values):
    """Aggregate types describe prefix availability and order, without keys."""
    counts = Counter()
    for _, _, x, y in values:
        shape = (len(x)>1, bool(y), len(y)>1, len(y)<len(x))
        cell = (x[0], max(x)-min(x), max(y)-min(y) if y else 0)
        counts[shape, cell] += 1
    return counts


def coordinates(shape, cell):
    _, exists, _, _ = shape
    f, varies, short_varies = cell
    return (f, f*(1-varies), max(f, varies),
            int(exists)*f, int(exists)*f*(1-short_varies), int(exists)*max(f, short_varies))

def shifts(counts, exact):
    """Feasible unit changes of aggregate cell counts within one structural type.

    A short prefix that varies also varies on the longer path. Without an
    extension the two variability flags are the same. When full estimates by
    group are public, no witness may vary the first or full-path state.
    """
    for key, n in counts.items():
        shape, before = key
        multi, _, short_multi, longer = shape
        original = coordinates(shape, before)
        for after in product((0, 1), repeat=3):
            _, v, t = after
            if (before == after or t > v or v > multi or t > short_multi or
                    (not longer and v != t) or (exact and before[:2] != after[:2])):
                continue
            candidate = coordinates(shape, after)
            delta = tuple(b-a for a, b in zip(original, candidate, strict=True))
            yield key, n, delta


def signature(totals, structures, exact, strict, phase_one):
    out = []
    for i, z in enumerate(structures[:2 if strict else 1]):
        f, lo, hi = totals[i*3:i*3+3]
        if i == 0:
            out.append(f if phase_one else prior.bracket(f, z["n"]))
        if i == 0 and exact:
            out.extend([lo, hi])
        else:
            out.extend([prior.bracket(lo, z["n"])[0], prior.bracket(hi, z["n"])[1]])
    return out


def witnesses(values, exact, strict, phase_one):
    """Require a distinct feasible value for each real singleton subtotal.

    A witness preserves known path lengths, the earlier first count or public
    band, and both proposed outward bounds. We seek sufficient witnesses with
    one or two shifts of count mass. Failure to find one withholds data, even
    when a larger change might exist. There are no record-level assignments.
    """
    counts = shape_counts(values)
    structure = support(values)[:2]
    totals = retained_metrics(structure[0])+retained_metrics(structure[1])
    check = tuple(sum(n*coordinates(shape, cell)[i] for (shape, cell), n in counts.items()) for i in range(6))
    need(totals == check)
    refs = components(totals, structure, strict)
    target = signature(totals, structure, exact, strict, phase_one)
    protect = {k for k, value in refs.items() if value == 1}
    moves = list(shifts(counts, exact))
    if not protect:
        return True
    def inspect(delta):
        trial = tuple(a+b for a, b in zip(totals, delta, strict=True))
        if signature(trial, structure, exact, strict, phase_one) == target:
            changed = components(trial, structure, strict)
            protect.intersection_update(k for k, value in changed.items() if value == 1)
    for _, _, d in moves:
        inspect(d)
        if not protect:
            return True
    for i, (key, count, a) in enumerate(moves):
        for key2, _, b in moves[i:]:
            if key2 != key or count >= 2:
                inspect(tuple(x+y for x, y in zip(a, b, strict=True)))
                if not protect:
                    return True
    return False


def release(source, values, phase_one):
    phase("paired release")
    summaries = support(values)[:2]
    whole = summaries[0]
    choice = None
    for exact, strict in ((True, True), (False, True), (False, False)):
        if exact and (not phase_one or not allowed_exact(values)):
            continue
        if witnesses(values, exact, strict, phase_one):
            choice = (exact, strict)
            break
    out = []
    for j, (frame, z) in enumerate(zip(FRAMES, summaries, strict=True)):
        exact = choice is not None and choice[0] and j == 0
        show = choice is not None and (j == 0 or choice[1])
        lower = upper = variable = rate = equal = ci_low = ci_high = majority = ""
        form = "withheld"
        if exact:
            form = "exact"
            lower, upper = z["lower"], z["upper"]
            variable = upper-lower
            majority = int(2*lower > z["n"])
            rate = round(variable/z["n"], 8)
            equal, ci_low, ci_high = interval(values)
        elif show:
            form = "outward"
            lower = prior.bracket(z["lower"], z["n"])[0]
            upper = prior.bracket(z["upper"], z["n"])[1]
        if show:
            need(lower <= z["lower"] <= z["initial"] <= z["upper"] <= upper)
        out.append(dict(project=source, frame=frame, windows=z["n"], groups=z["groups"], release=form,
                        lower=lower, upper=upper, variable=variable, fraction=rate, equal_groups=equal,
                        low95=ci_low, high95=ci_high, guaranteed_majority=majority))
    if phase_one:
        need(whole["initial"] == FIRST[source])
    else:
        earlier, = [r for r in prior_public() if r["project"] == source]
        need(earlier["release"] == "band")
        need(prior.bracket(whole["initial"], whole["n"]) ==
             (int(earlier["changes_low"]), int(earlier["changes_high"])))
        need(all(r["release"] != "exact" for r in out))
    return out


def prior_public():
    import csv
    with prior.REPORT.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def retrieval(packet, meta):
    groups, outcomes = [], []
    for source in FIRST:
        values = windows(packet, meta, source)
        groups.extend(coverage(source, values))
        outcomes.extend(release(source, values, True))
    return groups, outcomes


def alarms(packet, meta, scores):
    rows = []
    for source in FIRST:
        values = windows(packet, meta, source, scores)
        rows.extend(release(source, values, False))
    return rows
