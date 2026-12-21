"""Protocol 13. Read fixed categorical projections from a public replication package.

No original trace, quote viewer, session mapping table or author code is used.
Unknown descriptors are skipped as bytes. Only counters reach disk.
"""
from collections import Counter,defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from sources import P,get,load,save,valid

REPO="ND-SaNDwichLAB/coding-agent-misalignment"
REV="c887cc920129b2db0bdf218c8550e98f74f42f7c"
PINS={
    "LICENSE":(1059,"aa1cfe9f7eb3db3cd7395f3b2452ac1eb00d2b86"),
    "ReadMe.md":(6418,"530e3ec4d12a6e9873901635e7a6e9fefd8c217c"),
    "data/core/annotated_misalignments_spec.md":(4846,"094efbeeb6b53f8c057d9e3b01c30d7943019976"),
    "data/core/validated_misalignments_spec.md":(3216,"f6a41a098f25673c9961cf073e7e713ae190d19e"),
    "data/core/annotated_misalignments.json":(13625618,"78c4eee5220a09e024de0842421e1f4b02f71e6a"),
    "data/core/validated_misalignments.json":(16387277,"cf11774099860ae1c36fb2eebc5dab58aead3da0"),
}
NOTICES="4057628c9968d5e79b6299eed2cb4a7ac5194d017305d4d75aeaff5c5b3b5293"
AGG=P/"observability_counts.json"
SOURCES=("specstory","swe")
GOALS=("instruction","intention","both")
COMMON="session_sha misalignment_id source alignment_goal".split()
FIELDS={
    "validated":set(COMMON+["label","invalid_category"]),
    "annotated":set(COMMON+"S3 S4 C2 C3 C4 damage_severity resolution_status resolver".split())
}
REASONS={
    "unrequested_action_without_pushback":"unrequested",
    "intention_claim_without_pushback":"intention",
    "collaboration_style_without_pushback":"style",
    "invisible_project_context":"context",
    "invisible_agent_action":"action",
    "session_terminated_before_completion":"end",
    "evidence_contradicts_description":"contradicted",
    "truncation":"truncated"
}
SYMP=("all","scope_union","neither","only_s3","only_s4","both")
FIELD=re.compile(rb'\s*"([a-zA-Z0-9_]+)"\s*:\s*')
SCALAR=re.compile(rb'"(?:[^"\\]|\\.)*+"|null|true|false|-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?')
SEP=re.compile(rb'\s*([,{}\[\]])\s*')


def require(x,notice):
    if not x:
        raise ValueError(notice)


def fetch(name):
    size,digest=PINS[name]
    blob=get(f"https://raw.githubusercontent.com/{REPO}/{REV}/{name}")
    require(valid(blob,dict(size=size,digest=digest)),"Review package size or file identity.")
    return blob


def check():
    def public(leaf):
        return json.loads(get("https://api.github.com/repos/"+REPO+leaf,{"User-Agent":"real-turns-study"}))
    info=public("")
    require(not info["private"] and info["license"]["spdx_id"]=="MIT" and info["default_branch"]=="main",
        "Review license or repository status.")
    require(public("/commits/main")["sha"]==REV,"Check for newer notices and removal requests.")
    issues=public("/issues?state=all&per_page=100")
    state=[[i["number"],i["state"],i["title"],i["body"],i["comments"]] for i in issues]
    require(sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()==NOTICES,"Check updated notices.")
    for name in PINS:
        if name.endswith(".json"):
            continue
        doc=fetch(name)
        if name=="LICENSE":
            require(b"Copyright 2026 Ningzhi Tang" in doc and b"Permission is hereby granted" in doc,
                "Review copyright and license.")
    print("Package, terms, schemas and notice inventory verified.",flush=True)


def project(blob,fields):
    """Scan the pinned flat-object JSON. Decode only known metadata and codes."""
    at=0
    def separator(allowed):
        nonlocal at
        match=SEP.match(blob,at)
        require(match and match[1] in allowed,"Unexpected JSON layout.")
        at=match.end()
        return match[1]
    separator(b"[")
    while True:
        separator(b"{")
        row={}
        while True:
            m=FIELD.match(blob,at)
            require(m,"Unexpected field syntax.")
            column=m[1].decode("ascii")
            at=m.end()
            val=SCALAR.match(blob,at)
            require(val,"Expected a flat scalar field.")
            if column in fields:
                require(column not in row,"Duplicate projected field.")
                raw=val[0]
                if column in {"session_sha","misalignment_id"}:
                    row[column]=None if raw in (b'""',b'null') else sha256(raw).digest()
                elif column=="invalid_category":
                    row[column]=next((v for k,v in REASONS.items() if raw==json.dumps(k).encode()),"other")
                else:
                    require(len(raw)<64,"Unexpected categorical length.")
                    row[column]=json.loads(raw)
            at=val.end()
            if separator(b",}")==b"}":
                break
        require(row.keys()==fields,"Missing projected field.")
        require(row["source"] in SOURCES and row["alignment_goal"] in GOALS,"Review categorical vocabulary.")
        yield row
        if separator(b",]")==b"]":
            break
    require(at==len(blob),"Trailing content in input.")


def read(which):
    fields=FIELDS[which]
    name="data/core/"+which+"_misalignments.json"
    yield from project(fetch(name),fields)


