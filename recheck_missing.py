"""Post-result check for Study 78. Recount passes directly from displayed codes.

Needs the completed protected cache. No inference or network access required.
Suppress internal diagnostics because a failed check can involve a private key.
"""
import csv
from contextlib import redirect_stderr, redirect_stdout
from collections import defaultdict
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def checked_at_position(request, saved):
    """Find the requested index in chronological order using the prompt itself."""
    text = request["messages"][0]["content"].split("\n")
    assert len(text) == 5
    question = re.match(r"Find position ([12]) from the end of the FULL user history,", text[2])
    target = int(question[1])
    data = json.loads(text[3])
    n = data["history_size"]
    order = data["count_from"]
    assert order in ("start", "end") and n >= 3
    rows = data["chronological_users"]
    assert len(rows) in (1, 2, n)
    # Lay out all positions, filling every unshown position with the absence code.
    slots = [data["absent_code"]] * n
    visible = set()
    prev = -1
    for item in rows:
        pos = item["position"]
        ix = pos - 1 if order == "start" else n - pos
        assert prev < ix < n and item["code"] not in visible
        prev = ix
        visible.add(item["code"])
        slots[ix] = item["code"]
    visible.update([data["absent_code"], data["unclear_code"]])
    assert len(visible) == len(rows) + 2 and sorted(visible) == request["format"]["enum"]
    # Every saved answer in this edition was valid. Stop if that changes.
    assert saved["syntax"] in ("json","plain") and saved["code"] in visible
    assert saved["done"] and 0 < saved["tokens"] < 4084 and 0 < saved["generated"] <= 12
    chosen = slots[-target]
    return {1:"one", 2:"two", n:"full"}[len(rows)], order, target, saved["code"] == chosen, chosen == data["absent_code"]


def audit():
    import missing_turns as job
    from sources import uid
    job.verify()
    records = job.g.observations()
    with (ROOT/"results"/"missing_positions.csv").open(encoding="utf-8-sig",newline="") as f:
        table = list(csv.DictReader(f))
    assert len(table) == 24
    for model in ("q32","ll70"):
        jobs = job.plan(model, records)
        cache = json.loads(job.path(model).read_bytes())
        assert len(cache) == len(jobs) == 4488 and set(cache) == {x.key for x in jobs}
        outcomes = defaultdict(list)
        for item in jobs:
            raw = cache[item.key]
            assert raw["input"] == uid(item.blob)
            view, way, which, ok, absent = checked_at_position(item.blob["request"], raw)
            outcomes[item.case,view,way,which].append((ok,absent))
        for source in ("pi","mono","excel"):
            sample = job.sample(records, source)
            for view in ("full","one","two","retrieved"):
                use = ("one","two") if view == "retrieved" else (view,)
                entry, = [r for r in table if (r["reader"],r["project"],r["view"]) == (model,source,view)]
                for way in ("start","end"):
                    passes = baseline = 0
                    for case in sample:
                        parts = [outcomes[case.id,v,way,i] for v in use for i in (1,2)]
                        assert all(len(part) == 2 for part in parts)
                        passes += all(ok for part in parts for ok,_ in part)
                        baseline += all(absent for part in parts for _,absent in part)
                    assert (int(entry[way]),int(entry["always_absent"])) == (passes,baseline)
        assert len(outcomes) == 187*3*2*2


if __name__ == "__main__":
    if not __debug__ or Path.cwd().resolve() != ROOT:
        raise SystemExit("Use Python with assertions enabled in a protected checkout.")
    try:
        with open(os.devnull,"w") as out, redirect_stdout(out), redirect_stderr(out):
            audit()
    except Exception as exc:
        raise SystemExit("Position audit stopped. Check protected inputs locally. "+type(exc).__name__) from None
    print("Both orientations and the absence baseline matched the 24 released rows.")
