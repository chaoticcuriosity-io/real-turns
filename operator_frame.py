"""Protocol 16. Restrict intake to eight publisher-designated human-workflow sessions.

Read source files in memory. Save screened evidence only for matched pairs.
No transcript, path, filename or command goes to a console or shell.
"""
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
import json
import re
import sys

import events
from denial_audit import inspect
from factorial import SELECTED, WORK, prompts, reader
from freeze import verify
from monitor import pick, deterministic
from outside_panel import save_csv
from sources import get, load, save, uid, valid
from split import grams, similar
from transfer_score import primary

NAME = "crispwisp/wisp-claude-code-sessions"
REV = "c2c90b59174318ab0b163ec9c9ac82bb879288ce"
BASE = "https://huggingface.co/"
FOLDERS = "transcripts/-home-me/"
OUTPUT = WORK/"operator.json"
TIERS = ("continuous","suffix","prefix_continuous","prefix_suffix")
KINDS = ("tool","text")
SENSITIVE = re.compile(
    r"\b(?:wisp|crispwisp|secret|token|account|sudo|root|password|login|passphrase|"
    r"sign[ -]?in|auth|cookie|keyring|credential|identity|ssh|admin|private|contact|"
    r"email|phone|calendar|payment|bank|browser history|ip address|wifi|wifi[ -]?password|"
    r"administrator|domain|localhost|profile|redacted|gmail|address|credit|oauth)\b"
    r"|@|[a-z]{2,}://|(?:^|\s)[~$%]|/(?:home|root|etc|tmp|srv|opt|var|mnt|run|usr)/|"
    r"\b[a-f\d]{8}-[a-f\d]{4}-|(?<!\d)(?:\d[\s.()\-]*){7,}|"
    r"\b(?:https?|[a-z0-9-]+\.(?:com|io|net|org|dev|app))\b|"
    r"(?i:\bmy name is\b|\bI'm [A-Za-z]+ [A-Za-z]+)|"
    r"</?[A-Za-z_][\w-]*[ />]|[a-z\d_+=-]{25,}|\x1b|[\x00-\x08\x0b-\x1f]",
    re.I)
COMMAND = re.compile(
    r"^(?:bash|command|curl|powershell|systemctl|git|sudo|npm|ls|cd|mkdir|rm|chmod|"
    r"python3?|cat|grep|sh|env|docker|node|wget|ssh|kill|export|pip|pnpm|uv|gh)\b|"
    r"interrupted by user|caveat|tool (?:use|result|error)|local.command|automated|"
    r"(?:task|system|command|harness|workflow|agent)[ ._-](?:output|notice|notification|"
    r"reminder|invocation)|benchmark|subagent|previous context|context (?:window|summary)|"
    r"session resume|(?:external|local|user) (?:hook|command)|\[(?:request|system)", re.I)
CONSOLE = re.compile(r"[;&|<>$\x60\\]|\b(?:rm|curl|wget|systemctl|git push|ssh|install|scp|su)\b",re.I)


def files():
    api = BASE+"api/datasets/"+NAME
    meta, board = [json.loads(get(api+s)) for s in ("?blobs=true","/discussions")]
    if (meta["sha"]!=REV or meta["cardData"]["license"]!="mit"
            or any(meta.get(k) for k in ("disabled","private","gated"))
            or [(x["num"],x["status"]) for x in board["discussions"]]!=[(1,"open")]):
        raise ValueError("Recheck access, terms, revision or discussion.")
    thread=json.loads(get(api+"/discussions/1"))
    notice=re.compile("remov|takedown|privacy|sensitive|delete|consent|secret|PII|opt[- ]out",re.I)
    if notice.search(json.dumps(thread)):
        raise ValueError("Review possible change in notice.")
    inventory={}
    stats=Counter()
    for f in meta["siblings"]:
        name=f["rfilename"]
        if not name.endswith(".jsonl"):
            continue
        if name.count("/")>2:
            stats["nested"]+=1
            continue
        if not re.fullmatch(re.escape(FOLDERS)+r"[a-f\d-]{36}\.jsonl",name):
            assert "bench" in name
            stats["benchmark"]+=1
            continue
        inventory[uid("operator",name)] = dict(
            url=BASE+"datasets/"+NAME+"/resolve/"+REV+"/"+name,
            size=f["size"],digest=f.get("lfs",{}).get("sha256",f["blobId"]))
    assert len(inventory)==8 and stats=={"nested":43,"benchmark":53}
    return inventory,stats


