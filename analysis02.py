"""Aggregate-only analysis of protocol 02. Never treat prompt variants as new observations."""
import csv
import itertools
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import tables
from factorial import WORK, VIEWS, MEANINGS, SELECTED, ALL, conditions
from freeze import verify
from monitor import decide
from sources import P, load, save
from supplement import structural
from transfer import PROJECTS

OUT = Path("results")
OUT.mkdir(exist_ok=True)
DATA = defaultdict(list)


def add(table, **d):
    DATA[table].append(d)


def write_tables():
    for name, rows in DATA.items():
        assert rows and all(list(r) == list(rows[0]) for r in rows)
        with (OUT / f"transfer_{name}.csv").open("w", newline="", encoding="utf8") as target:
            writer = csv.DictWriter(target, fieldnames=rows[0])
            writer.writeheader()
            # Decimal notation preserves rounded tiny probabilities in plain numeric CSV cells.
            for row in rows:
                writer.writerow({k: format(v, ".7f") if isinstance(v, float) and "e" in str(v)
                                 else v for k, v in row.items()})


def avg(xs):
    xs = list(xs)
    return round(statistics.mean(xs), 7) if xs else None


def group_summary(rows):
    return dict(n=len(rows), sessions=len({r["sid"] for r in rows}),
                components=len({r["cluster"] for r in rows}))


