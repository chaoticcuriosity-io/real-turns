"""Protocol 17. Finite review-list contrasts and private blinded packets.

The only public output is aggregate membership and missing-outcome bounds.
No human file is opened by this builder.
"""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path

import numpy as np

from balance import selected
from complete_menu import PANELS
from events import sensitive
from freeze import verify
from menu_analysis import materialize
from outside_panel import save_csv
from sources import load, save, P, uid
from supplement import structural
from transfer import WORK
from transfer_audit import REVIEW_VERSION

READERS = ("q1","phi")
PROJECTS = ("mono","excel")
PANELS_USED = {"noncyclic":slice(96,None),"canonical":slice(0,1),
               "cyclic":slice(0,96),"all":slice(None)}
TARGET = "noncyclic"
PACKETS = ("priority","addendum")


def limits(signs,known):
    """Sharp bounds for a sum of signed binary outcomes over distinct cases."""
    assert set(known)<=set(signs) and all(type(v) is int and v in (0,1) for v in known.values())
    fixed=sum(signs[i]*v for i,v in known.items())
    unresolved=[z for i,z in signs.items() if i not in known and z]
    plus=sum(z for z in unresolved if z>0)
    minus=sum(-z for z in unresolved if z<0)
    return dict(fixed=fixed,unknown_positive_weight=plus,unknown_negative_weight=minus,
                lower=fixed-minus,upper=fixed+plus)


def contrast(full,top):
    return {i:1 if i in top else -1 for i in full^top}


def combine(*signed):
    return {i:sum(s.get(i,0) for s in signed) for i in set().union(*signed)}


def rank(ids,z,slots):
    """Return actual list, forced members and possible members under arbitrary ties."""
    assert len(z)==len(ids)==len(set(ids)) and list(ids)==sorted(ids) and 0<slots<=len(ids)
    assert np.isfinite(z).all()
    ordered=sorted(range(len(z)), key=lambda j:(-z[j],ids[j]))
    reference,flags=selected(z[None,:],slots)
    chosen={ids[j] for j in ordered[:slots]}
    assert chosen=={i for i,t in zip(ids,reference[0]) if t}
    cutoff=z[ordered[slots-1]]
    possible={i for i,s in zip(ids,z) if s>=cutoff}
    forced={i for i,s in zip(ids,z) if s>cutoff} if len(possible)>slots else possible
    assert forced<=chosen<=possible and bool(flags[0])==(len(possible)>slots)
    return chosen,forced,possible


def lookup(project):
    _,split,n=PANELS[project]
    index,entries=structural(project,split)
    old=load(WORK/"audit_tool.json")["records"]
    records={}
    for r in entries:
        if r["tier"]!="clean" or r["kind"]!="tool":
            continue
        i=r["id"]
        key=uid(REVIEW_VERSION,project,"tool",r["update"])
        before=old.get(key)
        h=r["history"]
        assert len(h)>1 and h[-1]==r["update"] and i==uid("neighbor",h[-1],r["action"])
        assert all(index[t]["sid"]==r["sid"] and index[t]["kind"]=="user" and
                   index[t]["seq"]<index[r["action"]]["seq"] and not index[t]["exclude"] for t in h)
        assert index[r["action"]]["kind"]=="tool" and not index[r["action"]]["exclude"]
        if before:
            assert before["state"]=="shown" and before["source"]==project
            assert all(before[k]==r[k] for k in ("action","history","sid","update"))
        assert i not in records
        records[i]=dict(source=project,sid=r["sid"],cluster=r["cluster"],history=h,
            action=r["action"],state="shown",old=key if before else None,
            stratum=before["group"] if before else "additional")
    assert len(records)==n==len({r["action"] for r in records.values()})
    return index,records


def coverage(keys,records):
    strata=Counter(records[i]["stratum"] for i in keys)
    assert set(strata)<={"probability","supplement","additional"}
    return dict(to_compare=len(keys),probability=strata["probability"],supplement=strata["supplement"],
        additional=strata["additional"],sessions=len({records[i]["sid"] for i in keys}),
        components=len({records[i]["cluster"] for i in keys}))