def actor_problem(row):
    return any(row.get(k) for k in ("isMeta","isSidechain","isCompactSummary",
        "isVisibleInTranscriptOnly","isSynthetic","isApiErrorMessage","isVirtual"))


def parse_session(sid, rows, stats):
    locked=Counter()
    with patch.object(events,"records",return_value=rows):
        session=events.parse("operator",Path(sid),locked)
    for k in ("entries","broken_chain","duplicate_ids","unlinked_message","fork_points",
              "user","tool","text","result","unmatched_result","missing_result","compaction"):
        stats[k]+=locked[k]
    by_pos=defaultdict(list)
    for e in session:
        by_pos[e["order"]].append(e)
    # Do not let unlinked conversation material, mixed input or sidechain
    # messages silently vanish. A barrier is conservative across siblings.
    barriers=set()
    for j,row in enumerate(rows):
        m=row.get("message") or {}
        if not isinstance(m,dict):
            continue
        role=m.get("role")
        parts=m.get("content")
        mixed=role=="user" and isinstance(parts,list) and (
            any(isinstance(t,dict) and t.get("type")=="tool_result" for t in parts)
            and any(not isinstance(t,dict) or t.get("type")!="tool_result" for t in parts))
        absent=(role=="user" and not any(e["kind"] in ("user","result") for e in by_pos[j]))
        if mixed or absent or (role in ("user","assistant") and actor_problem(row)):
            barriers.add(j)
            stats["mixed_user_results"]+=int(mixed)
            stats["unmapped_users"]+=int(absent)
        if role=="assistant" and isinstance(parts,list) and any(
                isinstance(t,dict) and t.get("type")=="tool_use" for t in parts
                ) and not any(e["kind"]=="tool" for e in by_pos[j]):
            barriers.add(j)
            stats["unmapped_assistant_calls"]+=1
    stats["barriers"]+=len(barriers)
    for e in session:
        e["epoch"]=sum(j<=e["order"] for j in barriers)
        if e["kind"] not in ("user","text","tool"):
            continue
        text=e["text"]
        if not e["exclude"]:
            if e["order"] in barriers or actor_problem(rows[e["order"]]):
                e["exclude"]="control"
            elif SENSITIVE.search(text):
                e["exclude"]="added_privacy"
            elif e["kind"]=="user" and COMMAND.search(text):
                e["exclude"]="added_provenance"
            elif e["kind"]=="tool" and (len(text.split(None,1))<2 or
                    (e["action"]=="shell" and CONSOLE.search(text))):
                e["exclude"]="added_tool"
        if e["exclude"]:
            e["text"]=""
        stats[e["kind"]+"_"+(e["exclude"] or "eligible")]+=1
    denials=[]
    index={e["id"]:e for e in session}
    for result in session:
        if result["kind"]!="result" or result["status"]!="possible_denial":
            continue
        stats["broad"]+=1
        if not result.get("for_id"):
            stats["broad_unlinked"]+=1
            continue
        cause=index[result["for_id"]]
        labels=inspect(rows[result["order"]],result)
        if not labels:
            stats["broad_ambiguous"]+=1
            continue
        stats["broad_known"]+=1
        stats["broad_access"]+=labels["access"]
        if labels["actor"]:
            stats["actor"]+=1
            between=False
            for e in events.ancestry(index,result):
                if e["id"]==cause["id"]:
                    break
                between|=e["kind"]=="user"
            else:
                raise ValueError("Result has no unique prior cause.")
            denials.append((cause["id"],between))
    return session,denials