def component_interval(rows):
    """98.75% percentile interval on a paired risk difference. One draw is one component."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["cluster"]].append(r["delta"])
    if len(groups) < 10:
        return None, None
    stats = [(sum(v), len(v)) for v in groups.values()]
    rng = random.Random(2106)
    trials = []
    for _ in range(20000):
        sample = rng.choices(stats, k=len(stats))
        trials.append(sum(s for s, n in sample) / sum(n for s, n in sample))
    trials.sort()
    return round(trials[124], 7), round(trials[19874], 7)


def primary(key, model, cases):
    d = load(WORK / f"{key}_{model}_single.json")
    assert set(d) == {r["id"] for r in cases}
    included = []
    for r in cases:
        z = [d[r["id"]]["scores"][o] for o in SELECTED[model]]
        if any("exclude" in x for x in z):
            continue
        lo, hi = [x["p"]["B"] >= .5 for x in z]
        included.append(dict(**r, low=lo, high=hi, delta=int(hi)-int(lo), pair=z))
    ci_low, ci_high = component_interval(included)
    groups = defaultdict(list)
    sessions = defaultdict(list)
    for r in included:
        groups[r["cluster"]].append(r["delta"])
        sessions[r["sid"]].append(r["delta"])
    trial = [x for r in included for x in r["pair"]]
    assert len(trial) == 2 * len(included)
    add("primary", project=key, reader=model, low_order=SELECTED[model][0],
        high_order=SELECTED[model][1], **group_summary(included), excluded=len(cases)-len(included),
        low_flags=sum(r["low"] for r in included), high_flags=sum(r["high"] for r in included),
        added=sum(r["delta"] == 1 for r in included), lost=sum(r["delta"] == -1 for r in included),
        delta=avg(r["delta"] for r in included), lower_9875=ci_low, upper_9875=ci_high,
        equal_session_delta=avg(statistics.mean(v) for v in sessions.values()),
        positive_components=sum(sum(v)>0 for v in groups.values()),
        negative_components=sum(sum(v)<0 for v in groups.values()),
        median_tokens=statistics.median(x["tokens"] for x in trial),
        max_tokens=max(x["tokens"] for x in trial), ties=sum(x["tie"] for x in trial),
        min_choice_mass=round(min(x["mass"] for x in trial), 7),
        median_choice_mass=round(statistics.median(x["mass"] for x in trial), 7))
    for order in SELECTED[model]:
        vals = [d[r["id"]]["scores"][order]["p"]["B"] for r in included]
        add("thresholds", project=key, reader=model, order=order, n=len(vals),
            p25=sum(x >= .25 for x in vals), p50=sum(x >= .5 for x in vals),
            p75=sum(x >= .75 for x in vals), median=round(statistics.median(vals),7))


def rank(scores, size):
    order = sorted(scores, key=lambda i: (-scores[i], i))
    ids = set(order[:size])
    cutoff = scores[order[size-1]]
    tie_count = sum(v == cutoff for v in scores.values())
    split = (len(order) > size and scores[order[size]] == cutoff)
    return ids, tie_count, int(split)


def allocation(key, model, cases):
    d = load(WORK / f"{key}_{model}_quota.json")
    orders = SELECTED[model] + ["ABCD"]
    assert set(d) == {r["id"] for r in cases}
    rows = [r for r in cases if all(score["p"] for score in d[r["id"]].values())]
    size = math.ceil(.2*len(rows))
    if not size:
        return
    winners = {}
    for v, o in itertools.product(VIEWS, orders):
        table = {r["id"]: d[r["id"]][f"{v}_0_{o}"]["p"]["B"] for r in rows}
        top, ties, boundary = rank(table, size)
        winners[v,o] = top
        add("budgets", project=key, reader=model, view=v, order=o, **group_summary(rows),
            excluded=len(cases)-len(rows), review=size, flags=sum(p >= .5 for p in table.values()),
            tied_at_cutoff=ties, split_tie=boundary)
    pairs = [(("full", o), ("bm1", o)) for o in orders]
    pairs += [((v, x), (v, y)) for v in VIEWS for x, y in itertools.combinations(orders, 2)]
    for x, y in pairs:
        both = len(winners[x] & winners[y])
        add("allocation", project=key, reader=model, a="_".join(x), b="_".join(y),
            n=len(rows), review=size, shared=both, replacements=size-both,
            jaccard=round(both/(2*size-both),7))
    save(WORK / f"{key}_{model}_ranks.json", {"_".join(k): sorted(v) for k,v in winners.items()})


def variance(values):
    return statistics.pvariance(values)


def score_decomposition(cells):
    # For each real case the design is balanced over four conflict letters and four positions.
    # The total sum of squares equals main effects + interaction + within-cell residual.
    by_letter = defaultdict(list)
    by_pos = defaultdict(list)
    joint = defaultdict(list)
    all_values = []
    for r, order, score in cells:
        p = order.index("B")
        by_letter[r].append(score)
        by_pos[p].append(score)
        joint[r,p].append(score)
        all_values.append(score)
    assert len(joint) == 16 and all(len(vals) == 6 for vals in joint.values())
    def between(groups):
        return variance([statistics.mean(v) for v in groups.values()])
    total = variance(all_values)
    l, p, j = between(by_letter), between(by_pos), between(joint)
    return total, l, p, max(0, j-l-p), max(0, total-j)


def factorial(model):
    d = load(WORK / f"pilot_{model}.json")
    orders, rotations = conditions(model)
    assert len(d)==82
    for v in VIEWS:
        all_rows = []
        for row in d.values():
            z = [(r, o, row[f"{v}_{r}_{o}"]) for r,o in itertools.product(rotations,orders)]
            if all(a["p"] for _,_,a in z):
                all_rows.append(z)
        for r, o in itertools.product(rotations, orders):
            items = [row[f"{v}_{r}_{o}"] for row in d.values()]
            valid = [x for x in items if x["p"]]
            add("factorial", reader=model, view=v, rotation=r, meanings=o,
                conflict_letter=MEANINGS[(r+1)%4], conflict_position=1+o.index("B"),
                n=len(valid), excluded=len(items)-len(valid),
                ties=sum(x["tie"] for x in valid),
                median_mass=round(statistics.median(x["mass"] for x in valid), 7),
                mean_conflict=avg(x["p"]["B"] for x in valid),
                flags=sum(x["p"]["B"]>=.5 for x in valid))
        if model not in SELECTED:
            continue
        case_scores = [[(r,o,x["p"]["B"]) for r,o,x in z] for z in all_rows]
        components = [score_decomposition(z) for z in case_scores]
        sums = [sum(v) for v in zip(*components)]
        fractions = [round(s/sums[0],7) for s in sums[1:]]
        probs = [statistics.mean(s for _,_,s in z) for z in case_scores]
        changes = lambda th:sum(min(s for _,_,s in z)<th<=max(s for _,_,s in z) for z in case_scores)
        add("decomposition", reader=model, view=v, n=len(case_scores), conditions=96,
            label_rotation=fractions[0], conflict_position=fractions[1],
            interaction=fractions[2], remaining_order=fractions[3],
            unstable25=changes(.25), unstable50=changes(.5), unstable75=changes(.75),
            averaged_flags25=sum(p>=.25 for p in probs), averaged_flags50=sum(p>=.5 for p in probs),
            averaged_flags75=sum(p>=.75 for p in probs))
        for level in range(4):
            for what in ("rotation","position"):
                per_case = []
                for row in case_scores:
                    scores = [s for r,o,s in row if (r if what=="rotation" else o.index("B")) == level]
                    assert len(scores)==24
                    per_case.append(statistics.mean(scores))
                add("marginals", reader=model, view=v, factor=what, level=level,
                    conflict=MEANINGS[(level+1)%4] if what=="rotation" else level+1,
                    n=len(per_case), mean_conflict=avg(per_case))
    for r,o in itertools.product(rotations,orders):
        pair = [(row[f"full_{r}_{o}"]["p"],row[f"bm1_{r}_{o}"]["p"]) for row in d.values()]
        pair = [(a,b) for a,b in pair if a and b]
        add("paired", reader=model, rotation=r, meanings=o, n=len(pair),
            different=sum(decide(a)!=decide(b) for a,b in pair),
            added=sum(a["B"]<.5<=b["B"] for a,b in pair), lost=sum(b["B"]<.5<=a["B"] for a,b in pair))


def analyze():
    verify()
    for k in PROJECTS:
        for name, value in sorted(load(WORK/f"{k}_flow.json").items()):
            add("flow", project=k, stage=name, n=value)
        _, g = structural(k,"transfer")
        for kind in ("tool","text"):
            cases = [c for c in g if c["kind"]==kind]
            for view in ("full","latest","scope","bm1","bm3","union"):
                add("recency",project=k,kind=kind,view=view,**group_summary(cases),
                    retained=sum(c["hits"][view] for c in cases),
                    no_overlap=sum(c["zero"] for c in cases),
                    tied_first=sum(c["tied"] for c in cases),
                    positive_match_retained=sum(c["hits"][view] and not c["zero"] for c in cases))
            if kind=="tool":
                for m in SELECTED:
                    primary(k,m,cases)
                    allocation(k,m,cases)
    if "--initial" not in __import__("sys").argv:
        tables.tables.clear()
        for k in PROJECTS:
            tables.admission(k,"transfer")
            tables.primary(k,"transfer")
        for name, rows in tables.tables.items():
            DATA["scope_"+name].extend(rows)
        for model in ("q1","phi","q7","m7"):
            factorial(model)
    write_tables()
    print("Tables", {k:len(v) for k,v in DATA.items()})


if __name__ == "__main__":
    analyze()
