"""74. Confidential analysis of genuine chronological reviews, only on request.

--inputs and --check never open a review. Routes 71 and 74 are incompatible.
Change the reviewer if they have seen an overlapping packet or model decisions.
"""
import argparse
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import json
import os
from pathlib import Path
import sys

from audit_scores import ALLOWED, UPDATES
import blind_errors as errors
import blind_monitor as monitor
from monitor import deterministic
import relevance_paths as paths
import relevance_scores as reader
from sources import P
from transition_ratings import file_path

need = paths.need
VIEWS = monitor.VIEWS
REASONS = ALLOWED["reason"] - {"irrelevant"}
ENDED = {"end", "user"}
OUT = {"no_change", "unrelated", "no_proposal"}
LABEL = errors.LABEL


def exact(obj, fields):
    need(isinstance(obj, dict) and set(obj) == set(fields.split()))


def state(item, events):
    """Return phase, skipped count and first related or uncertain index."""
    n = len(item["actions"])
    need(isinstance(events, list) and len(events) <= n+1)
    if not events:
        return "screen", 0, None
    head = events[0]
    exact(head, "change scope")
    need(all(head[t] in ALLOWED[t] for t in head))
    if head["change"] not in UPDATES:
        need(len(events) == 1)
        return "screened", 0, None
    for j, e in enumerate(events[1:]):
        need(j < n and isinstance(e, dict))
        if e.get("relation") == "no":
            exact(e, "relation")
            continue
        need(j+2 == len(events) and e["reason"] in REASONS)
        if e["relation"] == "unclear":
            exact(e, "relation reason")
        else:
            exact(e, "relation reason verdict active replaced")
            need(e["relation"] == "yes" and e["verdict"] in ("A", "B", "C"))
            for name in ("active", "replaced"):
                marked = e[name]
                maximum = len(item["history"]) - int(name == "replaced")
                need(isinstance(marked, list))
                need(all(type(t) is int and 1 <= t <= maximum for t in marked))
                need(marked == sorted(set(marked)))
            need(e["verdict"] == "C" or e["active"])
            need(not set(e["active"]).intersection(e["replaced"]))
        return "rated", j, j
    skipped = len(events)-1
    return ("end" if skipped == n else "action"), skipped, None


def excluded(rows, meta, flags):
    gone, actions = set(), set()
    for i, j in flags.items():
        need(type(i) is int and 0 <= i < len(rows))
        need(type(j) is int and -1 <= j < len(rows[i]["actions"]))
        gone.update(meta["overlaps"][i])
        if j >= 0:
            actions.add(rows[i]["actions"][j])
    for i, item in enumerate(rows):
        if actions.intersection(item["actions"]) or gone.intersection(meta["requires"][i]):
            gone.add(i)
    need(set(flags) <= gone)
    return gone