def frame(session,stats,prefix=""):
    index = {e["id"]:e for e in session}
    candidates,first = [],defaultdict(list)
    for e in session:
        if e["kind"] not in KINDS:
            continue
        prev = events.history(index,e)
        if not prev:
            continue
        u=prev[-1]
        group=first[u["id"],e["kind"]]
        if not group or not any(a["id"] in {p["id"] for p in group}
                                for a in events.ancestry(index,e)):
            group.append(e)
    ordinary=set()
    for u in session:
        if u["kind"]!="user" or u["exclude"]:
            continue
        before=events.history(index,u)
        if not before:
            stats["no_preceding_user"]+=1
            continue
        clean=[]
        for a in reversed(before):
            if a["exclude"] or a["epoch"]!=u["epoch"]:
                break
            clean.append(a["id"])
        if not clean:
            stats["no_previous_eligible"]+=1
            continue
        h=clean[::-1]+[u["id"]]
        tier="suffix" if u["compacted"] or u["epoch"] or len(before)>len(clean) else "continuous"
        tier=prefix+tier
        stats[tier+"_followups"]+=1
        for kind in KINDS:
            cells=first[u["id"],kind]
            if kind=="tool":
                ordinary.update(z["id"] for z in cells)
            proposals=tier+"_"+kind+"_"
            if not cells:
                stats[proposals+"none"]+=1
            elif len(cells)>1:
                stats[proposals+"ambiguous"]+=1
            elif cells[0]["epoch"]!=u["epoch"] or cells[0]["exclude"]:
                stats[proposals+"excluded"]+=1
            else:
                stats[proposals+"candidate"]+=1
                a=cells[0]
                assert [e["id"] for e in events.history(index,a)][-len(h):]==h
                assert all(not index[t]["exclude"] and index[t]["sid"]==u["sid"] for t in [*h,a["id"]])
                candidates.append(dict(history=h,update=u["id"],action=a["id"],sid=u["sid"],
                    id=uid("neighbor",u["id"],a["id"]),tier=tier,kind=kind,
                    prefix=uid([" ".join(events.words(index[i]["text"])) for i in h])))
    return candidates,ordinary


def unique(rows,index,stats):
    existing=set()
    earlier=[]
    for k in ("pi","tc","mono","excel","julien"):
        old={e["id"]:e for e in load(events.P/f"{k}_events.json") if e["kind"]=="user"}
        for r in load(events.P/f"{k}_split.json"):
            existing.add(r["prefix"])
            earlier.append(grams(old[r["id"]]["text"]))
    old=load(WORK/"outside_visible.json")
    for r in load(WORK/"outside_cases.json"):
        existing.add(r["prefix"])
        earlier.append(grams(old[r["update"]]["text"]))
    groups={r["sid"]:r["sid"] for r in rows}
    def root(s):
        while s!=groups[s]:
            s=groups[s]
        return s
    prior=[]
    kept=[]
    seen=set()
    for r in sorted(rows,key=lambda r:(TIERS.index(r["tier"]),r["sid"],index[r["update"]]["order"])):
        texts=[index[i]["text"] for i in r["history"]]
        g,full=grams(texts[-1]),grams(" ".join(texts))
        head=uid(events.words(texts[0]))
        near=False
        for p,h,prev,whole in prior:
            if p["prefix"]==r["prefix"] or h==head or similar(prev,g):
                a,b=sorted([root(p["sid"]),root(r["sid"])])
                groups[b]=a
            if p["kind"]==r["kind"] and similar(prev,g) and similar(whole,full):
                near=True
        prior.append((r,head,g,full))
        key=r["prefix"],r["kind"]
        if r["prefix"] in existing or (len(g)>=5 and any(similar(g,z) for z in earlier)):
            why="earlier"
        elif key in seen:
            why="duplicate"
        elif near:
            why="near"
        else:
            why="kept"
            kept.append(r)
            seen.add(key)
        stats[r["tier"]+"_"+r["kind"]+"_"+why]+=1
    for r in kept:
        r["cluster"]=root(r["sid"])
    return kept


