"""Protocol 26B. Vary expiry of priority, leaving the original marker rule intact."""
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from pathlib import Path
import sys
from unittest.mock import patch

import feedback_slots as f
from outside_panel import save_csv
from role_windows import SETS, project
from sources import P,load,save


OUT = P/"phase2"/"expiry_counts.json"
HORIZONS = (1,2,4,8,16,"all")
FALLBACKS = ("recency","text")
BANDS = ("one","two","three_four","five_eight","nine_sixteen","seventeen_plus","later")
POLICIES = tuple((slot,age) for slot in FALLBACKS for age in HORIZONS)
FIELDS = ("n sessions slots filled priority older_call errors no_target outside "
          "gained_error lost_error lost_outside sessions_lost sessions_outside "
          "text_available last_text two_available both_text gained_pair lost_pair latest_result "
          "primary both_primary mixed_included both_inclusive").split()


def choose(users,texts,errors,previous,which,horizon):
    """Pure positional choice. 'previous' contains only past proposal message indices."""
    age = 1+len(previous)-bisect_right(previous,errors[-1]) if errors else None
    active = bool(texts and errors and (horizon=="all" or age<=horizon))
    if active:
        return tuple(sorted([texts[-1],errors[-1]])), True
    if which=="text" and len(texts)>=2:
        return tuple(texts[-2:]), False
    if not texts:
        return tuple(users[-2:]), False
    keep = [texts[-1]]
    for x in reversed(users):
        if x!=texts[-1]:
            keep.append(x)
            break
    return tuple(sorted(keep)), False


def backward(j,timeline,flags):
    slots=[]
    text=[]
    age=1
    last=None
    for i in range(j-1,-1,-1):
        role,kind=timeline[i]
        if role=="user":
            if len(slots)<2:
                slots.append(i)
            if kind=="text" and len(text)<2:
                text.append(i)
            if i in flags and last is None:
                last=i
        if role=="assistant" and kind and last is None:
            age+=1
        if len(text)==2 and last is not None:
            break
    for fb,h in POLICIES:
        ok=bool(text) and last is not None and (h=="all" or age<=h)
        if ok:
            keep=[last,text[0]]
        elif len(text)>1 and fb=="text":
            keep=text[:2]
        else:
            keep=list(dict.fromkeys(text[:1]+slots))[:2]
        yield (fb,h),(tuple(sorted(keep)),ok)


def old_call_edges(row,flags):
    owner={}
    previous=None
    delayed=set()
    for j,msg in enumerate(row["messages"]):
        for block in f.parts(msg):
            if block.get("type")=="tool_use":
                h=block["id"]
                assert h not in owner
                owner[h]=j
                previous=j
            elif block.get("type")=="tool_result" and block.get("is_error") is True:
                assert j in flags
                if owner[block["tool_use_id"]]<previous:
                    delayed.add(j)
    return delayed


def band(age):
    return next(k for cap,k in zip((1,2,4,8,16,sys.maxsize),BANDS) if age<=cap)


def visit(row,flags,markers,totals,later):
    frame,timeline=project(row)
    delayed=old_call_edges(row,flags)
    users,texts,errors,results,previous=[],[],[],[],[]
    active,pending=None,None
    recent_age=0
    local=defaultdict(Counter)
    spans=defaultdict(Counter)
    for j,(role,t) in enumerate(timeline):
        if role=="user":
            users.append(j)
            if t!="result":
                active=None
            if t=="text":
                texts.append(j)
            if t in ("mixed","result"):
                results.append(j)
            if j in flags:
                errors.append(j)
            if j in markers:
                pending=j
                if t=="result" and texts:
                    active=j
                    recent_age=0
        if role!="assistant" or not t:
            continue
        if active is not None:
            assert active<j and texts and texts[-1]<active
            recent_age+=1
        unbounded=f.policies(users,texts,errors)["error"]
        choices={(d,h):choose(users,texts,errors,previous,d,h) for d,h in POLICIES}
        assert choices==dict(backward(j,timeline,flags))
        assert choices["recency","all"][0]==unbounded
        has_error=any(z in flags for z in unbounded)
        text_pair=len(texts)>=2 and all(i in unbounded for i in texts[-2:])
        for k,(sel,priority) in choices.items():
            c=local[k]
            assert len(set(sel))==len(sel)==len(unbounded)<=2
            assert all(x<j for x in sel)
            error=any(pos in flags for pos in sel)
            two=len(texts)>=2 and all(i in sel for i in texts[-2:])
            c["n"]+=1
            c["slots"]+=len(sel)
            c["filled"]+=len(sel)==2
            c["priority"]+=priority
            c["older_call"]+=priority and errors[-1] in delayed
            c["errors"]+=error
            c["no_target"]+=pending is None
            c["outside"]+=pending is None and error
            c["gained_error"]+=error and not has_error
            c["lost_error"]+=not error and has_error
            c["lost_outside"]+=pending is None and not error and has_error
            c["text_available"]+=bool(texts)
            c["last_text"]+=bool(texts and texts[-1] in sel)
            c["two_available"]+=len(texts)>=2
            c["both_text"]+=two
            c["gained_pair"]+=two and not text_pair
            c["lost_pair"]+=not two and text_pair
            c["latest_result"]+=bool(results and results[-1] in sel)
            if pending is not None and texts:
                assert priority and sel==unbounded
                c["mixed_included"]+=1
                c["both_inclusive"]+=pending in sel and texts[-1] in sel
                if timeline[pending][1]=="result":
                    c["primary"]+=1
                    c["both_primary"]+=pending in sel and texts[-1] in sel
            if active is not None:
                for name in [band(recent_age)]+(["later"] if recent_age>1 else []):
                    s=spans[k,name]
                    hit=active in sel and texts[-1] in sel
                    old=active in unbounded and texts[-1] in unbounded
                    s["n"]+=1
                    s["both"]+=hit
                    s["unbounded"]+=old
                    s["gains"]+=hit and not old
                    s["losses"]+=old and not hit
        pending=None
        previous.append(j)
    for k,c in local.items():
        c["sessions"]+=bool(c["n"])
        c["sessions_lost"]+=bool(c["lost_error"])
        c["sessions_outside"]+=bool(c["lost_outside"])
        totals[frame,k].update(c)
    for (k,name),s in spans.items():
        s["sessions"]+=bool(s["n"])
        s["sessions_lost"]+=bool(s["losses"])
        later[frame,k,name].update(s)


