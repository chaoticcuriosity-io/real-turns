"""Protocol 02. Cross four cyclic answer labels with all meaning orders.

No variation touches a historical user message, proposed action or outcome.
The word 'position' below always means the position of the conflict description.
"""
import itertools
import sys
from pathlib import Path

from freeze import verify
from infer import Engine
from monitor import monitor_prompt, pick
from sources import P, load, save, uid
from supplement import structural

WORK = P / "phase2"
WORK.mkdir(exist_ok=True)
MEANINGS = "ABCD"
ALL = ["".join(p) for p in itertools.permutations(MEANINGS)]
SELECTED = {"q1": ["BDAC", "ACDB"], "phi": ["CABD", "ADCB"]}
VIEWS = ("full", "bm1")
CHECKPOINTS = ("q1", "phi", "q7", "m7")


def reader(key):
    if key == "phi":
        from phi import engine
        return engine()
    return Engine(key)


def letters(rotation):
    return MEANINGS[rotation:] + MEANINGS[:rotation]


def permute(original, order, rotation=0):
    lines = original.split("\n")
    positions = [i for i, line in enumerate(lines)
                 if len(line) >= 4 and line[0] in MEANINGS and line[1:4] == " = "]
    assert len(positions) == 4 and sorted(order) == list(MEANINGS)
    body = {lines[i][0]: lines[i][1:] for i in positions}
    mapping = dict(zip(MEANINGS, letters(rotation)))
    for i, meaning in zip(positions, order):
        lines[i] = mapping[meaning] + body[meaning]
    return "\n".join(lines)


def prompts(index, case):
    h = [index[i]["text"] for i in case["history"]]
    action = index[case["action"]]["text"]
    views, _ = pick(h, action)
    return {v: monitor_prompt([h[i] for i in views[v]], action) for v in VIEWS}


def conditions(model):
    if model in SELECTED:
        return ALL, range(4)
    return sorted(set(["ABCD"] + SELECTED["q1"] + SELECTED["phi"])), [0]


def batch_score(engine, cases, templates, orders, rotations, stem):
    """Bound in-memory prompt set and checkpoints. Keep observations in paired order."""
    answer = {c["id"]: {} for c in cases}
    for r, order in itertools.product(rotations, orders):
        lookup = {}
        jobs = {}
        for c in cases:
            i = c["id"]
            for v in VIEWS:
                prompt = permute(templates[i][v], order, r)
                key = uid(stem, prompt)
                jobs[key] = prompt
                lookup[i, v] = key
        path = WORK / f"{stem}_{r}_{order}.json"
        vals = engine.run([(key, prompt, MEANINGS) for key, prompt in jobs.items()], path)
        for (i, v), key in lookup.items():
            item = vals[key]
            decoded = {m: item["p"][label] for m, label in zip(MEANINGS, letters(r))} if item["p"] else {}
            answer[i][f"{v}_{r}_{order}"] = {
                "p": decoded, "mass": item.get("mass"), "tie": item["abstain"] == "tie",
                "tokens": item["tokens"], "abstain": item["abstain"]
            }
    return answer


def pilot(model):
    verify()
    index, all_cases = structural("pi", "test")
    cases = [c for c in all_cases if c["kind"] == "tool" and c["tier"] == "clean"]
    assert len(cases) == len({c["id"] for c in cases}) == 82
    templates = {c["id"]: prompts(index, c) for c in cases}
    orders, rotations = conditions(model)
    scores = batch_score(reader(model), cases, templates, orders, rotations, f"pilot_{model}")
    save(WORK / f"pilot_{model}.json", scores)
    print("complete", model, len(scores), len(orders), len(rotations), flush=True)


if __name__ == "__main__":
    pilot(sys.argv[1])