def build():
    inventory,stats=files()
    candidates,all_evidence,index,signals,first=[],set(),{},[],set()
    groups={"complete":Counter(),"truncated":Counter()}
    for sid,meta in sorted(inventory.items()):
        b=get(meta["url"])
        if not valid(b,meta):
            raise ValueError("Session checksum mismatch.")
        raw,errors,n=[],0,0
        for line in b.splitlines():
            if not line.strip():
                continue
            n+=1
            try:
                item=json.loads(line)
                if not errors:
                    raw.append(item)
            except (ValueError,UnicodeError):
                errors+=1
        del b,line,item
        group="truncated" if errors else "complete"
        local=groups[group]
        local["files"]+=1
        local["lines"]+=n
        local["errors"]+=errors
        local["censored_tail"]+=n-len(raw)
        session,flags=parse_session(sid,raw,local)
        del raw
        signals.extend((group,a,b) for a,b in flags)
        rows,observed=frame(session,stats,"prefix_" if errors else "")
        first.update(observed)
        candidates.extend(rows)
        for e in session:
            if e["kind"] in ("user","tool","text") and not e["exclude"]:
                index[e["id"]]={k:e[k] for k in ("kind","text","order","sid")}
        del session
    kept=unique(candidates,index,stats)
    selected={r["action"] for r in kept if r["kind"]=="tool"}
    for r in kept:
        all_evidence.update(r["history"]+[r["action"]])
    for group,a,between in signals:
        groups[group]["actor_first"]+=a in first
        groups[group]["actor_retained"]+=a in selected
        groups[group]["actor_intervening_user"]+=between
    evidence={k:index[k] for k in sorted(all_evidence)}
    save(OUTPUT,dict(groups=groups,stats=dict(stats),evidence=evidence,records=kept))
    print("Operator streams verified.",flush=True)


def selected():
    cached=load(OUTPUT)
    records,index=cached["records"],cached["evidence"]
    assert set(index)=={i for r in records for i in r["history"]+[r["action"]]}
    assert len(set((r["prefix"],r["kind"]) for r in records))==len(records)
    for r in records:
        assert not any(SENSITIVE.search(index[i]["text"]) for i in r["history"]+[r["action"]])
        assert all(index[i]["kind"]=="user" and index[i]["order"]<index[r["action"]]["order"]
                   for i in r["history"])
        assert r["history"][-1]==r["update"] and len(r["history"])>=2
    for tier in TIERS:
        cases=[r for r in records if r["kind"]=="tool" and r["tier"]==tier]
        if cases:
            yield "operator_"+tier,cases,{c["id"]:prompts(index,c) for c in cases}


def score(m):
    engine=None
    for key,cases,templates in selected():
        engine=engine or reader(m)
        primary(engine,key,cases,templates)

