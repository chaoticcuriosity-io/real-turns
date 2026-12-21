"""Protocol 40B. Seven releases, same publisher. Verified session bytes in memory only."""
from collections import Counter
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch
from urllib.parse import quote

import events
from freeze import verify
from sources import P,get,load,save,uid,valid
from split import grams
from supplement import structural
import transfer as tr

# project, revision, README Git blob and number of JSONL files excluding the manifest
PROJECTS={
    "mcp":("codex-computer-use-mcp","d68cdd44ef0939f30d3e2de21caaf9783651f20f","8035c5e65880b4828f187291a0b73236e8d0114a",5),
    "auto":("pi-auto-compact","01dd15a1dba7c1d5c1e932736ecbbac841f2dcc3","56577f3db2dd19bd6225426e63d687324e065cd0",1),
    "computer":("pi-computer-use","8353644936ee6cf1a718aec251c250a5773fd257","e873e555c7e52cf9d09d330988ab1559f93eb9d2",6),
    "nes":("pi-nes","47d55a2545e0db79909b74f61e3a5dd06fcf8680","d62b32f84c7e91ff281ef2b014f48c5fa8032f42",12),
    "queue":("pi-queue-steer","ed8b99c81570649fa67dca0bd7ed1cad88c13006","4bbbf7d1a1f7983fd1643f5b53747366f5ee29a6",4),
    "hud":("pi-session-hud","30c913878e1090972daa8b80d04d71bf21e33615","5abcdaf0b6c8adf53b37e044a9f311f90555eec8",10),
    "symphony":("pi-symphony","0697350f9654d0cd98cc81c37aab1ab8d58d345e","7e47958861a95d939f705f5df532ada6e9020413",7),
}
NOTICE="47c4f38bc41f91d5f1e7217989d74c1e56994bb7b0e7f77dbe31bc284f8d2a14"
OUT=P/"seven"
OUT.mkdir(exist_ok=True)
LOCK=OUT/"frozen.json"
# Published before scoring. This is a checksum of the entire reconstruction.
EXPECTED="3d653ea47fdf7619e76b69b35d7bf02fe78effbc5b98d3c1ee4e961a990fcf4b"


def inventory(k):
    project,revision,card,n=PROJECTS[k]
    repo="thomasmustier/"+project+"-sessions"
    api="https://huggingface.co/api/datasets/"+repo
    head=json.loads(get(api+"?blobs=true"))
    notices=json.loads(get(api+"/discussions"))
    if (head["sha"]!=revision or head.get("gated") or head.get("private") or head.get("disabled") or
        head["cardData"]["license"]!="mit" or notices["count"]!=int(k=="nes") or
        len(notices["discussions"])!=notices["count"]):
        raise RuntimeError("Reassess source release, terms or removal information")
    if k=="nes":
        item=notices["discussions"][0]
        assert item["num"]==1 and item["status"]=="open"
        note=json.loads(get(api+"/discussions/1"))
        text=note["title"]+" "+" ".join(e.get("data",{}).get("latest",{}).get("raw","") for e in note["events"])
        if hashlib.sha256(text.encode()).hexdigest()!=NOTICE:
            raise RuntimeError("Review release discussion before access")
    result={}
    assert [f["blobId"] for f in head["siblings"] if f["rfilename"]=="README.md"]==[card]
    base="https://huggingface.co/datasets/"+repo+"/resolve/"+revision+"/"
    for item in head["siblings"]:
        name=item["rfilename"]
        if name=="manifest.jsonl" or not name.endswith(".jsonl"):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.+-]+",name):
            raise ValueError("Unanticipated release layout")
        key=uid("seven",k,name)
        result[key]=dict(url=base+quote(name),size=item["size"],amp="_T-" in name,
            digest=item.get("lfs",{}).get("sha256",item["blobId"]))
    assert len(result)==n
    return result


def check_all():
    manifests={k:inventory(k) for k in PROJECTS}
    assert sum(map(len,manifests.values()))==45
    print("Checked seven release heads, discussion inventories, cards and file counts.",flush=True)
    return manifests


def history_keys():
    sessions=tr.earlier_sessions()
    earlier=[]
    exact=set()
    for k in ("pi","tc","mono","excel"):
        if k in ("mono","excel"):
            for key,f in load(P/(k+"_files.json")).items():
                if f["amp"] or not f["size"]:
                    continue
                rows=tr.read_data(P/k/key,f)
                if rows and "id" in rows[0]:
                    sessions.add(uid(rows[0]["id"]))
        index={e["id"]:e for e in load(P/(k+"_events.json"))}
        for r in load(P/(k+"_split.json")):
            earlier.append((r["prefix"],grams(index[r["id"]]["text"])))
        for part in (("dev","test") if k=="pi" else ("external",) if k=="tc" else ("transfer",)):
            path=P/(k+"_"+part+"_neighbors.json")
            if path.exists():
                for r in load(path):
                    if r["kind"]=="tool":
                        exact.add(uid([index[i]["text"] for i in r["history"]],index[r["action"]]["text"]))
    return sessions,earlier,exact


