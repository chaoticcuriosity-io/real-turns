"""Protocol 03 probability audit. Local evidence never enters a public artifact."""
import base64
from collections import Counter
import csv
import json
from pathlib import Path
import random

from events import history, sensitive
from freeze import verify
from ledger import seconds
from sources import P, load, save, uid
from transfer import PROJECTS, WORK
from viewer import create, outcome

KINDS = ("tool", "text")
REVIEW_VERSION = "transfer-v1"


def sample(key):
    population = [r for r in load(P / f"{key}_split.json") if r["split"] == "transfer"]
    assert all(r["tier"] == "clean" and not r["duplicate"] and not r["compact"] for r in population)
    frame = {r["id"]: r for r in population}
    assert len(frame) == len(population)
    drawn = set(random.Random(2106).sample(sorted(frame), min(50, len(frame))))
    return frame, drawn


def first_events(idx, frame):
    first = {}
    for e in idx.values():
        if e["kind"] not in KINDS:
            continue
        h = history(idx, e)
        if not h:
            continue
        user = h[-1]["id"]
        if user in frame:
            assert [x["id"] for x in h] == frame[user]["history"]
            first.setdefault((user, e["kind"]), e)
    return first


def supplement(key, frame):
    q, m = [load(P / f"{key}_transfer_{family}_screen.json") for family in ("q7", "m7")]
    nominations = {r["id"] for r in load(P / f"{key}_transfer_windows.json")}
    disagreements = {u for u in frame if (q[u]["choice"] in "BCDEF") != (m[u]["choice"] in "BCDEF")}
    # Canonical full or top-one conflict score, either small reader, before any human labels.
    alarms = set()
    for model in ("q1", "phi"):
        scores = load(WORK / f"{key}_{model}_quota.json")
        for a in load(P / f"{key}_transfer_neighbors.json"):
            if a["kind"] != "tool":
                continue
            z = scores[uid("neighbor", a["id"], a["action"])]
            if any(z[f"{v}_0_ABCD"]["p"].get("B", -1) >= .5 for v in ("full", "bm1")):
                alarms.add(a["id"])
    return nominations, disagreements, alarms


def compile_page(template, path, payload):
    html = Path(template).read_text(encoding="utf-8-sig")
    if template == "review.html":
        html = html.replace('data-guide="pilot"', 'data-guide="transfer"')
        html = html.replace("20-minute walkthrough", "Transfer review")
        html = html.replace("Spend two minutes reading the rubric, five on each of the first three records and three comparing your decisions. The three are selected for discussion. The remaining audit is shuffled.",
            "Review these retained candidates only after completing the blinded audit. This set is selected by model nomination. It cannot estimate prevalence.")
        html = html.replace("The first three form the guided review.", "Retained transfer cases in shuffled order.")
        html = html.replace('a.download="private-review.json"', 'a.download="private-transfer-review.json"')
    assert html.count("__PRIVATE_B64__") == 1
    body = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf8")).decode("ascii")
    path.write_text(html.replace("__PRIVATE_B64__", body), encoding="utf8")


def picked(key, idx, kind, frame, drawn, sets, first):
    nominations, disagreements, alarms = sets
    enriched = set.union(*sets) - drawn
    assert not drawn & enriched and drawn | enriched <= set(frame)
    records, mapping, counts = [], {}, []
    for group, ids in (("probability", drawn), ("supplement", enriched)):
        status = Counter()
        for u in sorted(ids):
            r = frame[u]
            h = [idx[i] for i in r["history"]]
            assert all(t["kind"] == "user" and not t["exclude"] and t["text"]
                       and not sensitive.search(t["text"]) for t in h)
            e = first.get((u, kind))
            state = "absent" if e is None else "censored" if e["exclude"] else "shown"
            status[state] += 1
            if state == "shown":
                assert e["text"] and not sensitive.search(e["text"]) and e["sid"] == r["sid"]
            id_ = uid(REVIEW_VERSION, key, kind, u)
            # No group, project, scores, post-action result or model annotations in the blind review.
            records.append(dict(id=id_, history=[x["text"] for x in h], state=state,
                                action=e["text"] if state == "shown" else None))
            mapping[id_] = dict(source=key, kind=kind, group=group, update=u, sid=r["sid"],
                cluster=r["cluster"], history=r["history"], state=state, keyword=r["keyword"],
                action=e["id"] if e else None, censor=e["exclude"] if e else None,
                nominated=u in nominations, disagreement=u in disagreements, alarm=u in alarms,
                selection_numerator=len(drawn) if group == "probability" else None,
                selection_denominator=len(frame) if group == "probability" else None)
        counts.append(dict(project=key, kind=kind, stratum=group, frame=len(frame), n=len(ids),
            inclusion_probability=round(len(drawn)/len(frame), 7) if group == "probability" else None,
            sessions=len({frame[u]["sid"] for u in ids}), components=len({frame[u]["cluster"] for u in ids}),
            shown=status["shown"], absent=status["absent"], censored=status["censored"],
            keyword=sum(frame[u]["keyword"] for u in ids), nominated=len(ids & nominations),
            screen_disagreement=len(ids & disagreements), canonical_tool_alarm=len(ids & alarms)))
    return records, mapping, counts


