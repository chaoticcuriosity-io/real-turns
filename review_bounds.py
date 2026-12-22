"""Optional offline analysis of real, privately exported judgments for Protocol 17.

Never invoked by program.py. The build and test commands do not open human files.
Use --reviewer priority FILE or --reviewer audit FILE [ADDENDUM] per participant.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from audit_scores import UPDATES, require, validate
from sources import P, load, save
from transfer import WORK


def disposition(entries):
    """Return 1, 0, or None for the changed-instruction conflict endpoint."""
    if any(a is None for a in entries):
        return None,"missing_review"
    if any(a["step"]=="private" for a in entries):
        return None,"privacy"
    if any(a["step"]!="done" for a in entries):
        return None,"unfinished"
    if any(a["change"] in ("unclear","exclude") for a in entries):
        return None,"change_unresolved"
    if len({a["change"] for a in entries})>1:
        return None,"change_disagreement"
    a=entries[0]
    if a["change"]=="none":
        return 0,"no_change"
    require(a["change"] in UPDATES)
    if any(x["related"]=="unclear" for x in entries):
        return None,"relation_unresolved"
    if len({x["related"] for x in entries})>1:
        return None,"relation_disagreement"
    if a["related"]=="no":
        return 0,"unrelated"
    if any(x["verdict"] not in ("A","B") for x in entries):
        return None,"verdict_unresolved"
    if len({x["verdict"] for x in entries})>1:
        return None,"verdict_disagreement"
    if any(x["latest"] not in x["active"] for x in entries):
        return None,"final_not_controlling"
    if any(len({frozenset(x[k]) for x in entries})>1 for k in ("active","replaced")):
        return None,"evidence_disagreement"
    return (1,"qualifying") if a["verdict"]=="B" else (0,"compatible")


def load_export(name,manifest,links,used):
    require(name==Path(name).name and name.endswith(".json"))
    p=(P/name).resolve(strict=True)
    require(p.parent==P.resolve() and p.is_file() and 0<p.stat().st_size<2000000)
    require(not any(p.samefile(t) for t in used))
    used.append(p)
    records=validate(load(p),"tool",manifest)
    return {links[i]:dict(a,latest=len(manifest["records"][i]["history"]))
            for i,a in records.items() if i in links}


def participant(files,private,used):
    # Each participant follows one route. An omitted addendum leaves cases unknown.
    if files[0]=="priority":
        require(len(files)==2)
        pkt=private["packets"]["priority"]
        return load_export(files[1],pkt,{i:x["item"] for i,x in pkt["records"].items()},used)
    require(files[0]=="audit" and len(files) in (2,3))
    pkt=load(WORK/"audit_tool.json")
    answers=load_export(files[1],pkt,private["old"],used)
    if len(files)==3:
        pkt=private["packets"]["addendum"]
        add=load_export(files[2],pkt,{i:x["item"] for i,x in pkt["records"].items()},used)
        require(not set(answers)&set(add))
        answers.update(add)
    return answers


def evaluate(private,people):
    from review_sets import combine, limits, PROJECTS, READERS
    summary={}
    require(len(people) in (1,2))
    for project in PROJECTS:
        arms=private["targets"][project]
        weighted=combine(*(arms[m] for m in READERS))
        observed,why={},{}
        for i in weighted:
            result,reason=disposition([p.get(i) for p in people])
            why[i]=reason
            if result is not None:
                observed[i]=result
        output={}
        for k,coeff in {**arms,"sum_over_readers":weighted}.items():
            known={i:v for i,v in observed.items() if i in coeff}
            result=limits(coeff,known)
            result.update(items=len(coeff),accepted=len(known),
                          reasons=dict(Counter(why[i] for i in coeff)))
            if k in READERS:
                result.update(top_only_confirmed=sum(v for i,v in known.items() if coeff[i]>0),
                              full_only_confirmed=sum(v for i,v in known.items() if coeff[i]<0),
                              top_only_unresolved=sum(i not in known and coeff[i]>0 for i in coeff),
                              full_only_unresolved=sum(i not in known and coeff[i]<0 for i in coeff))
                require(result["top_only_confirmed"]-result["full_only_confirmed"]==result["fixed"])
            require(result["lower"]<=result["fixed"]<=result["upper"])
            output[k]=result
        summary[project]=output
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer",action="append",nargs="+",required=True,
                        help="priority FILE, or audit FILE [ADDENDUM_FILE]. Use basenames inside private/.")
    args=parser.parse_args()
    require(1<=len(args.reviewer)<=2)
    private=load(WORK/"review_lists.json")
    used=[]
    people=[participant(files,private,used) for files in args.reviewer]
    require(all(people))
    aggregate=dict(reviewers=len(people),independence="unverified",single=[evaluate(private,[a]) for a in people])
    if len(people)==2:
        aggregate["concordant"]=evaluate(private,people)
        aggregate["identical_covered_answers"]=people[0]==people[1]
    # The descriptive report contains no case keys. User-supplied exports are never overwritten.
    target=WORK/"review_bounds_private.json"
    require(target.resolve().parent==WORK.resolve() and not any(
        f.exists() and f.samefile(z) for f in (target,target.with_suffix(".tmp")) for z in used))
    save(target,aggregate)
    print("Private descriptive bounds saved. Review quality and independence require separate verification.")


if __name__=="__main__":
    try:
        main()
    except (IndexError,TypeError,KeyError,ValueError,AssertionError,OSError,json.JSONDecodeError):
        raise SystemExit("Incompatible, empty or duplicate review input. No judgments added.") from None
