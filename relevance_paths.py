"""74. Enumerate observed tool proposals up to a strict user or path boundary.

The local reader or reviewer never receives a tool result or a future instruction.
Read only the screened display prepared by the earlier parser. Treat it as data.
"""
from collections import Counter, defaultdict
from contextlib import chdir, redirect_stdout, redirect_stderr
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from events import ancestry, history, records, sensitive
import independent_review as first
import replay_branches as branch
from review_overlap import visible
from sources import P, load, uid


VERSION = "74-first-relevant-v1"
PAGE = P / "relevance_tool.html"
META = P / "relevance_tool.json"
WORK = P / "relevance"
CAP = 8
STOP = {"end", "user", "compaction", "fork", "withheld", "limit"}
STRICT = {"mono": 25, "excel": 120}
STAGE = "start"


def need(flag):
    if not flag:
        raise ValueError("Candidate verification stopped")


def phase(name):
    global STAGE
    STAGE = name


def fingerprint(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False,
                          allow_nan=False, separators=(",", ":")).encode("utf8")).hexdigest()


def unique(pairs):
    out = dict(pairs)
    need(len(out) == len(pairs))
    return out


def examine(rows, start, lineage, children, parents, tools, idx, frame):
    """Walk the raw path. Cross-check each display against the parent index."""
    cursor = start
    seen = {cursor}
    bundle = False
    kept, body, clean = [], [], 0
    previous = None
    while True:
        next_rows = children.get(cursor, [])
        if not next_rows:
            stop = "end"
            break
        if len(next_rows) != 1:
            stop = "fork"
            break
        cursor, = next_rows
        need(cursor not in seen)
        seen.add(cursor)
        raw = rows[cursor]
        if branch.boundary(raw):
            stop = "compaction"
            break
        if branch.message(raw).get("role") == "user":
            stop = "user"
            break
        calls = branch.blocks(raw)
        if not calls:
            continue
        need(branch.branch_users(rows, parents, cursor) == lineage)
        bundle |= len(calls) > 1
        action_list = tools[cursor]
        need([e["call"] for e in action_list] == [uid(frame["sid"], v.get("id")) for v in calls])
        for e in action_list:
            need(e["order"] == cursor and e["sid"] == frame["sid"] and e["kind"] == "tool")
            need([x["id"] for x in history(idx, e)] == frame["history"])
            if previous is not None:
                need(previous in {x["id"] for x in ancestry(idx, e)})
            previous = e["id"]
            if e["exclude"]:
                return kept, body, clean, "withheld"
            value = visible(e)
            if value in body:
                continue
            body.append(value)
            kept.append(e["id"])
            clean += int(not bundle)
            if len(kept) == CAP:
                return kept, body, clean, "limit"
    return kept, body, clean, stop


def build_records(project, base, older):
    phase("raw proposal traversal "+project)
    entries = load(P / (project+"_events.json"))
    idx = {r["id"]: r for r in entries}
    candidates = [r for r in load(P / (project+"_split.json")) if r["split"] == "transfer"]
    group = load(P / (project+"_groups.json"))
    need(len(candidates) == first.FRAMES[project][0] and len(idx) == len(entries))
    by_session = defaultdict(list)
    for row in candidates:
        need(not row["duplicate"] and row["tier"] == "clean" and not row["compact"])
        need(group[row["sid"]] == row["cluster"])
        by_session[row["sid"]].append(row)
    events = defaultdict(list)
    for e in entries:
        if e["sid"] in by_session:
            events[e["sid"]].append(e)
    out = {}
    for sid, users in by_session.items():
        rows = records(project, P / project / sid)
        parents, children = branch.raw_graph(rows)
        tools = defaultdict(list)
        for e in events[sid]:
            if e["kind"] == "tool":
                tools[e["order"]].append(e)
        need(set(tools) == {i for i, r in enumerate(rows) if branch.blocks(r)})
        for frame in users:
            u = frame["id"]
            start = idx[u]["order"]
            lineage = tuple(idx[k]["order"] for k in frame["history"])
            need(lineage[-1] == start and branch.branch_users(rows, parents, start) == lineage)
            original = uid("71-independent", project, u)
            reference, x = base["records"][original], older[original]
            need(reference["history"] == frame["history"] and reference["update"] == u)
            need([visible(idx[k]) for k in frame["history"]] == x["history"])
            kept, actions, strict, stop = examine(rows, start, lineage, children, parents, tools, idx, frame)
            need(bool(kept) == (reference["state"] == "shown"))
            if kept:
                need(kept[0] == reference["action"] and actions[0] == x["action"])
            if reference["state"] == "censored":
                need(stop in ("withheld", "fork"))
            if reference["state"] == "absent":
                need(stop != "withheld")
            key = uid(VERSION, project, u)
            need(original not in out)
            meta = dict(source=project, update=u, session=sid, group=frame["cluster"],
                        history=frame["history"], actions=kept, strict=strict, state=reference["state"],
                        stop=stop)
            item = dict(id=key, history=x["history"], actions=actions, stop=stop)
            out[original] = item, meta
    need(sum(m["strict"] > 0 for x, m in out.values()) == STRICT[project])
    need(len(out) == len(candidates))
    return out


