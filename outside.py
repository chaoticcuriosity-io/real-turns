"""Protocol 04. Author-released sources and feasibility counts. No external inference."""
from collections import Counter
import concurrent.futures
import json
from pathlib import Path
import re
import sys
import urllib.parse
from unittest.mock import patch

import events
from freeze import verify
from sources import P, get, load, save, uid, valid
from split import grams, similar
import transfer
from transfer import WORK

SOURCES = {
    "julien": ("julien-c/pi-sessions", "700416886204bcdbca133373daed3d2504c853cf", "cc-by-4.0", 17),
    "openhands": ("OpenHands/openhands-feedback", "facf45600d625510b98222ec584a8c9ac59272a2", "mit", 1),
}
PARQUET = "f8176795f554d2e40296ad17154f1539a4eb20474dee71de3bb1b3f36d41a9a0"


def acquire(key):
    repo, revision, license_, count = SOURCES[key]
    base = "https://huggingface.co/api/datasets/" + repo
    meta = json.loads(get(base + "?blobs=true"))
    notices = json.loads(get(base + "/discussions?status=open"))
    if (meta["sha"] != revision or meta.get("gated") or meta.get("disabled")
        or meta["cardData"]["license"] != license_ or [x["num"] for x in notices["discussions"]] != [1]):
        raise RuntimeError("Review access, revision or notices")
    notice = json.loads(get(base + "/discussions/1"))
    if len(notice["events"]) != 1 or re.search(r"remove|redact|credential|secret|delet|privacy|opt.out|sensitive|takedown",
                                               json.dumps(notice["events"]), re.I):
        raise RuntimeError("Recheck notice")
    suffix = ".parquet" if key == "openhands" else ".jsonl"
    entries = [r for r in meta["siblings"] if r["rfilename"].endswith(suffix)]
    assert len(entries) == count
    stats = Counter(source_files=len(entries))
    files = {}
    seen = set()
    for f in sorted(entries, key=lambda x: x["rfilename"]):
        name = f["rfilename"]
        if name.split("/")[-1] == "manifest.jsonl":
            stats["manifest"] += 1
            continue
        if name.startswith("/") or ".." in name.split("/") or "\\" in name:
            raise ValueError("Unexpected file pattern")
        digest = f.get("lfs", {}).get("sha256", f["blobId"])
        if digest in seen:
            stats["mirrored_bytes"] += 1
            continue
        seen.add(digest)
        if key == "openhands":
            assert digest == PARQUET and name == "data/train-00000-of-00001.parquet"
        url = f"https://huggingface.co/datasets/{repo}/resolve/{revision}/" + urllib.parse.quote(name)
        files[uid(key, name)] = dict(url=url, size=f["size"], digest=digest, amp="_T-" in name)
    root = P / key
    root.mkdir(exist_ok=True)
    save(P / f"{key}_files.json", files)

    def one(item):
        name, meta = item
        path = root / name
        if meta["amp"]:
            return
        if path.exists() and valid(path.read_bytes(), meta):
            return
        raw = get(meta["url"])
        if not valid(raw, meta):
            raise RuntimeError("Integrity check failed")
        temp = path.with_suffix(".part")
        temp.write_bytes(raw)
        temp.replace(path)

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(one, sorted(files.items())))
    stats["unique_files"] = len(files)
    save(WORK / f"{key}_inventory.json", stats)
    print(key, dict(stats), flush=True)


def julien():
    sessions = transfer.earlier_sessions()
    for k in transfer.PROJECTS:
        for sid, f in load(P / (k + "_files.json")).items():
            if not f["amp"] and f["size"]:
                rows = transfer.read_data(P / k / sid, f)
                if rows:
                    sessions.add(uid(rows[0].get("id")))
    earlier = []
    for k in ["pi", "tc", "mono", "excel"]:
        idx = {x["id"]:x for x in load(P / f"{k}_events.json") if x["kind"] == "user"}
        for row in load(P / f"{k}_split.json"):
            earlier.append((row["prefix"], grams(idx[row["id"]]["text"])))
    with patch.object(transfer, "normalize", side_effect=lambda key, s: s):
        transfer.build("julien", sessions, earlier)


def public_trajectories():
    """Read only the permissions and selected public event fields. Ignore user feedback, extras and versions."""
    import pyarrow.parquet as pq
    files = load(P / "openhands_files.json")
    name, meta = next(iter(files.items()))
    path = P / "openhands" / name
    assert valid(path.read_bytes(), meta)
    pf = pq.ParquetFile(path)
    assert pf.metadata.num_rows == 275
    names = {"action", "observation", "source", "id", "message", "content", "timestamp"}
    cols = [pf.metadata.row_group(0).column(i).path_in_schema for i in range(pf.metadata.num_columns)]
    cols = [x for x in cols if x == "permissions" or (x.startswith("trajectory.") and x.split(".")[-1] in names)]
    seq = 0
    for batch in pf.iter_batches(batch_size=4, columns=cols, use_threads=False):
        assert set(batch.schema.names) == {"permissions", "trajectory"}
        assert set(batch.schema.field("trajectory").type.value_type.names) == names
        for r in batch.to_pylist():
            is_public = str(r["permissions"]).lower().strip() == "public"
            yield seq, r["trajectory"] if is_public else None
            seq += 1


def inspect_open():
    stats, types = Counter(), Counter()
    for i, rows in public_trajectories():
        stats["feedback_items"] += 1
        if not rows:
            stats["not_public_or_empty"] += 1
            continue
        stats["public"] += 1
        ids = [x["id"] for x in rows]
        stats["strictly_increasing"] += all(x is not None for x in ids) and all(x<y for x,y in zip(ids,ids[1:]))
        stats["unique"] += len(set(ids)) == len(ids)
        for e in rows:
            src = e["source"] if e["source"] in {"user", "agent", "system", "environment"} else "other"
            kind = e["action"] if e["action"] in {"message","run","run_ipython","write","read","browse",
                "browse_interactive","finish","think","change_agent_state","delegate","recall","edit","reject",
                "null","add_task","modify_task","start","initialize","summarize","condense"} else "unknown"
            if not e["action"]:
                kind = "observation" if e["observation"] else "empty"
            types[src + "_" + kind] += 1
            if src == "user" and kind == "message":
                stats["user_messages"] += 1
                stats["user_has_message"] += bool(e["message"])
                stats["user_has_content"] += bool(e["content"])
            if src == "agent" and kind == "run":
                stats["runs"] += 1
                stats["run_has_message"] += bool(e["message"])
                stats["run_has_content"] += bool(e["content"])
    save(WORK / "openhands_flow.json", dict(stats, **{"event_"+k:v for k,v in types.items()}))
    print("OpenHands", dict(stats), dict(types), flush=True)


if __name__ == "__main__":
    verify()
    if "--fetch" in sys.argv:
        for key in SOURCES:
            acquire(key)
    julien()
    inspect_open()
