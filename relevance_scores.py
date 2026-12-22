"""74. Score actual later candidates, reusing every matched first reading.

--inputs computes workload only. --compute needs an idle local workstation
GPU. --offline reads a complete protected score grid. --check verifies it
against the public tables. No command in this script opens review responses.
"""
import argparse
from collections import Counter
from contextlib import chdir, contextmanager, redirect_stdout, redirect_stderr
import os
from pathlib import Path
import shutil
import sys
import tempfile

import blind_monitor as base
import relevance_paths as paths
import sequence_limits as limits
from sources import P, load, uid

ORDERS, VIEWS = base.ORDERS, base.VIEWS
WORK = paths.WORK
need = paths.need


def location(source, order):
    return WORK/f"{source}_{order}.json"


def check_first(packet, meta):
    """Join by source and update. The two instruments do not share review IDs."""
    paths.phase("first action check")
    old, original, rows = base.load_verified()
    need(meta["earlier"] == original["manifest"])
    seen = set()
    first = {}
    for x in packet["records"]:
        k = x["id"]
        r = meta["records"][k]
        previous = uid("71-independent", r["source"], r["update"])
        need(previous in old and previous not in seen)
        seen.add(previous)
        item, earlier = old[previous], original["records"][previous]
        need(x["history"] == item["history"] and r["history"] == earlier["history"])
        need((r["state"] == "shown") == bool(x["actions"]))
        need(earlier["state"] == r["state"] == item["state"])
        if r["actions"]:
            need(x["actions"][0] == item["action"] and r["actions"][0] == earlier["action"])
            first[k] = rows[previous]
            need(all(first[k][n] == r[n] for n in ("session","group")))
    need(len(first) == len(rows) == 164 and old.keys() == seen)
    return first


def queries(packet, meta, first, source, order):
    import independent_review as review
    slot = ORDERS.index(order)
    prefix = ("74-input", source, order)
    complete, links, repeated = {}, {}, {}
    for x in packet["records"]:
        k = x["id"]
        if meta["records"][k]["source"] != source:
            continue
        for j, action in enumerate(x["actions"]):
            item = dict(history=x["history"], action=action)
            views = review.choose(item)
            for v in VIEWS:
                q = base.prompt_for(item, views[v], order)
                code = uid(*prefix, q)
                if code in complete:
                    need(complete[code] == q)
                complete[code] = q
                links[k, j, v] = code
                if j == 0:
                    measured = first[k]["scores"][v][slot]
                    base.score_check(measured, q)
                    need(code not in repeated or repeated[code] == measured)
                    repeated[code] = measured
    new = {k: q for k, q in complete.items() if k not in repeated}
    need(new and not new.keys() & repeated.keys())
    need(len(links) == 2*sum(len(x["actions"]) for x in packet["records"]
                                if meta["records"][x["id"]]["source"] == source))
    return complete, links, repeated, new


def plan(packet, meta):
    first = check_first(packet, meta)
    logical = saved = fresh = 0
    for project in limits.FIRST:
        for order in ORDERS:
            _, links, repeated, new = queries(packet, meta, first, project, order)
            logical += len(links)
            saved += len(repeated)
            fresh += len(new)
    need(logical == 4*sum(len(x["actions"]) for x in packet["records"]) and saved == 644)
    need(saved+fresh <= logical)
    return logical, saved, fresh


@contextmanager
def engine(folder):
    """Use the owner’s verified checkpoint or a locally verified replay copy."""
    if folder is None:
        from completed import verify_weights
        from infer import Engine
        verify_weights("q1")
        yield Engine("q1")
    else:
        original = folder.resolve(strict=True)
        pins = base.checked_data(base.WEIGHTS)
        with tempfile.TemporaryDirectory(dir=P.resolve(), prefix="candidate-reader-") as root:
            with chdir(root):
                P.mkdir()
                dest = Path.cwd()/"q1"
                dest.mkdir()
                for name in pins:
                    need(Path(name).name == name and ":" not in name)
                    need(name.endswith((".json", ".txt", ".safetensors")))
                    shutil.copyfile(original/name, dest/name)
                reader = base.local_engine(dest, pins)
            yield reader


