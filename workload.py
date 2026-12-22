"""Count stored model evaluations from a closed list of inference caches.

Never report prompts, hashes, file names, answer text or individual costs.
The ledger covers published comparisons only. It is not a billing record.
"""
from collections import Counter
import csv
from itertools import permutations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "private"
PHASE = BASE / "phase2"
SMALL = ("q1", "phi")
BIG = ("ll70", "q32")
CHAT = (*SMALL, "q7")
ORDERS = ["".join(z) for z in permutations("ABCD")]
EXTRA = sorted(set(ORDERS) - {"ABCD","BCDA","CDAB","DABC"})
FIELDS = "study model format files rows skipped evaluations tokens generated".split()


def load(p):
    with p.open(encoding="utf-8-sig") as src:
        return json.load(src)


def collect():
    rows, visited = [], set()

    def add(stage, model, files, fmt="bf16", *, layout="plain", expected=None):
        stats = Counter()
        for f in files:
            assert f not in visited and f.is_relative_to(BASE)
            visited.add(f)
            stats["files"] += 1
            if layout == "states":
                import numpy as np
                with np.load(f,allow_pickle=False) as local:
                    lengths=local["tokens"]
                    assert local["states"].shape[:2]==(len(lengths),4)
                    assert local["prob"].shape==(len(lengths),4)
                    assert len(lengths) in (2,16) and 0<min(lengths)<=max(lengths)<=3072
                    stats["rows"]+=len(lengths)
                    stats["evaluations"]+=len(lengths)
                    stats["tokens"]+=int(lengths.sum())
                continue
            cache = load(f)
            assert isinstance(cache, dict)
            for item in cache.values():
                if layout in ("single","three"):
                    records = list(item["scores"].values())
                    assert len(records)==(3 if layout=="three" else 2)
                elif layout=="precision":
                    records = item
                    assert len(records)==2
                else:
                    records = [item]
                for r in records:
                    stats["rows"] += 1
                    if r.get("exclude")=="overflow" or r.get("abstain")=="over_budget":
                        assert fmt != "q4_k_m"
                        stats["skipped"] += 1
                        continue
                    if fmt=="q4_k_m" or layout=="completion":
                        assert type(r["generated"]) is int and r["generated"]>=0
                        stats["generated"] += r["generated"]
                    else:
                        assert "p" in r or "prob" in r or r.get("exclude")=="nonfinite"
                    assert type(r["tokens"]) is int and r["tokens"]>0
                    stats["evaluations"] += 1
                    stats["tokens"] += r["tokens"]
        if expected is not None:
            assert stats["rows"]==expected,(stage, model, stats["rows"], expected)
        rows.append(dict(study=stage,model=model,format=fmt,**{k:stats[k] for k in FIELDS[3:]}))

    for stage, sources in (("pilot",("pi_dev","pi_test","tc_external")),
                            ("transfer",("mono_transfer","excel_transfer"))):
        def group(suffix):
            return [BASE/f"{s}_{suffix}.json" for s in sources]
        for m in ("q7","m7"):
            for task in ("screen","ref"):
                add(stage+"_"+task,m,group(m+"_"+task))
        add(stage+"_screen","ll8",group("llama_screen"),"q4_k_m")
        add(stage+"_ref","q32",group("q32_ref"),"q4_k_m")
        add(stage+"_reader","q1",group("q1"))
        add(stage+"_attribute","q1",group("q1_attribution_cache"))
        if stage=="pilot":
            add("pilot_neighbors","q1",group("q1_sensitivity_cache"))
            add("pilot_neighbors","phi",[BASE/"pi_test_phi_sensitivity_cache.json"])
    for m in SMALL:
        folder=BASE/"alarm_transitions"
        add("monitor_states",m,[BASE/"monitor_states"/m/f"{p}{j:03}.npz"
            for p,n in (("pilot",82),("mono",29),("excel",135)) for j in range(n)],
            "fp32",layout="states",expected=2788)
        add("transition_replay",m,[folder/f"{p}_{m}_single.json" for p in ("mono","excel")],
            "fp32",layout="single",expected=328)
        add("transitions",m,[folder/f"{v}_{m}_single.json" for v in ("full","bm1")],
            "fp32",layout="three",expected=6*load(folder/"frozen.json")["n"])
        add("matched_chat",m,[BASE/"matched_chat"/f"{m}_{j}_scores.json" for j in range(576)])
        add("seven",m,[BASE/"seven"/f"{m}_{j}.json" for j in range(576)])
        add("completed_verdict",m,[PHASE/"completed"/f"{frame}_{m}_{o}.json"
            for frame in ("pilot","mono","excel") for o in ORDERS],"fp32",layout="completion",expected=11808)
        add("pilot_order",m,[BASE/f"order_{m}_cache.json"])
        add("pilot_extremes",m,[BASE/f"precision_{m}.json"],"fp32",layout="precision",expected=164)
        add("transfer_extremes",m,[PHASE/f"{s}_{m}_single.json" for s in ("mono","excel")],
            "fp32",layout="single",expected=328)
        add("outside_extremes",m,[PHASE/f"openhands_exploratory_{s}_{m}_single.json"
                                 for s in ("continuous","older_gap")],"fp32",layout="single",expected=58)
        cells=[PHASE/f"trajector_{tier}_operation_{m}_single.json"
               for tier in ("wrapped","suffix","suffix_wrapped")]
        add("trajector_operations",m,cells,"fp32",layout="single",expected=18)
        quota = [f for s in ("mono","excel") for f in sorted(PHASE.glob(f"{s}_{m}_quota_0_????.json"))]
        assert len(quota)==6 and all(f.stem[-4:] in ORDERS for f in quota)
        add("transfer_quota",m,quota)
        def cycle(root, prefix):
            return [root/f"{prefix}_{r}_{o}.json" for r in range(4) for o in ORDERS]
        add("pilot_cycle",m,cycle(PHASE,f"pilot_{m}"))
        add("transfer_cycle",m,[f for s in ("mono","excel") for f in cycle(PHASE,f"balance_{s}_{m}")])
        add("direction_cycle",m,cycle(BASE/"direction",f"menu_{m}"))
    for m in ("m7","q7"):
        files=sorted(PHASE.glob(f"pilot_{m}_0_????.json"))
        assert len(files)==5 and all(f.stem[-4:] in ORDERS for f in files)
        add("pilot_five",m,files)
        for project,distinct in (("pilot",147),("mono",58),("excel",264)):
            extra=[PHASE/"menu"/f"{project}_{m}_{a}_{o}.json" for a in EXTRA for o in ORDERS]
            add(project+"_reader_transfer",m,extra,expected=480*distinct)
    for m in CHAT:
        add("direction_direct",m,[BASE/"direction"/f"{m}_cache.json"])
    for m in BIG:
        add("large",m,[PHASE/f"large_{m}.json"],"q4_k_m",expected=2624)
    for m in BIG:
        add("string_mode",m,[PHASE/f"strings_{m}.json"],"q4_k_m",expected=2624)
        add("response_mode",m,[PHASE/f"constraint_{m}.json"],"q4_k_m",expected=1312)
        add("citation",m,[BASE/"governing"/f"codes_{m}.json"],"q4_k_m",expected=3783)
        add("binding",m,[BASE/"governing"/f"binding_{m}.json"],"q4_k_m",expected=5610)
        add("position_codes",m,[BASE/"governing"/f"position_codes_{m}.json"],"q4_k_m",expected=4920)
        add("missing_turns",m,[BASE/"governing"/f"missing_turns_{m}.json"],"q4_k_m",expected=4488)
        add("proposal_screen",m,[BASE/"proposal_screen"/f"{m}_calls.json"],"q4_k_m",expected=2952)
        add("cue_visibility",m,[BASE/"cue_visibility"/f"{m}_calls.json"],"q4_k_m",expected=2928)
        add("word_evidence",m,[PHASE/f"word_evidence_{m}.json"],"q4_k_m",expected=5552)
        newer=BASE/"correction_words"
        add("correction_words",m,[newer/f"{m}_calls.json"],"q4_k_m",expected=len(load(newer/"records.json"))*12)
        if m=="q32":
            add("response_shapes",m,[PHASE/"word_shapes_q32.json"],"q4_k_m",expected=2460)
    for m in SMALL:
        for project in ("pilot","mono","excel"):
            files=[PHASE/"menu"/f"{project}_{m}_{a}_{o}.json" for a in EXTRA for o in ORDERS]
            assert len(files)==480
            add(project+"_remaining",m,files)
    for m in CHAT:
        if load(BASE/"limit"/f"{m}_scores.json"):
            add("limit_direct",m,[BASE/"limit"/f"{m}_cache.json"])
        else:
            add("limit_direct",m,[])
        for task, n in (("direction",17),("limit",50)):
            present=load(BASE/"rule_reading"/f"{task}_{m}_links.json")
            add(task+"_rule",m,[BASE/"rule_reading"/f"{task}_{m}_{i}.json"
                                 for i in range(n)] if present else [])
    for m in (*SMALL,"q7","m7"):
        add("visibility",m,[BASE/"visibility"/f"{m}_cache.json"])
        add("structure",m,[BASE/"structure"/f"structure_{m}_cache.json"])
        add("fidelity",m,[BASE/"fidelity"/f"{m}_{j}.json" for j in range(17)])
        listing=BASE/"list_changes"
        add("list_reader",m,[listing/f"{m}_list_scores.json"],
            expected=len(load(listing/f"{m}_list_manifest.json")["manifest"]))
        add("all_positions",m,[BASE/"all_positions"/f"{m}_{j}.json" for j in range(17)],expected=19601)
        for project,distinct in (("pilot",146),("mono",23),("excel",162)):
            files=[BASE/"restore_latest"/f"{project}_{m}_{a}_{o}.json" for a in EXTRA for o in ORDERS]
            add(project+"_restore_latest",m,files,expected=480*distinct)
        add("action_order",m,[BASE/"action_order"/m/f"{p}_{j:03}.json"
            for p in ("grid","again") for j in range(117)],expected=631*26)
        add("prior_proposal",m,[BASE/"earlier"/f"{m}_{j}.json" for j in range(17)])
    recovered=load(BASE/"recordings"/"recovered.json")["records"]
    cells=Counter((r["tier"],r["detail"]) for r in recovered)
    for m in ("q7","m7"):
        add("recovered_changes",m,[PHASE/f"recovered_{m}_changes.json"] if max(cells.values(),default=0)>1 else [])
    for m in SMALL:
        files=[PHASE/f"recovered_{t}_{d}_{v}_{m}_single.json" for (t,d),n in cells.items() if n>1 for v in ("full","bm1")]
        add("recovered_orders",m,files,"fp32",layout="single",expected=sum(v*4 for v in cells.values() if v>1))
    exports=load(PHASE/"export_frame.json")["records"]
    cells=Counter((r["source"],r["tier"],r["detail"]) for r in exports)
    for m in ("q7","m7"):
        add("exports_changes",m,[PHASE/f"exports_{m}_change.json"] if max(cells.values(),default=0)>1 else [])
    for m in SMALL:
        files=[PHASE/f"exports_{s}_{t}_{d}_{v}_{m}_single.json" for (s,t,d),n in cells.items()
               if n>1 for v in ("full","bm1")]
        add("exports_orders",m,files,"fp32",layout="single",expected=sum(v*4 for v in cells.values() if v>1))
    forms = ["canonical", *[f"f{i:03}" for i in range(144)], "repeat", "reorder"]
    for m in ("q7", "m7"):
        add("shared_screen",m,[BASE/"shared_screen"/f"{m}_{name}.json" for name in forms],expected=89523)
    add("shared_screen","ll8",[BASE/"shared_screen"/"ll8.json"],"q4_k_m",expected=333)
    add("later_candidates","q1",[BASE/"relevance"/f"{s}_{o}.json" for s in ("mono","excel")
                                  for o in ("ABCD","DCBA")], expected=2012)
    assert len(set((r["study"],r["model"]) for r in rows))==len(rows)
    return rows