def construct():
    phase("blind instrument cross-check")
    old, base = first.construct()
    old_items = {x["id"]: x for x in old["records"]}
    all_rows = {}
    for project in first.FRAMES:
        data = build_records(project, base, old_items)
        need(not data.keys() & all_rows.keys())
        all_rows.update(data)
    need(set(base["keys"]) == all_rows.keys())
    ordered = [all_rows[k] for k in base["keys"]]
    metadata = {x["id"]: m for x, m in ordered}
    local = dict(version=VERSION, requires=base["requires"], overlaps=base["overlaps"],
                 records=[x for x, m in ordered])
    meta = dict(version=VERSION, keys=[x["id"] for x, m in ordered], records=metadata,
                overlaps=base["overlaps"], requires=base["requires"], earlier=base["manifest"])
    token = fingerprint((local, meta))
    local["manifest"] = meta["manifest"] = token
    verify(local, meta)
    return local, meta

def verify(packet, meta):
    phase("packet verification")
    need(set(packet) == {"manifest", "version", "requires", "overlaps", "records"})
    need(set(meta) == set(packet) | {"keys", "earlier"})
    tag = fingerprint([{k: v for k, v in item.items() if k != "manifest"} for item in (packet, meta)])
    need(meta["manifest"] == packet["manifest"] == tag)
    need(packet["version"] == meta["version"] == VERSION)
    keys = meta["keys"]
    need(len(set(keys)) == len(keys) == len(packet["records"]) == 413)
    need(set(keys) == meta["records"].keys())
    need([x["id"] for x in packet["records"]] == keys)
    for field in ("overlaps", "requires"):
        need(meta[field] == packet[field] and len(meta[field]) == len(keys))
    positions = {r["update"]: i for i, k in enumerate(keys) for r in [meta["records"][k]]}
    need(len(positions) == len(keys))
    need(sum(map(len, meta["requires"])) == 1245)
    shared = defaultdict(set)
    used = set()
    for i, x in enumerate(packet["records"]):
        k = x["id"]
        r = meta["records"][k]
        need(set(x) == {"id", "history", "actions", "stop"})
        need(set(r) == {"source", "session", "group", "history", "actions", "state", "stop",
                        "update", "strict"})
        need(k == uid(VERSION, r["source"], r["update"]) and r["source"] in first.FRAMES)
        need(2 <= len(r["history"]) == len(x["history"]) and r["history"][-1] == r["update"])
        need(0 <= r["strict"] <= len(r["actions"]) == len(x["actions"]) <= CAP)
        need(len(x["actions"]) == len(set(x["actions"])) == len(set(r["actions"])))
        need(not used.intersection(r["actions"]))
        used.update(r["actions"])
        need((r["state"] == "shown") == bool(x["actions"]))
        need(x["stop"] == r["stop"] and x["stop"] in STOP)
        need((len(x["actions"]) == CAP) == (x["stop"] == "limit"))
        need(all(t and isinstance(t, str) and not sensitive.search(t) for t in x["history"]+x["actions"]))
        need(meta["requires"][i] == sorted(positions[j] for j in r["history"][:-1] if j in positions))
        for j in meta["requires"][i]:
            need(j < i and set(meta["requires"][j]) <= set(meta["requires"][i]))
            need(set(meta["overlaps"][j]) <= set(meta["overlaps"][i]))
        for event, text in zip(r["history"], x["history"], strict=True):
            shared[("event", event)].add(i)
            shared[("text", text)].add(i)
    for i, x in enumerate(packet["records"]):
        r = meta["records"][x["id"]]
        related = set().union(*(shared["event", e] for e in r["history"]),
                              *(shared["text", t] for t in x["history"]))
        need(meta["overlaps"][i] == sorted(related))
    for source, (size, groups, n) in first.FRAMES.items():
        frame = [r for r in meta["records"].values() if r["source"] == source]
        need(len(frame) == size and len({r["group"] for r in frame}) == groups)
        count = Counter(r["state"] for r in frame)
        need(count["shown"] == n and count["censored"] == {"mono":17, "excel":142}[source])
        need(count["absent"] == {"mono":37, "excel":53}[source])
        need(sum(r["strict"] > 0 for r in frame) == STRICT[source])


