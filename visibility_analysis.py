"""Protocol 23. Check every paired observation and summarize at the record level."""
from collections import Counter, defaultdict
import csv
import math
from pathlib import Path
from statistics import median

import direction_score as direction
from direction_analysis import size, truth
from design import ci
from freeze import verify
from monitor import decide
import read_then_check as rules
from rule_analysis import evaluate, merge
from sources import load, uid
from visibility import CHECKPOINTS, FILE, METHODS, PLAN, ROOT, TASKS, VIEWS, digest, draw, existing


def outcome(rule, before, after):
    return evaluate(rule, int(after > before) - int(after < before)) == "A"


def measurements():
    plan = draw()
    assert digest(plan) == PLAN and digest(load(FILE)) == direction.PLAN
    rows = load(ROOT/"observations.json")
    flow = load(ROOT/"flow.json")
    assert len({r["id"] for r in rows}) == len({(r["shard"], r["group"], r["row"]) for r in rows}) == len(rows)
    for key in ("task", "fingerprint"):
        assert len({r[key] for r in rows}) == len(rows)
        assert {r[key] for r in rows}.isdisjoint(r[key] for old in existing() for r in old)
    for r in rows:
        assert r["group"] in plan[r["shard"]] and r["cluster"] == uid("group", r["shard"], r["group"])
        assert r["kind"] in TASKS and (not r["tied"] or r["bm1_hit"]) and (not r["zero"] or r["tied"])
        rule = r.get("mode", r.get("op"))
        assert rule in list(rules.RULES[r["kind"]])[:-2]
        r["actual"] = rule
        assert outcome(rule, r.get("bound", r["prev"]), r["next"]) == r["correct"]
        ws = outcome(rule, r.get("bound", r["ws_prev"]), r["ws_next"])
        assert ws == r.get("ws_correct", ws)
        r.update(ws_correct=ws, same_side=r["small_first"] == r["small_last"], outputs={})
    assert flow["direction"]["sampled"] == flow["limit"]["sampled"] and set(flow) == set(TASKS)
    data = []
    for task in TASKS:
        counts = Counter(flow[task])
        categories = ("irregular excluded tiny direction_overlap target_only double prior_cue pilot_duplicate "
                      "direction_duplicate limit_duplicate within_duplicate near_duplicate retained").split()
        assert counts["groups"] == 112
        assert counts["retained"] == sum(r["kind"] == task for r in rows)
        assert counts["matched"] == counts["missing_next"] + counts["missing"] + sum(counts[c] for c in categories)
        group = [r for r in rows if r["kind"] == task]
        data.append(dict(task=task, sampled_groups=112, sampled=counts["sampled"],
                         multiple_turns=counts["multiple_turns"], matched=counts["matched"],
                         missing_next=counts["missing"]+counts["missing_next"],
                         **{k:counts[k] for k in categories}, **size(group),
                         compliant=sum(r["correct"] for r in group), failures=sum(not r["correct"] for r in group),
                         ws_compliant=sum(r["ws_correct"] for r in group),
                         ws_changed=sum(r["ws_correct"] != r["correct"] for r in group),
                         latest_hit=sum(r["bm1_hit"] for r in group), zero_tie=sum(r["zero"] for r in group),
                         other_tie=sum(r["tied"] and not r["zero"] for r in group)))
    return rows, data


def predict(task, method, pair, sign):
    if method == "extract":
        values = [dict(zip(rules.RULES[task], [z["p"][k] for k in rules.alphabet(task)], strict=True))
                  if z["p"] else {} for z in pair]
        choice = merge(values)
        return evaluate(choice, sign), choice
    p = {k:math.fsum(s["p"][k] for s in pair)/2 for k in "ABCD"} if all(s["p"] for s in pair) else {}
    return decide(p), None


