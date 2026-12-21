"""Protocol 24. Offline aggregates or fresh, in-memory source-level replication."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import csv
import sys

from recording_sources import RELEASES, checked, decode, raw
from sources import P, load, save, uid


ROOT = P/"recordings"
FIELDS = {
    "inventory": ("files bytes malformed unsupported envelopes duplicate_envelope observed_session_ids "
                  "shared_session_ids nonunique_files records messages structural_files files_with_users "
                  "files_with_followups files_with_call files_with_unique strict_empty"),
    "chains": ("nodes node_ids duplicate_node_ids nodes_without_id unlinked_messages roots missing_parent_key "
               "missing_parent_id forward_pointer ambiguous_parent cross_session unreachable linked_messages "
               "unusable_messages forks indexed_files bad_index branch_markers"),
    "roles": ("roles assistant user system tool_role other_role ordinary_user result_only mixed sidechain "
              "control origin compact breaks assistant_turns_with_calls multiple_call_turns untyped_calls nonassistant_calls"),
    "links": ("calls call_ids duplicate_call_ids calls_no_id arguments_present attached_result error_present "
              "results results_no_id no_matching_call ambiguous_call not_downstream linked_results "
              "calls_with_link extra_links"),
    "transitions": ("followups first_assignment next_user boundary fork end first_call first_batch "
                    "first_no_unique_id first_unique"),
}


@dataclass
class Node:
    pos: int
    parent: int|None
    kind: str
    calls: list
    results: list


def ident(x):
    return x if isinstance(x,str) and x else None


def text_only(c):
    if isinstance(c,str):
        return bool(c.strip())
    return isinstance(c,list) and bool(c) and all(
        isinstance(z,dict) and z.get("type")=="text" and isinstance(z.get("text"),str)
        and z["text"].strip() for z in c)


def branch(x):
    return any(k in x for k in ("parent","branch","parentId","parentUuid","parent_id","branchId","parentIndex"))


def classify(row, name, s):
    native = name=="echo"
    m = row.get("message") if native else row
    compact = bool(row.get("isCompactSummary") or row.get("subtype")=="compact_boundary" or row.get("type")=="compaction")
    side = bool(row.get("isSidechain"))
    origin = bool(row.get("origin"))
    control = any(row.get(k) for k in ("isMeta","isVisibleInTranscriptOnly","isAutomated","isSystem","isSynthetic","automated"))
    s["sidechain"] += side
    s["control"] += control
    s["compact"] += compact
    s["origin"] += origin
    stop = compact or side or control or origin
    if m is None and native and "message" not in row:
        if stop:
            s["breaks"] += 1
        return ("break" if stop else "pass"), [], []
    s["messages"] += 1
    if not isinstance(m,dict):
        s["breaks"] += 1
        return "break", [], []
    role, c = m.get("role"), m.get("content")
    s["roles"] += 1
    key = role if role in ("user","assistant","system") else ("tool_role" if role in ("tool","toolResult") else "other_role")
    s[key] += 1
    if native:
        blocks = [z for z in c if isinstance(z,dict)] if isinstance(c,list) else []
        candidates = [z for z in blocks if z.get("type")=="tool_use"]
        results = [ident(z.get("tool_use_id")) for z in blocks if z.get("type")=="tool_result"]
        pure = bool(results) and len(c)==len(results)
    else:
        candidates = m.get("toolCalls",[])
        if not isinstance(candidates,list):
            candidates = []
            s["untyped_calls"] += 1
            stop = True
        pure = key=="tool_role"
        results = [ident(m.get("toolCallId"))] if pure else []
    mixed = bool(results) and not pure
    s["result_only"] += pure
    s["mixed"] += mixed
    s["results"] += len(results)
    s["results_no_id"] += results.count(None)
    calls = []
    if key != "assistant" and candidates:
        s["nonassistant_calls"] += len(candidates)
        stop = True
    elif candidates:
        s["assistant_turns_with_calls"] += 1
        s["multiple_call_turns"] += len(candidates)>1
        for z in candidates:
            if not isinstance(z,dict):
                s["untyped_calls"] += 1
                calls.append(None)
                continue
            calls.append(ident(z.get("id")))
            s["arguments_present"] += ("input" if native else "arguments") in z
            s["attached_result"] += any(k in z for k in ("result","output","response","toolResult"))
            s["error_present"] += "isError" in z or "is_error" in z
    s["calls"] += len(calls)
    s["calls_no_id"] += calls.count(None)
    kind = "break"
    if not stop and not mixed:
        if pure and key in ("user","tool_role"):
            kind = "result"
        elif not any(row.get(k) for k in ("sourceToolAssistantUUID","toolUseResult","toolResult","toolCallId")):
            if key=="user" and text_only(c):
                kind = "user"
            elif key=="assistant":
                kind = "assistant"
    s["ordinary_user"] += kind=="user"
    s["breaks"] += kind=="break"
    return kind, calls, results


def projected(rows, s):
    body = rows[0].get("sessionDetail")
    if (len(rows)!=1 or not isinstance(body,dict) or not ident(body.get("id")) or
        not isinstance(body.get("turns"),list) or not body["turns"] or
        not all(isinstance(x,dict) for x in body["turns"])):
        s["unsupported"] += 1
        return [], [], False
    s["envelopes"] += 1
    turns = body["turns"]
    indices = [x.get("index") for x in turns]
    good = (indices[0] in (0,1) and all(type(ix) is int and ix==indices[0]+i for i,ix in enumerate(indices)))
    s["indexed_files"] += good
    s["bad_index"] += not good
    s["branch_markers"] += sum(map(branch,turns)) + int(branch(body))
    s["nodes"] += len(turns)
    nodes = [Node(i, i-1 if i else None, *classify(x,"tracebench",s)) for i,x in enumerate(turns)]
    return nodes, [uid("projected",body["id"])], good and not s["branch_markers"]


def native(rows, s):
    s["envelopes"] += 1
    seen = Counter(ident(x.get("uuid")) for x in rows)
    seen.pop(None,None)
    s["node_ids"] = len(seen)
    s["duplicate_node_ids"] = sum(n>1 for n in seen.values())
    s["nodes"] += len(rows)
    ids = set()
    parents, nodes = {}, []
    for i, row in enumerate(rows):
        key = ident(row.get("uuid"))
        sid = ident(row.get("sessionId"))
        parent = row.get("parentUuid")
        has_message = "message" in row
        if sid and (key or has_message):
            ids.add(uid("echo",sid))
        kind, calls, results = classify(row,"echo",s)
        if key is None:
            s["nodes_without_id"] += 1
            s["unlinked_messages"] += has_message
            s["unusable_messages"] += has_message
            nodes.append(Node(i,None,"break",calls,results))
            continue
        prev = None
        ok = bool(sid) and seen[key]==1
        if "parentUuid" not in row:
            s["missing_parent_key"] += 1
            ok = False
        elif parent is None:
            s["roots"] += 1
        elif not ident(parent) or parent not in seen:
            s["missing_parent_id"] += 1
            ok = False
        elif seen[parent]>1:
            s["ambiguous_parent"] += 1
            ok = False
        elif parent not in parents:
            s["forward_pointer"] += 1
            ok = False
        else:
            j, reachable = parents[parent]
            if rows[j].get("sessionId")!=sid:
                s["cross_session"] += 1
                ok = False
            if not reachable:
                ok = False
            if ok:
                prev = j
        parents[key] = (i, ok)
        s["unreachable"] += not ok
        s["linked_messages"] += has_message and ok
        s["unusable_messages"] += has_message and not ok
        nodes.append(Node(i,prev,kind if ok else "break",calls,results))
    return nodes, sorted(ids), len(ids)==1 and not s["unusable_messages"]


def resolve(nodes, is_ordered, s):
    children = defaultdict(list)
    owners = defaultdict(list)
    for node in nodes:
        assert node.parent is None or node.parent<node.pos
        children[node.parent].append(node.pos)
        for k in node.calls:
            if k is not None:
                owners[k].append(node.pos)
    s["call_ids"] = len(owners)
    s["duplicate_call_ids"] = sum(len(v)>1 for v in owners.values())
    s["forks"] = sum(len(v)>1 for k,v in children.items() if k is not None)
    # Entry/exit times distinguish siblings without walking long histories.
    enter, leave = {}, {}
    clock = 0
    stack = [(i,False) for i in children[None]]
    while stack:
        pos, out = stack.pop()
        clock += 1
        if out:
            leave[pos] = clock
        else:
            enter[pos] = clock
            stack.append((pos,True))
            stack.extend((v,False) for v in children[pos])
    assert len(enter)==len(leave)==len(nodes)
    reached = set()
    for node in nodes:
        for k in node.results:
            if k is None:
                continue
            if k not in owners:
                s["no_matching_call"] += 1
            elif len(owners[k])!=1:
                s["ambiguous_call"] += 1
            elif not (enter[owners[k][0]] < enter[node.pos] < leave[owners[k][0]]):
                s["not_downstream"] += 1
            else:
                s["linked_results"] += 1
                reached.add(k)
    s["calls_with_link"] = len(reached)
    s["extra_links"] = s["linked_results"]-len(reached)
    if not is_ordered:
        return []
    s["structural_files"] += 1
    s["files_with_users"] += bool(s["ordinary_user"])
    state = {}
    links = []
    for node in nodes:
        parent = node.parent
        previous = state[parent] if parent is not None and len(children[parent])==1 else None
        if node.kind=="break":
            previous = None
        elif node.kind=="user":
            if previous is None:
                s["first_assignment"] += 1
            else:
                s["followups"] += 1
                i = node.pos
                while True:
                    if len(children[i])!=1:
                        s["fork" if children[i] else "end"] += 1
                        break
                    i = children[i][0]
                    child = nodes[i]
                    if child.kind in ("break","user"):
                        s["boundary" if child.kind=="break" else "next_user"] += 1
                        break
                    if child.kind=="assistant" and child.calls:
                        s["first_call"] += 1
                        s["first_batch"] += len(child.calls)>1
                        k = child.calls[0]
                        if k is not None and len(owners[k])==1:
                            s["first_unique"] += 1
                            links.append((previous,node.pos,i))
                        else:
                            s["first_no_unique_id"] += 1
                        break
            previous = node.pos
        state[node.pos] = previous
    s["files_with_followups"] += s["followups"]>0
    s["files_with_call"] += s["first_call"]>0
    s["files_with_unique"] += bool(links)
    s["strict_empty"] += not links
    return links


def scan(job):
    name, index, meta = job
    data = raw(meta)
    rows = decode(data)
    stats = Counter(files=1, bytes=len(data))
    del data
    ids = []
    if rows is None:
        stats["malformed"] = 1
    else:
        stats["records"] += len(rows)
        nodes, ids, ok = (native if name=="echo" else projected)(rows, stats)
        stats["nonunique_files"] = int(len(ids)!=1)
        resolve(nodes, ok, stats)
    return index, ids, stats


def combine(name, ids, stats, seen):
    new = set(ids)-seen
    stats["shared_session_ids"] = len(set(ids)&seen)
    stats["observed_session_ids"] = len(new)
    seen.update(ids)
    if name=="tracebench" and stats["shared_session_ids"]:
        return Counter(files=1, bytes=stats["bytes"], duplicate_envelope=1)
    return stats


def check(name, s):
    assert s["files"] == RELEASES[name][3]
    assert s["files"] == sum(s[k] for k in ("malformed","unsupported","envelopes","duplicate_envelope"))
    assert s["roles"] == sum(s[k] for k in ("user","assistant","system","tool_role","other_role"))
    assert s["results"] == sum(s[k] for k in ("results_no_id","no_matching_call","ambiguous_call","not_downstream","linked_results"))
    assert s["linked_results"] == s["extra_links"]+s["calls_with_link"]
    assert s["calls_with_link"] <= s["call_ids"] <= s["calls"]-s["calls_no_id"]
    assert s["followups"] == sum(s[k] for k in ("first_call","boundary","end","fork","next_user"))
    assert s["first_call"] == s["first_unique"] + s["first_no_unique_id"]
    assert s["first_batch"] <= s["first_call"]
    assert s["first_assignment"] + s["followups"] <= s["ordinary_user"] <= s["user"]
    assert s["structural_files"] == s["strict_empty"] + s["files_with_unique"]
    assert (s["files_with_unique"] <= s["files_with_call"] <= s["files_with_followups"]
            <= s["files_with_users"] <= s["structural_files"] <= s["envelopes"])
    assert set(s).issubset({k for fields in FIELDS.values() for k in fields.split()})


def census(name, fresh=False):
    files = checked(name)
    folder = ROOT/name
    folder.mkdir(exist_ok=True,parents=True)
    aggregate = Counter()
    seen = set()
    # Constant-size batches bound memory. Only opaque ID digests and counts are checkpointed.
    n = 6 if name=="tracebench" else 1
    jobs = [(name,i,m) for i,(_,m) in enumerate(files)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0,len(jobs),n):
            group = jobs[start:start+n]
            paths = {i:folder/(files[i][0]+".json") for _,i,_ in group}
            tmp = {}
            pending = []
            for job in group:
                i = job[1]
                if not fresh and paths[i].exists():
                    old = load(paths[i])
                    assert old["release"] == RELEASES[name][1]
                    tmp[i] = (old["digests"], Counter(old["stats"]))
                else:
                    pending.append(job)
            for i, ids, stats in pool.map(scan,pending):
                if not fresh:
                    save(paths[i],dict(release=RELEASES[name][1],digests=ids,stats=stats))
                tmp[i] = ids, stats
            for _,i,_ in group:
                ids, stats = tmp[i]
                aggregate.update(combine(name,ids,stats,seen))
            if start%60==0 or len(jobs)==start+len(group):
                print("Files checked",name,aggregate["files"],len(jobs),flush=True)
    check(name,aggregate)
    return aggregate


def export(all_counts):
    for table, fields in FIELDS.items():
        with open(Path("results")/("recording_"+table+".csv"), "w", encoding="utf8",newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["sample",*fields.split()],lineterminator="\n")
            writer.writeheader()
            for name, counts in all_counts.items():
                writer.writerow(dict(sample=name, **{k:counts[k] for k in fields.split()}))


def verify_source(all_counts):
    for table, fields in FIELDS.items():
        with open(Path("results")/("recording_"+table+".csv"), encoding="utf-8-sig",newline="") as f:
            data = list(csv.DictReader(f))
        assert len(data)==len(RELEASES)
        for row in data:
            s=all_counts[row["sample"]]
            assert all(int(row[k])==s[k] for k in fields.split())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    flags = sys.argv[1:]
    if flags and flags not in (["--compute"], ["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source, or no flag for local summaries.")
    counts = {}
    for name in RELEASES:
        path = ROOT/(name+".json")
        if flags:
            x = census(name, flags==["--verify-source"])
            if flags==["--compute"]:
                if path.exists() and Counter(load(path))!=x:
                    raise ValueError("Local recording counts changed.")
                save(path,x)
        else:
            x = Counter(load(path))
        check(name,x)
        counts[name] = x
    if flags==["--verify-source"]:
        verify_source(counts)
        print("All source and transfer fields agree with the recording tables.")
    else:
        export(counts)
        print("Recording tables", len(FIELDS), "releases",len(counts))