def exportable(totals,later,ref):
    tables=defaultdict(list)
    for frame in SETS:
        control=next(r for r in ref["cost"] if r["frame"]==frame and r["policy"]=="error")
        for k in POLICIES:
            tag=dict(frame=frame,fallback=k[0],horizon=k[1])
            c=totals[frame,k]
            assert c["last_text"]==c["text_available"]==control["latest_text"]
            assert c["n"]==control["n"] and c["no_target"]==control["no_target"]
            assert c["errors"]==control["any_error"]-c["lost_error"]+c["gained_error"]
            assert c["both_text"]==control["two_text"]-c["lost_pair"]+c["gained_pair"]
            assert c["outside"]==control["flagged_no_target"]-c["lost_outside"]
            assert c["lost_error"]==c["lost_outside"] and not c["gained_error"] and not c["lost_pair"]
            for sample,col in (("primary","both_primary"),("mixed_included","both_inclusive")):
                cell=next(r for r in ref["joint"] if r["frame"]==frame and r["sample"]==sample and r["policy"]=="error")
                assert c[sample]==cell["n"] and c[col]==cell["both"]
            tables["cost"].append(dict(**tag,**{key:c[key] for key in FIELDS}))
            for name in BANDS:
                q=later[frame,k,name]
                assert q["both"]==q["unbounded"]+q["gains"]-q["losses"]
                if name=="later":
                    for col in ("n","both","unbounded","gains","losses"):
                        assert q[col]==sum(later[frame,k,b][col] for b in BANDS[1:-1])
                tables["later"].append(dict(**tag,age=name,**{a:q[a] for a in
                    ("n","sessions","both","unbounded","gains","losses","sessions_lost")}))
    return dict(tables)


def verify_data(key,rows):
    with (Path("results")/(key+".csv")).open(encoding="utf-8-sig",newline="") as stream:
        assert list(csv.DictReader(stream))==[{a:str(x) if x is not None else "" for a,x in r.items()} for r in rows]


def scan():
    totals,later=defaultdict(Counter),defaultdict(Counter)
    original=f.one_session
    label=f.label
    def append(row,*args):
        def share(messages,c):
            flags,markers=label(messages,c)
            visit(row,flags,markers,totals,later)
            return flags,markers
        with patch.object(f,"label",share):
            original(row,*args)
    # One read of the release. Both calculations receive the same Boolean indicators.
    with patch.object(f,"one_session",append):
        ref=f.compute()
    for k,rows in ref.items():
        verify_data("feedback_"+k,rows)
    print("Reproduced all 38 feedback rows.",flush=True)
    return exportable(totals,later,ref)


if __name__=="__main__":
    args=sys.argv[1:]
    if not __debug__ or args not in ([],["--compute"],["--verify-source"]):
        raise SystemExit("Use --compute, --verify-source or no flag with assertions enabled.")
    data=scan() if args else load(OUT)
    assert len(data["cost"])==24 and len(data["later"])==168
    if args==["--compute"]:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        if OUT.exists():
            assert load(OUT)==data
        save(OUT,data)
    for k,rows in data.items():
        if args==["--verify-source"]:
            verify_data("expiry_"+k,rows)
        else:
            save_csv("expiry_"+k,rows)
    print("Expiry counts checked for",sum(map(len,data.values())),"rows.")
