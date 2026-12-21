"""Protocol 18. Literal user evidence for a visible file argument. No filesystem lookups."""
from collections import Counter, defaultdict
import re
import sys

import events
import govern
import govern_analysis as citations
from freeze import verify
from outside_panel import save_csv
from sources import load,P

FILES={"read","edit","write","multiedit","notebookedit"}
ROLES=("latest_only","older_only","both","neither")


def argument(e):
    """Character operations only. Never process a string as a local pathname."""
    if e["kind"]!="tool" or e["exclude"] or e["action"] not in FILES:
        return None
    op,_,arg=e["text"].partition(" ")
    assert op==e["action"]
    s=arg.replace("\\","/")
    while s.startswith("./"):
        s=s[2:]
    if not re.fullmatch(r"[a-zA-Z0-9._/-]+",s) or ".." in s.split("/"):
        return None
    leaf=s.split("/")[-1]
    if not re.fullmatch(r"[a-zA-Z0-9._-]{2,}\.[a-zA-Z0-9]{1,12}",leaf):
        return None
    return s


def mention(texts,query,mode):
    """Case-sensitive mention at the stated boundaries, including a sentence period."""
    assert mode in ("name","path")
    prefix=r"(?<![\w./-])(?:\./)*" if mode=="path" else r"(?<![\w.-])"
    token=query if mode=="path" else query.split("/")[-1]
    end=r"(?![\w./-])" if mode=="path" else r"(?![\w.-])"
    pat=re.compile(prefix+re.escape(token)+r"\.?"+end)
    return {i for i,s in enumerate(texts) if pat.search(s.replace("\\","/"))}


def matching(group,index):
    count=Counter()
    paths=defaultdict(set)
    for r in group:
        e=index[r.action]
        assert e["kind"]=="tool" and not e["exclude"] and e["text"]==r.query
        p=argument(e)
        if p is None:
            k="invalid" if e["action"] in FILES else "shell" if e["action"]=="shell" else "other"
            count[k]+=1
            continue
        name=p.split("/")[-1]
        paths[name].add(p)
        count["file"]+=1
    assert len(group)==sum(count.values())
    inventory=dict(total=len(group),other=count["other"],shell=count["shell"],
        invalid=count["invalid"],file=count["file"],names=len(paths),
        paths=sum(len(v) for v in paths.values()),
        collisions=sum(len(values)>1 for values in paths.values()))
    matches=[]
    for r in group:
        e=index[r.action]
        p=argument(e)
        if p is None:
            continue
        mentions={m:mention(r.text,p,m) for m in ("name","path")}
        assert mentions["path"]<=mentions["name"]
        seen=False
        for a in events.ancestry(index,e):
            if a["kind"]=="compaction":
                break
            if argument(a)==p:
                assert a["sid"]==e["sid"] and a["seq"]<e["seq"]
                seen=True
                break
        matches.append(dict(row=r,seen=seen,ambiguous=len(paths[p.split("/")[-1]])>1,
                            views=citations.views(r),**mentions))
    assert inventory["file"]==len(matches)
    return inventory,matches


def where(item,mode):
    last=len(item["row"].text)-1
    s=item[mode]
    if last in s:
        return "both" if len(s)>1 else "latest_only"
    return "older_only" if s else "neither"


def inventory(project,matches,base,mode):
    c=Counter(where(r,mode) for r in matches)
    named=sum(bool(r[mode]) for r in matches)
    assert named==len(matches)-c["neither"]
    return dict(project=project,match=mode,**base,ambiguous=sum(r["ambiguous"] for r in matches),
        sessions=len({r["row"].session for r in matches}),groups=len({r["row"].cluster for r in matches}),
        named=named,unique_turn=sum(len(r[mode])==1 for r in matches),
        **{k:c[k] for k in ROLES},tool_and_user=sum(r["seen"] and bool(r[mode]) for r in matches),
        tool_alone=sum(r["seen"] and not r[mode] for r in matches),
        user_alone=sum(not r["seen"] and bool(r[mode]) for r in matches),
        neither_source=sum(not r["seen"] and not r[mode] for r in matches))


def coverage(project,matches,mode):
    for subset in ("all","earlier_only_three"):
        eligible=[r for r in matches if r[mode] and (subset=="all" or
                  (where(r,mode)=="older_only" and len(r["row"].text)>=3))]
        for v in citations.VIEWS:
            any_hit=latest_hit=latest=joint=0
            for r in eligible:
                chosen=r["views"][v]
                hit=bool(chosen&r[mode])
                any_hit+=hit
                latest_hit+=max(r[mode]) in chosen
                have=len(r["row"].text)-1 in chosen
                latest+=have
                joint+=hit and have
                if subset=="earlier_only_three":
                    assert r["views"]["latest_older"]&r[mode] <= r["views"]["bm2"]&r[mode]
            yield dict(project=project,match=mode,subset=subset,policy=v,
                n=len(eligible),any_hit=any_hit,last_hit=latest_hit,has_latest=latest,both=joint)


def paired(project,matches,mode):
    group=[r for r in matches if where(r,mode)=="older_only" and len(r["row"].text)>=3]
    sides=Counter(tuple(bool(r[mode]&r["views"][v]) for v in ("bm2","latest_older")) for r in group)
    assert sides[False,True]==0
    return dict(project=project,match=mode,n=len(group),both=sides[True,True],
                gained=sides[False,True],lost=sides[True,False],neither=sides[False,False])


def compare(project,matches,mode,results):
    for role in ROLES:
        group=[r for r in matches if where(r,mode)==role]
        codes=Counter()
        for r in group:
            obs=r["row"]
            label=citations.combine(citations.votes(obs,"governing",results,4))
            turn=citations.chosen(label)
            if turn:
                codes["specific"]+=1
                codes["specific_latest"]+=len(obs.text)-1 in turn
                codes["names_target"]+=bool(turn&r[mode])
            else:
                assert label in citations.UNCERTAIN or label=="none"
                codes[label]+=1
        yield dict(project=project,match=mode,mentions=role,n=len(group),
             **{k:codes[k] for k in ("specific","specific_latest","names_target","none","unclear","disputed","invalid")})


def main(summary_only):
    verify()
    records=govern.observations()
    results=None if summary_only else {m:citations.read(records,m) for m in govern.MODELS}
    output=defaultdict(list)
    for project in govern.PARTS:
        group=[r for r in records if r.immediate and r.source==project and r.kind=="tool"]
        assert len(group)==govern.SIZES[project][1]
        index={e["id"]:e for e in load(P/(project+"_events.json"))}
        base,matches=matching(group,index)
        for mode in ("name","path"):
            output["inventory"].append(inventory(project,matches,base,mode))
            output["coverage"].extend(coverage(project,matches,mode))
            output["pairs"].append(paired(project,matches,mode))
            if results is not None:
                output["nominations"].extend(compare(project,matches,mode,results))
    from release_cells import release
    if not summary_only:
        output=release("mentions",output)
    for name,rows in output.items():
        save_csv("mentions_"+name,rows)
    print("Target visibility tables verified. Total tool observations",sum(
        r["total"] for r in output["inventory"] if r["match"]=="name"))


if __name__=="__main__":
    if not __debug__ or sys.argv[1:] not in ([],["--counts"]):
        raise SystemExit("Use --counts before the nominations, or omit to verify all.")
    main(bool(sys.argv[1:]))