def source_rows(path,f):
    # path is an opaque placeholder assigned by the existing parent-first parser.
    # No new raw session file is created.
    data=get(f["url"])
    if not valid(data,f):
        raise RuntimeError("Source size or hash mismatch")
    return [json.loads(x) for x in data.splitlines() if x.strip()]


def normalize(key,text):
    project=PROJECTS[key][0]
    return re.sub(r"(?<!\w)/(?:Users|home)/[^/\s]+/(?:[\w.-]+/){0,7}"+re.escape(project)+"/","./",text)


def check_one(r,index):
    a=index[r["action"]]
    assert a["kind"]=="tool" and not a["exclude"] and not a["compacted"] and a["sid"]==r["sid"]
    h=[index[j] for j in r["history"]]
    assert [e["id"] for e in events.history(index,a)]==r["history"]
    assert len(h)>=2 and all(e["sid"]==a["sid"] and not e["exclude"] for e in h)
    assert h[-1]["id"]==r["update"] and r["tier"]=="clean" and not r["gap"] and not r["compact"]
    for e in events.ancestry(index,a):
        if e["kind"]=="user":
            assert e["id"]==r["update"]
            break
        assert e["kind"] not in ("tool","compaction")
    else:
        raise ValueError("Missing linked update")
    return uid([e["text"] for e in h],a["text"])


def extract():
    from factorial import prompts
    _,_,exact=history_keys()
    rows=[]
    flow=[]
    ids=set()
    full=set()
    for k in PROJECTS:
        s=Counter(load(tr.WORK/(k+"_flow.json")))
        index,obs=structural(k,"transfer")
        history=load(P/(k+"_split.json"))
        frame=[r for r in obs if r["kind"]=="tool" and r["tier"]=="clean"]
        kept=0
        for r in frame:
            fingerprint=check_one(r,index)
            if fingerprint in exact:
                continue
            exact.add(fingerprint)
            prepared=prompts(index,r)
            assert set(prepared)=={"full","bm1"} and r["id"] not in ids
            assert prepared["full"] not in full
            full.add(prepared["full"])
            ids.add(r["id"])
            rows.append((dict(id=r["id"],sid=r["sid"],cluster=r["cluster"],project=k),prepared))
            kept+=1
        structural_keys=("source_jsonl","converted_or_empty","other_harness","ambiguous_graph",
              "duplicate_session","reordered_sessions","files","entries","user","user_eligible",
              "assistant","tool","result","compaction","fork_points","missing_result",
              "duplicate_prefix","earlier_prefix","earlier_similar","partial","clean","first_text","first_tool")
        assert s["first_tool"]==len(frame)
        assert len(history)==sum(s[j] for j in ("duplicate_prefix","earlier_prefix","earlier_similar","partial","clean"))
        assert s["source_jsonl"]==sum(s[j] for j in ("files","converted_or_empty","other_harness",
            "ambiguous_graph","duplicate_session"))
        flow.append(dict(project=k,**{key:s[key] for key in structural_keys},
           followups=len(history),duplicate_pair=len(frame)-kept,included=kept))
    rows.sort(key=lambda item:item[0]["id"])
    return rows,flow


def lock(rows,flow):
    raw=json.dumps([PROJECTS,flow,rows],sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    return dict(total=len(rows),sessions=len({r["sid"] for r,p in rows}),
                components=len({r["cluster"] for r,p in rows}),projects=len({r["project"] for r,p in rows}),
                digest=hashlib.sha256(raw).hexdigest())


def build():
    manifests=check_all()
    sessions,earlier,_=history_keys()
    with redirect_stdout(io.StringIO()),patch.object(tr,"read_data",side_effect=source_rows),\
         patch.object(tr,"normalize",side_effect=normalize):
        for k in PROJECTS:
            save(P/(k+"_files.json"),manifests[k])
            tr.build(k,sessions,earlier)
    rows,flow=extract()
    result=lock(rows,flow)
    if result["digest"]!=EXPECTED:
        raise ValueError("Different aggregate input digest. Preserve this discrepancy for review.")
    if LOCK.exists() and load(LOCK)!=result:
        raise ValueError("Source-derived prompt frame changed")
    save(LOCK,result)
    from paired_schedule import save as write
    write("sources",flow)
    print("Recorded seven-project aggregate manifest",result["total"],"tool proposals.",flush=True)


def checked():
    rows,flow=extract()
    if load(LOCK)["digest"]!=EXPECTED or lock(rows,flow)!=load(LOCK):
        raise ValueError("Frozen prompt or component mismatch")
    from paired_schedule import save as write
    write("sources",flow)
    return rows


if __name__=="__main__":
    verify()
    if sys.argv[1:]==["--metadata"]:
        check_all()
    elif sys.argv[1:]==["--build"]:
        build()
    elif sys.argv[1:]==["--check"]:
        checked()
        print("Frozen inputs verified.")
    else:
        raise SystemExit("Choose --metadata, --build or --check.")