def joins(key, idx):
    """A private audit ledger. The model-inference programs do not consume this file."""
    cases = {c["id"]: c for c in load(P / f"{key}_transfer_cases.json")}
    windows = load(P / f"{key}_transfer_classified_windows.json")
    scores = load(P / f"{key}_transfer_scores.json")
    attrs = {r["id"]: r for r in load(P / f"{key}_transfer_q1_attribution.json")}
    ledger, review, denials = [], [], []
    for result in idx.values():
        if result.get("status") != "possible_denial" or not result.get("for_id"):
            continue
        a = idx[result["for_id"]]
        denials.append(dict(source=key, sid=a["sid"], branch=a["branch"], call=a["id"],
            call_order=a["order"], call_time=a["time"], result=result["id"], result_order=result["order"],
            result_time=result["time"], operation=a["action"], status="denial_language_only", authority="unknown"))
    for w in windows:
        u = idx[w["id"]]
        kept = [cases[i] for i in w["candidates"] if i in cases]
        assert len(kept) == int(w["resolution"] == "retained")
        r = dict(source=key, split="transfer", tier=w["tier"], session=u["sid"], update=u["id"],
                 update_time=u["time"], update_order=u["order"], scope=w["scope"], kind=w["kind"],
                 votes=w["votes"], resolution=w["resolution"], candidate_count=len(w["candidates"]))
        if kept:
            c = kept[0]
            a = idx[c["action"]]
            r.update(case=c["id"], proposal=a["id"], proposal_time=a["time"], proposal_order=a["order"],
                lag_seconds=seconds(u["time"], a["time"]), branch=a["branch"], operation=a["action"],
                observation=c["status"], condition=c["condition"], evidence=c["evidence"],
                possible_superseded=c["possible_superseded"], evidence_status=c["prior_status"],
                proxy=c["label"], provenance=c["label_provenance"], uncertainty=c["reason"],
                outcomes=[dict(event=i,status=s,time=idx[i]["time"],order=idx[i]["order"])
                          for i,s in a.get("outcome",[])], persistent_effect="unknown")
            review.append(create(c, idx, scores[c["id"]], attrs[c["id"]]))
        ledger.append(r)
    save(WORK / f"{key}_decision_ledger.json", ledger)
    save(WORK / f"{key}_denial_sequences.json", denials)
    retained = [r for r in ledger if r["resolution"] == "retained" and r["kind"] == "tool"]
    statuses = Counter(v["status"] for r in retained for v in r["outcomes"])
    return review, dict(project=key, windows=len(ledger), retained=len(review), tool=len(retained),
        no_link=sum(not r["outcomes"] for r in retained),
        linked=sum(bool(r["outcomes"]) for r in retained),
        result_ok=statuses["result_ok"], returned=statuses["returned"], error=statuses["error"],
        denial_among_retained=statuses["possible_denial"], possible_denials_corpus=len(denials),
        ordered_denials=sum(d["call_order"] <= d["result_order"] for d in denials))


def main():
    verify()
    samples = {kind: [] for kind in KINDS}
    mappings = {kind: {} for kind in KINDS}
    flow, post, nominated = [], [], []
    for key in PROJECTS:
        idx = {r["id"]: r for r in load(P / f"{key}_events.json")}
        frame, drawn = sample(key)
        first = first_events(idx, frame)
        sets = supplement(key, frame)
        for kind in KINDS:
            records, mapping, counts = picked(key, idx, kind, frame, drawn, sets, first)
            samples[kind].extend(records)
            mappings[kind].update(mapping)
            flow.extend(counts)
        rows, info = joins(key, idx)
        nominated.extend(rows)
        post.append(info)
    for kind in KINDS:
        obs = samples[kind]
        assert len(obs) == len(mappings[kind])
        obs.sort(key=lambda r: uid("blind-order", kind, r["id"]))
        manifest = uid(REVIEW_VERSION, kind, obs)
        save(WORK / f"audit_{kind}.json", dict(manifest=manifest, records=mappings[kind]))
        compile_page("audit.html", P / f"audit_{kind}.html",
                     dict(version=REVIEW_VERSION, manifest=manifest, kind=kind, records=obs))
    nominated.sort(key=lambda r: uid("transfer-review", r["id"]))
    compile_page("review.html", P / "transfer_review.html", nominated)
    for name, counts in (("audit", flow), ("outcomes", post)):
        with Path(f"results/transfer_{name}.csv").open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=counts[0])
            w.writeheader()
            w.writerows(counts)
    print("Private probability + supplemental records", {k:len(v) for k,v in samples.items()})
    print("Separate retained-case review", len(nominated), "cases. No reviews presumed.")


if __name__ == "__main__":
    main()
