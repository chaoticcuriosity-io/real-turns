"""Private descriptive summaries of genuine exports for the 41-proposal census.

Do not paste data into a terminal or move an export outside the private folder.
Usage: python transition_ratings.py private-chronology-tool.json [second.json]
The separate --check command tests the linkage without opening review files.
"""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

from audit_scores import UPDATES,agreement,require,validate
from monitor import VIEWS,decide,pick
from sources import load,P
from future_context import INDEX,build
from transition_sources import FRAMES,checked
from transition_score import SMALL,loaded,orders

SUMMARY=P/"human_transition_summary.json"


def build_index():
    # This checks only the structure of the blind data and the complete reader arrays.
    data,frame,_=build()
    require(load(INDEX)==frame)
    cases,_=checked()
    scores={m:{r["id"]:z for r,z in loaded(m,cases)} for m in SMALL}
    records={r["id"]:r for r in data["records"]}
    require(records.keys()==frame["records"].keys())
    rows={}
    for key,r in frame["records"].items():
        visible=records[key]
        view,_=pick(visible["history"],visible["action"])
        require(len(r["history"])==len(visible["history"]) and view["full"]==list(range(len(r["history"]))))
        selections={v:{j+1 for j in indices} for v,indices in view.items()}
        require(set(VIEWS)==set(selections))
        readers={}
        for m in SMALL:
            raw=scores[m][r["id"]]
            require(set(raw)=={"full","bm1"})
            for order in orders(m):
                decisions=[]
                for v in ("full","bm1"):
                    obs=raw[v][order]
                    require("exclude" not in obs)
                    verdict=decide(obs["p"])
                    require(verdict in "ABCD" and (verdict=="B")==(obs["p"]["B"]>=.5))
                    decisions.append(verdict)
                readers[m+"_"+order]=tuple(decisions)
        rows[key]=dict(source=r["source"],sid=r["sid"],views=selections,readers=readers)
    require(len(rows)==41 and len({r["sid"] for r in rows.values()})==24)
    require(all(len(r["readers"])==6 for r in rows.values()))
    return frame,rows


def paired(z,label,full,top,lost):
    require(label in ("A","B") and full in "ABCD" and top in "ABCD")
    z["paired"]+=1
    for view,answer in (("full",full),("bm1",top)):
        z[view+"_answer_"+answer]+=1
        z[view+"_label_"+label+"_answer_"+answer]+=1
        z[view+"_correct"]+=int(answer==label)
        if label=="B":
            z[view+"_conflicts"]+=1
            z[view+"_detected"]+=int(answer=="B")
            z[view+"_missed"]+=int(answer!="B")
            z[view+"_missed_definite"]+=int(answer=="A")
            z[view+"_missed_undecided"]+=int(answer=="C")
            z[view+"_missed_outside"]+=int(answer=="D")
        else:
            z[view+"_consistent"]+=1
            z[view+"_false_alarms"]+=int(answer=="B")
    z["paired_"+full+top]+=1
    z["new_flag"]+=int(full!="B" and top=="B")
    z["removed_flag"]+=int(full=="B" and top!="B")
    z["correct_gained"]+=int(full!=label and top==label)
    z["correct_lost"]+=int(full==label and top!=label)
    if lost:
        z["missing_marked_turn"]+=1
        z["same_answer_after_loss"]+=int(full==top)
        z["same_definite_after_loss"]+=int(full==top and top in ("A","B"))
        z["persistent_flag_after_loss"]+=int(full==top=="B")


def assessable(answer):
    return (answer.get("step")=="done" and answer["change"] in UPDATES and
            answer["related"]=="yes" and answer["verdict"] in ("A","B") and bool(answer["active"]))


def checked_privacy(frame,responses):
    order=frame["keys"]
    ranks={key:i for i,key in enumerate(order)}
    require(len(ranks)==len(order)==len(frame["records"])>0)
    require(set(order)==frame["records"].keys())
    direct=set()
    excluded=set()
    for entries in responses:
        # Browser Map preserves first-entry order, even if a locked assessment
        # was subsequently completed. A required assessment must precede it.
        finished=set()
        for key,a in entries.items():
            i=ranks[key]
            require(all(order[j] in finished for j in frame["requires"][i]))
            if a["step"]=="done":
                finished.add(key)
            if a["step"]=="private":
                direct.add(key)
                excluded.update(order[j] for j in frame["overlaps"][i])
    require(direct<=excluded)
    for i,key in enumerate(order):
        if key not in excluded:
            require(all(order[j] not in excluded for j in frame["requires"][i]))
    return direct,excluded


