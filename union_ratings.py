"""Summarize only genuine local responses to the integrated 54B instruments.

No case text or answers are printed. No attempt is made to reconstruct
decisions from a tutorial, infer omitted answers or replace partial ratings.
"""
import json
import sys

import audit_scores as audit
from audit_scores import require
import evidence_audit
import review_bounds
from review_overlap import build,encode_page,filename,hypotheses,KINDS,validate_links
from sources import load,P
from transfer import WORK
from transition_ratings import file_path,checked_privacy


def verify_packets():
    _,packets=build()
    original,lists,evidence=hypotheses()
    for kind,(data,frame) in packets.items():
        require(load(filename(kind))==frame)
        page=P/("union_"+kind+".html")
        require(page.read_text(encoding="utf-8-sig")==encode_page(data))
        validate_links(frame,kind)
        require(len(data["records"])==(292 if kind=="tool" else 251))
        for name,links in frame["links"].items():
            source=original[name]["records"]
            route={item:key for key,item in links.items()}
            require(len(route)==len(links) and route.keys()==source.keys())
            for key,item in links.items():
                # Verify keys, step states and lengths with no test answers.
                require(source[item]["history"]==frame["records"][key]["history"])
                require(route[item]==key and frame["records"][key]["kind"]==kind)
            if name=="priority":
                require({x["item"] for x in source.values()}==
                        set().union(*(set(ids) for groups in lists["targets"].values() for ids in groups.values())))
            if name=="evidence":
                require({x["item"] for x in source.values()}==evidence["meta"].keys())
    return {k:m for k,(_,m) in packets.items()}


def route(entries,frame,kind,name,original):
    # Validate a one-to-one relabeling in memory. Only actual entries survive.
    links=frame["links"][name]
    mapped=[dict(answer,id=links[key]) for key,answer in entries.items() if key in links]
    if not mapped:
        return {}
    restored=audit.validate(dict(version=audit.REVIEW_VERSION,manifest=original["manifest"],
                                  kind=kind,reviews=mapped),kind,original)
    require(restored.keys()=={links[k] for k in entries.keys()&links.keys()})
    return restored


def privacy(frame,direct,excluded):
    groups={"whole":set(frame["records"])}
    groups.update({k:set(links) for k,links in frame["links"].items()})
    return {name:dict(n=len(members),direct_any_file=len(members&direct),
                      overlap_only_any_file=len(members&(excluded-direct)),
                      eligible_after_privacy=len(members-excluded)) for name,members in groups.items()}


def analyze(kind,frame,people):
    direct,excluded=checked_privacy(frame,people)
    clean=[{k:v for k,v in response.items() if k not in excluded} for response in people]
    originals,lists,evidence=hypotheses()
    routed={name:[route(rows,frame,kind,name,originals[name]) for rows in clean]
            for name in frame["links"] if name!="addendum"}
    answer=dict(manifest=frame["manifest"],kind=kind,review_files=len(people),
        prior_exposure="unknown",independence="unverified",
        privacy=privacy(frame,direct,excluded),
        note="Privacy exclusions across all files are missing in endpoint counts. Memberships overlap.")
    tag="transfer_"+kind
    base=originals[tag]["records"]
    answer["transfer"]=[audit.summarize(z,base)["strata"] for z in routed[tag]]
    # Keep nonresponse, incomplete assessments and privacy exclusions separate.
    for review in answer["transfer"]:
        for key,counts in review.items():
            members={k for k,i in frame["links"][tag].items()
                     if base[i]["source"]+"_"+base[i]["group"]==key}
            suppressed=len(members&excluded)
            counts["privacy_direct_any_file"]=len(members&direct)
            counts["privacy_overlap_only_any_file"]=suppressed-len(members&direct)
            counts["other_missing"]=counts.get("no_entry",0)-suppressed
            require(counts["other_missing"]>=0 and counts["sampled"]==len(members))
            require(sum(counts.get(k,0) for k in ("done","locked","other_missing",
                    "privacy_direct_any_file","privacy_overlap_only_any_file"))==len(members))
    if len(people)==2:
        answer["transfer_agreement"]=audit.agreement(*routed[tag],base)
        answer["matching_after_privacy"]=clean[0]==clean[1]
    if kind=="tool":
        roster=originals["priority"]["records"]
        by_action=[{roster[i]["item"]:dict(v,latest=len(roster[i]["history"])) for i,v in person.items()}
                   for person in routed["priority"]]
        require(all(len(x)==len(y) for x,y in zip(by_action,routed["priority"],strict=True)))
        answer["lists_single"]=[review_bounds.evaluate(lists,[m]) for m in by_action]
        answer["evidence_single"]=[evidence_audit.summarize(evidence,[z]) for z in routed["evidence"]]
        if len(people)==2:
            answer["lists_both"]=review_bounds.evaluate(lists,by_action)
            answer["evidence_both"]=evidence_audit.summarize(evidence,routed["evidence"])
    return answer


def run(args):
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    if args==["--check"]:
        verify_packets()
        print("Checked 292 tool follow-ups, 251 text follow-ups and all original links. No rating file opened.")
        return
    require(len(args) in (2,3) and args[0] in KINDS)
    kind=args[0]
    paths=[file_path(k) for k in args[1:]]
    require(len(paths)==1 or not paths[0].samefile(paths[1]))
    frame=verify_packets()[kind]
    reports=[audit.validate(load(path),kind,frame) for path in paths]
    answer=analyze(kind,frame,reports)
    out=WORK/("union_"+kind+"_private_summary.json")
    require(not out.is_symlink() and out.resolve().parent==WORK.resolve() and WORK.resolve().parent==P.resolve())
    if out.exists():
        require(load(out)==answer)
    else:
        with out.open("x",encoding="utf8") as f:
            json.dump(answer,f,ensure_ascii=False,indent=2,sort_keys=True)
    print("Private integrated summary saved. No public outputs were updated.")


if __name__=="__main__":
    try:
        run(sys.argv[1:])
    except (AssertionError,ValueError,KeyError,IndexError,TypeError,OSError):
        raise SystemExit("Review file, linkage, order or output failed validation. Check locally.") from None
