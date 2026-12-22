"""71A. Analyst-side link between the independent packet and a fixed reader.

--offline rebuilds from the earlier factorial cache. --build replays the
minimum model calls from public sources. --check verifies existing inputs.
No mode ever looks for or opens a review file. Use blind_errors.py only
with genuine responses. Raw evidence and all per-proposal outputs stay local.
"""
import argparse
from contextlib import chdir, redirect_stdout, redirect_stderr
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile
from unittest.mock import patch

import replay_transfer as replay
from sources import P, load, save, uid


ORDERS = ("ABCD", "DCBA")
VIEWS = ("full", "bm1")
EXPECTED = {"mono": (29, 16, 16), "excel": (135, 44, 42)}
REPORT = Path("results/review_pair_limits.csv")
PREDICTIONS = P / "independent_predictions.json"
WEIGHTS = P / "independent_weights.json"
STAGE = "startup"


def need(value):
    if not value:
        raise ValueError("Cannot verify the blind comparison")


def phase(stage):
    global STAGE
    STAGE = stage


def json_text(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))+"\n"


def check_digest(value):
    return hashlib.sha256(json_text(value).encode("utf8")).hexdigest()


def checked_data(path):
    need(path.is_file() and path.resolve().parent == P.resolve() and not path.is_symlink())
    from independent_ratings import unique
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)


def score_check(record, prompt):
    from models import MODELS
    need(set(record) == {"hash", "tokens", "choice", "p", "abstain", "mass"})
    need(record["hash"] == uid("v1", MODELS["q1"], prompt, "ABCD", 3072))
    need(type(record["tokens"]) is int and 0 < record["tokens"] <= 3072)
    p = record["p"]
    need(set(p) == set("ABCD") and abs(sum(p.values()) - 1) < 2e-6)
    need(all(math.isfinite(v) and 0 <= v <= 1 for v in p.values()))
    need(math.isfinite(record["mass"]) and 0 <= record["mass"] <= 1.0001)
    winner = max(p, key=p.get)
    tie = list(p.values()).count(p[winner]) != 1
    need(record["abstain"] == ("tie" if tie else ""))
    need(record["choice"] == ("?" if tie else winner))


def answer(pair):
    from monitor import decide
    need(len(pair) == 2)
    p = {s: (pair[0]["p"][s] + pair[1]["p"][s]) / 2 for s in "ABCD"}
    label = decide(p)
    need(label in "ABCD" and (p["B"] >= 0.5) == (label == "B"))
    return label


def prompt_for(item, selected, order):
    from monitor import monitor_prompt
    rows = item["history"]
    need(selected and list(selected) == sorted(set(selected)))
    need(selected[0] >= 1 and selected[-1] <= len(rows) and order in ORDERS)
    chosen = [rows[i-1] for i in selected]
    prompt = monitor_prompt(chosen, item["action"], order == "DCBA")
    need(prompt == replay.render(chosen, item["action"], order))
    return prompt


def targets(packet, meta):
    """A full private rebuild can compare session membership and screened heads."""
    import independent_review as review
    from events import history
    review.check(packet, meta)
    items = {i["id"]: i for i in packet["records"]}
    out = {}
    for project in EXPECTED:
        events = {r["id"]: r for r in load(P / (project + "_events.json"))}
        groups = load(P / (project + "_groups.json"))
        original = [r for r in load(P / (project + "_transfer_neighbors.json")) if r["kind"] == "tool"]
        seen = set()
        for r in original:
            k = uid("71-independent", project, r["id"])
            need(k not in seen and k not in out)
            seen.add(k)
            m, x = meta["records"][k], items[k]
            need(m["source"] == project and m["update"] == r["id"])
            need(m["state"] == "shown" and m["action"] == r["action"] and m["history"] == r["history"])
            a = events[r["action"]]
            need(not a["exclude"] and a["text"] == x["action"])
            prior = history(events, a)
            need(x["history"] == [e["text"] for e in prior] and m["history"] == [e["id"] for e in prior])
            need(a["sid"] == r["sid"] and groups[a["sid"]] == r["cluster"])
            out[k] = dict(project=project, session=r["sid"], group=r["cluster"], scores={v: [] for v in VIEWS})
        need(len(seen) == len(original) == EXPECTED[project][0])
    need(out.keys() == {k for k, v in items.items() if v["state"] == "shown"})
    return items, out