def groups(r):
    s3,s4=r["S3"],r["S4"]
    require(type(s3)==type(s4)==bool,"Review Boolean symptom tags.")
    yield "all"
    if s3 or s4:
        yield "scope_union"
        yield "both" if s3 and s4 else "only_s3" if s3 else "only_s4"
    else:
        yield "neither"


def update(c,r):
    rs=r["resolution_status"]
    rv=r["resolver"]
    resolved=rs=="RS1" and rv in ("RV1","RV2","RV3")
    unknown=rs=="RS2" and rv is None
    c["episodes"]+=1
    c["known"]+=resolved
    c["unknown"]+=unknown
    c["unexpected"]+=not (resolved or unknown)
    for key in ("RV1","RV2","RV3"):
        c[key]+=resolved and rv==key
    c["outcome_unknown"]+=r["damage_severity"]=="DS4"
    c["both_unknown"]+=unknown and r["damage_severity"]=="DS4"
    issue=r["C2"] is not None or r["C3"] is not None
    direct="direct" in (r["C2"],r["C3"])
    explicit=r["alignment_goal"] in ("instruction","both")
    c["instruction_component"]+=explicit
    c["scope_or_premature"]+=issue
    c["direct_scope_or_premature"]+=direct
    c["context_loss"]+=r["C4"] is not None
    c["direct_context_loss"]+=r["C4"]=="direct"
    c["direct_instruction_known"]+=explicit and direct and resolved


def aggregate():
    check()
    reasons=defaultdict(Counter)
    resolution=defaultdict(Counter)
    keys=defaultdict(Counter)
    session_counts=defaultdict(set)
    missing=Counter()
    for which in ("validated","annotated"):
        n=0
        for r in read(which):
            source=r["source"]
            sess,event=r["session_sha"],r["misalignment_id"]
            if which=="validated":
                label=r["label"]
                require(label in ("VALID","INVALID"),"Review validation labels.")
                for goal in ("all",r["alignment_goal"]):
                    c=reasons[source,goal]
                    c["extracted"]+=1
                    c["valid" if label=="VALID" else r["invalid_category"]]+=1
                if label!="VALID":
                    n+=1
                    continue
            else:
                for group in groups(r):
                    update(resolution[source,group],r)
                    if sess:
                        session_counts[source,group].add(sess)
            if sess and event:
                keys[source,which][sess,event]+=1
            else:
                missing[source,which]+=1
            n+=1
        print("Source projection",which,n,flush=True)
    tables=defaultdict(list)
    for source in SOURCES:
        v,a=[keys[source,k] for k in ("validated","annotated")]
        shared=v.keys() & a.keys()
        unambiguous=sum(v[i]==a[i]==1 for i in shared)
        m1,m2=[missing[source,k] for k in ("validated","annotated")]
        tables["join"].append(dict(source=source,valid=sum(v.values())+m1,annotated=sum(a.values())+m2,
            missing_valid=m1,missing_annotated=m2,duplicate_valid=sum(v.values())-len(v),
            duplicate_annotated=sum(a.values())-len(a),only_valid_keys=len(v.keys()-a.keys()),
            only_annotated_keys=len(a.keys()-v.keys()),ambiguous_keys=len(shared)-unambiguous,
            unique_matches=unambiguous))
        for goal in ("all",*GOALS):
            c=reasons[source,goal]
            rejected=c["extracted"]-c["valid"]
            require(rejected==sum(c[k] for k in [*REASONS.values(),"other"]),"Validation totals differ.")
            tables["validation"].append(dict(source=source,goal=goal,extracted=c["extracted"],
                valid=c["valid"],rejected=rejected,absent_pushback=c["unrequested"]+c["intention"]+c["style"],
                invisible=c["context"]+c["action"],**{k:c[k] for k in [*REASONS.values(),"other"]}))
        for group in SYMP:
            c=resolution[source,group]
            require(c["episodes"]>0 and c["known"]==sum(c[k] for k in ("RV1","RV2","RV3")),
                    "Check the resolution denominator.")
            tags=dict(source=source,group=group)
            tables["resolution"].append(dict(**tags,sessions=len(session_counts[source,group]),**c))
            for event,n in (("after_pushback",c["RV2"]),("either",c["RV2"]+c["RV3"])):
                def ratio(x,y):
                    return round(x/y,7) if y else None
                total=c["episodes"]
                tables["bounds"].append(dict(**tags,event=event,n=total,visible=c["known"],observed=n,
                    missing=total-c["known"],conditional=ratio(n,c["known"]),lower=ratio(n,total),
                    upper=ratio(n+total-c["known"],total)))
    return dict(tables)


def write(tables):
    for k,rows in tables.items():
        require(k in ("bounds","validation","resolution","join"),"Table name error.")
        path=Path("results")/("observability_"+k+".csv")
        with path.open("w",encoding="utf8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print("Only aggregate tables retained",{k:len(rows) for k,rows in tables.items()})


if __name__=="__main__":
    if sys.argv[1:]==["--compute"]:
        counts=aggregate()
        save(AGG,counts)
    elif not sys.argv[1:]:
        counts=load(AGG)
    else:
        raise SystemExit("Supply --compute after verifying terms. No flag reuses aggregate counts.")
    write(counts)