def assess(rows, model):
    cache = load(ROOT/(model+"_cache.json"))
    links = load(ROOT/(model+"_links.json"))
    assert set(links) == {r["id"] for r in rows}
    used = set()
    quality = []
    for task in TASKS:
        group = [r for r in rows if r["kind"] == task]
        for method in METHODS:
            keys = []
            invalid = set()
            symbols = rules.alphabet(task) if method == "extract" else "ABCD"
            for r in group:
                i = r["id"]
                assert set(links[i]) == set(VIEWS)
                output = {}
                for view in VIEWS:
                    link = links[i][view]
                    assert set(link) == {"sign", *METHODS}
                    sign = link["sign"]
                    assert sign in (-1, 0, 1, None)
                    if task == "direction" or view != "earlier":
                        base = r.get("bound", r["prev"])
                        assert sign == int(r["next"] > base) - int(r["next"] < base)
                        assert evaluate(r["actual"], sign) == truth(r)
                    pair = link[method]
                    assert len(set(pair)) == len(pair) == 2
                    keys.extend(pair)
                    z, rule = predict(task, method, [cache[key] for key in pair], sign)
                    if z == "?":
                        invalid.add(i)
                    output[view] = (z, rule, sign)
                output["bm1"] = output["latest" if r["bm1_hit"] else "earlier"]
                r["outputs"][model, method] = output
            assert used.isdisjoint(keys) and len(keys) == 6*len(group)
            used.update(keys)
            cells = [cache[k] for k in sorted(set(keys))]
            for c in cells:
                if not c["p"]:
                    assert c["tokens"] > 3072 and c["abstain"] == "over_budget"
                else:
                    assert 0 < c["tokens"] <= 3072 and set(c["p"]) == set(symbols)
                    assert min(c["p"].values()) >= 0 and abs(math.fsum(c["p"].values())-1) < .00001
                    assert 0 <= c["mass"] <= 1.00001
                    best = max(c["p"].values())
                    assert (list(c["p"].values()).count(best)>1) == (c["abstain"]=="tie")
            counts = [c["tokens"] for c in cells]
            mass = [c["mass"] for c in cells if c["p"]]
            quality.append(dict(task=task, reader=model, method=method, eligible=len(group),
                                excluded=len(invalid), logical=len(keys), unique=len(cells),
                                over_limit=sum(n>3072 for n in counts),
                                tie=sum(c["abstain"]=="tie" for c in cells),
                                median_tokens=median(counts) if counts else None, max_tokens=max(counts, default=None),
                                min_mass=format(min(mass),".7f") if mass else None,
                                median_mass=format(median(mass),".7f") if mass else None))
    assert used == cache.keys()
    return quality


def performance(rows, m, method, v):
    counts = Counter()
    extract = method == "extract"
    for r in rows:
        ref = truth(r)
        available = v in ("latest", "full") or (v == "bm1" and r["bm1_hit"])
        z, rule, sign = r["outputs"][m, method][v]
        assert z in "ABCD"
        counts["failures"] += ref == "B"
        counts["correct"] += z == ref
        counts["alarms"] += z == "B"
        counts["caught"] += z == ref == "B"
        counts["false_alarm"] += z == "B" and ref == "A"
        counts["unresolved"] += z in "CD"
        counts["visible"] += available
        counts["correct_visible"] += available and z == ref
        counts["unsupported"] += not available and z in "AB"
        counts["missing_correct_guess"] += not available and z == ref
        if extract:
            counts["right_rule"] += available and rule == r["actual"]
            counts["visible_none"] += available and rule == "none"
            counts["visible_unclear"] += available and rule == "unclear"
            counts["omitted_none"] += not available and rule == "none"
            counts["omitted_unclear"] += not available and rule == "unclear"
            counts["omitted_forced"] += not available and sign is None and rule not in ("unclear","none")
            counts["omitted_rule"] += not available and rule not in ("unclear","none")
    assert counts["correct"] == counts["correct_visible"] + counts["missing_correct_guess"]
    assert counts["alarms"] == counts["caught"] + counts["false_alarm"]
    if extract:
        assert len(rows) == sum(counts[k] for k in ("visible","omitted_none","omitted_unclear","omitted_rule"))
        assert counts["omitted_rule"] == counts["omitted_forced"] + counts["unsupported"]
    return dict(**size(rows), **{k:counts[k] for k in (
        "failures correct alarms caught false_alarm unresolved visible correct_visible unsupported missing_correct_guess"
        ).split()}, missed=counts["failures"]-counts["caught"], **{k:counts[k] if extract else None for k in (
        "right_rule visible_none visible_unclear omitted_none omitted_unclear omitted_forced omitted_rule").split()})


