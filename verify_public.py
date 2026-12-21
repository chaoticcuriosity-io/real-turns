"""Offline, standard-library checks on the public tables. No access to private inputs."""
import csv
from collections import Counter
import hashlib
from itertools import permutations
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
TABLES = ROOT/"results"


def require(condition, what):
    if not condition:
        raise ValueError(what)


def table(stem, **where):
    with (TABLES / (stem+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in where.items())]


def one(stem, **where):
    rows = table(stem,**where)
    require(len(rows)==1, "Expected one aggregate in " + stem)
    return rows[0]


def count(r,k):
    return int(r[k])


def sumcols(r,cols):
    return sum(count(r,c) for c in cols.split())


def check_visible_material():
    lock = json.loads((ROOT/"lock.json").read_text(encoding="utf-8-sig"))
    checked = 0
    for name, expected in lock["files"].items():
        if name.startswith("private/"):
            continue
        data = (ROOT/name).read_bytes().replace(b"\r\n",b"\n").removeprefix(b"\xef\xbb\xbf")
        require(hashlib.sha256(data).hexdigest()==expected,"Pilot lock mismatch in "+name)
        checked += 1
    require(checked == 14, "Pilot code inventory")
    for f in TABLES.iterdir():
        require(f.suffix in (".csv",".svg"),"Unexpected results format")
        txt = f.read_text(encoding="utf-8-sig")
        require(not re.search(r"[0-9a-f]{18}|https?://(?!www.w3.org)|@|[A-Za-z]:\\",txt),"Review export "+f.name)
        if f.suffix==".svg":
            ElementTree.fromstring(txt)
            continue
        rows = list(csv.reader(txt.splitlines()))
        require(len(rows)>1 and len(set(rows[0]))==len(rows[0]),"Empty table or duplicate fields "+f.name)
        for row in rows:
            require(len(row)==len(rows[0]) and all(re.fullmatch(
                r"(?:[a-zA-Z_][a-zA-Z_0-9]*|-?\d+(?:\.\d+)?|)",v) for v in row),"Cell schema "+f.name)
    for f in [*ROOT.glob("*.md"),*(ROOT/"protocols").glob("*.md")]:
        for target in re.findall(r"\]\(([^)\s]+)\)",f.read_text(encoding="utf-8-sig")):
            if target.startswith(("https://","http://","#")):
                continue
            dest=(f.parent/unquote(target.split("#")[0])).resolve()
            require(dest.is_relative_to(ROOT) and dest.exists(),f"Broken relative link {f.name} -> {target}")
    for template in ("review.html","audit.html"):
        data=(ROOT/template).read_text(encoding="utf-8-sig")
        require(data.count("__PRIVATE_B64__")==1 and not re.search(
            r"innerHTML|document\.write|eval\(|fetch\(|https?:|sendBeacon",data),"Review template")
    print("Public lock, tabular schemas, SVG parsing, unfilled templates and relative links passed.")


def pilot():
    base = dict(source="pi", split="test", tier="clean", kind="tool")
    for v,hits in dict(bm1=28,scope=29,bm3=52,union=82,full=82,latest=82).items():
        r=one("recency",view=v,**base)
        require((int(r["n"]),int(r["sessions"]),int(r["hits"]))==(82,29,hits),"Pilot retention")
    r=one("primary",view="bm1",**base)
    require((int(r["n"]),int(r["unresolved"]),int(r["retained"]))==(4,4,0),"Pilot abstentions")
    order_set={"".join(order) for order in permutations("ABCD")}
    for model, high, repeat in (("q1",82,82),("phi",57,59)):
        data=table("answer_order",model=model)
        require(len(data)==24 and {r["order"] for r in data}==order_set,"Original order set")
        require(max(int(r["full_flags"]) for r in data)==high and min(int(r["full_flags"]) for r in data)==0,
                "Pilot extreme alarm counts")
        require(sorted(int(r["full_fp32_extreme"]) for r in data if r["full_fp32_extreme"])==[0,repeat],
                "Single-case repeats")
        for view in ("full","bm1"):
            rows=table("transfer_factorial",reader=model,view=view)
            joint=Counter((r["conflict_letter"],r["conflict_position"]) for r in rows)
            require(len(rows)==96 and len(joint)==16 and set(joint.values())=={6},"Crossed panel balance")
            for r in rows:
                require(r["meanings"].index("B")+1==int(r["conflict_position"]) and
                    r["conflict_letter"]=="BCDA"[int(r["rotation"])],"Remapping")
                require(sumcols(r,"n excluded")==82,"Factorial coverage")
            d=one("transfer_decomposition",reader=model,view=view)
            require(abs(sum(float(d[k]) for k in ("label_rotation","conflict_position",
                    "interaction","remaining_order"))-1)<1e-6,"Variance decomposition")
        rows=table("transfer_paired",reader=model)
        diff=[int(r["added"])-int(r["lost"]) for r in rows]
        require((min(diff),max(diff))==({"q1":(-9,30),"phi":(-13,36)}[model]),"Evidence comparison range")
        for r in rows:
            a,b=(one("transfer_factorial",reader=model,view=v,rotation=r["rotation"],meanings=r["meanings"])
                 for v in ("full","bm1"))
            require(int(b["flags"])-int(a["flags"])==int(r["added"])-int(r["lost"]),"Paired alert accounting")
    require(sum(int(r["n"]) for r in table("chat"))==30 and sum(int(r["follow"]) for r in table("chat"))==28,
            "Separate chat observation")
    print("Pilot, 24-order sweep, 96-format design, remapping and paired contrast identities passed.")


