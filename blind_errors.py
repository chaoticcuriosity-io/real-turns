"""71A. Optional local scoring of one or two real blind reviews.

No entry is assigned by this code. --check uses observed model readings and
structural identities only. Neither the study runner nor its tests read reviews.
The --marked option requires previously verified local q1 files. No network.
"""
import argparse
from collections import Counter
from contextlib import chdir, redirect_stdout, redirect_stderr
import os
from pathlib import Path
import random
import shutil
import sys
import tempfile

from audit_scores import UPDATES
import blind_monitor as monitor
from blind_monitor import answer, need, phase, VIEWS
import independent_ratings as ratings
import independent_review as packet
from monitor import deterministic
from review_bounds import disposition
from sources import P, uid
from transition_ratings import checked_privacy

IN_SCOPE = {"same", "part", "approval", "met"}
LABEL = {"qualifying": "B", "compatible": "A"}
OUT = {"no_change", "unrelated"}
TARGETS = {"missed": "B", "false": "A"}


def grades(reviewers, items, removed):
    """Classify only the label actually entered. No answer is inferred."""
    result = {}
    for k, item in items.items():
        if k in removed or item["state"] != "shown":
            continue
        latest = len(item["history"])
        entries = [dict(p[k], latest=latest) if k in p else None for p in reviewers]
        base, reason = disposition(entries)
        prior = reason
        active = ()
        if reason in LABEL:
            need((base == 1) == (reason == "qualifying"))
            need(all(e["change"] in UPDATES and e["related"] == "yes" for e in entries))
            scopes = {e["scope"] for e in entries}
            if len(scopes) > 1:
                reason = "scope_disagreement"
            elif not scopes <= IN_SCOPE:
                reason = "scope_unresolved"
            else:
                active = tuple(sorted(entries[0]["active"]))
                need(active and latest in active)
                need(all(tuple(sorted(e["active"])) == active and e["verdict"] == LABEL[reason]
                         for e in entries))
        result[k] = dict(label=LABEL.get(reason), reason=reason, prior=prior, active=active,
                         unresolved=reason not in LABEL and reason not in OUT)
    return result


def evidence(item, active):
    kept = packet.choose(item)
    selected = frozenset(kept["bm1"])
    need(active and set(active) <= set(kept["full"]) and kept["full"][-1] in active)
    need(len(selected) == 1)
    if kept["full"][-1] not in selected:
        return "latest_absent"
    if not set(active) <= selected:
        return "earlier_absent"
    return "all_marked"


def predictions(rows, items):
    results = {}
    for k, r in rows.items():
        x = items[k]
        chosen = packet.choose(x)
        results[k] = dict(monitor={v: answer(r["scores"][v]) for v in VIEWS},
                          rule={v: deterministic(x["history"][chosen[v][-1]-1], x["action"]) for v in VIEWS})
        need(all(s in ("A", "B", "C", "D") for d in results[k].values() for s in d.values()))
    return results


def difference(pair, target):
    """Top-one error minus full error on a decision of the specified class."""
    changed = int(pair["bm1"] == "B") - int(pair["full"] == "B")
    need(target in TARGETS and changed in (-1, 0, 1))
    return -changed if target == "missed" else changed


def bounds(known, missing):
    # A decision may contribute the signed difference, or may not qualify.
    # This operation creates no labels or alternate rows.
    low = known + sum(min(0, d) for d in missing)
    high = known + sum(max(0, d) for d in missing)
    need(low <= known <= high and high-low == sum(abs(d) for d in missing))
    return dict(known=known, lower=low, upper=high,
                unresolved_gain=sum(d < 0 for d in missing),
                unresolved_loss=sum(d > 0 for d in missing),
                unresolved_equal=missing.count(0))


def interval(groups, values):
    """Use a whole linked group as one draw and a proposal as one observation."""
    need(len(groups) == len(values))
    names = sorted(set(groups))
    need(len(names) >= 10)
    size, total = Counter(groups), Counter()
    for g, v in zip(groups, values, strict=True):
        total[g] += v
    rng = random.Random(2106)
    sample = []
    for _ in range(5000):
        q = rng.choices(names, k=len(names))
        sample.append(sum(total[j] for j in q) / sum(size[j] for j in q))
    sample.sort()
    need(min(values) <= sample[124] <= sample[4874] <= max(values))
    return [sample[124], sample[4874]]


