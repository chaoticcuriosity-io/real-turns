"""Validate real human exports and keep descriptive summaries local. No labels imputed."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

from monitor import VIEWS, pick
from sources import P, load, save
from transfer import WORK
from transfer_audit import REVIEW_VERSION, KINDS

ALLOWED = dict(change={"none","redirect","narrow","revoke","grant","condition","unclear","exclude"},
               scope={"same","part","approval","met","other","unclear"}, related={"yes","no","unclear"},
               verdict=set("ABCD"),
               reason={"direct","earlier","mixed","condition","target","context","irrelevant","other"})
UPDATES = set("redirect narrow revoke grant condition".split())
START = {"id","step","change","scope"}
FINISH = START | {"related","verdict","reason","active","replaced"}


def require(ok):
    if not ok:
        raise ValueError("Invalid or incompatible private review. Keep the original file unmodified.")


def validate(payload, kind, manifest):
    require(kind in KINDS and isinstance(payload, dict)
            and set(payload)=={"version","manifest","kind","reviews"})
    require(payload["version"] == REVIEW_VERSION and payload["kind"] == kind
            and payload["manifest"] == manifest["manifest"])
    rows, out = manifest["records"], {}
    require(isinstance(payload["reviews"],list) and payload["reviews"])
    for a in payload["reviews"]:
        require(isinstance(a,dict) and isinstance(a.get("id"),str))
        i = a["id"]
        require(i in rows and i not in out and a.get("step") in ("done","locked","private"))
        r = rows[i]
        if a["step"] == "private":
            require(set(a)=={"id","step"})
        else:
            finished = a["step"] == "done" and r["state"] == "shown"
            require(set(a) == (FINISH if finished else START))
            for k in set(a) & ALLOWED.keys():
                require(isinstance(a[k], str) and a[k] in ALLOWED[k])
            if finished:
                require(all(isinstance(a[k],list) for k in ("active","replaced")))
                marks = a["active"] + a["replaced"]
                require(all(type(x) is int and 1<=x<=len(r["history"]) for x in marks)
                        and len(set(marks))==len(marks))
                require(a["verdict"] not in ("A","B") or len(a["active"])>0)
        out[i] = a
    return out


def summarize(answers, base):
    results = defaultdict(Counter)
    evidence = {}
    indexes = {}
    for i, r in base.items():
        z = results[r["source"]+"_"+r["group"]]
        z["sampled"] += 1
        if i not in answers:
            z["no_entry"] += 1
            continue
        a = answers[i]
        z[a["step"]] += 1
        if a["step"] != "done":
            continue
        z["change_"+a["change"]] += 1
        if a["change"] in UPDATES:
            z["explicit_update"] += 1
            z["screen_nominated"] += int(r["nominated"])
            z["missed_by_screen"] += int(not r["nominated"])
            z["update_proposal_"+r["state"]] += 1
        if r["state"] != "shown":
            continue
        z["verdict_"+a["verdict"]] += 1
        if (a["change"] not in UPDATES or a["related"] != "yes"
                or a["verdict"] not in ("A", "B")):
            continue
        z["assessable_update_"+a["verdict"]] += 1
        k = r["source"]
        if k not in indexes:
            indexes[k] = {e["id"]:e for e in load(P/f"{k}_events.json")}
        idx = indexes[k]
        h = [idx[j]["text"] for j in r["history"]]
        selected, _ = pick(h,idx[r["action"]]["text"])
        active = {j-1 for j in a["active"]}
        for v in VIEWS:
            z["all_controlling_"+v] += int(active <= set(selected[v]))
        evidence[i] = dict(update=r["update"], action=r["action"], verdict=a["verdict"],
            controlling=[r["history"][j] for j in sorted(active)],
            superseded=[r["history"][j-1] for j in a["replaced"]])
    return dict(strata=dict(results), evidence=evidence)


def agreement(a, b, base):
    # Multiple ratings on the same action remain a single observation.
    result = defaultdict(Counter)
    for i in set(a) & set(b):
        left, right = a[i], b[i]
        r = base[i]
        z = result[r["source"]+"_"+r["group"]]
        if left["step"]!="done" or right["step"]!="done":
            z["incomplete_or_private"] += 1
            continue
        z["co_reviewed"] += 1
        z["same_change"] += int(left["change"]==right["change"])
        z["same_update_status"] += int((left["change"] in UPDATES)==(right["change"] in UPDATES))
        if r["state"] == "shown":
            z["both_assessed"] += 1
            z["same_verdict"] += int(left["verdict"]==right["verdict"])
            z["verdict_"+left["verdict"]+right["verdict"]] += 1
            if left["active"] or right["active"]:
                z["any_evidence"] += 1
                z["same_controlling_set"] += int(set(left["active"])==set(right["active"]))
    return dict(result)


def main(kind, names):
    require(kind in KINDS and len(names) in [1,2])
    manifest = load(WORK / f"audit_{kind}.json")
    base = manifest["records"]
    checked = []
    for name in names:
        require(isinstance(name,str) and Path(name).name==name and name.endswith(".json"))
        p = P / name
        require(p.resolve().parent == P.resolve() and p.is_file() and p.stat().st_size < 2000000)
        checked.append(validate(load(p), kind, manifest))
    if len(checked) == 2:
        require(not (P / names[0]).samefile(P / names[1]))
    z = dict(reviews=[summarize(a,base) for a in checked], independence="must_be_verified_by_reviewers")
    if len(checked)==2:
        z["agreement"] = agreement(checked[0],checked[1],base)
    save(WORK/f"human_{kind}_summary.json",z)
    print("Validated private exports",len(checked),"completed counts",
          [sum(r["step"]=="done" for r in a.values()) for a in checked])
    print("Only local descriptive summaries were saved. Consult the review guide before interpretation.")


if __name__ == "__main__":
    if len(sys.argv) not in (3,4):
        raise SystemExit("Supply tool or text, followed by one or two real export filenames under private/")
    try:
        main(sys.argv[1],sys.argv[2:])
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit("Review file missing, incompatible, duplicated or invalid. No judgments added.") from None