def transfer():
    for key,n,expected in (("mono",29,[(0,29),(1,25)]),("excel",135,[(1,135),(5,106)])):
        for model,extremes in zip(("q1","phi"),expected):
            r=one("transfer_primary",project=key,reader=model)
            low, high=int(r["low_flags"]),int(r["high_flags"])
            require((low,high)==extremes and sumcols(r,"n excluded")==n,"Transfer counts")
            delta=high-low
            require(delta==int(r["added"])-int(r["lost"]) and abs(delta/n-float(r["delta"]))<1e-6,"Paired delta")
            require(0<float(r["lower_9875"])<=float(r["delta"])<=float(r["upper_9875"])<=1,"Interval bounds")
            for side in ("low","high"):
                t=one("transfer_thresholds",project=key,reader=model,order=r[side+"_order"])
                require(int(t["p25"])>=int(t["p50"])>=int(t["p75"]) and t["p50"]==r[side+"_flags"],
                        "Threshold sensitivity")
            for row in table("transfer_allocation",project=key,reader=model):
                q=math.ceil(n/5)
                require(int(row["review"])==q==sumcols(row,"shared replacements"),"Selection overlap")
                require(abs(int(row["shared"])/(q+int(row["replacements"]))-float(row["jaccard"]))<1e-6,"Jaccard")
        s=one("transfer_scope_primary",source=key,kind="tool",view="full")
        require(s["unresolved"]==s["n"] and int(s["n"])==(2 if key=="mono" else 8),"Reference attrition")
        for kind in ("tool","text"):
            for g in table("transfer_audit",project=key,kind=kind):
                require(sumcols(g,"absent censored shown")==int(g["n"]),"Audit coverage")
                if g["stratum"]=="probability":
                    require(int(g["n"])==50 and math.isclose(float(g["inclusion_probability"]),50/int(g["frame"]),abs_tol=1e-7),
                            "Inclusion probabilities")
                else:
                    require(not g["inclusion_probability"],"Separate enriched review")
    print("Prospective paired rates, intervals, budget overlap, unresolved cases and sampling probabilities passed.")


def budget_and_sources():
    reports=table("balance_policies")
    require(len(reports)==60,"Budget family size")
    for row in reports:
        k=row["design"]
        g={f:row[f] for f in ("project","reader","view")}
        count_p=int(row["policies"])
        expected={"canonical":1,"reverse_pair":1,"uniform_one":96,
                  "uniform_four":math.comb(96,4),"balanced_four":24*6**4}[k]
        require(count_p==expected,"Enumeration size")
        hist=table("balance_histogram",design=k,**g)
        require(sum(int(r["policies"]) for r in hist)==count_p,"Subset histogram total")
        slots=sum(int(r["replacements"])*int(r["policies"]) for r in hist)
        require(slots==int(row["total_replaced"]),"Subset histogram first moment")
        require(abs(slots/count_p-float(row["mean_slots"]))<1e-6,"Mean review replacements")
        if k.endswith("_four"):
            tie=one("balance_ties",design=k,**g)
            require(int(tie["total_min"])<=slots<=int(tie["total_max"]),"Worst and best tie bounds")
            require(tie["boundary_ties"]==row["boundary_ties"],"Cutoff tie count")
    for r in table("balance_contrast"):
        g={f:r[f] for f in ("project","reader","view")}
        b=one("balance_policies",design="balanced_four",**g)
        u=one("balance_policies",design="uniform_four",**g)
        delta=float(b["mean_slots"])-float(u["mean_slots"])
        require(abs(delta-float(r["slot_difference"]))<2e-6,"Four-call paired difference")
        require(abs(delta/int(r["slots"])-float(r["fraction_difference"]))<2e-6,"Four-call fraction")
        hi=one("balance_ties",design="balanced_four",**g)
        lo=one("balance_ties",design="uniform_four",**g)
        require(float(hi["maximum_mean"])<float(lo["minimum_mean"]),"Tie finding")
    src={r["outcome"]:int(r["n"]) for r in table("outside_flow",source="openhands",stage="exploratory_null_mapping")}
    require(src["received"]==src["missing_id"]+src["time_sequence"]+src["eligible_stream"],"OpenHands streams")
    require(src["followup"]==sum(src[k] for k in ("no_call_at_end","no_call_before_user","censor_first_privacy",
           "censor_first_unsupported","censor_first_opaque","continuous_n","older_gap_n","matching_prefix")),
           "OpenHands follow-up censoring")
    for r in table("outside_primary"):
        require(int(r["high_flags"])-int(r["low_flags"])==int(r["added"])-int(r["lost"]),"Outside pairs")
        require(bool(r["lower_9875"])==(int(r["components"])>=10),"Small-group suppression")
    print("Every four-call allocation histogram, mean, tie bound and additional source flow passed.")


def checksums():
    file=ROOT/"SHA256SUMS"
    if not file.exists():
        return
    entries=file.read_text(encoding="utf8").splitlines()
    for entry in entries:
        digest,name=entry.split("  ",1)
        f=(ROOT/name).resolve()
        require(f.is_relative_to(ROOT) and f.is_file() and not name.startswith(("private/",".git/")),
                "Unsafe integrity manifest entry")
        require(hashlib.sha256(f.read_bytes()).hexdigest()==digest,"Release byte mismatch in "+name)
    print(len(entries),"release files match the checksum manifest.")


def main():
    check_visible_material()
    pilot()
    transfer()
    budget_and_sources()
    checksums()
    print("Offline checks passed. These do not reconstruct private records or adjudicate any proposal.")


if __name__=="__main__":
    main()
