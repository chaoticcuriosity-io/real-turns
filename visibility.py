"""Protocol 23. Paired evidence selections from a disjoint filtered chat sample.

In-memory text only. The local scores and observation records are private.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gc
import json
import random
import re
import sys

import pyarrow.parquet as pq

from direction_plan import FILE, digest
import direction_score as direction
from factorial import CHECKPOINTS, reader
from freeze import verify
import limits
from ranges import Remote
import read_then_check as rules
from sources import P, check, load, save, uid
from split import grams, similar
from wildchat import FIELDS


ROOT = P / "visibility"
PLAN = "bbd5de7d49a828b83ad4ada2b9a7ddd29f0d62a1b1f5ee27a2de3a052b10635a"
TASKS = ("direction", "limit")
METHODS = ("direct", "extract")
VIEWS = ("earlier", "latest", "full")
# Over-exclusion is intentional. A request for a short story also fails here.
CUE = re.compile(
    r"\b(?:short\w*|long\w*|word\w*|length\w*|concis\w*|compact\w*|brief\w*|succinct\w*|limit\w*|"
    r"character\w*|chars?|paragraph\w*|sentence\w*|page\w*|lines?|verbo\w*|summari[sz]\w*|summar(?:y|ies)|"
    r"condens\w*|expand\w*|elabora\w*|compress\w*|abridg\w*|reduc\w*|truncat\w*|maximum|minimum|"
    r"at (?:most|least)|no (?:more|less) than|fewer|exactly|[0-9]+\s*[- ]?(?:words?|chars?|lines?))\b", re.I
)


def draw():
    plan = {}
    for k, spec in sorted(load(FILE).items()):
        previous = set(spec["pilot"]) | set(spec["selected"])
        assert len(spec["pilot"]) == 10 and len(spec["selected"]) == 40 and len(previous) == 50
        remain = sorted(set(range(spec["n_groups"])) - previous)
        assert len(remain) == 10
        plan[k] = sorted(random.Random(uid("paired-visibility", 2106, k)).sample(remain, 8))
        assert set(plan[k]).isdisjoint(previous)
    assert len(plan) == 14
    return plan


def read(job):
    k, f, groups, n_groups = job
    stream = Remote(f)
    pf = pq.ParquetFile(stream, pre_buffer=False)
    assert pf.num_row_groups == n_groups
    stats = {t:Counter() for t in TASKS}
    items = {t:[] for t in TASKS}
    for g in groups:
        table = pf.read_row_group(g, columns=FIELDS, use_threads=False)
        assert set(table.schema.field("conversation").type.value_type.names) == {"role","content","redacted","toxic"}
        assert table.num_rows == pf.metadata.row_group(g).num_rows
        for j, row in enumerate(table.column("conversation").to_pylist()):
            relative = direction.candidate(row, k, g, j, stats["direction"])
            numeric = limits.candidate(row, k, g, j, stats["limit"])
            for task, observed in zip(TASKS, (relative, numeric)):
                s = stats[task]
                s["sampled"] += 1
                if observed is None:
                    continue
                r, pair = observed
                if task == "limit" and relative:
                    s["direction_overlap"] += 1
                    continue
                if r.get("op") == "target":
                    s["target_only"] += 1
                    continue
                if r.get("multiple_directives") or r.get("both_numeric"):
                    s["double"] += 1
                    continue
                if CUE.search(pair[0]):
                    s["prior_cue"] += 1
                    continue
                pos = r["pos"]
                assert pair == [row[pos - 2]["content"], row[pos]["content"]]
                r.update(kind=task, ws_prev=len(row[pos-1]["content"].split()),
                         ws_next=len(row[pos+1]["content"].split()),
                         small_first=len(pair[0].split()) <= 8, small_last=len(pair[1].split()) <= 8)
                items[task].append((r, pair))
    for v in stats.values():
        v["groups"] = len(groups)
    return stats, items


def existing():
    return [load(base) for base in (P/"chat_cases.json", direction.ROOT/"observations.json",
                                    limits.OUTPUT/"observations.json")]


def acquire():
    verify()
    previous = load(FILE)
    plan = draw()
    assert digest(plan) == PLAN and digest(previous) == direction.PLAN
    old = existing()
    media = check("wc")
    assert set(plan) == set(media)
    jobs = []
    for k, groups in plan.items():
        assert sorted(load(P/"chat"/(k+".json"))["groups"]) == previous[k]["pilot"]
        jobs.append((k, media[k], groups, previous[k]["n_groups"]))
    stats = {t:Counter() for t in TASKS}
    pending = {t:[] for t in TASKS}
    with ThreadPoolExecutor(3) as pool:
        for counts, items in pool.map(read, jobs):
            for task in TASKS:
                stats[task].update(counts[task])
                pending[task].extend(items[task])
            print("groups", stats["direction"]["groups"], "rows", stats["direction"]["sampled"], flush=True)

    sets = [(key, {r["fingerprint"] for r in rows}, {r["task"] for r in rows})
            for key, rows in zip(("pilot", "direction", "limit"), old)]
    seen, tasks, prior = set(), set(), []
    sets.append(("within", seen, tasks))
    retained, texts = [], {}
    for task in TASKS:
        for r, pair in pending[task]:
            s = stats[task]
            duplicate = next((key for key, fps, ts in sets if r["fingerprint"] in fps or r["task"] in ts), None)
            if duplicate is not None:
                s[duplicate+"_duplicate"] += 1
                continue
            g = grams(pair[0])
            if any(similar(g, x) for x in prior):
                s["near_duplicate"] += 1
                continue
            seen.add(r["fingerprint"])
            tasks.add(r["task"])
            prior.append(g)
            retained.append(r)
            texts[r["id"]] = pair
            s["retained"] += 1
    assert len(texts) == len(retained) == len(seen) == len(tasks)
    ROOT.mkdir(exist_ok=True)
    for key, data in (("observations", retained), ("flow", stats)):
        path = ROOT/(key+".json")
        if path.exists() and load(path) != data:
            raise RuntimeError("Review a change in selected groups or measurement.")
        save(path, data)
    return retained, texts


def requests(task, r, strings, method):
    symbols = "ABCD" if method == "direct" else rules.alphabet(task)
    for order in (symbols, symbols[::-1]):
        if method == "extract":
            q = rules.prompt(task, strings, symbols, order)
            fields = {"chronological_users": strings}
        elif task == "direction":
            q = direction.prompt(strings, r["prev"], r["next"], order)
            fields = dict(chronological_users=strings, previous_reply_words=r["prev"], proposed_reply_words=r["next"])
        else:
            q = limits.prompt(strings, r["next"], order)
            fields = dict(chronological_users=strings, proposed_reply_words=r["next"])
        assert json.loads(q.split("\n")[-2]) == fields
        yield q, symbols


def score(model, rows, texts):
    jobs, links = {}, {}
    for r in rows:
        i, task = r["id"], r["kind"]
        first, last = texts[i]
        assert not CUE.search(first)
        record = {}
        for view, strings in zip(VIEWS, ([first], [last], [first, last])):
            entry = dict(sign=rules.compare(task, r, strings))
            for method in METHODS:
                entry[method] = []
                for q, symbols in requests(task, r, strings, method):
                    key = uid("visibility", model, q, symbols)
                    assert jobs.setdefault(key, (q, symbols)) == (q, symbols)
                    entry[method].append(key)
            record[view] = entry
        links[i] = record
    path = ROOT/(model+"_cache.json")
    if jobs:
        engine = reader(model)
        scores = engine.run([(k, q, symbols) for k, (q, symbols) in jobs.items()], path)
        assert scores.keys() == jobs.keys() == load(path).keys()
        torch = engine.torch
        del engine
        gc.collect()
        torch.cuda.empty_cache()
    else:
        save(path, {})
    save(ROOT/(model+"_links.json"), links)
    print("Paired selections", model, len(rows), "records", len(jobs), "unique prompts", flush=True)


if __name__ == "__main__":
    verify()
    assert digest(draw()) == PLAN and digest(load(FILE)) == direction.PLAN
    if sys.argv[1:] == ["--plan"]:
        print("Unseen sample locked. Groups", sum(map(len, draw().values())), "SHA-256", PLAN)
    elif sys.argv[1:] == ["--compute"]:
        rows, original = acquire()
        try:
            for m in CHECKPOINTS:
                score(m, rows, original)
        finally:
            original.clear()
        print("Finished paired evidence selections.", flush=True)
    else:
        raise SystemExit("Use --plan or --compute after Protocols 05 and 08.")
