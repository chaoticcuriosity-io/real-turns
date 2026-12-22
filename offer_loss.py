"""Post hoc diagnostic of losses in P42. No alternative observations admitted."""
from collections import Counter,defaultdict
from pathlib import Path
import csv

import events
from freeze import verify
from offers import FLAGS,PARTS,SIZES,ROOT,offer_text
from offer_source import oldfile
from sources import load,P

STAGES=("not_assistant","control","call","no_single_visible","sensitive","provenance",
        "code_or_long","empty_unclear","extra_screen","eligible")


def reason(row):
    if not row:
        return "not_assistant"
    m=row.get("message")
    if not isinstance(m,dict) or m.get("role")!="assistant":
        return "not_assistant"
    if row.get("subtype")=="compact_boundary" or any(row.get(k) for k in FLAGS):
        return "control"
    value=m.get("content")
    if m.get("tool_calls") or (isinstance(value,list) and any(
        isinstance(z,dict) and z.get("type") in ("toolCall","tool_use") for z in value)):
        return "call"
    if type(value)==list:
        if any(type(z)!=dict or z.get("type") not in ("text","thinking","redacted_thinking")
                for z in value):
            return "no_single_visible"
        visible=[z for z in value if z["type"]=="text"]
        if len(visible)!=1:
            return "no_single_visible"
        value=visible[0].get("text")
    if type(value)!=str:
        return "no_single_visible"
    original=events.reason(value.strip())
    if original:
        if original in ("empty","unclear"):
            return "empty_unclear"
        if original=="privacy":
            return "sensitive"
        return original
    return "eligible" if offer_text(row) else "extra_screen"


def analyze(frame,records):
    source=load(P/(frame+"_files.json"))
    index={r["id"]:r for r in load(P/(frame+"_events.json"))}
    files=defaultdict(list)
    for r in records:
        files[r["session"]].append(r)
    losses=Counter()
    for sid,entries in files.items():
        raw=oldfile(frame,sid,source[sid])
        by_id={r["id"]:r for r in raw if r.get("id")}
        for decision in entries:
            e=index[decision["key"]]
            assert e["kind"]=="user" and e["sid"]==sid
            parent=by_id.get(raw[e["order"]]["parentId"])
            stage=reason(parent)
            assert stage in STAGES
            assert (stage=="eligible")==decision["accepted"]==bool(offer_text(parent))
            losses[stage]+=1
    assert sum(losses.values())==len(records)==SIZES[frame][0]
    return dict(frame=frame,n=len(records),**{s:losses[s] for s in STAGES})


def main():
    verify()
    data=load(ROOT/"ledger_42c.json")
    rows=[analyze(k,data[k]["rows"]) for k in PARTS]
    with Path("results","offers_attrition.csv").open("w",encoding="utf8",newline="") as dst:
        c=csv.DictWriter(dst,fieldnames=list(rows[0]))
        c.writeheader()
        c.writerows(rows)
    print("Verified all original follow-up losses, preserving the locked analysis.")


if __name__=="__main__":
    main()