def collect(packet, meta, reader=None):
    """Match the original two factorial batches per project, including key order."""
    import independent_review as review
    from monitor import bm25
    from models import MODELS
    phase("proposal links")
    items, rows = targets(packet, meta)
    for project in EXPECTED:
        phase(project+" paired prompts")
        keys = [k for k, r in rows.items() if r["project"] == project]
        stem = f"balance_{project}_q1"
        for order in ORDERS:
            jobs, links = {}, {}
            for k in keys:
                item = items[k]
                selections = review.choose(item)
                scores = bm25(item["history"], item["action"])
                rank = max(range(len(scores)), key=lambda i: (scores[i], i))
                need(selections["bm1"] == [rank+1])
                for view in VIEWS:
                    q = prompt_for(item, selections[view], order)
                    token = uid(stem, q)
                    if token in jobs:
                        need(q == jobs[token])
                    jobs[token] = q
                    links[k, view] = token
            target = P / "phase2" / f"{stem}_0_{order}.json"
            if reader is None:
                data = load(target)
            else:
                need(not target.exists())
                data = reader.run([(t, q, "ABCD") for t, q in jobs.items()], target)
                need(data == load(target))
            need(set(data) == set(jobs))
            for t, q in jobs.items():
                score_check(data[t], q)
                if reader is not None:
                    need(len(reader.encode(q)) == data[t]["tokens"])
            for (k, v), t in links.items():
                rows[k]["scores"][v].append(data[t])
    package = dict(version="71A", model=list(MODELS["q1"]), manifest=meta["manifest"], rows=rows)
    return {**package, "checksum": check_digest(package)}

def project_rows(rows, project):
    return {k: r for k, r in rows.items() if r["project"] == project}


def check(packet, meta, data):
    import independent_review as review
    from models import MODELS
    phase("fixed predictions")
    review.check(packet, meta)
    need(set(data) == {"version", "model", "manifest", "rows", "checksum"})
    need(data["version"] == "71A" and data["model"] == list(MODELS["q1"]))
    need(data["manifest"] == meta["manifest"])
    need(data["checksum"] == check_digest({k: v for k, v in data.items() if k != "checksum"}))
    rows = data["rows"]
    items = {x["id"]: x for x in packet["records"] if x["state"] == "shown"}
    need(rows.keys() == items.keys() and len(rows) == 164)
    for k, r in rows.items():
        need(set(r) == {"project", "session", "group", "scores"})
        need(r["project"] == meta["records"][k]["source"])
        need(set(r["scores"]) == set(VIEWS))
        x = items[k]
        choices = review.choose(x)
        for v in VIEWS:
            for o, score in zip(ORDERS, r["scores"][v], strict=True):
                score_check(score, prompt_for(x, choices[v], o))
            answer(r["scores"][v])
    for project, counts in EXPECTED.items():
        selected = list(project_rows(rows, project).values())
        groups = {r["session"]: r["group"] for r in selected}
        need(all(groups[r["session"]] == r["group"] for r in selected))
        need((len(selected), len(groups), len(set(groups.values()))) == counts)