# Group related work before writing any public file. In particular, adding up
# third-opinion requests for an early small screen can narrow withheld counts.
# Keep the raw inventory in memory only. No pooled row includes a verdict.
POOLS = {
    "early_reading": set("pilot_screen pilot_ref pilot_reader pilot_attribute pilot_neighbors "
                         "transfer_screen transfer_ref transfer_reader transfer_attribute".split()),
    "other_coding": set("outside_extremes trajector_operations recovered_changes recovered_orders "
                        "exports_changes exports_orders".split()),
    "direct_chat": {"direction_direct", "limit_direct"},
}


def release_rows(rows):
    by_stage = {stage:key for key, group in POOLS.items() for stage in group}
    assert len(by_stage) == sum(map(len,POOLS.values()))
    assert not set(by_stage).intersection(POOLS)
    assert all(stage in {r["study"] for r in rows} for stage in by_stage)
    block = {}
    for r in rows:
        assert set(r) == set(FIELDS)
        assert all(type(r[k]) is int and r[k]>=0 for k in FIELDS[3:])
        assert r["rows"] == r["evaluations"] + r["skipped"]
        assert r["tokens"] >= r["evaluations"]
        name, m, fmt = r["study"], r["model"], r["format"]
        if name in by_stage:
            name = by_stage[name]
            if name != "direct_chat":
                m = "pooled"
        tag = (name, m, fmt)
        if tag in block:
            assert name in POOLS
        else:
            block[tag] = Counter()
        block[tag].update({field:r[field] for field in FIELDS[3:]})
    public = [dict(study=name, model=m, format=fmt, **counts)
              for (name,m,fmt),counts in sorted(block.items())]
    for fmt in ("bf16","fp32","q4_k_m"):
        for field in FIELDS[3:]:
            assert sum(t[field] for t in public if t["format"] == fmt) == sum(
                           t[field] for t in rows if t["format"] == fmt)
    assert all(t["format"] in ("bf16","fp32","q4_k_m") and t["evaluations"] >= 100
               and t["skipped"] != 1 and t["generated"] != 1 for t in public)
    assert all(t["study"] not in by_stage for t in public)
    return public


def main():
    if not __debug__:
        raise SystemExit("Verification requires Python assertions.")
    rows=release_rows(collect())
    with (ROOT/"results"/"compute_ledger.csv").open("w",encoding="utf8",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=FIELDS,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for fmt in sorted(set(r["format"] for r in rows)):
        print(fmt,{k:sum(r[k] for r in rows if r["format"]==fmt) for k in FIELDS[3:]})


if __name__=="__main__":
    main()
