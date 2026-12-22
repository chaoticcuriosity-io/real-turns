"""Study 63. Shared and crossed annotation forms for original user follow-ups."""
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import dataclass
import itertools
import json
import os
import sys
import time

from completed import verify_weights
from freeze import verify
from govern import PARTS, observations
from infer import Engine
from models import MODELS
from screen import question
from sources import P, load, uid
import spark
from supplement import structural

OUT = P / "shared_screen"
LABELS = "ABCDEFG"
NORMAL = LABELS[:6]
READERS = ("q7", "m7")
SET1 = ("BCDEFA", "CEBADF", "EACFBD", "AFEDCB", "FDABEC", "DBFCAE")
SET2 = ("CDEFAB", "DFCBEA", "FBDACE", "BAFEDC", "AEBCFD", "ECADBF")
LAYOUTS = SET1 + SET2
GRID = tuple((f"f{i:03}", r, c) for i, (r, c) in enumerate(itertools.product(LAYOUTS, repeat=2)))
FORMS = (("canonical", NORMAL, NORMAL), *GRID, ("repeat", SET1[0], SET1[0]),
         ("reorder", SET1[0], SET1[0]))
COUNTS = {"pi": (196, 8, 82, 4), "mono": (83, 4, 29, 2), "excel": (330, 15, 135, 8)}
THIRD = OUT / "ll8.json"


def positive(meaning):
    return int(meaning in {"B", "C", "D", "E", "F"})


def balance():
    assert len(set(LAYOUTS)) == 12 and NORMAL not in LAYOUTS
    assert len(set(x for x, r, c in FORMS)) == len(FORMS) == 147
    for order in (SET1, SET2):
        assert all(sorted(row) == list(NORMAL) for row in order)
        assert all(sorted(col) == list(NORMAL) for col in zip(*order, strict=True))
        assert Counter((x, y) for row in order for x, y in zip(row, row[1:])) == Counter(
            itertools.permutations(NORMAL, 2))
    for meaning in NORMAL:
        pairs = Counter((rows.index(meaning), codes.index(meaning)) for _, rows, codes in GRID)
        assert len(pairs) == 36 and set(pairs.values()) == {4}
    assert len(set((r, c) for _, r, c in GRID)) == 144
    assert len(set((r, c) for _, r, c in GRID if r == c)) == 12


def arrange(prompt, rows, codes):
    """Replace six answer rows only. Split on physical line feeds, never inside the JSON."""
    head, *tail = prompt.split("\n", 7)
    definitions, suffix = tail[:6], tail[-1]
    assert len(tail) == 7 and suffix.startswith("G quoted, automated, vague assent")
    assert all(d.startswith(m + " ") for m, d in zip(NORMAL, definitions, strict=True))
    entries = [LABELS[codes.index(m)] + definitions[NORMAL.index(m)][1:] for m in rows]
    return "\n".join([head, *entries, suffix])


def decode(letter, codes):
    if letter in ("?", "G"):
        return letter
    assert letter in tuple(NORMAL)
    return codes[NORMAL.index(letter)]


def check_grid(prompt):
    head, *definitions, tail = prompt.split("\n", 7)
    assert arrange(prompt, NORMAL, NORMAL) == prompt
    seen = set()
    for _, r, c in GRID:
        text = arrange(prompt, r, c)
        prefix, *opts, end = text.split("\n", 7)
        assert prefix == head and end == tail
        assert sorted(row[0] for row in opts) == list(NORMAL)
        assert ("".join(row[0] for row in opts) == NORMAL) == (r == c)
        assert [decode(row[0], c) for row in opts] == list(r)
        back = {decode(row[0], c): row[1:] for row in opts}
        assert [m + back[m] for m in NORMAL] == definitions
        seen.add(text)
    assert len(seen) == 144 and prompt not in seen


@dataclass
class Follow:
    source: str
    key: str
    session: str
    group: str
    prompt: str
    separate: str
    old: tuple
    third: str | None
    nominated: bool
    tool: bool
    linked: bool


def request_hash(prompt, reader):
    return uid("v1", MODELS[reader], prompt, LABELS, 3072)


def third_hash(prompt):
    return uid("json-v2", prompt, LABELS, spark.DIGEST)


def validate(rec, expected):
    assert rec["hash"] == expected and rec["choice"] in {*LABELS, "?"}
    assert type(rec["tokens"]) is int and rec["tokens"] > 0
    if rec["tokens"] > 3072:
        assert rec["abstain"] == "over_budget" and not rec["p"] and rec["choice"] == "?"
        return
    prob = rec["p"]
    assert set(prob) == set(LABELS) and all(0 <= x <= 1 for x in prob.values())
    assert abs(sum(prob.values()) - 1) < 1e-5 and 0 <= rec["mass"] <= 1.0001
    top = [x for x in prob if prob[x] == max(prob.values())]
    assert rec["choice"] == (top[0] if len(top) == 1 else "?")
    assert rec["abstain"] == ("" if len(top) == 1 else "tie")


def validate_third(item, prompt):
    assert item["hash"] == third_hash(prompt)
    assert item["choice"] in {*LABELS, "?"} and type(item["tokens"]) is int
    assert type(item["generated"]) is int and item["generated"] >= 0 and item["tokens"] > 0
    if item["tokens"] >= 4088:
        assert item["choice"] == "?"


