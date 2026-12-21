"""Rebuild interactive figures from the public CSVs. No private inputs."""
import csv
from itertools import permutations, product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
MEANINGS = "ABCD"
ORDERS = ["".join(p) for p in permutations(MEANINGS)]
CYCLIC = [MEANINGS[i:] + MEANINGS[:i] for i in range(4)]
READERS = ("q1", "phi")


def rows(filename):
    with (ROOT/"results"/(filename+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def original():
    data = []
    for r in rows("answer_order"):
        fp32 = r["full_fp32_extreme"]
        assert r["model"] in READERS and r["order"] in ORDERS
        data.append([r["model"], r["order"], int(r["full_flags"]), int(r["bm1_flags"]),
            int(fp32) if fp32 else None])
    assert len(data) == len({tuple(t[:2]) for t in data}) == 48
    return data


def matrix():
    complete = (ROOT/"results/menu_conditions.csv").is_file()
    source = "menu_conditions" if complete else "transfer_factorial"
    projects = {"pilot":82}
    if complete:
        projects.update(mono=29,excel=135)
    assignments = CYCLIC + [m for m in ORDERS if m not in CYCLIC] if complete else CYCLIC
    scores = {}
    for r in rows(source):
        if r["reader"] not in READERS and not complete:
            continue
        k = r.get("project","pilot")
        n = projects[k]
        a = r["assignment"] if complete else CYCLIC[int(r["rotation"])]
        o = r["meanings"]
        assert a in assignments and o in ORDERS
        assert a[1] == r["conflict_letter"] and o.index("B")+1 == int(r["conflict_position"])
        assert n == int(r["n"]) and int(r["excluded"]) == 0
        key = k,r["reader"],a,o,r["view"]
        num = int(r["alarms" if complete else "flags"])
        assert key not in scores and 0 <= num <= n
        scores[key] = num
    changes = {}
    for r in rows("menu_changes" if complete else "transfer_paired"):
        if r["reader"] not in READERS and not complete:
            continue
        k = r.get("project","pilot")
        a = r["assignment"] if complete else CYCLIC[int(r["rotation"])]
        key = k,r["reader"],a,r["meanings"]
        f,t = (scores[key+(v,)] for v in ("full","bm1"))
        added = int(r["top_only"] if complete else r["added"])
        lost = int(r["full_only"] if complete else r["lost"])
        assert key not in changes and projects[k] == int(r["n"])
        assert t-f == added-lost and 0 <= added <= t and 0 <= lost <= f and f+added <= projects[k]
        if complete:
            assert f-lost == int(r["both"]) and projects[k]-f-added == int(r["neither"])
        changes[key] = [added,lost]
    assert len(changes)*2 == len(scores)
    result = dict(source=source,projects=projects,assignments=assignments,orders=ORDERS,panels={})
    for k,m in product(projects,READERS):
        result["panels"][k+"_"+m] = [
            [scores[k,m,a,o,v] for v in ("full","bm1")] + changes[k,m,a,o] for a,o in product(assignments,ORDERS)]
    assert len(scores) == 2 * sum(map(len,result["panels"].values()))
    return result


def coverage():
    """Pass only the project-level count grid and three fixed paired contrasts."""
    src = rows("nest_curve")
    paired = rows("nest_doubling")
    result = {}
    for k,n in dict(pi=65,mono=19,excel=103).items():
        project = result[k] = dict(n=n,policies={},pairs={})
        for m in ("lexical","recency","newest","prefix"):
            grid = [r for r in src if r["source"]==k and r["selector"]==m]
            assert [int(r["cap"]) for r in grid] == list(range(1,513))
            assert all(int(r["n"])==n for r in grid)
            project["policies"][m] = [[int(r[v]) for v in ("latest","tokens","messages","any","full")] for r in grid]
            changes = [r for r in paired if r["source"]==k and r["selector"]==m]
            assert [int(r["low"]) for r in changes] == [64,128,256]
            project["pairs"][m] = [[int(r[v]) for v in ("gained_latest","lost_latest","lost_content","fewer")]
                                   for r in changes]
        a = project["policies"]
        assert [t[0] for t in a["newest"]] == [t[0] for t in a["recency"]]
    return result


def thresholds():
    result={}
    grid=rows("threshold_grid")
    for r in rows("transfer_primary"):
        key=r["project"]+"_"+r["reader"]
        records=[z for z in grid if z["project"]+"_"+z["reader"]==key]
        assert [int(x["cutoff_pct"]) for x in records]==list(range(101))
        result[key]=dict(n=int(r["n"]),orders=[r["low_order"],r["high_order"]],
                         counts=[[int(x["low"]),int(x["high"])] for x in records])
    return result


def build(check=False):
    for name,key,data in [("counts","ORDER_COUNTS",original()),("matrix","ALARM_MATRIX",matrix()),
                           ("coverage","TURN_COVERAGE",coverage()),("cutoffs","THRESHOLDS",thresholds())]:
        path = ROOT/"docs"/(name+".js")
        payload = json.dumps(data,separators=(",",":"),allow_nan=False)
        content = "// Generated by display_data.py from published counts.\nwindow."+key+"="+payload+";\n"
        if check:
            if path.read_text(encoding="utf8") != content:
                raise ValueError("Stale asset " + path.name)
        else:
            path.write_text(content,encoding="utf8",newline="\n")
    print("Public figures checked against the source tables." if check else "Rebuilt public figure data.")


if __name__ == "__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check to verify committed assets.")
    build(bool(sys.argv[1:]))
