"""Protocol 24. Fail closed on release changes before decoding. In-memory only."""
from collections import Counter
import hashlib
import json
import re
import sys
from urllib.parse import quote

from sources import get, uid, valid


RELEASES = {
    "tracebench": ("dayvidpham/TraceBench","215dffba4c9e0cf91b27212fa3bc72e7714458e6",
                   "transcripts/",1482,"5206bba8eef15589a553286b20327d0be65cfc597263beb7485746ca0c340e13"),
    "echo": ("contextecho2026/persona-drift-contextecho","732f23b2105698f52645f3cceb3d18e44ef9fcc2",
             "data/sessions/",3,"59d0b355ead3a7e93a23b9c2977052b75985ed141609a2ee11ed1be1322069bb"),
}
DOCS = {
    "tracebench": {"README.md":"98ddf31833f9f502df65cf51e27253cf73c91d26",
                   "manifest.json":"ab67995640ec4d867663d85255aa264f5c005ddf"},
    "echo": {"README.md":"cf7477351de83fe438b2005df22feb4018853f5d",
             "DATASHEET.md":"aa003d64db3b00925f1cd92ce4cb29b1ffff3762"},
}
NOTICE = "a3a2ab8a3a602f358d7947b9a22bfbc2aae8b59e8a8f9f47894602f13e4e0d20"
SAMPLE = dict(tracebench=3, echo=1)


def checked(name):
    if not __debug__:
        raise SystemExit("Enable assertions")
    repo, rev, prefix, n, fingerprint = RELEASES[name]
    api = "https://huggingface.co/api/datasets/" + repo
    root = "https://huggingface.co/datasets/" + repo
    pinned = json.loads(get(api+"?blobs=true"))
    assert pinned["sha"] == rev and pinned["cardData"]["license"] == "cc-by-sa-4.0"
    assert not any(pinned.get(k) for k in ("gated","disabled","private"))
    notices = json.loads(get(api+"/discussions?status=open"))
    numbers = sorted(i["num"] for i in notices["discussions"])
    assert len(numbers) == notices["count"] and numbers == ([1] if name=="tracebench" else [])
    if numbers:
        a = json.loads(get(api+"/discussions/1"))
        s = a["title"]+"".join(str(e.get("data",{}).get("latest",{}).get("raw","")) for e in a["events"])
        assert a["status"] == "open" and hashlib.sha256(s.encode()).hexdigest() == NOTICE
    files = {v["rfilename"]:v for v in pinned["siblings"]}
    assert len(files) == len(pinned["siblings"])
    for filename, blob in DOCS[name].items():
        b = get(root+"/raw/"+rev+"/"+filename)
        assert files[filename]["blobId"] == blob and valid(b, dict(size=files[filename]["size"],digest=blob))
        if filename == "manifest.json":
            manifest = json.loads(b)
            assert (manifest["sessions"],manifest["pull_requests"],manifest["traces"],
                    manifest["unresolved_traces"],len(manifest["failed_sessions"])) == (1482,49,1548,10,4)
            assert (manifest["redaction_level"],manifest["redaction_rule_set_version"],
                    manifest["push_contract_version"]) == ("standard","3.1.1","0.1.1")
    inv = sorted((p,i["size"],i.get("lfs",{}).get("sha256",i["blobId"]))
                 for p,i in files.items() if p.startswith(prefix))
    assert hashlib.sha256(json.dumps(inv,separators=(",",":")).encode()).hexdigest()==fingerprint
    assert len(inv)==n and all(re.fullmatch("[A-Za-z0-9_.-]+[.]jsonl",p[len(prefix):]) for p,_,_ in inv)
    out = {uid("schema",2106,p):dict(size=size,digest=d,url=root+"/resolve/"+rev+"/"+quote(p))
           for p,size,d in inv}
    assert len(out) == n
    return [(k,out[k]) for k in sorted(out)]


def raw(meta):
    data = get(meta["url"])
    if not valid(data, meta):
        raise ValueError("Source file integrity failure")
    return data


def decode(data):
    """One JSON object per line or one array. No guessing malformed JSON."""
    try:
        if data.lstrip().startswith(b"["):
            rows = json.loads(data)
        else:
            rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        if not rows or not all(isinstance(row,dict) for row in rows):
            return None
        return rows
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        return None


# Fixed structural vocabulary only. Do not traverse arguments, metadata, reasoning or result payloads.
KEYS = frozenset("""message messages conversation turns text content parts role type id parentId parentUuid uuid
sessionId session_id session session_detail sessionDetail entries records provider event events state data
toolCallId toolCalls tool_calls toolUseResult tool_use_id tool_use tool_result toolResult callId toolName
call_id toolName name arguments input tool tools results isError is_error error status timestamp kind origin
sender user assistant model actions index branch branchId parent parent_id parent_uuid isSidechain isMeta
summary isCompactSummary isVisibleInTranscriptOnly sourceToolAssistantUUID subtype compact_boundary
prompt response payload transcript blocks items transcriptContent detail details turn sequence version
harness metadata messagesById createdAt order seq format mode agentId author source""".split())
NODES = set("message messages conversation turns parts session session_detail sessionDetail entries records event "
            "events data toolCalls tool_calls actions payload transcript blocks items transcriptContent detail details "
            "turn sequence".split())


def structure(d, path, counts, depth=0):
    if depth>7:
        return
    if isinstance(d, list):
        for t in d:
            structure(t,path,counts,depth+1)
        return
    if not isinstance(d,dict):
        return
    counts[path+"/objects"] += 1
    for k in KEYS.intersection(d):
        v = d[k]
        counts[path+"/"+k+":"+type(v).__name__] += 1
        if k in NODES or (k=="content" and isinstance(v,(dict,list)) and path.count("/content")==0):
            structure(v,path+"/"+k,counts,depth+1)


def inspect(name):
    totals = Counter()
    sample = checked(name)[:SAMPLE[name]]
    for _, meta in sample:
        rows = decode(raw(meta))
        if rows is None:
            totals["invalid_files"] += 1
            continue
        totals["files"] += 1
        structure(rows,"root",totals)
    for k,v in sorted(totals.items()):
        print(name,k,v)


if __name__=="__main__":
    if sys.argv[1:]==["--check"]:
        for key in RELEASES:
            files=checked(key)
            print("Eligible files",key,len(files),"bytes",sum(s["size"] for _,s in files))
    elif sys.argv[1:]==["--schema"]:
        for key in RELEASES:
            inspect(key)
    else:
        raise SystemExit("Use --check or --schema. Recheck the source state before access.")
