"""Prospective project transfers under protocol 02. No text in terminal output."""
import concurrent.futures
import json
import re
import sys
import urllib.parse
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import events
from design import neighbors
from freeze import verify
from sources import P, load, save, uid, valid, get
from split import grams, similar, split

PROJECTS = {
    "mono": ("thomasmustier/pi-mono-sessions", "c69a50cb9b94463768ae94eda88d946c5d0be937", 150),
    "excel": ("thomasmustier/pi-for-excel-sessions", "c56d6623ec2f558737ad804dd9f36163dbd0860d", 215),
}
WORK = P / "phase2"
WORK.mkdir(exist_ok=True)


def inventory(key):
    repo, expected, count = PROJECTS[key]
    api = "https://huggingface.co/api/datasets/" + repo
    meta = json.loads(get(api + "?blobs=true"))
    discussions = json.loads(get(api + "/discussions?status=open"))
    if (meta["sha"] != expected or meta.get("gated") or meta.get("disabled")
            or meta["cardData"]["license"] != "mit"
            or [x["num"] for x in discussions["discussions"]] != [1]):
        raise RuntimeError("Recheck source, new notice or revision")
    files = {}
    for f in meta["siblings"]:
        name = f["rfilename"]
        if not name.endswith(".jsonl") or name.endswith("manifest.jsonl"):
            continue
        if "/" in name or not re.fullmatch(r"[A-Za-z0-9_.+-]+", name):
            raise ValueError("Unexpected source layout")
        url = ("https://huggingface.co/datasets/" + repo + "/resolve/" + expected
               + "/" + urllib.parse.quote(name))
        files[uid(key, name)] = dict(url=url, size=f["size"], amp="_T-" in name,
                                    digest=f.get("lfs", {}).get("sha256", f["blobId"]))
    if len(files) != count:
        raise ValueError("Review source changes")
    save(P / f"{key}_files.json", files)
    print(key, len(files), "files", sum(f["amp"] for f in files.values()), "converted", flush=True)
    return files


def download(key):
    files = inventory(key)
    root = P / key
    root.mkdir(exist_ok=True)

    def single(item):
        sid, f = item
        if not f["size"] or f["amp"]:
            return
        path = root / sid
        if path.exists() and valid(path.read_bytes(), f):
            return
        data = get(f["url"])
        if not valid(data, f):
            raise RuntimeError("Source verification failed")
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(single, sorted(files.items())))


def read_data(path, f):
    data = path.read_bytes()
    if not valid(data, f):
        raise RuntimeError("Invalid content hash")
    return [json.loads(x) for x in data.splitlines() if x.strip()]


def stable_parents(rows):
    """Put the parent before the child, preserving original record coordinates."""
    if not rows or rows[0].get("type") != "session":
        return None
    lookup = {r.get("id"): i for i, r in enumerate(rows)}
    if len(rows) != len(lookup) or None in lookup:
        return None
    order = []
    seen = set()
    for j in range(len(rows)):
        queue, visiting = [], set()
        while j not in seen:
            if j in visiting or j is None:
                return None
            visiting.add(j)
            queue.append(j)
            if j == 0:
                break
            if "parentId" not in rows[j]:
                return None
            parent = rows[j]["parentId"]
            if parent is None:
                break
            j = lookup.get(parent)
            if j == 0:
                return None
        for i in reversed(queue):
            order.append(i)
            seen.add(i)
    return order


def normalize(key, s):
    name = "(?:pi|pi-mono)" if key == "mono" else "pi-for-excel"
    return re.sub(r"(?<!\w)/(?:Users|home)/[^/\s]+/(?:[\w.-]+/){0,7}" + name + "/", "./", s)


def earlier_sessions():
    unique = set()
    for key in ["pi", "tc"]:
        for f in load(P / f"{key}_files.json"):
            rows = events.records(key, P / key / f)
            if key == "pi":
                unique.add(uid(rows[0].get("id")))
            else:
                unique.update(uid(x["sessionId"]) for x in rows if x.get("sessionId"))
    return unique


def build(key, sessions, earlier):
    stats = Counter()
    ev = []
    meta = load(P / f"{key}_files.json")
    for sid, f in sorted(meta.items()):
        stats["source_jsonl"] += 1
        if f["amp"] or not f["size"]:
            stats["converted_or_empty"] += 1
            continue
        p = P / key / sid
        rows = read_data(p, f)
        if rows and rows[0].get("harness", "pi") != "pi":
            stats["other_harness"] += 1
            continue
        order = stable_parents(rows)
        if order is None:
            stats["ambiguous_graph"] += 1
            continue
        session = uid(rows[0]["id"])
        if session in sessions:
            stats["duplicate_session"] += 1
            continue
        sessions.add(session)
        if order != list(range(len(rows))):
            stats["reordered_sessions"] += 1
        with patch.object(events, "records", return_value=[rows[j] for j in order]), \
                patch.object(events, "project", side_effect=lambda x: normalize(key, x)):
            parsed = events.parse("pi", p, stats)
        for e in parsed:
            e["source"] = key
            e["order"] = order[e["order"]]
        ev.extend(parsed)

    save(P / f"{key}_events.json", ev)
    index = {e["id"]: e for e in ev}
    if len(index) != len(ev) or stats["broken_chain"]:
        raise ValueError("Unexpected graph problem")
    candidates = split(key)
    seen_prefixes = {p for p, _ in earlier}
    current = []
    for r in candidates:
        r["split"] = "excluded"
        g = grams(index[r["id"]]["text"])
        current.append((r["prefix"], g))
        if r["duplicate"]:
            stats["duplicate_prefix"] += 1
        elif r["prefix"] in seen_prefixes:
            stats["earlier_prefix"] += 1
        elif len(g) >= 5 and any(similar(g, z) for _, z in earlier):
            stats["earlier_similar"] += 1
        elif r["tier"] != "clean":
            stats["partial"] += 1
        else:
            r["split"] = "transfer"
            stats["clean"] += 1
    earlier.extend(current)
    save(P / f"{key}_split.json", candidates)
    for r in neighbors(key, "transfer"):
        stats["first_" + r["kind"]] += 1
    save(WORK / f"{key}_flow.json", stats)
    print(key, dict(stats), flush=True)


def run(fetch=False):
    verify()
    if fetch:
        for key in PROJECTS:
            download(key)
    sessions = earlier_sessions()
    earlier = []
    for k in ["pi", "tc"]:
        users = {x["id"]: x for x in load(P / f"{k}_events.json") if x["kind"] == "user"}
        for row in load(P / f"{k}_split.json"):
            earlier.append((row["prefix"], grams(users[row["id"]]["text"])))
    for k in PROJECTS:
        build(k, sessions, earlier)


if __name__ == "__main__":
    run("--fetch" in sys.argv)