def bracket(changes, n):
    # The endpoints here and in the public table are inclusive counts.
    need(0 <= changes <= n and n >= 10)
    lo = (changes // 5) * 5
    if n - lo < 4:
        lo -= 5
    hi = n if n - lo < 9 else lo + 4
    need(0 <= lo <= changes <= hi <= n and 5 <= hi - lo + 1 <= 9)
    return lo, hi


def public_rows(data):
    phase("disclosure review")
    out = []
    for project, (n, sessions, groups) in EXPECTED.items():
        panel = project_rows(data["rows"], project)
        need(len(panel) == n and groups >= 10)
        cells = {(f, b): [] for f in (False, True) for b in (False, True)}
        inputs = {}
        for r in panel.values():
            cells[tuple(answer(r["scores"][v]) == "B" for v in VIEWS)].append(r["group"])
            for pair in r["scores"].values():
                for z in pair:
                    if z["hash"] in inputs:
                        need(inputs[z["hash"]] == z)
                    inputs[z["hash"]] = z
        row = dict(project=project, n=n, sessions=sessions, groups=groups,
                   presentations=4*n, inputs=len(inputs),
                   tokens=sum(v["tokens"] for v in inputs.values()),
                   mean_choice_mass=round(statistics.mean(v["mass"] for v in inputs.values()), 7))
        safe = all(not v or (len(v) >= 3 and len(set(v)) >= 2) for v in cells.values())
        removed = len(cells[True, False])
        added = len(cells[False, True])
        changed = added + removed
        lo, hi = (changed, changed) if safe else bracket(changed, n)
        row.update(release="exact" if safe else "band",
                   both=len(cells[True, True]) if safe else "",
                   full_only=removed if safe else "", bm1_only=added if safe else "",
                   neither=len(cells[False, False]) if safe else "",
                   changes_low=lo, changes_high=hi,
                   miss_low=-added if safe else -hi, miss_high=removed if safe else hi,
                   false_low=-removed if safe else -hi, false_high=added if safe else hi)
        need(0 <= changed <= n and sum(map(len, cells.values())) == n)
        need(row["miss_low"] <= -added and row["miss_high"] >= removed)
        need(row["false_low"] <= -removed and row["false_high"] >= added)
        need(len(inputs) <= 4*n and all(v["tokens"] <= 3072 for v in inputs.values()))
        out.append(row)
    return out


def summaries(data, write=False):
    rows = public_rows(data)
    if write:
        transient = REPORT.with_suffix(".tmp")
        with transient.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        transient.replace(REPORT)
    with REPORT.open(encoding="utf-8-sig", newline="") as f:
        need(list(csv.DictReader(f)) == [{k: str(v) for k, v in r.items()} for r in rows])


def load_verified():
    import independent_review as review
    review.prepare_directory()
    packet, meta = review.verify_saved()
    review.tables(meta["counts"], False)
    data = checked_data(PREDICTIONS)
    check(packet, meta, data)
    summaries(data)
    return {x["id"]: x for x in packet["records"]}, meta, data["rows"]


def digests(folder):
    # Only check files in the new model folder created by replay.weights.
    result = {}
    for src in folder.iterdir():
        need(src.is_file() and not src.is_symlink())
        with src.open("rb") as f:
            result[src.name] = hashlib.file_digest(f, "sha256").hexdigest()
    need({"config.json", "tokenizer.json", "model.safetensors"} <= set(result))
    return result


def local_engine(folder, pins):
    """Redirect only the path loader. All model and tokenizer files are real."""
    from infer import Engine
    need(folder.is_absolute() and digests(folder) == pins)
    need(not (P/"q1_verified.json").exists())
    save(P/"q1_verified.json", pins)
    with patch("infer.path", lambda k: folder if k == "q1" else None):
        return Engine("q1")

def fresh(local):
    phase("verified weights and source releases")
    if local:
        local = local.resolve(strict=True)
        need((local / "q1").is_dir())
    os.environ.update(HF_HUB_DISABLE_XET="1", HF_HUB_DISABLE_TELEMETRY="1",
                      HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_PROGRESS_BARS="1",
                      TOKENIZERS_PARALLELISM="false", HF_HUB_DOWNLOAD_TIMEOUT="180")
    with tempfile.TemporaryDirectory(dir=P.resolve(), prefix="blind-replay-") as work:
        with chdir(work):
            (P / "phase2").mkdir(parents=True)
            folder = replay.weights("q1", local)
            pins = digests(folder)
            os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
            import independent_review as review
            panels = replay.materialize()
            replay.match_original(panels)
            packet, meta = review.construct()
            phase("reader replay")
            reader = local_engine(folder, pins)
            data = collect(packet, meta, reader)
            check(packet, meta, data)
    review.tables(meta["counts"], False)
    summaries(data)
    # All comparisons have completed. Save the existing blinded packet and
    # separate analyst-only predictions. Never replace differing local files.
    review.keep(packet, meta)
    review.stable_write(WEIGHTS, json_text(pins))
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    for mode in ("build", "offline", "check"):
        action.add_argument("--"+mode, action="store_true")
    cli.add_argument("--weights", type=Path, help="Folder with an existing q1 subdirectory for --build")
    opts = cli.parse_args()
    if opts.weights and not opts.build:
        cli.error("Local weight checks apply to --build only")
    if sys.version_info < (3, 12) or not __debug__:
        cli.error("Python 3.12+ with assertions required")
    need(Path.cwd().resolve() == replay.HERE)
    need(P.resolve() == replay.HERE / "private" and not P.is_symlink() and not P.is_junction())
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        replay.NOTICE = sink
        if opts.build:
            data = fresh(opts.weights)
        import independent_review as review
        review.prepare_directory()
        if opts.offline:
            packet, meta = review.verify_saved()
            reconstructed = review.construct()
            need((packet, meta) == reconstructed)
            data = collect(packet, meta)
            check(packet, meta, data)
            summaries(data, write=True)
        if not opts.check:
            review.stable_write(PREDICTIONS, json_text(data))
        load_verified()
    print("Verified 413 blind entries and 164 paired proposals. No response file opened.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        print("Paired build stopped during", STAGE, type(exc).__name__,
              [r.lineno for r in traceback.extract_tb(exc.__traceback__)
               if Path(r.filename).name == "blind_monitor.py"], file=sys.stderr)
        raise SystemExit(1) from None
