"""71. Local summaries from genuine reviews of the independent source packet.

--check verifies the unassessed packet and algebra, reading no responses.
One or two named files invoke the scorer. No item-level report is exported.
"""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import json
import os
from pathlib import Path
import sys

from audit_scores import require, validate
import independent_review as packet
from monitor import VIEWS
from review_bounds import disposition
from sources import P
from transition_ratings import checked_privacy, file_path

REASON = ("missing","partial","complete","excluded")
SUMMARY = P/"independent_summary.json"


def unique(pairs):
    result = dict(pairs)
    require(len(result)==len(pairs))
    return result


def responses(names,meta):
    files = [file_path(n) for n in names]
    require(1<=len(files)<=2)
    require(len(files)==1 or not files[0].samefile(files[1]))
    answers = []
    for path in files:
        require(path.stem not in {SUMMARY.stem,packet.META.stem})
        content = json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)
        entries = validate(content,"tool",meta)
        checked_privacy(meta,[entries])
        require(bool(entries) and entries not in answers)
        answers.append(entries)
    return answers


def status(entries):
    if any(x is None for x in entries):
        return "missing"
    if any(x["step"]!="done" for x in entries):
        return "partial"
    return "complete"


def required_evidence(entries):
    """Assess completeness even when the final message was not a change."""
    if status(entries)!="complete":
        return None,"incomplete"
    if not all(r["verdict"] in ("A","B") and r["active"] for r in entries):
        return None,"no_definite_judgment"
    if any(len({r[k] for r in entries})>1 for k in ("change","scope","related","verdict")):
        return None,"judgment_disagreement"
    if any(len({frozenset(r[k]) for r in entries})>1 for k in ("active","replaced")):
        return None,"evidence_disagreement"
    return frozenset(entries[0]["active"]),"resolved"


def limits(counts,unresolved):
    # Known difference plus at most one per unresolved eligible proposal with different positions.
    known = counts["bm1_only"]-counts["latest_only"]
    return dict(bm1_minus_latest_known=known,unresolved_different=unresolved,
                minimum=known-unresolved,maximum=known+unresolved)


def summarize(key,meta,items,people,excluded):
    rows = meta["records"]
    ids = [k for k in meta["keys"] if rows[k]["source"]==key]
    n,_,shown = packet.FRAMES[key]
    require(len(ids)==n and sum(rows[k]["state"]=="shown" for k in ids)==shown)
    declared = Counter()
    stages = Counter()
    changes = Counter()
    reasons = Counter()
    outcomes = Counter()
    hits = Counter({v:0 for v in VIEWS})
    paired = Counter({k:0 for k in ("both","bm1_only","latest_only","neither")})
    multiple = different = removed = 0
    for k in ids:
        x = items[k]
        declared[x["state"]] += 1
        shown_here = x["state"]=="shown"
        if k in excluded:
            stages["excluded"] += 1
            removed += int(shown_here)
            continue
        entries = [person.get(k) for person in people]
        stages[status(entries)] += 1
        # The change was locked before the proposal, even if the second part is incomplete.
        if all(entries):
            values = {r["change"] for r in entries}
            changes[next(iter(values)) if len(values)==1 else "disagreement"] += 1
        else:
            changes["missing"] += 1
        if not shown_here:
            continue
        _, label = disposition([dict(v,latest=len(x["history"])) if v else None for v in entries])
        outcomes[label] += 1
        chosen = packet.choose(x)
        active, explanation = required_evidence(entries)
        reasons[explanation] += 1
        if active is None:
            different += int(chosen["latest"]!=chosen["bm1"])
            continue
        multiple += int(len(active)>1)
        ok = {v:active<=set(chosen[v]) for v in VIEWS}
        require(ok["full"] and (not ok["bm1"] or (ok["bm3"] and ok["union"])))
        require(not ok["latest"] or ok["union"])
        for v in VIEWS:
            hits[v] += int(ok[v])
        b,t = ok["bm1"],ok["latest"]
        paired["both" if b and t else "bm1_only" if b else "latest_only" if t else "neither"] += 1
    require(sum(stages.values())==n==sum(changes.values())+stages["excluded"])
    require(sum(outcomes.values())==sum(reasons.values())==shown-removed)
    m = reasons["resolved"]
    require(sum(paired.values())==hits["full"]==m)
    require(hits["bm1"]==paired["both"]+paired["bm1_only"])
    require(hits["latest"]==paired["both"]+paired["latest_only"])
    require(0<=different<=shown-removed-m)
    require(all(0<=hits[v]<=m-multiple for v in ("scope","latest","bm1")))
    bounds = limits(paired,different)
    require(bounds["bm1_minus_latest_known"]==hits["bm1"]-hits["latest"])
    return dict(frame=n,states=dict(declared),progress={k:stages[k] for k in REASON},
                locked_change_including_partial=dict(changes),shown_excluded=removed,
                shown_remaining=shown-removed,changed_instruction_endpoint=dict(outcomes),
                evidence_eligibility=dict(reasons),resolved_denominator=m,multiple_controls=multiple,
                retained_all=dict(hits),paired=dict(paired),difference_on_remaining_shown=bounds)


def assess(meta,items,people):
    direct,excluded = checked_privacy(meta,people)
    runs = {"first":people[:1]}
    if len(people)==2:
        runs.update(second=people[1:],agreement=people)
    result = dict(interpretation="Counts on one screened transfer split. Missing or disputed evidence remains unresolved. "
        "Selector hits require every active turn. The difference is BM25 top one minus latest in counts. "
        "Bounds include unresolved non-private shown proposals. They are not sampling intervals. "
        "Two files cannot establish independence. No authorization rate or accuracy inference follows.",
        direct_privacy=len(direct),overlapping_privacy=len(excluded-direct),
        readers={r:{k:summarize(k,meta,items,entries,excluded) for k in packet.FRAMES} for r,entries in runs.items()})
    return result


def geometry(meta,items):
    """Only observed positions. Never construct a rating or sample answer file."""
    for key,(_,_,n) in packet.FRAMES.items():
        all_shown = [items[k] for k,r in meta["records"].items() if r["source"]==key and r["state"]=="shown"]
        require(len(all_shown)==n)
        choices = [packet.choose(r) for r in all_shown]
        require(all(r["latest"]==[r["full"][-1]] for r in choices))
        require(all(set(r["union"])==set(r["latest"]+r["bm1"]) for r in choices))
        # With no ratings, only unequal retrievals can move the difference.
        d = sum(r["bm1"]!=r["latest"] for r in choices)
        start = limits(Counter(),d)
        require(d==sum(len(r["union"])==2 for r in choices))
        require(start["minimum"]==-d and start["maximum"]==d)
        require(n-d=={"mono":21,"excel":78}[key])


def main():
    args = sys.argv[1:]
    checking = args==["--check"]
    if not checking and (len(args) not in (1,2) or not all(n.endswith(".json") for n in args)):
        raise SystemExit("Use --check or the name of one or two genuine exports from this packet in private/.")
    packet.prepare_directory()
    with open(os.devnull,"w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        data,meta = packet.verify_saved()
        packet.tables(meta["counts"],False)
        items = {r["id"]:r for r in data["records"]}
        geometry(meta,items)
        if not checking:
            people = responses(args,meta)
            summary = assess(meta,items,people)
            packet.stable_write(SUMMARY,json.dumps(summary,sort_keys=True,indent=2)+"\n")
    if checking:
        print("Checked all 164 shown proposals and paired selection bounds. No response file opened.")
    else:
        print("Saved the private review summary. Keep it local. No public results changed.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("Could not verify the private input or summary.",type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
