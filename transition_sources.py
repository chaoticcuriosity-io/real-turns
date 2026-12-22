"""Protocol 52. Review release metadata before any session, then verify blobs in RAM."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import hashlib
import io
import json
import re
import sys
from unittest.mock import patch
from urllib.parse import quote

import events
from factorial import prompts
from freeze import verify
from monitor import pick,deterministic
from sources import P,get,load,save,uid,valid
from split import grams,similar,split
import small_sources as seven
from supplement import structural
import transfer as tr

OUT=P/"alarm_transitions"
OUT.mkdir(exist_ok=True)
LOCK=OUT/"frozen.json"
# Public input commitment set after structural screening and before scoring.
EXPECTED="2b02803e588316592e4fcdfbb323a76018d47c19245d477469a671aeae397bae"
# Repository, commit, README Git blob, number of nonmanifest JSONLs, converted Amp names.
PROJECTS={
    "kobold":("moikapy/0xKobolds","50d5828c62757953a90a25328ad2450f646fc987","d994c8c4a4c1ef07c3f432e0a95e183e17247681",20,0),
    "slides":("thomasmustier/clean-slides-sessions","5e53f2d2805c7a64fb2a723dd81601e504629c87","7e8e2e1ee7403ef7791f0596200ae4b27d08c6c4",11,0),
    "tui":("thomasmustier/economist-tui-sessions","4677c01face70c24a104c85dd5bb2f42052e46b0","f31f64df01fcf1e8fb8ee7e8d800144ebe1388c2",10,0),
    "glass":("thomasmustier/pine-of-glass-sessions","6a335bccb1b5558ed48f11af5f3bd6c36ab4aa87","5851ef0a92325acf7d2d079ba6976d40d1793e83",84,5),
    "pinet":("thomasmustier/pinet-sessions","687928bb07eb417a048a90a4e4e9a93cd2683ec7","df1791c7522c4170b297398b72cadab4c4af0a81",55,1),
}
NOTICES={
    "kobold":"ee4725902d193e972684a5a334423aae7099a8f7cb81dbb1363dc8e507a046f8",
    "tui":"dac2f07daaf31c5e6604fbba8b08287d26c5afe84a4030200e19ed63a88b9fcf",
}
FRAMES=("separate","pooled")
PREVIOUS=("pi","tc","mono","excel",*seven.PROJECTS)
SENSITIVE=re.compile(events.sensitive.pattern+r"|moikapy",events.sensitive.flags)


def inventory(k):
    repo,revision,card,n,amp=PROJECTS[k]
    api="https://huggingface.co/api/datasets/"+repo
    head=json.loads(get(api+"?blobs=true"))
    notices=json.loads(get(api+"/discussions"))
    if (head["id"]!=repo or head["sha"]!=revision or head.get("gated") or head.get("private")
          or head.get("disabled") or head["cardData"]["license"]!="mit" or
          notices["count"]!=int(k in NOTICES) or len(notices["discussions"])!=notices["count"]):
        raise RuntimeError("Reassess revision, terms or removal information")
    if k in NOTICES:
        item,=notices["discussions"]
        assert item["num"]==1 and item["status"]=="open"
        note=json.loads(get(api+"/discussions/1"))
        text=note["title"]+" "+" ".join(e.get("data",{}).get("latest",{}).get("raw","") for e in note["events"])
        if hashlib.sha256(text.encode()).hexdigest()!=NOTICES[k]:
            raise RuntimeError("Notice or access change")
    expected_cards=[card]+(["283778518bf6266386116eb35512280cc1337eb8"] if k=="kobold" else [])
    assert sorted(f["blobId"] for f in head["siblings"] if f["rfilename"].lower().endswith(".md"))==sorted(expected_cards)
    base="https://huggingface.co/datasets/"+repo+"/resolve/"+revision+"/"
    result={}
    for item in head["siblings"]:
        name=item["rfilename"]
        if name.split("/")[-1]=="manifest.jsonl" or not name.endswith(".jsonl"):
            continue
        if name.count("/")!=int(k=="kobold") or any(
            part in (".","..") or not re.fullmatch(r"[A-Za-z0-9_.+-]+",part) for part in name.split("/")):
            raise ValueError("Source layout changed")
        key=uid("transition",k,name)
        result[key]=dict(url=base+quote(name),size=item["size"],amp="_T-" in name,
            digest=item.get("lfs",{}).get("sha256",item["blobId"]))
    assert len(result)==n and sum(x["amp"] for x in result.values())==amp
    return result


def metadata():
    result={k:inventory(k) for k in PROJECTS}
    assert sum(len(a) for a in result.values())==180
    print("Verified metadata, current notices and 180 file descriptors for five releases.",flush=True)
    return result


def fetch(path,f):
    blob=get(f["url"])
    if not valid(blob,f):
        raise ValueError("Source digest mismatch")
    try:
        rows=[json.loads(x) for x in blob.splitlines() if x.strip()]
    except (UnicodeDecodeError,json.JSONDecodeError):
        return []
    if not all(isinstance(r,dict) for r in rows):
        return []
    return rows


def project(k,text):
    target="0xKobolds?" if k=="kobold" else re.escape(PROJECTS[k][0].split("/")[1].removesuffix("-sessions"))
    return re.sub(r"(?<!\w)/(?:Users|home)/[^/\s]+/(?:[\w.-]+/){0,7}"+target+r"/","./",text,flags=re.I)


def corrected(k):
    # Treat the original clusters as a lower bound. Recompute all eligible similarities
    # independently, including later messages with exactly five distinct trigrams.
    rows=split(k)
    old=load(P/(k+"_groups.json"))
    roots={x:x for x in old}
    def root(x):
        while roots[x]!=x:
            x=roots[x]
        return x
    def join(a,b):
        a,b=sorted([root(a),root(b)])
        roots[b]=a
    seen={}
    for r in rows:
        if r["prefix"] in seen:
            join(r["sid"],seen[r["prefix"]])
        seen[r["prefix"]]=r["sid"]
    prior=[]
    for e in usable_users(k):
        gs=grams(e["text"])
        if len(gs)<5:
            continue
        for sid,g in prior:
            if similar(g,gs):
                join(e["sid"],sid)
        prior.append((e["sid"],gs))
    aligned={s:root(s) for s in roots}
    assert all(aligned[s]==aligned[v] for s,v in old.items())
    for r in rows:
        r["cluster"]=aligned[r["sid"]]
    save(P/(k+"_groups.json"),aligned)
    save(P/(k+"_split.json"),rows)
    return rows


def usable_users(k):
    return (e for e in load(P/(k+"_events.json")) if e["kind"]=="user" and not e["exclude"])


def histories():
    sessions,prior,exact=seven.history_keys()
    for k in seven.PROJECTS:
        idx={e["id"]:e for e in usable_users(k)}
        for r in load(P/(k+"_split.json")):
            prior.append((r["prefix"],grams(idx[r["id"]]["text"])))
        index={e["id"]:e for e in load(P/(k+"_events.json"))}
        for r in load(P/(k+"_transfer_neighbors.json")):
            if r["kind"]=="tool":
                exact.add(uid([index[i]["text"] for i in r["history"]],index[r["action"]]["text"]))
    return sessions,prior,exact


def inputs():
    sessions,prior,_=histories()
    seen={r["digest"] for k in PREVIOUS for r in load(P/(k+"_files.json")).values()}
    inventories=metadata()
    with redirect_stdout(io.StringIO()),patch.object(tr,"read_data",side_effect=fetch),\
         patch.object(tr,"normalize",side_effect=project),patch.object(tr,"split",side_effect=corrected),\
         patch.object(events,"sensitive",SENSITIVE):
        for k,files in inventories.items():
            count=0
            for i in sorted(files):
                f=files[i]
                if f["digest"] in seen and f["size"] and not f["amp"]:
                    f["size"]=0
                    count+=1
                seen.add(f["digest"])
            save(P/(k+"_files.json"),files)
            tr.build(k,sessions,prior)
            flow=load(tr.WORK/(k+"_flow.json"))
            flow["converted_or_empty"]=flow.get("converted_or_empty",0)-count
            flow["duplicate_file"]=count
            assert flow["converted_or_empty"]>=PROJECTS[k][4]
            save(tr.WORK/(k+"_flow.json"),flow)


def competing(index):
    # Count distinct first tool entries, without replacing an excluded proposal.
    # Multiple calls in one assistant entry share an original order index.
    last={}
    choices=defaultdict(set)
    for e in index.values():
        previous=last.get(e["parent"])
        if e["kind"]=="user":
            previous=e["id"]
        if e["kind"]=="tool" and previous is not None:
            choices[previous].add(e["order"])
        if e["kind"] in ("tool","compaction"):
            previous=None
        last[e["id"]]=previous
    return choices


def cohort(project):
    return FRAMES[int(project!="kobold")]


def add_turns(k,previous):
    previous.extend(g for e in usable_users(k) if len(g:=grams(e["text"]))>=5)


def extract():
    _,_,exact=histories()
    previous=[]
    for k in PREVIOUS:
        add_turns(k,previous)
    cases=[]
    paths=[]
    full=set()
    ids=set()
    for k in PROJECTS:
        stat=Counter(load(tr.WORK/(k+"_flow.json")))
        groups=load(P/(k+"_groups.json"))
        blocked=set()
        for e in usable_users(k):
            g=grams(e["text"])
            if len(g)>=5 and any(similar(x,g) for x in previous):
                blocked.add(groups[e["sid"]])
        add_turns(k,previous)
        index,neighbors=structural(k,"transfer")
        choices=competing(index)
        relevant=[r for r in neighbors if r["kind"]=="tool" and r["tier"]=="clean"]
        followups=load(P/(k+"_split.json"))
        for r in relevant:
            pair=seven.check_one(r,index)
            assert r["cluster"]==groups[r["sid"]]
            action=index[r["action"]]
            order=action["order"]
            entries=choices[r["update"]]
            assert order in entries
            if len(entries)>1:
                stat["competing"]+=1
            elif r["cluster"] in blocked:
                stat["group_overlap"]+=1
            elif pair in exact:
                stat["duplicate_pair"]+=1
            else:
                prepared=prompts(index,r)
                assert set(prepared)=={"full","bm1"} and r["id"] not in ids
                assert prepared["full"] not in full and prepared["full"]!=prepared["bm1"]
                texts=[index[j]["text"] for j in r["history"]]
                assert not any(SENSITIVE.search(t) for t in texts+[action["text"]])
                view,diag=pick(texts,action["text"])
                assert r["hits"]["bm1"]==(view["bm1"]==view["latest"])
                assert r["tied"]==diag["tied"] and r["zero"]==diag["zero"]
                info=dict(project=k,frame=cohort(k),sid=r["sid"],cluster=r["cluster"],id=r["id"],
                          turns=len(texts),tied=r["tied"],zero=r["zero"],
                          latest=r["hits"]["bm1"],scope=r["hits"]["scope"],three=r["hits"]["bm3"])
                for v in ("full","bm1"):
                    info["rule_"+v]=deterministic(texts[view[v][-1]],action["text"])
                cases.append((info,prepared))
                full.add(prepared["full"])
                ids.add(r["id"])
                stat["included"]+=1
            exact.add(pair)
        assert stat["first_tool"]==len(relevant)==sum(stat[x] for x in
            ("competing","group_overlap","duplicate_pair","included"))
        assert stat["source_jsonl"]==sum(stat[x] for x in
            ("converted_or_empty","duplicate_file","other_harness","ambiguous_graph","duplicate_session","files"))
        assert len(followups)==sum(stat[x] for x in
            ("duplicate_prefix","earlier_prefix","earlier_similar","partial","clean"))
        fields=("source_jsonl converted_or_empty duplicate_file other_harness ambiguous_graph duplicate_session "
                "reordered_sessions files entries user user_eligible assistant tool result compaction fork_points "
                "missing_result duplicate_prefix earlier_prefix earlier_similar partial clean first_text first_tool "
                "competing group_overlap duplicate_pair included")
        paths.append(dict(project=k,frame=cohort(k),**{name:stat[name] for name in fields.split()},followups=len(followups)))
    cases.sort(key=lambda r:r[0]["id"])
    assert len({r["id"] for r,t in cases})==len(cases)
    assert all(len({r["project"] for r,t in cases if r["cluster"]==g})==1 for g in {r["cluster"] for r,t in cases})
    return cases,paths


def digest(cases,paths):
    raw=json.dumps([PROJECTS,paths,cases],sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    return dict(n=len(cases),sessions=len({r["sid"] for r,t in cases}),
        groups=len({r["cluster"] for r,t in cases}),digest=hashlib.sha256(raw).hexdigest())


def checked(create=False):
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    verify()
    cases,paths=extract()
    lock=digest(cases,paths)
    if EXPECTED and lock["digest"]!=EXPECTED:
        raise ValueError("Screened frame differs from the public commitment")
    if LOCK.exists() and lock!=load(LOCK):
        raise ValueError("Previously frozen input changed")
    if create:
        save(LOCK,lock)
    elif not EXPECTED or not LOCK.exists():
        raise ValueError("Freeze the source cohort before scoring")
    return cases,paths


if __name__=="__main__":
    verify()
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    if sys.argv[1:]==["--metadata"]:
        metadata()
    elif sys.argv[1:]==["--build"]:
        inputs()
        checked(create=True)
        print("Screened and froze project inputs.",flush=True)
    elif sys.argv[1:]==["--check"]:
        checked()
        print("Verified project inputs.",flush=True)
    else:
        raise SystemExit("Choose --metadata, --build or --check")
