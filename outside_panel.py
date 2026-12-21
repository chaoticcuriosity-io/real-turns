"""OpenHands field adapter from the prospective supplement. Only approved aggregates printed."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import sys

import events
import analysis02
from factorial import reader, prompts, SELECTED
from freeze import verify
from outside import public_trajectories
from sources import P, load, save, uid
from split import grams, similar
from transfer import WORK
from transfer_score import primary

KEY = "openhands"
SPLITS = ("continuous", "older_gap")
PREFIXES = {"run": "Running command: ", "read": "Reading file: ", "write": "Writing file: "}


def extract(e):
    tag = e["action"]
    if tag not in PREFIXES:
        return "", "unsupported"
    msg = e["message"] or ""
    prefix = PREFIXES[tag]
    if not msg.startswith(prefix) or not msg[len(prefix):].strip():
        return "", "unsupported"
    value = msg[len(prefix):]
    # Explicitly prohibit the project-specific Pi path normalization here.
    if events.sensitive.search(value) or events.project(value) != value:
        return "", "privacy"
    if tag == "run":
        _, text, why = events.action("shell", {"command": value})
    else:
        _, text, why = events.action(tag, {"file_path": value})
    return text if not why else "", why


def eligible_stream(rows, stats):
    if not rows:
        stats["nonpublic_or_empty"] += 1
        return False
    ids = [x["id"] for x in rows]
    if any(i is None for i in ids):
        stats["missing_id"] += 1
        return False
    if ids[0] != 0 or any(x >= y for x, y in zip(ids, ids[1:])):
        stats["id_order"] += 1
        return False
    stats["any_gap_before_time_filter"] += any(y-x != 1 for x,y in zip(ids,ids[1:]))
    if any(not x["timestamp"] for x in rows) or any(a["timestamp"] > b["timestamp"] for a,b in zip(rows,rows[1:])):
        stats["time_sequence"] += 1
        return False
    if any(x["action"] == "delegate" for x in rows) or sum(x["action"] == "initialize" for x in rows) > 1:
        stats["ambiguous"] += 1
        return False
    return True


def candidates(seq, rows, stats, index, allow_setup=False, ignore_null=False):
    sid = uid(KEY, seq)
    h, normalized, user_positions = [], [], []
    continuous, pending, latest = True, None, None
    previous = -1
    for e in rows:
        i, actor, act = e["id"], e["source"], e["action"]
        if i != previous + 1:
            continuous = False
            if pending:
                stats["missing_since_user"] += 1
                pending = None
        previous = i
        if actor == "user":
            if (ignore_null and act is None and e["observation"] == "null"
                    and not e["content"] and e["message"] == "No observation"):
                stats["documented_null"] += 1
                continue
            if pending:
                stats["no_call_before_user"] += 1
                pending = None
            if act != "message":
                stats["stop_user_control_or_observation"] += 1
                return
            text = e.get("content") or ""
            why = events.reason(text)
            if not text or text != e["message"] or why:
                stats["stop_user_" + (why or "mismatch")] += 1
                return
            latest = uid(KEY, sid, "user", i)
            h.append(latest)
            user_positions.append(i)
            normalized.append(" ".join(events.words(text)))
            index[latest] = dict(kind="user", text=text, sid=sid, order=i)
            stats["eligible_user"] += 1
            if len(h) >= 2:
                stats["followup"] += 1
                pending = latest
            continue
        if actor == "environment":
            if act in ("initialize", None, "null"):
                continue
            if allow_setup and not h and act == "change_agent_state":
                stats["pre_user_state_event"] += 1
                continue
            stats["stop_environment_action"] += 1
            if pending:
                stats["unobserved_before_environment_action"] += 1
            return
        if actor != "agent":
            stats["stop_unknown_actor"] += 1
            if pending:
                stats["unobserved_before_unknown_actor"] += 1
            return
        if act in (None, "null", "message", "think", "finish"):
            continue
        if not pending:
            continue
        u, pending = pending, None
        value, why = extract(e)
        if why:
            stats["censor_first_" + why] += 1
            continue
        assert value and not events.sensitive.search(value)
        action = uid(KEY, sid, "tool", i)
        index[action] = dict(kind="tool", text=value, sid=sid, order=i)
        tier = SPLITS[0] if continuous else SPLITS[1]
        stats["before_dedup_" + tier] += 1
        yield dict(id=uid("neighbor", u, action), update=u, history=list(h), action=action, kind="tool",
                   tier=tier, sid=sid, prefix=uid(normalized), initial=uid(normalized[0]),
                   origin=seq, event_index=i, user_positions=list(user_positions))
    if pending:
        stats["no_call_at_end"] += 1


def dedup(cands, index, stats):
    previous_prefixes, earlier_grams = set(), []
    for k in ("pi", "tc", "mono", "excel", "julien"):
        idx = {r["id"]:r for r in load(P / f"{k}_events.json") if r["kind"] == "user"}
        for r in load(P / f"{k}_split.json"):
            previous_prefixes.add(r["prefix"])
            earlier_grams.append(grams(idx[r["id"]]["text"]))
    roots = {r["sid"]: r["sid"] for r in cands}
    def root(i):
        while roots[i] != i:
            i = roots[i]
        return i
    def link(a, b):
        x, y = sorted([root(a), root(b)])
        roots[y] = x
    prior, seen, kept = [], set(), []
    for c in sorted(cands, key=lambda r: (r["tier"], r["origin"], r["event_index"])):
        text = index[c["update"]]["text"]
        g = grams(text)
        first = grams(index[c["history"][0]]["text"])
        context = grams(" ".join(index[i]["text"] for i in c["history"]))
        near = False
        for p, pg, pf, pc in prior:
            if p["initial"] == c["initial"] or similar(first, pf) or similar(pg,g) or p["prefix"] == c["prefix"]:
                link(p["sid"], c["sid"])
            if similar(context,pc) and similar(g,pg):
                near = True
        prior.append((c,g,first,context))
        if c["prefix"] in previous_prefixes or len(g) >= 5 and any(similar(g,a) for a in earlier_grams):
            stats["earlier_source"] += 1
        elif c["prefix"] in seen:
            stats["matching_prefix"] += 1
        elif near:
            stats["matching_task"] += 1
        else:
            seen.add(c["prefix"])
            kept.append(c)
    for c in kept:
        c["cluster"] = root(c["sid"])
    return kept


def save_csv(name, rows):
    assert rows
    with Path("results", name + ".csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def build():
    verify()
    index, cands, stats = {}, [], Counter()
    initial, setup = Counter(), Counter()
    for seq, rows in public_trajectories():
        stats["received"] += 1
        if not eligible_stream(rows, stats):
            continue
        stats["eligible_stream"] += 1
        original = list(candidates(seq, rows, initial, {}))
        assert not original
        initial["usable_candidates"] += len(original)
        first_fix = list(candidates(seq, rows, setup, {}, allow_setup=True))
        assert not first_fix
        setup["usable_candidates"] += len(first_fix)
        cands.extend(candidates(seq, rows, stats, index, allow_setup=True, ignore_null=True))
    kept = dedup(cands, index, stats)
    for tier in SPLITS:
        g = [c for c in kept if c["tier"] == tier]
        for name, value in analysis02.group_summary(g).items():
            stats[tier + "_" + name] = value
    needed = {i for r in kept for i in r["history"]+[r["action"]]}
    save(WORK / "outside_visible.json", {i:index[i] for i in sorted(needed)})
    save(WORK / "outside_cases.json", kept)
    save(WORK / "outside_selection.json", stats)
    datasets = [("julien", "inventory", load(WORK / "julien_inventory.json")),
                ("julien", "screen", load(WORK / "julien_flow.json")),
                (KEY, "inventory", load(WORK / "openhands_flow.json")),
                (KEY, "first_implementation", initial), (KEY, "screen_after_setup", setup),
                (KEY, "exploratory_null_mapping", stats)]
    save_csv("outside_flow", [dict(source=s, stage=t, outcome=k, n=n) for s, t, z in datasets
                              for k,n in sorted(z.items())])
    print("OpenHands flow", dict(stats))


def selected():
    index, rows = load(WORK / "outside_visible.json"), load(WORK / "outside_cases.json")
    for tier in SPLITS:
        cases = [c for c in rows if c["tier"] == tier]
        if cases:
            yield "openhands_exploratory_" + tier, cases, {c["id"]:prompts(index,c) for c in cases}


def compute(model):
    verify()
    panels = list(selected())
    if panels:
        engine = reader(model)
        for key, cases, templates in panels:
            primary(engine, key, cases, templates)


def analyze():
    verify()
    analysis02.DATA.clear()
    for key, cases, _ in selected():
        for m in SELECTED:
            analysis02.primary(key, m, cases)
    for name, rows in analysis02.DATA.items():
        save_csv("outside_" + name, rows)
    print("Independent tables", {k:len(v) for k,v in analysis02.DATA.items()})


if __name__ == "__main__":
    if sys.argv[1:] == ["--build"]:
        build()
    elif sys.argv[1:] == ["--analyze"]:
        analyze()
    elif sys.argv[1:] in (["q1"], ["phi"]):
        compute(sys.argv[1])
    else:
        raise SystemExit("Supply --build, q1, phi or --analyze")