def old_coverage(meta):
    phase("prior action coverage")
    matches, total, additional = 0, 0, 0
    for project, n in (("mono", 2), ("excel", 8)):
        old = [r for r in load(P/(project+"_transfer_cases.json"))
               if r["tier"] == "clean" and r["kind"] == "tool"]
        need(len(old) == n)
        for r in old:
            candidate = meta["records"][uid(VERSION, project, r["update"])]
            need(r["history"] == candidate["history"])
            matches += int(r["action"] in candidate["actions"])
            additional += int([r["action"]] != candidate["actions"][:1])
            total += 1
    need(total == 10 and additional == 2)
    return [dict(n=total, earlier_additional=additional, status="complete" if matches == total else "incomplete",
                 matched=matches if matches not in (1, total-1) else "")]


def table(suffix, rows, write):
    phase("table "+suffix)
    path = Path("results")/("sequence_"+suffix+".csv")
    if write:
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf8", newline="") as f:
            out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
        tmp.replace(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        need(list(csv.DictReader(f)) == [{k: str(v) for k, v in r.items()} for r in rows])

def page(packet):
    import base64
    template = Path("relevance.html").read_text(encoding="utf-8-sig")
    logic = Path("relevance.js").read_text(encoding="utf-8-sig")
    need(template.count("__PRIVATE_PAYLOAD__") == template.count("__LOCAL_REVIEW__") == 1)
    need("</script" not in logic.lower())
    need(not any(t in (template+logic).lower() for t in ("innerhtml", "outerhtml", "eval(", "fetch(",
                  "xmlhttprequest", "http:", "https:", "localstorage", "sessionstorage")))
    token = base64.b64encode(json.dumps(packet, ensure_ascii=False, separators=(",", ":")).encode("utf8"))
    return template.replace("__PRIVATE_PAYLOAD__", token.decode("ascii")).replace("__LOCAL_REVIEW__", logic)


def saved():
    import base64
    import re
    phase("saved instrument")
    first.prepare_directory()
    for path in (PAGE, META):
        need(path.is_file() and path.resolve() == first.ROOT/path and not path.is_symlink())
    source = PAGE.read_text(encoding="utf8")
    encoded, = re.findall(r'const payload="([a-zA-Z0-9+/=]+)";', source)
    packet = json.loads(base64.b64decode(encoded, validate=True), object_pairs_hook=unique)
    meta = json.loads(META.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    verify(packet, meta)
    need(source == page(packet))
    return packet, meta


def build_source():
    import replay_transfer
    phase("fresh public reconstruction")
    with tempfile.TemporaryDirectory(dir=P.resolve(), prefix="relevant-paths-") as folder:
        with chdir(folder):
            (P/"phase2").mkdir(parents=True)
            replay_transfer.materialize()
            return construct()


def main(args):
    first.prepare_directory()
    if args not in (["--build"], ["--check"], ["--offline"], ["--inputs"]):
        raise SystemExit("Use --build for public data, --check, --inputs or --offline with a protected cache.")
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        if args == ["--check"]:
            data, meta = saved()
        else:
            data, meta = build_source() if args == ["--build"] else construct()
        if args == ["--inputs"]:
            need(old_coverage(meta)[0]["n"] == 10)
        else:
            import sequence_limits as limits
            offline = args == ["--offline"]
            coverage, sensitivity = limits.retrieval(data, meta)
            table("coverage", coverage, offline)
            table("retention", sensitivity, offline)
            if offline:
                table("nominations", old_coverage(meta), True)
            if args != ["--check"]:
                first.stable_write(META, json.dumps(meta, ensure_ascii=False, sort_keys=True)+"\n")
                first.stable_write(PAGE, page(data))
                need((data, meta) == saved())
    print("Verified all 413 follow-ups, 164 first tool displays and 1,245 prerequisites.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        import traceback
        safe = {"relevance_paths.py", "sequence_limits.py"}
        print("Stopped at", STAGE, type(exc).__name__,
              [(Path(r.filename).name, r.lineno) for r in traceback.extract_tb(exc.__traceback__)
               if Path(r.filename).name in safe], file=sys.stderr)
        raise SystemExit(1) from None
