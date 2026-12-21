"""Protocol 36. Build the blind selector-disagreement packet, without model nominations."""
from collections import Counter
from pathlib import Path
import base64
import json
import re

from audit_scores import UPDATES,require,validate
from fidelity import LEX,REC,COUNTS,base
from freeze import verify
import govern
from outside_panel import save_csv
from review_sets import packet
from sources import P,load,save,uid
from supplement import structural
from transfer import WORK
from transfer_audit import REVIEW_VERSION

MANIFEST=WORK/"evidence_audit.json"


def limits(s,u,n):
    """S is a signed count, U is the number unresolved and N is the frame."""
    assert 0<=abs(s)+u<=n
    low,high=s-u,s+u
    possible=[j for j in range(u+1) if abs(s)+j>u-j]
    best=0 if abs(s)>u else (u-abs(s))//2+1 if u>0 else None
    assert best==(min(possible) if possible else None)
    return dict(low=low,high=high,low_fraction=round(low/n,7),high_fraction=round(high/n,7),
                direction="recency" if low>0 else "lexical" if high<0 else "open" if u else "tie",
                best_additional=best)


def old_views():
    evidence=set()
    for stem in ("review","transfer_review"):
        html=(P/(stem+".html")).read_text(encoding="utf-8-sig")
        b64=re.search(r'const data="([A-Za-z0-9+/=]+)"',html)[1]
        for v in json.loads(base64.b64decode(b64)):
            evidence.add(uid(tuple(x["id"] for x in v["history"]),v["action"]))
    return evidence


def build():
    verify()
    frames=govern.observations()
    old=old_views()
    existing=load(WORK/"audit_tool.json")["records"]
    other=load(WORK/"review_lists.json")["packets"]["priority"]["records"]
    proxy={v["item"] for v in other.values()}
    rows,meta,events,report=[],{},{},[]
    for project,(n,s,g,w) in COUNTS.items():
        idx,previous=structural(project,govern.PARTS[project])
        assert not idx.keys() & events.keys()
        events.update(idx)
        records={r["action"]:r for r in previous if r["kind"]=="tool" and len(r["history"])>=3}
        source=[z for z in frames if z.immediate and z.kind=="tool" and z.source==project and len(z.text)>=3]
        assert len(source)==n
        cases=[]
        for z in source:
            r=records[z.action]
            assert r["history"][-1]==z.user and r["tier"]=="clean"
            assert z.text==[idx[x]["text"] for x in r["history"]] and z.query==idx[r["action"]]["text"]
            views=base(z)
            lexical,recency=[set(i+1 for i in views[v]) for v in (LEX,REC)]
            latest=len(r["history"])
            assert len(lexical)==len(recency)==2 and latest in recency
            if lexical==recency:
                continue
            assert len(lexical&recency)==1 and recency-lexical=={latest} and max(lexical)<latest
            key=uid(REVIEW_VERSION,project,"tool",r["update"])
            if key in existing:
                ref=existing[key]
                assert ref["history"]==r["history"] and ref["action"]==r["action"] and ref["state"]=="shown"
            assert r["id"] not in meta
            meta[r["id"]]=dict(history=r["history"],action=r["action"],source=project,
                lexical=sorted(lexical),recency=sorted(recency),cluster=z.cluster,session=z.session,
                transfer=key in existing,priority=r["id"] in proxy,
                viewer=uid(tuple(r["history"]),z.query) in old)
            cases.append(meta[r["id"]])
            rows.append(r["id"])
        assert len(cases)==w
        report.append(dict(project=project,frame=n,same=n-w,different=w,
            sessions=len({r["session"] for r in cases}),components=len({r["cluster"] for r in cases}),
            **{k:sum(r[k] for r in cases) for k in ("viewer","transfer","priority")},
            any_previous=sum(r["transfer"] or r["priority"] or r["viewer"] for r in cases),
            **limits(0,w,n)))
        for u in range(w+1):
            for score in range(u-w,w-u+1):
                b=limits(score,u,n)
                assert b["low"]>=-w and b["high"]<=w and b["low"]<=score<=b["high"]
    assert len(meta)==len(set(rows))==56
    header=packet("evidence",rows,meta,events)
    assert len(header["records"])==len(rows)
    assert {v["item"] for v in header["records"].values()}==set(rows)
    save(MANIFEST,dict(packets={"evidence":header},meta=meta))
    save_csv("evidence_audit",report)
    print("Blind evidence packet built. Reviewed no responses or proxy decisions.")


def contribution(cases,row,limited):
    if any(a is None for a in cases):
        return None,"unreviewed"
    if any(a["step"]=="private" for a in cases):
        return None,"privacy"
    if any(a["step"]!="done" for a in cases):
        return None,"unfinished"
    for key in ("change","related","verdict","active"):
        values={tuple(sorted(a[key])) if key=="active" else a[key] for a in cases}
        if len(values)>1:
            return None,key+"_disagreement"
    a=cases[0]
    if a["change"] in ("unclear","exclude"):
        return None,"change_unresolved"
    if limited and (a["change"]=="none" or a["related"]=="no"):
        return 0,"outside_change"
    if a["related"]=="unclear":
        return None,"relation_unresolved"
    if a["verdict"] not in ("A","B"):
        return None,"verdict_unresolved"
    assert not limited or (a["change"] in UPDATES and a["related"]=="yes")
    marked=set(a["active"])
    require(marked)
    x=marked<=set(row["lexical"])
    y=marked<=set(row["recency"])
    kind="both" if x and y else "lexical" if x else "recency" if y else "neither"
    return int(y)-int(x),kind


def summarize(manifest,reviews):
    records=manifest["packets"]["evidence"]["records"]
    rows=[]
    for p,(n,s,g,w) in COUNTS.items():
        for mode in ("broad","change_related"):
            reasons=Counter()
            total=missing=0
            for key,ref in records.items():
                row=manifest["meta"][ref["item"]]
                if row["source"]!=p:
                    continue
                value,reason=contribution([v.get(key) for v in reviews],row,mode=="change_related")
                reasons[reason]+=1
                if value is None:
                    missing+=1
                else:
                    total+=value
            assert sum(reasons.values())==w
            assert total==reasons["recency"]-reasons["lexical"]
            rows.append(dict(project=p,endpoint=mode,n=n,different=w,S=total,U=missing,reasons=dict(reasons),
                             **limits(total,missing,n)))
    return rows


def evaluate(names):
    require(len(names) in (1,2))
    verify()
    private=load(MANIFEST)
    records=private["packets"]["evidence"]
    answers,files=[],[]
    for name in names:
        require(name==Path(name).name and name.endswith(".json"))
        path=(P/name).resolve(strict=True)
        require(path.is_file() and path.parent==P.resolve() and 0<path.stat().st_size<2000000)
        require(not any(path.samefile(t) for t in files))
        files.append(path)
        answers.append(validate(load(path),"tool",records))
    out=dict(independence="unverified",reviewers=len(answers),single=[summarize(private,[v]) for v in answers])
    if len(answers)==2:
        out.update(concordant=summarize(private,answers),identical=answers[0]==answers[1])
    report=WORK/"evidence_bounds_private.json"
    require(report.resolve().parent==WORK.resolve() and not any(
        f.exists() and f.samefile(z) for f in (report,report.with_suffix(".tmp")) for z in files))
    save(report,out)
    print("Private evidence summary saved. No review data sent or printed.")


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--build"]:
        build()
    elif sys.argv[1:2]==["--reviews"]:
        evaluate(sys.argv[2:])
    else:
        raise SystemExit("Use --build, or --reviews followed by one or two real export basenames in private/.")