def compare(project,model,family,ids,matrices,records):
    slots=math.ceil(.2*len(ids))
    (full,forced_f,possible_f),(top,forced_t,possible_t)=[
        rank(ids,matrices[v][PANELS_USED[family]].mean(axis=0),slots) for v in ("full","bm1")]
    signed=contrast(full,top)
    different=(possible_f-forced_t)|(possible_t-forced_f)
    always=(forced_f-possible_t)|(forced_t-possible_f)
    assert always<=set(signed)<=different
    assert sum(signed.values())==0 and len(signed)==2*(slots-len(full&top))
    row=dict(project=project,model=model,family=family,eligible=len(ids),slots=slots,
        both=len(full&top),neither=len(ids)-len(full|top),full_only=len(full-top),top_only=len(top-full),
        full_tie=int(possible_f!=forced_f),top_tie=int(possible_t!=forced_t),
        always_different=len(always),possibly_different=len(different),
        **coverage(signed,records),absolute_yields=len(full|top),**limits(signed,{}))
    return row,signed,full|top,different


def joint(project,family,by_model,records):
    (x,a,union_a,possible_a),(y,b,union_b,possible_b)=[by_model[m] for m in READERS]
    z=combine(a,b)
    both=set(a)&set(b)
    opposite=sum(a[i]!=b[i] for i in both)
    lo,hi=limits(z,{})["lower"],limits(z,{})["upper"]
    assert lo==x["lower"]+y["lower"]+opposite and hi==x["upper"]+y["upper"]-opposite
    return dict(project=project,family=family,**coverage(z,records),both_readers=len(both),
        opposite_readers=opposite,possible_under_ties=len(possible_a|possible_b),
        absolute_yields=len(union_a|union_b),**limits(z,{}))


def packet(tag,keys,records,index):
    import base64
    meta,obs={},[]
    for i in sorted(keys):
        r=records[i]
        k=uid("review-lists",tag,i)
        assert k not in meta
        meta[k]=dict(state="shown",history=r["history"],item=i)
        users=[index[t]["text"] for t in r["history"]]
        action=index[r["action"]]["text"]
        assert all(x and not sensitive.search(x) for x in [*users,action])
        obs.append(dict(id=k,history=users,state="shown",action=action))
    obs.sort(key=lambda r:uid("order-17",tag,r["id"]))
    manifest=uid(REVIEW_VERSION,tag,obs)
    envelope=dict(version=REVIEW_VERSION,manifest=manifest,kind="tool",records=obs)
    template=Path("audit.html").read_text(encoding="utf-8-sig")
    assert template.count("__PRIVATE_B64__")==1 and template.count("private-audit-")==1
    template=template.replace("private-audit-",f"private-{tag}-")
    out=P/f"{tag}_tool.html"
    if obs:
        body=base64.b64encode(json.dumps(envelope,ensure_ascii=False).encode("utf8")).decode("ascii")
        out.write_text(template.replace("__PRIVATE_B64__",body),encoding="utf8")
    elif out.exists():
        raise ValueError("Stale nonempty review packet detected.")
    return dict(manifest=manifest,records=meta)

def main():
    verify()
    with Path("results/menu_evidence.csv").open(newline="",encoding="utf-8-sig") as f:
        reference={(r["project"],r["reader"],r["family"]):r for r in csv.DictReader(f)}
    cases,events={},{}
    results,shared,targets=[],[],{}
    for project in PROJECTS:
        index,rec=lookup(project)
        assert not set(rec)&set(cases) and not set(index)&set(events)
        cases.update(rec)
        events.update(index)
        details=defaultdict(dict)
        for m in READERS:
            _,arrays,ids=materialize(project,m,with_ids=True)
            assert set(ids)<=set(rec)
            for family in PANELS_USED:
                t=compare(project,m,family,ids,arrays,rec)
                details[family][m]=t
                results.append(t[0])
                if family!="canonical":
                    ref=reference[project,m,family]
                    assert int(ref["avg_replacements"])==t[0]["full_only"]
                    assert int(ref["slots"])==t[0]["slots"] and int(ref["n"])==t[0]["eligible"]
        for family,items in details.items():
            shared.append(joint(project,family,items,rec))
        targets[project]={m:details[TARGET][m][1] for m in READERS}
    keys=set().union(*(z for model in targets.values() for z in model.values()))
    extra={i for i in keys if not cases[i]["old"]}
    manifests={k:packet(k,group,cases,events) for k,group in zip(PACKETS,(keys,extra))}
    mapping={cases[i]["old"]:i for i in keys-extra}
    assert len(mapping)+len(extra)==len(keys)
    assert sum(r["to_compare"] for r in shared if r["family"]==TARGET)==len(keys)
    assert sum(r["additional"] for r in shared if r["family"]==TARGET)==len(extra)
    save(WORK/"review_lists.json",dict(packets=manifests,old=mapping,targets=targets))
    save_csv("review_sets",results)
    save_csv("review_joint",shared)
    print("Blind priority items",len(keys),"additional to original packet",len(extra),
          "No reviews opened, inferred or entered.",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use a Python interpreter with checks enabled.")
    main()
