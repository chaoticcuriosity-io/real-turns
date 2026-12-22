"""Build the quota explorer with published aggregates. No case or score data."""
import json
from pathlib import Path
import sys

from alarm_volume import read

HERE=Path(__file__).resolve().parent


def payload():
    table={k:read("capacity_"+k)+read("readers_"+k) for k in ("curve","load","deletion","limits")}
    change=read("variation_fractions")
    small=read("adjacent_effects")
    added=read("readers_alarms")
    index={}
    for frame,count in (("pilot",82),("mono",29),("excel",135)):
        for reader in ("q1","phi","q7","m7"):
            def take(table,**options):
                return [r for r in table if r.get("project",r.get("frame"))==frame and r["reader"]==reader
                        and all(r[k]==v for k,v in options.items())]
            curve=take(table["curve"],family="noncyclic")
            assert [int(r["slots"]) for r in curve]==list(range(1,count))
            assert all(r["displays"]=="480" for r in curve)
            picks="presentation neighbor evidence full_ties retrieved_ties positive_mass".split()
            row=dict(n=count,groups=int(curve[0]["groups"]),
                     ranks=[[int(r[k]) if r[k] else None for k in picks] for r in curve])
            if reader in ("q1","phi"):
                wide,=take(change,view="full",family="new")
                adj,=take(small,family="new",part="any")
                assert int(wide["evidence_changes"])*3==int(adj["evidence_changes"])
                row["flags"]=[int(wide["display_changes"]),int(adj["swap_changes"]),int(wide["evidence_changes"])]
            else:
                alarm,=take(added)
                row["flags"]=[int(alarm[k]) for k in ("wide","adjacent","evidence")]
            row["sensitivity"]={}
            for edit in ("presentation","neighbor"):
                lim,=take(table["limits"],family="noncyclic",edit=edit)
                rem,=take(table["deletion"],family="noncyclic",edit=edit)
                row["sensitivity"][edit]=[float(lim["lower_gap"]),float(lim["upper_gap"]),
                                          float(rem["minimum"]),float(rem["maximum"])]
            if frame!="pilot":
                row["load"]=[]
                for policy in ("half","pilot_full"):
                    val,=take(table["load"],view="full",policy=policy)
                    row["load"].append([int(val[k]) for k in "absolute_error over minimum maximum total".split()])
            index[frame+"-"+reader]=row
    return index


def build(check=False):
    path=HERE/"docs"/"capacitydata.js"
    s="window.CAPACITY = "+json.dumps(payload(),ensure_ascii=True,separators=(",",":"))+";\n"
    if check:
        if path.read_text(encoding="utf8")!=s:
            raise ValueError("Regenerate the review-capacity figure")
    else:
        path.write_text(s,encoding="utf8",newline="\n")
    print("Quota explorer checked against all 972 single-display budget rows.")


if __name__=="__main__":
    build("--check" in sys.argv)