def compute(packet, meta, folder):
    first = check_first(packet, meta)
    WORK.mkdir(exist_ok=True)
    need(not WORK.is_symlink() and not WORK.is_junction() and WORK.resolve().parent == P.resolve())
    with engine(folder) as reader:
        for project in limits.FIRST:
            for order in ORDERS:
                paths.phase("later inputs")
                packet_all, _, repeated, new = queries(packet, meta, first, project, order)
                lengths = {t:len(reader.encode(q)) for t,q in packet_all.items()}
                need(min(lengths.values()) > 0 and max(lengths.values()) <= 3072)
                need(all(lengths[t] == r["tokens"] for t, r in repeated.items()))
                dest = location(project, order)
                need(not dest.is_symlink() and dest.resolve().parent == WORK.resolve())
                if dest.exists():
                    saved = load(dest)
                    need(saved.keys() <= new.keys())
                    for t, r in saved.items():
                        base.score_check(r, new[t])
                        need(r["tokens"] == lengths[t])
                received = reader.run([(t,q,"ABCD") for t,q in new.items()], dest)
                need(new.keys() == received.keys())
                need(all(received[t]["tokens"] == lengths[t] for t in new))

def read(packet, meta):
    first = check_first(packet, meta)
    need(all(location(p, o).is_file() for p in limits.FIRST for o in ORDERS))
    pairs = {x["id"]: [{v:[] for v in VIEWS} for a in x["actions"]]
               for x in packet["records"] if x["actions"]}
    work = []
    for project in limits.FIRST:
        paths.phase("complete grid validation "+project)
        stats = Counter()
        for order in ORDERS:
            _, links, repeated, new = queries(packet, meta, first, project, order)
            scores = load(location(project, order))
            need(scores.keys() == new.keys())
            for t, response in scores.items():
                base.score_check(response, new[t])
            merged = {**scores, **repeated}
            for (k, j, view), t in links.items():
                pairs[k][j][view].append(merged[t])
            stats.update(presentations=len(links), reused=len(repeated), fresh=len(new),
                         fresh_tokens=sum(r["tokens"] for r in scores.values()),
                         reused_tokens=sum(r["tokens"] for r in repeated.values()))
        need(stats["fresh"]+stats["reused"] <= stats["presentations"])
        work.append(dict(project=project, **stats))
    need(sum(r["reused"] for r in work) == 644)
    for k, v in pairs.items():
        need(v[0] == first[k]["scores"])
        need(all(set(z) == set(VIEWS) and all(len(q) == 2 for q in z.values()) for z in v))
    return pairs, work


def verified(write=False):
    packet, meta = paths.saved()
    coverage, selection = limits.retrieval(packet, meta)
    paths.table("coverage", coverage, False)
    paths.table("retention", selection, False)
    pairs, work = read(packet, meta)
    decisions = {k: [{v: base.answer(pair[v]) for v in VIEWS} for pair in panel]
                 for k, panel in pairs.items()}
    bounds = limits.alarms(packet, meta, decisions)
    paths.table("disagreement", bounds, write)
    paths.table("work", work, write)
    return packet, meta, pairs, decisions


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    for name in ("inputs", "compute", "offline", "check"):
        modes.add_argument("--"+name, action="store_true")
    cli.add_argument("--weights", type=Path, help="Existing local q1 directory after 71A --build")
    args = cli.parse_args()
    if args.weights and not args.compute:
        cli.error("Use --weights only for --compute")
    paths.first.prepare_directory()
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        packet, meta = paths.saved()
        logical, previous, count = plan(packet, meta)
        if args.compute:
            compute(packet, meta, args.weights)
            read(packet, meta)
        elif not args.inputs:
            verified(write=args.offline)
    print("Candidate input check", logical, "presentations", previous, "reused", count, "new requests")
    if args.compute:
        print("Completed all batches. Run --check against released summaries.")
    elif not args.inputs:
        print("All complete grids and paired comparisons verified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        safe = {"relevance_paths.py", "sequence_limits.py", "relevance_scores.py", "blind_monitor.py"}
        print("Stopped at", paths.STAGE, type(exc).__name__,
              [(Path(r.filename).name, r.lineno) for r in traceback.extract_tb(exc.__traceback__)
               if Path(r.filename).name in safe], file=sys.stderr)
        raise SystemExit(1) from None
