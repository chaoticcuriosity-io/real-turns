"""Protocol 42. Data-only adapters. Never follow a link or action inside a record."""
from collections import Counter
import hashlib
import json
from pathlib import PurePosixPath
import re
import urllib.parse

from sources import P,load,get,valid,check,uid
from transfer import inventory


SOURCES={
    "wisp":("crispwisp/wisp-claude-code-sessions","c2c90b59174318ab0b163ec9c9ac82bb879288ce",
            "44e4af70d9fe60546ba592a28cce73940c40caa563a83025ef9992bd76bc85fe",104,[1],8,21599557),
    "export":("RangaPrasath/coding-sessions","9745612dbb84733bd9da15544e7ca8cebaa82c2a",
              "54721a54a92f1b15b4a1fe398725fefb84de6d1d5dfe75e36bd6ab84d5a9a927",1,[],1,222722379)}
NOTICE="c25a7b196084c1bb3ad771766d54c66926cda83dcea041aafc69ea5fbba6022d"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def collect(key):
    repo,rev,card_sha,expected,discussions,n,number=SOURCES[key]
    root="https://huggingface.co/"
    api=root+"api/datasets/"+repo
    head=json.loads(get(api+"?blobs=true"))
    assert head["id"]==repo and head["sha"]==rev and head["cardData"]["license"]=="mit"
    assert not any(head.get(z) for z in ("gated","private","disabled"))
    topic=json.loads(get(api+"/discussions?status=open"))
    assert topic["count"]==len(discussions)
    assert sorted(a["num"] for a in topic["discussions"])==discussions
    if key=="wisp":
        notice=json.loads(get(api+"/discussions/1"))
        text=[notice["title"]]+[a["data"]["latest"]["raw"] for a in notice["events"]
                                if a.get("type")=="comment"]
        assert sha(json.dumps(text,ensure_ascii=False).encode())==NOTICE
    card=get(root+"datasets/"+repo+"/raw/"+rev+"/README.md")
    assert sha(card)==card_sha
    files=[f for f in head["siblings"] if f["rfilename"].endswith(".jsonl")]
    assert len(files)==expected
    if key=="wisp":
        # The label in the pinned README identifies the only admissible
        # directory. It need not appear in this code or in an output.
        names=[re.match(r"^- \*\*\x60([^\x60]+)\x60\*\*",z) for z in card.decode("utf8").splitlines()
               if "main wisp sessions" in z]
        assert len(names)==1 and names[0]
        folder=PurePosixPath(names[0][1]).name
        files=[f for f in files if PurePosixPath(f["rfilename"]).parent.name==folder and
               f["rfilename"].count("/")==2 and "subagents" not in f["rfilename"]]
    assert len(files)==n and sum(f["size"] for f in files)==number
    seen=set()
    layout=[]
    for f in files:
        name=f["rfilename"]
        assert not name.startswith("/") and ".." not in PurePosixPath(name).parts
        url=root+"datasets/"+repo+"/resolve/"+rev+"/"+urllib.parse.quote(name)
        digest=f.get("lfs",{}).get("sha256",f["blobId"])
        assert re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}",digest) and name not in seen
        seen.add(name)
        layout.append(dict(url=url,size=f["size"],digest=digest))
    return sorted(layout,key=lambda r:r["digest"])


def preflight():
    # The pre-existing manifests are used only after the releases have
    # passed all their earlier gates. New session bodies have not been read.
    for k in ("pi","mono","excel"):
        old=load(P/(k+"_files.json"))
        current=check(k) if k=="pi" else inventory(k)
        assert current==old
    return {k:collect(k) for k in SOURCES}


def verified(file):
    raw=get(file["url"])
    if not valid(raw,file):
        raise ValueError("Mismatch in source digest")
    return raw


def jsonl(raw):
    for line in raw.splitlines():
        if line.strip():
            item=json.loads(line)
            if not isinstance(item,dict):
                raise ValueError("Check release format")
            yield item


def oldfile(frame,sid,info):
    raw=(P/frame/sid).read_bytes()
    if not valid(raw,info):
        raise ValueError("Legacy input does not match the release")
    return list(jsonl(raw))


def wisp_stream(files,flow):
    seen=set()
    for f in files:
        body=verified(f)
        digest=sha(body)
        flow["files"]+=1
        if digest in seen:
            flow["duplicate_files"]+=1
            continue
        seen.add(digest)
        try:
            records=list(jsonl(body))
        except (ValueError,UnicodeError):
            flow["invalid_files"]+=1
            flow["omitted_entries"]+=sum(bool(l.strip()) for l in body.splitlines())
            continue
        flow["entries"]+=len(records)
        yield uid(digest),records


def export_stream(files,flow):
    file,=files
    data=verified(file)
    seen=set()
    try:
        sessions=list(jsonl(data))
    except (ValueError,UnicodeError):
        flow["invalid_files"]+=1
        flow["omitted_entries"]+=sum(bool(l.strip()) for l in data.splitlines())
        return
    del data
    flow["files"]=1
    if len(sessions)!=79:
        raise ValueError("Review number of sessions")
    ids=[uid(x["id"]) if x.get("id") else None for x in sessions]
    tally=Counter(ids)
    if (None in tally or len(tally)!=70 or sum(n>1 for n in tally.values())!=5
            or len({uid(r["messages"]) for r in sessions})!=79):
        raise ValueError("Check ambiguous session identities")
    count=0
    retained=0
    for sid,r in zip(ids,sessions,strict=True):
        messages=r["messages"]
        assert isinstance(messages,list) and all(isinstance(m,dict) for m in messages)
        count+=len(messages)
        flow["entries"]+=len(messages)
        if not sid or tally[sid]!=1:
            flow["conflict_id"]+=1
            continue
        digest=uid(r["messages"])
        if digest in seen:
            flow["duplicate_streams"]+=1
            continue
        seen.add(digest)
        retained+=len(messages)
        yield uid("codex_export",sid),messages
    if (count,retained)!=(22876,17520) or flow["conflict_id"]!=14:
        raise ValueError("Review number of messages")