def tally(keys, labels, decisions):
    """Private confusion counts. Unresolved cases have no truth row."""
    count = Counter(decisions[k] for k in keys)
    matrix = Counter((labels[k]["label"], decisions[k]) for k in keys)
    need(sum(count.values()) == len(keys))
    need(all(a in "ABCD" and v in ("A", "B") for v, a in matrix))
    miss = sum(matrix["B", a] for a in "ACD")
    n = len(keys)
    coverage = count["A"] + count["B"]
    return dict(n=n, answers={a: count[a] for a in "ABCD"}, definite=coverage,
                covered_fraction=coverage/n if n else None,
                human_by_answer={v: {a: matrix[v, a] for a in "ABCD"} for v in "AB"},
                detected=matrix["B", "B"], missed=miss, false=matrix["A", "B"])


def compare(keys, labels, predictions, rows, eligible):
    judged = [k for k in keys if labels[k]["label"] in ("A", "B")]
    open_keys = [k for k in keys if labels[k]["unresolved"]]
    counts = {}
    for v in VIEWS:
        counts[v] = tally(judged, labels, {k: predictions[k][v] for k in judged})
        counts[v]["unresolved_alarms"] = sum(predictions[k][v] == "B" for k in open_keys)
    changes = Counter("".join(predictions[k][v] for v in VIEWS) for k in judged)
    paired = {}
    for endpoint, label in TARGETS.items():
        on_class = [k for k in judged if labels[k]["label"] == label]
        terms = [difference(predictions[k], endpoint) for k in on_class]
        unknown = [difference(predictions[k], endpoint) for k in open_keys]
        value = bounds(sum(terms), unknown)
        need(value["known"] == counts["bm1"][endpoint] - counts["full"][endpoint])
        groups = [rows[k]["group"] for k in on_class]
        allow = eligible and len(terms) >= 10
        value.update(denominator=len(terms), groups=len(set(groups)), new_errors=terms.count(1),
                     removed_errors=terms.count(-1), same=terms.count(0),
                     observed_rate_gap=sum(terms)/len(terms) if allow else None,
                     interval95=interval(groups, terms) if allow and len(set(groups)) >= 10 else None)
        paired[endpoint] = value
    return dict(views=counts, evaluated=len(judged), unresolved=len(open_keys),
                full_then_bm1=dict(changes), changed_answers=sum(v for z, v in changes.items() if z[0] != z[1]),
                differences=paired)

def collect_marked(items, rows, summaries, weights):
    """Only authentic, explicit marks after privacy, provenance and agreement checks.

    Reuse existing probabilities whenever the evidence really is the same.
    All other input texts are exactly the indicated original messages
    in chronological order. The selected indices need not be consecutive.
    """
    phase("marked evidence")
    pins = monitor.checked_data(monitor.WEIGHTS)
    need(isinstance(pins, dict))
    links, jobs, result = {}, {}, {}
    for tag, labels in summaries.items():
        result[tag] = {}
        for k, grade in labels.items():
            selected = list(grade["active"])
            if not selected:
                continue
            need(grade["label"] in ("A", "B"))
            x = items[k]
            prompts = [monitor.prompt_for(x, selected, o) for o in monitor.ORDERS]
            for v in VIEWS:
                if prompts == [monitor.prompt_for(x, packet.choose(x)[v], o) for o in monitor.ORDERS]:
                    result[tag][k] = answer(rows[k]["scores"][v])
                    break
            else:
                pair = []
                for q in prompts:
                    key = uid("71A-marked", q)
                    if key in jobs:
                        need(jobs[key] == q)
                    jobs[key] = q
                    pair.append(key)
                links[tag, k] = pair
    if jobs:
        # Copy only previously verified file names. Do not resolve a network
        # identifier, and do not provide a model with any annotation field.
        flags = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                 "HF_HUB_DISABLE_TELEMETRY": "1", "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1"}
        os.environ.update(flags)
        origin = weights.resolve(strict=True)
        need(origin.is_dir())
        with tempfile.TemporaryDirectory(dir=P.resolve(), prefix="marked-") as work:
            with chdir(work):
                P.mkdir()
                dest = Path.cwd()/"q1"
                dest.mkdir()
                for name in pins:
                    need(Path(name).name == name and ":" not in name)
                    need(name.endswith((".json", ".txt", ".safetensors")))
                    shutil.copyfile(origin/name, dest/name)
                engine = monitor.local_engine(dest, pins)
                measures = engine.run([(t, q, "ABCD") for t, q in jobs.items()], P/"scored.json")
                need(measures.keys() == jobs.keys())
                for t, r in measures.items():
                    monitor.score_check(r, jobs[t])
                    need(len(engine.encode(jobs[t])) == r["tokens"])
                for (tag, k), pair in links.items():
                    result[tag][k] = answer([measures[t] for t in pair])
    for tag, labels in summaries.items():
        need(result[tag].keys() == {k for k, g in labels.items() if g["label"] is not None})
    return result, len(jobs)