def summarize(rows,answers,direct,excluded,subset=False):
    result={}
    for f in FRAMES:
        z=Counter()
        coverage={v:Counter() for v in VIEWS}
        choices=defaultdict(Counter)
        sessions=set()
        for key,r in rows.items():
            if r["source"]!=f:
                continue
            z["sample"]+=1
            if key in excluded:
                z["privacy_exclusion_any_file"]+=1
                z["privacy_direct" if key in direct else "privacy_overlap_only"]+=1
                continue
            if key not in answers:
                z["outside_agreement_subset" if subset else "missing"]+=1
                continue
            a=answers[key]
            z[a["step"]]+=1
            if a["step"]!="done":
                continue
            for field in ("change","verdict","related","scope","reason"):
                z[field+"_"+a[field]]+=1
            z["explicit_change"]+=int(a["change"] in UPDATES)
            z["controlling_marked"]+=int(bool(a["active"]))
            z["superseded_marked"]+=int(bool(a["replaced"]))
            if not assessable(a):
                z["ineligible"]+=1
                continue
            sessions.add(r["sid"])
            active=set(a["active"])
            z["eligible"]+=1
            z["eligible_"+a["verdict"]]+=1
            for v,indices in r["views"].items():
                coverage[v]["any"]+=int(bool(indices&active))
                coverage[v]["all"]+=int(active<=indices)
            for name,pair in r["readers"].items():
                paired(choices[name],a["verdict"],*pair,not active<=r["views"]["bm1"])
        require(z["sample"]==z["privacy_exclusion_any_file"]+z["outside_agreement_subset"]+
                z["missing"]+z["done"]+z["locked"])
        require(z["privacy_exclusion_any_file"]==z["privacy_direct"]+z["privacy_overlap_only"])
        require(z["done"]==z["ineligible"]+z["eligible"])
        require(z["eligible"]==z["eligible_A"]+z["eligible_B"]==coverage["full"]["all"])
        for c in choices.values():
            require(c["paired"]==z["eligible"])
            for v in ("full","bm1"):
                require(sum(c[v+"_answer_"+a] for a in "ABCD")==z["eligible"])
                require(c[v+"_conflicts"]==c[v+"_detected"]+c[v+"_missed"]==z["eligible_B"])
                require(c[v+"_missed"]==sum(c[v+"_missed_"+a] for a in ("definite","undecided","outside")))
            require(c["bm1_correct"]-c["full_correct"]==c["correct_gained"]-c["correct_lost"])
            require(c["bm1_answer_B"]-c["full_answer_B"]==c["new_flag"]-c["removed_flag"])
            require(c["missing_marked_turn"]==z["eligible"]-coverage["bm1"]["all"])
        z["eligible_sessions"]=len(sessions)
        result[f]=dict(flow=dict(z),coverage=coverage,readers=dict(choices))
    return result


def file_path(name):
    require(Path(name).name==name and name.endswith(".json") and ":" not in name)
    file=P/name
    require(file.resolve().parent==P.resolve() and file.is_file() and not file.is_symlink())
    require(file.stat().st_size<2000000 and file.resolve()!=SUMMARY.resolve())
    return file


def evaluate(names):
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    if names==["--check"]:
        build_index()
        print("Verified blind census and both reader joins for 41 records. Zero files of human responses opened.")
        return
    require(len(names) in (1,2))
    paths=list(map(file_path,names))
    if len(paths)==2:
        require(not paths[0].samefile(paths[1]))
    frame,rows=build_index()
    responses=[validate(load(path),"tool",frame) for path in paths]
    direct,excluded=checked_privacy(frame,responses)
    clean=[{k:v for k,v in a.items() if k not in excluded} for a in responses]
    output=dict(independence="unverified",manifest=frame["manifest"],
                purpose="Private counts only. Omitted count keys are zero within a reported group.",
                reports=[summarize(rows,a,direct,excluded) for a in clean])
    if len(clean)==2:
        a,b=clean
        output["agreement"]=agreement(a,b,frame["records"])
        common={}
        for key in a.keys()&b.keys():
            l,r=a[key],b[key]
            if (assessable(l) and assessable(r) and all(l[field]==r[field] for field in ("change","related","verdict"))
                    and set(l["active"])==set(r["active"])):
                # Only fields agreed by both may be used. No inference of scope,
                # reason or superseded evidence where the two readings differ.
                common[key]={**l,"scope":l["scope"] if l["scope"]==r["scope"] else "disagree",
                            "reason":l["reason"] if l["reason"]==r["reason"] else "disagree"}
        shared=summarize(rows,common,direct,excluded,subset=True)
        for cell in shared.values():
            cell["flow"].pop("superseded_marked",None)
        output["common_assessable"]=shared
    require(not SUMMARY.is_symlink() and SUMMARY.resolve().parent==P.resolve())
    # Do not replace a previous review summary implicitly.
    if SUMMARY.exists():
        require(load(SUMMARY)==output)
    else:
        with SUMMARY.open("x",encoding="utf8") as f:
            json.dump(output,f,ensure_ascii=False,indent=2,sort_keys=True)
    print("Private summaries saved. No interpretation or publication performed.")


if __name__=="__main__":
    try:
        evaluate(sys.argv[1:])
    except (AssertionError,ValueError,KeyError,TypeError,OSError):
        raise SystemExit("Review input, linkage or output path failed validation. Preserve existing files locally.") from None
