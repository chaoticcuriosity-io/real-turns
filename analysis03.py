"""Protocol 03. Descriptive paired stability of local readers, no truth labels."""
from collections import Counter, defaultdict
from itertools import product
import csv
from pathlib import Path
import statistics
import sys

from design import ci
from factorial import MEANINGS, WORK
from freeze import verify
from larger import MODELS, INTERFACES, ORDERS, jobs
from sources import load, uid
from supplement import structural
from transfer import PROJECTS

RESULTS = Path("results")
VARIANTS = (*ORDERS, "bm1", "repeat")
EXPECTED = {"mono": 29, "excel": 135}


def read_checked_cache(model):
    planned = jobs(model)
    cache = load(WORK / f"large_{model}.json")
    if set(cache) != {r[0] for r in planned} or len(cache) != 16 * sum(EXPECTED.values()):
        raise ValueError("Incomplete large-reader cache. Resume larger.py first.")
    data = {}
    for key, project, case, interface, variant, request in planned:
        r = cache[key]
        condition = (project, case, interface, variant)
        assert tuple(r[s] for s in ("project", "case", "interface", "variant")) == condition
        assert r["input"] == uid(request) and condition not in data
        assert r["answer"] in list(MEANINGS) + ["?"]
        if r["answer"] != "?":
            assert 0 < r["tokens"] < 4084 and r["done"]
        data[condition] = r
    for proj, case, interface, variant in data:
        if variant == "repeat":
            assert data[proj, case, interface, variant]["input"] == data[proj, case, interface, "ABCD"]["input"]
    return data


def valid_group(items):
    return all(x in MEANINGS for x in items)


def changes(items, alarm=False):
    return len({x == "B" if alarm else x for x in items}) > 1


def transition(cases, interface, other):
    pairs = [(r[interface]["ABCD"], r[interface][other]) for r in cases]
    valid = [(x, y) for x, y in pairs if valid_group([x, y])]
    counts = Counter(valid)
    return dict(other=other, pairs=len(valid), excluded=len(pairs)-len(valid),
                changed=sum(x != y for x, y in valid),
                added=sum(x != "B" and y == "B" for x, y in valid),
                lost=sum(x == "B" and y != "B" for x, y in valid),
                **{x + y: counts[x, y] for x, y in product(MEANINGS, repeat=2)})


def evaluate(model):
    data = read_checked_cache(model)
    out = defaultdict(list)
    for project in PROJECTS:
        _, g = structural(project, "transfer")
        cases = [dict(id=c["id"], sid=c["sid"], cluster=c["cluster"]) for c in g
                 if c["kind"] == "tool" and c["tier"] == "clean"]
        assert len(cases) == EXPECTED[project]
        for c in cases:
            for interface in INTERFACES:
                c[interface] = {v: data[project, c["id"], interface, v]["answer"] for v in VARIANTS}
        for interface in INTERFACES:
            tags = dict(project=project, reader=model, interface=interface)
            for v in VARIANTS:
                current = [data[project, c["id"], interface, v] for c in cases]
                count = Counter(x["answer"] for x in current)
                lengths = [x["tokens"] for x in current if x["tokens"] is not None]
                out["conditions"].append(dict(**tags, variant=v, planned=len(current),
                    valid=len(current)-count["?"], invalid=count["?"],
                    **{x: count[x] for x in MEANINGS},
                    median_tokens=statistics.median(lengths) if lengths else None,
                    max_tokens=max(lengths, default=None),
                    missing_length=sum(not x["tokens"] for x in current),
                    over_budget=sum(t >= 4084 for t in lengths), incomplete=sum(not x["done"] for x in current)))
            panel = []
            for r in cases:
                vals = [r[interface][o] for o in ORDERS]
                if valid_group(vals):
                    panel.append(vals)
                    r[interface + "_varies"] = int(changes(vals, True))
            out["stability"].append(dict(**tags, n=len(panel), excluded=len(cases)-len(panel),
                varies_alarm=sum(changes(x, True) for x in panel),
                varies_verdict=sum(changes(x) for x in panel),
                always_C=sum(set(x) == {"C"} for x in panel),
                always_B=sum(set(x) == {"B"} for x in panel),
                any_AB=sum(bool(set(x) & {"A", "B"}) for x in panel),
                any_B=sum("B" in x for x in panel),
                **{"B_in_" + str(j): sum(x.count("B") == j for x in panel) for j in range(7)}))
            for other in ("bm1", "repeat"):
                out["transitions"].append(dict(**tags, **transition(cases, interface, other)))
        common = [r for r in cases if all(i + "_varies" in r for i in INTERFACES)]
        for r in common:
            r["delta"] = r["word_varies"] - r["letter_varies"]
        lower, upper = ci(common, lambda r: r["delta"])
        out["contrast"].append(dict(project=project, reader=model, n=len(common), excluded=len(cases)-len(common),
            sessions=len({r["sid"] for r in common}), components=len({r["cluster"] for r in common}),
            letter_only=sum(r["delta"] == -1 for r in common), word_only=sum(r["delta"] == 1 for r in common),
            both=sum(r["word_varies"] and r["letter_varies"] for r in common),
            neither=sum(not r["word_varies"] and not r["letter_varies"] for r in common),
            word_minus_letter=round(statistics.mean(r["delta"] for r in common),7) if common else None,
            lower_95=lower, upper_95=upper))
    return out


def main():
    verify()
    tables = defaultdict(list)
    for model in MODELS:
        for name, rows in evaluate(model).items():
            tables[name].extend(rows)
    RESULTS.mkdir(exist_ok=True)
    for name, rows in tables.items():
        with (RESULTS / f"larger_{name}.csv").open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Larger-reader tables", {k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