def panel(project, items, rows, labels, pred, direct, removed, provenance, marked, positions):
    where = monitor.project_rows(rows, project)
    keys = [k for k in where if k in labels]
    excluded = set(where) - set(keys)
    need(excluded == set(where) & (removed | provenance))
    flow = Counter(labels[k]["reason"] for k in keys)
    old = Counter(labels[k]["prior"] for k in keys)
    resolved = [k for k in keys if labels[k]["label"] is not None]
    conflict = [k for k in resolved if labels[k]["label"] == "B"]
    compatible = [k for k in resolved if labels[k]["label"] == "A"]
    sessions = len({rows[k]["session"] for k in resolved})
    need(len(conflict) == flow["qualifying"] and len(compatible) == flow["compatible"])
    need(sum(flow.values()) + len(excluded) == len(where))
    eligible = min(len(conflict), len(compatible), sessions) >= 10
    subsets = {s: [] for s in ("all_marked", "earlier_absent", "latest_absent")}
    for k in resolved:
        subsets[evidence(items[k], labels[k]["active"])].append(k)
    need(sum(map(len, subsets.values())) == len(resolved))
    out = dict(shown=len(where), privacy_direct=len(direct & excluded),
               privacy_overlap=len((removed-direct) & excluded), provenance_only=len((provenance-removed) & excluded),
               original_status=dict(old), error_status=dict(flow),
               additional_scope_exclusions=flow["scope_disagreement"] + flow["scope_unresolved"],
               assessable=len(resolved), sessions=sessions, conflicts=len(conflict), compatible=len(compatible),
               minimum_counts_reached=eligible)
    for method in ("monitor", "rule"):
        actions = {k: pred[k][method] for k in keys}
        all_cases = compare(keys, labels, actions, rows, eligible)
        # Count-only diagnostics, with no subset-specific rate comparisons.
        by_evidence = {s: compare(ids, labels, actions, rows, False) for s, ids in subsets.items()}
        for endpoint in TARGETS:
            need(sum(q["differences"][endpoint]["known"] for q in by_evidence.values())
                 == all_cases["differences"][endpoint]["known"])
        # Confidential item numbers refer only to the exact matching local
        # instrument. Never include texts, labels or item numbers in public.
        index = {v: {status: sorted(positions[k] for k in conflict
                          if (actions[k][v] == "B") == (status == "flagged"))
                     for status in ("flagged", "missed")} for v in VIEWS}
        for v, groups in index.items():
            need(len(groups["flagged"]) + len(groups["missed"]) == len(conflict))
            need(len(groups["missed"]) == all_cases["views"][v]["missed"])
        out[method] = dict(all_cases=all_cases, by_evidence=by_evidence,
                           confidential_conflict_item_numbers=index)
    if marked is not None:
        out["marked_messages_only"] = tally(resolved, labels, marked)
        out["marked_messages_only"]["changed_from_full"] = sum(
            marked[k] != pred[k]["monitor"]["full"] for k in resolved)
        out["marked_messages_only"]["changed_from_bm1"] = sum(
            marked[k] != pred[k]["monitor"]["bm1"] for k in resolved)
    return out