def roster(deep=False):
    verify()
    balance()
    observations_all = observations()
    entries = []
    for source, part in PARTS.items():
        prefix = source + "_" + part
        group = [o for o in observations_all if o.source == source and o.kind == "screen"]
        tool = {r["update"] for r in structural(source, part)[1] if r["tier"] == "clean" and r["kind"] == "tool"}
        linked = [r["update"] for r in load(P / (prefix + "_cases.json"))
                  if r["tier"] == "clean" and r["kind"] == "tool"]
        assert len(linked) == len(set(linked))
        a, b, third = (load(P / (prefix + "_" + m + "_screen.json")) for m in (*READERS, "llama"))
        n, eligible, nt, nl = COUNTS[source]
        assert len(group) == n and len(tool) == nt and len(linked) == nl
        assert tool | set(linked) <= {o.user for o in group}
        assert sum(o.previous_screen for o in group) == eligible
        for o in group:
            key = o.user
            body = question([{"text": t} for t in o.text], "q7")
            assert body == question([{"text": t} for t in o.text], "m7")
            assert json.loads(body.split("\n")[-2]) == o.text
            separate = spark.independent(o.text)
            assert json.loads(separate.split("\n")[-2]) == o.text
            if deep:
                check_grid(body)
            for reader, data in zip(READERS, (a, b), strict=True):
                validate(data[key], request_hash(body, reader))
            old = a[key]["choice"], b[key]["choice"]
            votes = sum(map(positive, old))
            last = None
            if key in third:
                validate_third(third[key], separate)
                last = third[key]["choice"]
            else:
                assert votes == 0
            assert o.previous_screen == (votes + positive(last) >= 2)
            assert key not in linked or o.previous_screen
            entries.append(Follow(source, key, o.session, o.cluster, body, separate,
                                  old, last, o.previous_screen, key in tool, key in linked))
    assert len(entries) == len(set(row.key for row in entries)) == 609
    assert sum(row.tool for row in entries) == 246 and sum(row.linked for row in entries) == 14
    return entries


def path(model, form):
    return OUT / (model + "_" + form + ".json")


def keys(entries, form):
    labels = [uid("shared-screen-tie-order", row.key) if form == "reorder" else row.key
              for row in entries]
    assert len(set(labels)) == len(entries)
    return labels


def jobs(entries, display):
    name, rows, codes = display
    return [(label, arrange(item.prompt, rows, codes), LABELS)
            for label, item in zip(keys(entries, name), entries, strict=True)]


def read_scored(model, display, tasks):
    name, _, _ = display
    raw = load(path(model, name))
    assert set(raw) == {key for key, _, _ in tasks}
    result = []
    for key, prompt, letters in tasks:
        assert letters == LABELS
        rec = raw[key]
        validate(rec, request_hash(prompt, model))
        result.append(rec)
    return result


def check_prefix(target, keys_hashes, is_service=False):
    if not target.exists():
        return
    present = load(target)
    assert set(present) <= set(keys_hashes)
    for key, value in present.items():
        assert value["hash"] == keys_hashes[key]
    if is_service:
        assert list(present) == list(keys_hashes)[:len(present)]
    else:
        assert all(type(v["tokens"]) is int for v in present.values())


def score(model, entries):
    assert model in READERS
    verify_weights(model)
    OUT.mkdir(exist_ok=True)
    engine = Engine(model)
    assert len({engine.letters[m] for m in LABELS}) == 7
    start = time.perf_counter()
    for i, display in enumerate(FORMS, 1):
        name = display[0]
        tasks = jobs(entries, display)
        target = path(model, name)
        check_prefix(target, {key: request_hash(prompt, model) for key, prompt, _ in tasks})
        with open(os.devnull, "w") as sink, redirect_stdout(sink):
            engine.run(tasks, target, budget=3072)
        read_scored(model, display, tasks)
        print("SharedScreen", model, i, "of", len(FORMS), "elapsed",
              round(time.perf_counter() - start), flush=True)


def unfinished(entries):
    return sorted([row for row in entries if row.third is None],
                  key=lambda r: uid("shared-screen-third", r.key))


def completed_third(entries):
    raw = load(THIRD)
    assert set(raw) == {row.key for row in unfinished(entries)}
    for row in unfinished(entries):
        validate_third(raw[row.key], row.separate)
    return raw


def supplement(entries):
    remaining = unfinished(entries)
    assert remaining and not any(row.nominated for row in remaining)
    OUT.mkdir(exist_ok=True)
    check_prefix(THIRD, {row.key: third_hash(row.separate) for row in remaining}, True)
    spark.ask([(row.key, row.separate, LABELS) for row in remaining], THIRD)
    completed_third(entries)
    print("Filled original third-opinion coverage for", len(remaining), "user follow-ups.")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    option, = sys.argv[1:]
    if option == "--plan":
        frame = roster(True)
        print("Verified", len(frame), "screen inputs", len(GRID), "new forms", len(frame)*len(FORMS),
              "logical requests per workstation reader including controls", len(unfinished(frame)),
              "missing third opinions.")
    elif option in READERS:
        score(option, roster())
    elif option == "--third":
        supplement(roster())
    else:
        raise SystemExit("Choose --plan, q7, m7 or --third")


if __name__ == "__main__":
    main()