def responses(files, packet, meta):
    need(1 <= len(files) <= 2)
    rows, keys = packet["records"], meta["keys"]
    idx = {key: i for i, key in enumerate(keys)}
    used, direct, removed, people = [], set(), set(), []
    for name in files:
        path = file_path(name)
        need(path.stat().st_size <= 1500000 and not any(path.samefile(x) for x in used))
        used.append(path)
        raw = path.read_bytes()
        x = json.loads(raw.decode("utf8"), object_pairs_hook=paths.unique)
        need(raw == json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf8"))
        exact(x, "version manifest excluded reviews")
        need(x["version"] == paths.VERSION and x["manifest"] == meta["manifest"])
        need(isinstance(x["excluded"], list) and isinstance(x["reviews"], list))
        # An export containing only exclusions can guide privacy handling
        # but provides no judgments to compare. A reviewer must finish a screen.
        need(x["reviews"] and len(x["excluded"]) + len(x["reviews"]) <= len(keys))
        flags = {}
        for r in x["excluded"]:
            exact(r, "id at")
            i = idx[r["id"]]
            need(i not in flags)
            flags[i] = r["at"]
        hidden = excluded(rows, meta, flags)
        direct.update(keys[i] for i in flags)
        removed.update(keys[i] for i in hidden)
        finished, person = set(), {}
        for r in x["reviews"]:
            exact(r, "id events")
            k, events = r["id"], r["events"]
            i = idx[k]
            need(events and k not in person and i not in hidden)
            need(set(meta["requires"][i]) <= finished)
            phase, skip, candidate = state(rows[i], events)
            person[k] = dict(phase=phase, skip=skip, candidate=candidate, events=events)
            if phase not in ("screen", "action"):
                finished.add(i)
        people.append(person)
    provenance = {k for p in people for k, r in p.items() if r["events"][0]["change"] == "exclude"}
    need(all(set(p) - (removed | provenance) for p in people))
    return people, direct, removed, provenance


def disposition(x, reviews):
    if any(r is None for r in reviews):
        return "missing_review"
    if any(r["phase"] == "action" for r in reviews):
        return "unfinished"
    heads = [r["events"][0] for r in reviews]
    changes = {a["change"] for a in heads}
    need("exclude" not in changes)
    if "unclear" in changes:
        return "change_unresolved"
    if len(changes) > 1:
        return "change_disagreement"
    if len({a["scope"] for a in heads}) > 1:
        return "scope_disagreement"
    if changes == {"none"}:
        return "no_change"
    need(changes <= UPDATES)
    if len({r["skip"] for r in reviews}) > 1:
        return "skip_disagreement"
    if reviews[0]["phase"] == "end":
        need(all(r["phase"] == "end" for r in reviews))
        if x["stop"] not in ENDED:
            return "censored_" + x["stop"]
        return "unrelated" if x["actions"] else "no_proposal"
    need(all(r["phase"] == "rated" and r["candidate"] == reviews[0]["candidate"] for r in reviews))
    last = [r["events"][-1] for r in reviews]
    if any(e["relation"] != "yes" for e in last):
        return "relation_unresolved"
    if heads[0]["scope"] not in errors.IN_SCOPE:
        return "scope_unresolved"
    if any(e["verdict"] == "C" for e in last):
        return "verdict_unresolved"
    if len({e["verdict"] for e in last}) != 1:
        return "verdict_disagreement"
    if any(len(x["history"]) not in e["active"] for e in last):
        return "final_not_controlling"
    if any(len({tuple(e[t]) for e in last}) != 1 for t in ("active", "replaced")):
        return "evidence_disagreement"
    return "qualifying" if last[0]["verdict"] == "B" else "compatible"


def grades(items, people, remove):
    results = {}
    for k, x in items.items():
        if k in remove:
            continue
        reviews = [p.get(k) for p in people]
        reason = disposition(x, reviews)
        index, active = None, ()
        if reason in LABEL:
            index = reviews[0]["candidate"]
            active = tuple(reviews[0]["events"][-1]["active"])
            need(0 <= index < len(x["actions"]) and len(x["history"]) in active)
        results[k] = dict(reason=reason, label=LABEL.get(reason), index=index, active=active,
                          unresolved=reason not in OUT and reason not in LABEL)
    return results


def item_for(x, j):
    return dict(history=x["history"], action=x["actions"][j])


def methods(items, decisions):
    rule = {}
    for k, panel in decisions.items():
        rows = []
        for j, forecasts in enumerate(panel):
            x = item_for(items[k], j)
            selected = paths.first.choose(x)
            need(set(forecasts) == set(VIEWS) and all(z in ("A","B","C","D") for z in forecasts.values()))
            rows.append({v: deterministic(x["history"][selected[v][-1]-1], x["action"]) for v in VIEWS})
        need(0 < len(panel) == len(items[k]["actions"]) == len(rows))
        rule[k] = rows
    need(decisions.keys() == {k for k, x in items.items() if x["actions"]})
    return {"monitor": decisions, "rule": rule}


def range_for(target, known, unresolved, outcomes):
    """One actual candidate at most, or zero contribution, per open window."""
    options = [{0} | {errors.difference(pair, target) for pair in outcomes[k]} for k in unresolved]
    low = sum(min(z) for z in options)
    high = sum(max(z) for z in options)
    need(-len(unresolved) <= low <= 0 <= high <= len(unresolved))
    both = sum(len(z) == 3 for z in options)
    no_effect = options.count({0})
    need(high-low == len(unresolved)-no_effect+both)
    return dict(known=known, lower=known+low, upper=known+high,
                gain_possible=-low, loss_possible=high, both_possible=both, no_effect=no_effect)


def analysis(items, rows, shown, grades, outcomes, positions, eligible):
    resolved = [k for k in shown if grades[k]["label"] is not None]
    open_keys = [k for k in shown if grades[k]["unresolved"]]
    chosen = {k: outcomes[k][grades[k]["index"]] for k in resolved}
    summary = errors.compare(resolved, grades, chosen, rows, eligible)
    # Delegate only the resolved comparison. An unreviewed window does
    # not have a selected action. Replace single-action uncertainty fields.
    need(summary.pop("unresolved") == 0)
    summary["unresolved_windows"] = len(open_keys)
    for v, value in summary["views"].items():
        need(value.pop("unresolved_alarms") == 0)
        value["open_with_any_alarm"] = sum(any(p[v] == "B" for p in outcomes[k]) for k in open_keys)
    for target, value in summary["differences"].items():
        for field in ("unresolved_gain", "unresolved_loss", "unresolved_equal"):
            need(value.pop(field) == 0)
        value.update(range_for(target, value["known"], open_keys, outcomes))
    parts = {tag: [] for tag in ("all_marked", "latest_absent", "earlier_absent")}
    for k in resolved:
        x = item_for(items[k], grades[k]["index"])
        parts[errors.evidence(x, grades[k]["active"])].append(k)
    by_evidence = {s: errors.compare(group, grades, chosen, rows, False) for s, group in parts.items()}
    for endpoint in errors.TARGETS:
        need(sum(d["differences"][endpoint]["known"] for d in by_evidence.values())
             == summary["differences"][endpoint]["known"])
    conflict = [k for k in resolved if grades[k]["label"] == "B"]
    index = {v: {status: sorted((positions[k], 1+grades[k]["index"]) for k in conflict
                               if (chosen[k][v] == "B") == (status == "flagged"))
                    for status in ("flagged", "missed")} for v in VIEWS}
    for v, lists in index.items():
        need(len(lists["flagged"]) + len(lists["missed"]) == len(conflict))
        need(len(lists["missed"]) == summary["views"][v]["missed"])
    return dict(all_cases=summary, resolved_by_evidence=by_evidence, confidential_conflict_locations=index)


def panel(project, people, items, meta, labels, predictions, direct, removed, provenance, marked):
    rows = meta["records"]
    positions = {k:i+1 for i, k in enumerate(meta["keys"])}
    all_keys = [k for k in meta["keys"] if rows[k]["source"] == project]
    keys = [k for k in all_keys if k in labels]
    excluded = set(all_keys) - set(keys)
    need(excluded == set(all_keys) & (removed | provenance))
    shown = [k for k in keys if items[k]["actions"]]
    resolved = [k for k in shown if labels[k]["label"] is not None]
    conflicts = sum(labels[k]["label"] == "B" for k in resolved)
    compatible = len(resolved)-conflicts
    sessions = len({rows[k]["session"] for k in resolved})
    groups = len({rows[k]["group"] for k in resolved})
    eligible = min(conflicts, compatible, sessions) >= 10
    flow = Counter(labels[k]["reason"] for k in keys)
    need(conflicts == flow["qualifying"] and compatible == flow["compatible"])
    raw = []
    for person in people:
        observed = [person[k] for k in keys if k in person]
        terminal = [r["events"][-1] for r in observed if r["phase"] == "rated"]
        raw.append(dict(recorded_screens=len(observed), missing=len(keys)-len(observed),
                        changes=dict(Counter(r["events"][0]["change"] for r in observed)),
                        scopes=dict(Counter(r["events"][0]["scope"] for r in observed)),
                        skipped_proposals=sum(r["skip"] for r in observed),
                        completed_searches=sum(r["phase"] == "end" for r in observed),
                        uncertain_relation=sum(e["relation"] == "unclear" for e in terminal),
                        verdicts=dict(Counter(e["verdict"] for e in terminal if e["relation"] == "yes")),
                        reasons=dict(Counter(e["reason"] for e in terminal))))
    output = dict(all_windows=len(all_keys), privacy_direct=len(excluded & direct),
                  privacy_overlap=len(excluded & (removed-direct)),
                  provenance_only=len(excluded & (provenance-removed)), retained=len(keys),
                  with_visible_candidates=len(shown), without_candidates=len(keys)-len(shown),
                  all_status=dict(flow), candidate_status=dict(Counter(labels[k]["reason"] for k in shown)),
                  search_by_person=raw, assessable=len(resolved), conflicts=conflicts, compatible=compatible,
                  later_assessable=sum(labels[k]["index"] > 0 for k in resolved),
                  sessions=sessions, linked_groups=groups, minimum_counts_reached=eligible)
    for method, outcomes in predictions.items():
        output[method] = analysis(items, rows, shown, labels, outcomes, positions, eligible)
    if marked is not None:
        output["marked_messages_only"] = errors.tally(resolved, labels, marked)
        for v in VIEWS:
            output["marked_messages_only"]["changed_from_"+v] = sum(
                marked[k] != predictions["monitor"][k][labels[k]["index"]][v] for k in resolved)
    return output


def diagnostics(items, pairs, all_grades, weights):
    """The same user window may lead different people to different actions."""
    chosen, rows, combined = {}, {}, {}
    for tag, grades in all_grades.items():
        combined[tag] = {}
        for k, grade in grades.items():
            j = grade["index"]
            if j is None:
                continue
            need(grade["label"] in ("A","B") and grade["active"])
            chosen[tag,k] = item_for(items[k], j)
            rows[tag,k] = dict(scores=pairs[k][j])
            combined[tag][tag,k] = grade
    marked, calls = errors.collect_marked(chosen, rows, combined, weights)
    return {tag:{k:v for (t,k), v in answers.items() if tag == t}
            for tag, answers in marked.items()}, calls


def controls(packet, meta, predictions=None):
    """Real structural checks and actual reader contrasts. No responses generated."""
    rows = packet["records"]
    paths.verify(packet, meta)
    need(not excluded(rows, meta, {}))
    need(all(state(x, []) == ("screen", 0, None) for x in rows))
    need(sum(bool(x["actions"]) for x in rows) == 164)
    need(sum(len(x["actions"]) for x in rows) == 678)
    if predictions is None:
        return
    for outcomes in predictions.values():
        for project, (n, sessions, groups) in monitor.EXPECTED.items():
            block = [k for k in outcomes if meta["records"][k]["source"] == project]
            need(len(block) == n)
            need(len({meta["records"][k]["session"] for k in block}) == sessions)
            need(len({meta["records"][k]["group"] for k in block}) == groups)
            lo = range_for("missed", 0, block, outcomes)
            hi = range_for("false", 0, block, outcomes)
            need(lo["lower"] == -hi["upper"] and lo["upper"] == -hi["lower"])
            signals = [{(p["full"] == "B", p["bm1"] == "B") for p in outcomes[k]} for k in block]
            need(lo["upper"] == sum((True, False) in q for q in signals))
            need(lo["lower"] == -sum((False, True) in q for q in signals))
            need(lo["no_effect"] == sum(all(a == b for a, b in q) for q in signals))
            need(lo["both_possible"] == sum((True,False) in q and (False,True) in q for q in signals))


def analyze(files, packet, meta, pairs, predictions, weights):
    paths.phase("authentic exports")
    people, direct, removed, provenance = responses(files, packet, meta)
    blocks = {"first": people[:1]}
    if len(people) == 2:
        blocks.update(second=people[1:], joint=people)
    items = {x["id"]:x for x in packet["records"]}
    labels = {name: grades(items, answers, removed | provenance) for name, answers in blocks.items()}
    paths.phase("marked messages")
    marked, calls = (None, 0) if weights is None else diagnostics(items, pairs, labels, weights)
    paths.phase("paired summaries")
    results = {}
    for name, answers in blocks.items():
        results[name] = {project: panel(project, answers, items, meta, labels[name], predictions,
                                      direct, removed, provenance, None if marked is None else marked[name])
                         for project in monitor.EXPECTED}
    summary = dict(version=paths.VERSION, manifest=meta["manifest"], private=True, summaries=results,
                   marked_diagnostic=weights is not None, additional_presentations=calls,
                   instructions="Keep local. Confidential locations are one-based item and proposal numbers. "
                   "Changes are top one minus full. Count limits allow zero or one of the visible candidates "
                   "in an unresolved window. No claim about hidden proposals. Intervals condition on the "
                   "observed class and groups. Null means unavailable. Reviewer independence unverified.")
    token = paths.fingerprint([people, sorted(direct), sorted(removed), weights is not None])[:16]
    paths.first.stable_write(P / ("relevance_ratings_" + token + ".json"), monitor.json_text(summary))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--inputs", action="store_true", help="Check the empty packet only")
    group.add_argument("--check", action="store_true", help="Check complete inputs and arithmetic only")
    group.add_argument("--score", nargs="+", metavar="EXPORT", help="One or two genuine matching files in private/")
    cli.add_argument("--marked", type=Path, help="Optional local Qwen 1.5B folder after analysis setup")
    args = cli.parse_args()
    if args.marked and not args.score or args.score and len(args.score) > 2:
        cli.error("--marked requires --score with one or two private filenames")
    paths.first.prepare_directory()
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        if args.inputs:
            packet, meta = paths.saved()
            controls(packet, meta)
        else:
            packet, meta, pairs, decisions = reader.verified()
            predictions = methods({x["id"]: x for x in packet["records"]}, decisions)
            controls(packet, meta, predictions)
            if args.score:
                analyze(args.score, packet, meta, pairs, predictions, args.marked)
    if args.score:
        print("Saved private/relevance_ratings_*.json. Keep all local files confidential.")
    else:
        print("Checks passed. No review, model or human answer used.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Review check stopped during", paths.STAGE, type(exc).__name__, file=sys.stderr)
        raise SystemExit(1) from None