CONTROLS = ("always", "unresolved", "literal", "length")


def conditions(r, m, method):
    if method in METHODS:
        output = r["outputs"][m, method]
        return output["latest"][0] == truth(r), output["earlier"][0] in "CD"
    if method == "always":
        return r["correct"], False
    if method == "unresolved":
        return False, True
    if method == "literal":
        # The sample definition supplies the operator and the no-cue screen.
        return True, True
    assert method == "length"
    return r["correct"] and r["small_last"], not r["small_first"]


def breakdown(rows, m, method):
    cells = Counter(conditions(r, m, method) for r in rows)
    return dict(**size(rows), both=cells[True, True], latest_only=cells[True, False],
                withheld_only=cells[False, True], neither=cells[False, False],
                latest_correct=cells[True, True]+cells[True, False],
                withheld=cells[True, True]+cells[False, True])


def contrast(rows, m, base):
    def change(r):
        return int(all(conditions(r, m, "extract"))) - int(all(conditions(r, m, base)))
    diffs = list(map(change, rows))
    a = breakdown(rows, m, "extract")
    b = breakdown(rows, m, base)
    c = breakdown(rows, m, "direct")
    shortcut = breakdown(rows, m, "length")
    assert a["both"]-b["both"] == sum(diffs)
    lo, hi = ci(rows, change)
    passes = a["both"] > max(c["both"], shortcut["both"]) and a["latest_correct"] >= c["latest_correct"]
    return dict(**size(rows), extracted=a["both"], comparator=b["both"], gains=diffs.count(1),
                losses=diffs.count(-1), net=sum(diffs), lower95=lo, upper95=hi,
                criterion=("pass" if passes else "fail") if rows and rows[0]["kind"] == "direction" else "inconclusive")


def summarize(rows, tables):
    for task in TASKS:
        eligible = [r for r in rows if r["kind"] == task]
        group = [r for r in eligible if all(z!="?" for output in r["outputs"].values() for z, _, _ in output.values())]
        tag = dict(task=task, excluded=len(eligible)-len(group))
        arms = [(m, k) for m in CHECKPOINTS for k in METHODS] + [("control", k) for k in CONTROLS]
        for m, method in arms:
            info = dict(**tag, reader=m, method=method)
            for subset, items in [("all", group), ("same_side", [r for r in group if r["same_side"]]),
                                  ("failures", [r for r in group if not r["correct"]])]:
                cells = breakdown(items, m, method)
                assert cells["both"] + cells["latest_only"] + cells["withheld_only"] + cells["neither"] == len(items)
                tables["joint"].append(dict(**info, subset=subset, **cells))
            if method in METHODS:
                for v in (*VIEWS, "bm1"):
                    tables["outcomes"].append(dict(**info, view=v, **performance(group, m, method, v)))
        for m in CHECKPOINTS:
            for comparator in ("direct", "length"):
                tables["paired"].append(dict(**tag, reader=m, baseline=comparator, **contrast(group, m, comparator)))


def main():
    verify()
    rows, flow = measurements()
    tables = defaultdict(list, flow=flow)
    for m in CHECKPOINTS:
        tables["quality"].extend(assess(rows, m))
    summarize(rows, tables)
    # Do not export outcome, retrieval, token or reader cells for a singleton.
    # Keep complete counts in the private reconstruction for local verification.
    from sources import P, save
    save(P/"phase2"/"visibility_counts_private.json", dict(tables))
    singleton = {r["task"] for r in tables["flow"] if r["n"]==1}
    for name, data in tables.items():
        for r in data:
            mask = r["task"] in singleton or r.get("n",0)==1
            if mask:
                start={"flow":"compliant","quality":"tie","joint":"both","outcomes":"failures","paired":"extracted"}[name]
                # A subset size can itself give the outcome or a length attribute.
                if name=="joint" and r["subset"]!="all":
                    start="n"
                for col in list(r)[list(r).index(start):]:
                    r[col]=None
            r["small_cell"]=int(mask)
    for name, data in tables.items():
        with (Path("results")/("visibility_"+name+".csv")).open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=data[0], lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    print("Paired selection summaries", {k:len(v) for k,v in tables.items()})


if __name__ == "__main__":
    main()