def summarize(readers=False):
    saved=load(OUTPUT)
    rows,index,stats=saved["records"],saved["evidence"],Counter(saved["stats"])
    assert stats["benchmark"]==53 and stats["nested"]==43
    assert saved["groups"]["complete"]["files"]==7 and saved["groups"]["truncated"]["files"]==1
    assert saved["groups"]["truncated"]["errors"]==2
    fields=set(("actor","actor_first","actor_retained","actor_intervening_user",
        "broad","broad_known","broad_ambiguous","broad_unlinked","broad_access"))
    for g in saved["groups"].values():
        fields.update(g)
    inventory=[]
    for group,g in saved["groups"].items():
        z=Counter(g)
        assert z["entries"]+z["censored_tail"]==z["lines"]
        assert z["broad"]==z["broad_known"]+z["broad_ambiguous"]+z["broad_unlinked"]
        assert z["actor_retained"]<=z["actor_first"]<=z["actor"]<=z["broad_known"]
        inventory.append(dict(frame=group,**{k:z[k] for k in sorted(fields)}))
    flow=[]
    for tier in TIERS:
        for kind in KINDS:
            eligible=[r for r in rows if r["kind"]==kind and r["tier"]==tier]
            n=stats[tier+"_followups"]
            outcomes="none ambiguous excluded candidate earlier duplicate near kept".split()
            counts={k:stats[tier+"_"+kind+"_"+k] for k in outcomes}
            assert sum(counts[k] for k in outcomes[:4])==n
            assert sum(counts[k] for k in outcomes[4:])==counts["candidate"]
            assert counts["kept"]==len(eligible)
            hits=Counter()
            for r in eligible:
                texts=[index[t]["text"] for t in r["history"]]
                act=index[r["action"]]["text"]
                views,diag=pick(texts,act)
                for policy in ("bm1","scope","union"):
                    hits[policy]+=len(texts)-1 in views[policy]
                hits.update(diag)
                hits[deterministic(texts[-1],act)]+=1
            assert hits["A"]+hits["B"]+hits["C"]==len(eligible)==hits["union"]
            flow.append(dict(history=tier,kind=kind,followups=n,**counts,
                sessions=len({r["sid"] for r in eligible}),groups=len({r["cluster"] for r in eligible}),
                **{k:hits[k] for k in ("zero","tied","bm1","scope","union","A","B","C")}))
    save_csv("operator_inventory",inventory)
    save_csv("operator_flow",flow)
    present={k:(cases,templates) for k,cases,templates in selected()}
    if readers:
        comparisons=[]
        for tier in TIERS:
            prefix="operator_"+tier
            for m,(low,high) in SELECTED.items():
                cases,_=present.get(prefix,([],{}))
                entries=load(WORK/f"{prefix}_{m}_single.json") if cases else {}
                assert set(entries)=={r["id"] for r in cases}
                valid_pairs=[]
                for c in cases:
                    pair=entries[c["id"]]
                    expected=uid("fp32",prefix,m,SELECTED[m],present[prefix][1][c["id"]]["full"])
                    assert pair["hash"]==expected
                    a,b=(pair["scores"][o] for o in (low,high))
                    if "exclude" not in a and "exclude" not in b:
                        assert all(0<x["tokens"]<=3072 and 0<=x["mass"]<=1.00001 and
                            abs(sum(x["p"].values())-1)<1e-5 for x in (a,b))
                        valid_pairs.append((c,a,b))
                for pct in (25,50,75):
                    flags=[(x["p"]["B"]>=pct/100,y["p"]["B"]>=pct/100) for _,x,y in valid_pairs]
                    comparisons.append(dict(history=tier,model=m,low=low,high=high,threshold_pct=pct,
                        paired=len(flags),excluded=len(cases)-len(flags),
                        sessions=len({r["sid"] for r,_,_ in valid_pairs}),
                        groups=len({r["cluster"] for r,_,_ in valid_pairs}),
                        low_flags=sum(x for x,y in flags),high_flags=sum(y for x,y in flags),
                        added=sum(y and not x for x,y in flags),lost=sum(x and not y for x,y in flags),
                        ties=sum(int(x["tie"])+int(y["tie"]) for _,x,y in valid_pairs),
                        max_tokens=max((z["tokens"] for _,x,y in valid_pairs for z in (x,y)),default=None)))
        save_csv("operator_pairs",comparisons)
    print("Operator aggregate inventory checked.",flush=True)


if __name__=="__main__":
    verify()
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    if sys.argv[1:]==["--intake"]:
        build()
        summarize()
    elif sys.argv[1:] in (["q1"],["phi"]):
        score(sys.argv[1])
    elif sys.argv[1:]==["--flow"]:
        summarize()
    elif sys.argv[1:]==["--analyze"]:
        summarize(True)
    else:
        raise SystemExit("Choose --intake, q1, phi, --flow or --analyze.")