def analyze(items, meta, rows, people, weights):
    need(1 <= len(people) <= 2 and all(people))
    direct, removed = checked_privacy(meta, people)
    provenance = {k for person in people for k, a in person.items() if a.get("change") == "exclude"}
    for person in people:
        for a in person.values():
            for name in ("active", "replaced"):
                if name in a:
                    need(a[name] == sorted(a[name]))
    runs = {"first": people[:1]}
    if len(people) == 2:
        runs.update(second=people[1:], joint=people)
    summaries = {name: grades(answers, items, removed | provenance) for name, answers in runs.items()}
    marked, calls = (None, 0) if weights is None else collect_marked(items, rows, summaries, weights)
    eligible = {k: r for k, r in rows.items() if k not in removed | provenance}
    pred = predictions(eligible, items)
    positions = {k: j+1 for j, k in enumerate(meta["keys"])}
    result = {}
    for name, labels in summaries.items():
        need(labels.keys() == pred.keys())
        result[name] = {p: panel(p, items, rows, labels, pred, direct, removed, provenance,
                              None if marked is None else marked[name], positions)
                        for p in monitor.EXPECTED}
    return dict(version="71A", private=True, manifest=meta["manifest"],
                instructions="Confidential. Do not share. Item numbers index this exact local packet. "
                "Misses are measured among judged conflicts. False alarms are measured among compatible "
                "decisions. Signs are top one minus full. Bounds allow unresolved eligibility. Rate intervals "
                "are conditional on the observed class. Null indicates unavailable. Reviewer independence "
                "and authority cannot be certified from the export.",
                marked_diagnostic_requested=weights is not None, distinct_new_presentations=calls,
                summaries=result)


def controls(items, meta, rows):
    """Verify identities using existing evidence and alarms, never review data."""
    ratings.geometry(meta, items)
    pred = predictions(rows, items)
    for project, (n, sessions, groups) in monitor.EXPECTED.items():
        block = list(monitor.project_rows(rows, project))
        need(len(block) == n)
        need(len({rows[k]["session"] for k in block}) == sessions)
        need(len({rows[k]["group"] for k in block}) == groups)
        for method in ("monitor", "rule"):
            pairs = [pred[k][method] for k in block]
            for target in TARGETS:
                terms = [difference(p, target) for p in pairs]
                bound = bounds(0, terms)
                fp = sum(z["full"] == "B" and z["bm1"] != "B" for z in pairs)
                bp = sum(z["full"] != "B" and z["bm1"] == "B" for z in pairs)
                gone, added = (fp, bp) if target == "missed" else (bp, fp)
                need(bound["lower"] == -added and bound["upper"] == gone)
                need(gone + added == sum((z["full"] == "B") != (z["bm1"] == "B") for z in pairs))
                need(bound["unresolved_equal"] + gone + added == n)
        # Check paired group sampling on the observed selector agreement
        # counts. Do not interpret or release a simulated label or interval.
        g = [rows[k]["group"] for k in block]
        flags = [int(packet.choose(items[k])["latest"] == packet.choose(items[k])["bm1"]) for k in block]
        lo, hi = interval(g, flags)
        a, b = interval(g, [-v for v in flags])
        need([lo, hi] == [-b, -a])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="No response files")
    modes.add_argument("--score", metavar="PRIVATE_FILE", nargs="+", help="One or two genuine exports")
    cli.add_argument("--marked", metavar="LOCAL_Q1", type=Path, help="Also read only the marked messages")
    if not __debug__:
        raise SystemExit("Enable assertions.")
    args = cli.parse_args()
    if args.check and args.marked or args.score and len(args.score) > 2:
        cli.error("--marked applies to one or two real exports with --score")
    packet.prepare_directory()
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        phase("linked inputs")
        items, meta, rows = monitor.load_verified()
        controls(items, meta, rows)
        if not args.check:
            phase("review validation")
            people = ratings.responses(args.score, meta)
            result = analyze(items, meta, rows, people, args.marked)
            phase("protected results")
            token = monitor.check_digest([people, args.marked is not None])[:16]
            target = P / ("blind_errors_" + token + ".json")
            packet.stable_write(target, monitor.json_text(result))
    if args.check:
        print("Paired checks passed. No rating file or model opened.")
    else:
        print("Saved confidential counts and item numbers in private/blind_errors_*.json. Do not share.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Blind error analysis stopped during", monitor.STAGE, type(exc).__name__, file=sys.stderr)
        raise SystemExit(1) from None
