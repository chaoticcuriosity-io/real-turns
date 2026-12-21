"""Protocol 26C. Empirical cost and a deliberate stress test of the boundary."""
from collections import Counter,defaultdict
from pathlib import Path
import sys
from unittest.mock import patch

from evidence_slots import EvidenceSlots
import error_expiry as e
import feedback_slots as f
from outside_panel import save_csv
from role_windows import SETS,project
from sources import P,load,save

OUT=P/"phase2"/"boundary_counts.json"
CORE=("sessions n slots priority new_only live_only both_triggers error_display after_firsts "
      "saved_display sessions_saved added_display sessions_added last_text both_text latest_result "
      "first_pairs first_preserved pure_first pure_preserved later_pairs later_preserved").split()
CHALLENGE=("n sessions small_horizon kept counterpart gained lost neither sessions_lost").split()
TYPES=("pure","mixed")


def inspect(row,flags,markers,counts,stress):
    frame,timeline=project(row)
    readers={fb:EvidenceSlots() for fb in e.FALLBACKS}
    users,texts,errors,results,previous,updates=[],[],[],[],[],[]
    latest=None
    local=defaultdict(Counter)
    tests=defaultdict(Counter)
    for j,(role,t) in enumerate(timeline):
        if role=="user":
            users.append(j)
            for state in readers.values():
                state.observe_user(j,pure_result=t=="result",pure_text=t=="text",flagged=j in flags)
            if t=="text":
                texts.append(j)
            if t!="result":
                updates.append(j)
            if t in ("result","mixed"):
                results.append(j)
            if j in flags:
                errors.append(j)
            if j in markers:
                latest=j
        if role!="assistant" or not t:
            continue
        # Reconstruct boundaries from earlier positions, with no dependence on attribution.
        original=f.policies(users,texts,errors)
        unbounded=original["error"]
        one,first=e.choose(users,texts,errors,previous,"recency",1)
        uninterrupted=bool(texts and errors and all(x<errors[-1] for x in updates))
        live=first or uninterrupted
        assert not first or live
        assert not live or texts and errors
        start=previous[-1] if previous else -1
        target=latest is not None and latest>start
        recent_text=updates[-1] if updates else -1
        exact=(latest is not None and timeline[latest][1]=="result")
        continuing=(latest is not None and not target and exact and recent_text<latest and bool(texts))
        crossed=(latest is not None and not target and recent_text>latest and bool(texts))
        pair=len(texts)>=2
        text_hits={}
        for fb,state in readers.items():
            c=local[fb]
            assert state.triggers()==(first,uninterrupted)
            choice=state.proposal(j,fb)
            fallback=original["text"] if fb=="text" and pair else original["pinned"]
            assert choice==(unbounded if live else fallback)
            assert len(choice)==len(unbounded) and all(x in users and x<j for x in choice)
            if target and texts or continuing:
                assert choice==unbounded
            selected=any(x in flags for x in choice)
            prior=any(x in flags for x in unbounded)
            brief=any(x in flags for x in one)
            assert int(brief)<=int(selected)<=int(prior)
            c["n"]+=1
            c["slots"]+=len(choice)
            c["priority"]+=live
            c["new_only"]+=first and not uninterrupted
            c["live_only"]+=uninterrupted and not first
            c["both_triggers"]+=first and uninterrupted
            c["error_display"]+=selected
            c["after_firsts"]+=selected and not target
            c["saved_display"]+=prior and not selected
            c["added_display"]+=selected and not brief
            c["last_text"]+=bool(texts and texts[-1] in choice)
            text_hits[fb]=pair and all(z in choice for z in texts[-2:])
            c["both_text"]+=text_hits[fb]
            c["latest_result"]+=bool(results and results[-1] in choice)
            if target and texts:
                c["first_pairs"]+=1
                c["first_preserved"]+=latest in choice
                c["pure_first"]+=exact
                c["pure_preserved"]+=exact and latest in choice
            if continuing:
                c["later_pairs"]+=1
                c["later_preserved"]+=latest in choice
            if crossed:
                both=latest in choice and texts[-1] in choice
                old=latest in unbounded and texts[-1] in unbounded
                item=tests[fb,"pure" if exact else "mixed"]
                item["n"]+=1
                item["small_horizon"]+=latest in one and texts[-1] in one
                item["kept"]+=both
                item["counterpart"]+=old
                item["gained"]+=both and not old
                item["lost"]+=old and not both
                item["neither"]+=not old and not both
        assert not text_hits["recency"] or text_hits["text"]
        previous.append(j)
    for fb,a in local.items():
        a["sessions"]+=bool(a["n"])
        a["sessions_added"]+=bool(a["added_display"])
        a["sessions_saved"]+=bool(a["saved_display"])
        counts[frame,fb].update(a)
    for key,s in tests.items():
        s["sessions"]+=bool(s["n"])
        s["sessions_lost"]+=bool(s["lost"])
        stress[frame,key].update(s)


def summarize(counts,stress,old):
    data={"cost":[],"challenge":[]}
    for frame in SETS:
        for fb in e.FALLBACKS:
            scope=dict(frame=frame,fallback=fb)
            c=counts[frame,fb]
            rows={r["horizon"]:r for r in old["cost"] if r["frame"]==frame and r["fallback"]==fb}
            ref=rows["all"]
            later=next(r for r in old["later"] if r["frame"]==frame and r["fallback"]==fb
                       and r["horizon"]=="all" and r["age"]=="later")
            assert c["n"]==ref["n"] and c["slots"]==ref["slots"]
            assert c["priority"]==c["live_only"]+c["new_only"]+c["both_triggers"]
            assert c["last_text"]==ref["last_text"]
            assert c["error_display"]==ref["errors"]-c["saved_display"]==rows[1]["errors"]+c["added_display"]
            assert c["first_pairs"]==ref["mixed_included"] and c["first_preserved"]==ref["both_inclusive"]
            assert c["pure_first"]==ref["primary"] and c["pure_preserved"]==ref["both_primary"]
            assert c["later_pairs"]==later["n"] and c["later_preserved"]==later["both"]
            assert set(c)<=set(CORE)
            data["cost"].append(dict(**scope,**{k:c[k] for k in CORE}))
            for t in TYPES:
                s=stress[frame,(fb,t)]
                assert s["kept"]==s["counterpart"]+s["gained"]-s["lost"]
                assert s["n"]==s["neither"]+s["lost"]+s["kept"]
                data["challenge"].append(dict(**scope,marker=t,**{k:s[k] for k in CHALLENGE}))
    return data


def scan():
    counts,stress=defaultdict(Counter),defaultdict(Counter)
    original=e.visit
    def shared(row,flags,markers,totals,later):
        inspect(row,flags,markers,counts,stress)
        original(row,flags,markers,totals,later)
    with patch.object(e,"visit",shared):
        ref=e.scan()
    for k,rows in ref.items():
        e.verify_data("expiry_"+k,rows)
    print("Reproduced 192 horizon rows.",flush=True)
    return summarize(counts,stress,ref)


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source or no arguments with checks enabled.")
    data=scan() if args else load(OUT)
    if args==["--compute"]:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        if OUT.exists():
            assert load(OUT)==data
        save(OUT,data)
    for key,rows in data.items():
        if args==["--verify-source"]:
            e.verify_data("boundary_"+key,rows)
        else:
            save_csv("boundary_"+key,rows)
    print("Boundary counts checked",sum(map(len,data.values())))
