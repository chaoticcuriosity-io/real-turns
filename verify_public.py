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
    import public_counts, paired_release
    pairing=paired_release.run(TABLES)
    require(pairing==dict(adjacent_edges=1806,adjacent_effects=36,constraint_paired=2,
                           constraint_repeat=12,fidelity_coverage=230,fidelity_primary=81,
                           fidelity_selection=324,fidelity_views=87,larger_transitions=10,prior_changes=84),
            "Paired disclosure coverage")
    protected=public_counts.run(TABLES, False)
    require(protected==dict(mentions_coverage=45,mentions_pairs=3,primary=36,recency=12,
                            screening=2,sensitivity=30,trajector_sample=1,
                            transfer_scope_primary=24,transfer_scope_screening=1,windows=2),
            "Expected disclosure-control coverage")
    for r in table("recency"):
        if int(r["sessions"])>1 and int(r["n"])-int(r["largest_session"])<=1:
            require(not any(r[x] for x in "session_mean loo_low loo_high lo hi".split()),"Session complement")
    for r in table("sensitivity"):
        if int(r["n"])<=13:
            require(not any(list(r.values())[list(r).index("flags"):]),"Small group coverage across views")
    for src in ("primary","transfer_scope_primary"):
        for r in table(src):
            if r["review_n"]=="1":
                require(not r["surfaced"],"Single review slot")
            if r["resolved_evidence_sets"]=="1":
                require(not r["complete_set"],"One linked set")
            if "1" in (r["consistent"],r["unresolved"],r["conflicts"]):
                require(not any(r[x] for x in "assessable_AB issued_AB consistent_flagged unresolved_flags missed".split()),
                        "Single reference group")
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
        exponent_fields={"scores":"mean_error mse","moments":"full bm1 change midpoint product mean_product covariance full_bias bm1_bias",
                         "projection":"full_gain bm1_gain full_vs_separate bm1_vs_separate"}
        measurement=re.fullmatch(r"adjustment_(?:extra_)?(moments|scores|projection)",f.stem)
        precise=set(exponent_fields[measurement[1]].split()) if measurement else set()
        require(precise<=set(rows[0]),"Missing measurement column")
        for j,row in enumerate(rows):
            require(len(row)==len(rows[0]),"Cell count "+f.name)
            for k,v in zip(rows[0],row):
                if j and f.stem=="state_differences" and k in ("aligned_band","crossed_band"):
                    require(v in {"0_10","10_25","25_50","50_75","75_90","90_100"},
                            "Only registered positive-share bands")
                elif j and k in precise:
                    require(re.fullmatch(r"-?\d\.\d{15}e[+-]\d{2}",v) and abs(float(v))<=4,
                            "Scientific measurement format "+f.name)
                else:
                    require(re.fullmatch(r"(?:[a-zA-Z_][a-zA-Z_0-9]*|-?\d+(?:\.\d+)?|)",v),"Cell schema "+f.name)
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


def stages(name):
    tab=table(name)
    result={r["stage"]:int(r["n"]) for r in tab}
    require(len(tab)==len(result),"Unique stages in "+name)
    return Counter(result)


def confusion(r):
    n=count(r,"n")
    require(sumcols(r,"observed_failures observed_matches")==n==sumcols(r,"definite unresolved"),"Classes")
    require(sumcols(r,"AA AB AC AD")==count(r,"observed_matches"),"Correct-direction row")
    require(sumcols(r,"BA BB BC BD")==count(r,"observed_failures"),"Failure row")
    require(sumcols(r,"AA BB")==count(r,"correct")==sumcols(r,"correct_and_visible correct_missing"),"Hits")
    require(sumcols(r,"AB BA")==count(r,"incorrect_definite") and r["AB"]==r["false_alarms"],"Alarms")
    require(r["BB"]==r["detected_failures"] and sumcols(r,"BA BC BD")==count(r,"missed_failures"),"Misses")
    require(sumcols(r,"AC AD BC BD")==count(r,"unresolved"),"Unresolved class")
    require(count(r,"correct_and_visible")<=count(r,"retained")<=n,"Visible support")
    require(sumcols(r,"correct_missing missing_unresolved retained")<=n,"Missing support")
    if r["reader"]=="grammar":
        require(r["correct"]==r["retained"] and count(r,"incorrect_definite")==0,"Rule comparator")
    if r["reader"]=="constant":
        require(r["AA"]==r["observed_matches"] and r["BA"]==r["observed_failures"],"Constant comparator")


def direction():
    f=stages("direction_flow")
    require((f["groups"],f["sampled"],f["common"])==(560,558996,162),"Chat draw")
    require(f["matched"]==sum(f[k] for k in ("missing_next","irregular","excluded","tiny",
            "pilot_duplicate","exact_duplicate","near_duplicate","retained")),"Direction attrition")
    require(f["common"]+f["excluded_for_reader"]==f["reader_eligible"]==f["retained"],"Common frame")
    for d,n,s in (("shorter",136,133),("longer",26,26)):
        r=one("direction_observed",direction=d)
        require((count(r,"n"),count(r,"follows"))==(n,s),"Direction observation")
    for r in table("direction_retrieval"):
        require(sumcols(r,"bm1_retained bm1_omitted")==count(r,"n") and
                sumcols(r,"no_overlap with_match_retained")==count(r,"bm1_retained"),"Retrieval ties")
    require(len(table("direction_readers"))==15,"Chat panel")
    for r in table("direction_readers"):
        confusion(r)
        require(count(r,"retained")== (30 if r["view"]=="bm1" else 162),"Measured visibility")
    for r in table("direction_paired",pool="paired"):
        k="correct_and_visible" if count(r,"require_evidence") else "correct"
        c=[count(one("direction_readers",reader=r["reader"],view=r[h]),k) for h in ("baseline","alternative")]
        diff=count(r,"added")-count(r,"lost")
        require(c[1]-c[0]==diff and abs(float(r["delta"])-diff/count(r,"n"))<1e-6,"Direction pairs")
    for r in table("direction_quality"):
        require(sumcols(r,"included over_budget")==count(r,"eligible"),"Chat prompt counts")
    print("Chat draw, denominators, confusion matrices, grounded hits and paired outcomes passed.")


def linkage():
    a=stages("linkage_inventory")
    require(a["sessions"]==635886==a["account_user"]+a["account_other"]+a["account_unknown"],"Session frame")
    require(a["tasks"]==353432==sum(a[k] for k in ("task_duplicate","task_gap","singleton","followups")),"Task frame")
    for prefix in ("time_","pair_","logs_"):
        require(sum(v for k,v in a.items() if k.startswith(prefix))==a["followups"]==106583,"Pair attrition")
    f=stages("linkage_coverage")
    require(f["event_rows"]==3600000 and f["partitions"]==24,"Event sample")
    require(sum(f[k] for k in ("n","boundary","repeated","bad_start","gap"))==f["distinct_sessions"],"Interior blocks")
    for r in table("linkage_proposals"):
        require(sumcols(r,"n boundary repeated bad_start gap")==count(r,"candidate"),"Block exclusions")
        require(sumcols(r,"unparsed absent multiple missing_id unclear_role identified")==count(r,"n"),"Earliest marker")
        require(count(r,"tool_link")<=count(r,"id_link")<=count(r,"identified"),"Event joins")
        require(bool(r["lower95"])==(count(r,"partitions")>=10),"File bootstrap condition")
        if count(r,"n"):
            require(abs(float(r["fraction"])-count(r,"identified")/count(r,"n"))<1e-6,"Marker fraction")
    strict=one("linkage_proposals",frame="user_ordered_both")
    require((count(strict,"n"),count(strict,"identified"),count(strict,"tool_link"))==(4798,4455,1),"Strict linkage")
    t=table("linkage_role")
    for r in t:
        require(sumcols(r,"user_marker no_marker")==count(strict,r["state"]),"Role by marker")
    require(sum(count(r,"user_marker") for r in t)==count(strict,"user_before_or_at"),"Role count")
    z=one("linkage_alternative",grouping="all")
    require(z["n"]==strict["identified"] and z["original_tool"]==strict["tool_link"],"Alternate projection frame")
    for r in table("linkage_alternative"):
        require(sumcols(r,"original alternate neither")==sumcols(r,"n both"),"Alternative-key union")
    p=stages("presence_inventory")
    require(p["partitions"]==505 and p["event_rows"]==75631136,"Log index census")
    require(p["session_keys_with_rows"]+p["orphan_keys"]==p["distinct_event_keys"],"Distinct event keys")
    for k,v in [("log_found",a["log_found"]),("has_rows",p["session_keys_with_rows"])]:
        require(sum(count(r,"sessions") for r in table("presence_flags") if int(r[k]))==v,"Log availability")
    require(sum(count(r,"sessions") for r in table("presence_flags"))==a["sessions"],"All metadata keys")
    for r in table("presence_pairs"):
        require(sumcols(r,"both only_prior only_current neither")==count(r,"n"),"Pair key census")
    require(count(one("presence_pairs",frame="user_ordered_both"),"n")==a["valid_user"],"Chronology check")
    print("Session census, task sequences, marker projection, role overlap and key linkage passed.")


def chat_menu():
    for r in table("direction_menu_ranges"):
        fields={k:r[k] for k in ("reader","view")}
        cells=table("direction_menu_cells",**fields)
        require(len(cells)==len({(x["rotation"],x["meanings"]) for x in cells})==96,"Chat factorial")
        for k in [k[4:] for k in r if k.startswith("min_")]:
            nums=[count(z,k) for z in cells]
            require((min(nums),max(nums))==(count(r,"min_"+k),count(r,"max_"+k)),"Direction menu ranges")
        for z in [*cells,*table("direction_menu_controls",**fields)]:
            require(sumcols(z,"coverage unresolved")==count(z,"n") and
                    sumcols(z,"detected false_alarms")==count(z,"flags"),"Chat choice identity")
            require(count(z,"grounded_correct")<=count(z,"correct")<=count(z,"coverage"),"Chat coverage")
            require(count(z,"grounded_surfaced")<=count(z,"surfaced")<=count(z,"failures"),"Chat queue")
            require(count(z,"slots")==math.ceil(count(z,"n")/5),"Chat queue size")
        for z in table("direction_menu_rank",**fields):
            expected=31104 if z["design"]=="balanced_four" else math.comb(96,4)
            bins=table("direction_menu_histogram",design=z["design"],**fields)
            require(count(z,"policies")==expected==sum(count(v,"policies") for v in bins),"Chat budget policies")
            total=sum(count(v,"surfaced")*count(v,"policies") for v in bins)
            require(total==count(z,"total_surfaced") and abs(total/expected-float(z["mean_surfaced"]))<1e-6,
                    "Chat budget hits")
            require(count(z,"total_grounded")<=total,"Grounded selection")
    require(len(table("direction_menu_ties"))==36,"Cutoff analysis count")
    for row in table("direction_menu_ties"):
        require(count(row,"minimum")<=count(row,"actual")<=count(row,"maximum"),"Direction tie extrema")
        if row["design"] in ("canonical","reverse_pair","all"):
            c=one("direction_menu_controls",reader=row["reader"],view=row["view"],design=row["design"])
            require(count(row,"actual")==count(c,"surfaced"),"Control selection")
        if row["design"].endswith("_four"):
            z=one("direction_menu_rank",reader=row["reader"],view=row["view"],design=row["design"])
            require(row["policies"]==z["policies"] and row["actual"]==z["total_surfaced"],"Four-call yield")
    for row in table("direction_menu_repeat"):
        fields={k:row[k] for k in ("reader","view")}
        a=one("direction_readers",**fields)
        b=one("direction_menu_controls",design="reverse_pair",**fields)
        require(count(row,"before")==sumcols(a,"false_alarms detected_failures"),"Initial flags")
        require(row["after"]==b["flags"] and row["after_yield"]==b["surfaced"],"Recomputed flags")
    print("Direction display ranges, ranked counts, cutoff bounds, numerical repeats and subset histograms passed.")


def selection_costs():
    curves=table("nest_curve")
    require(len(curves)==len({(r["source"],r["selector"],r["cap"]) for r in curves})==6144,
            "Token cap grid")
    require(len(table("evidence_costs"))==45,"Budget rows")
    for src,n in dict(pi=65,mono=19,excel=103).items():
        for sel in ("lexical","recency","newest","prefix"):
            series={count(r,"cap"):r for r in curves if r["source"]==src and r["selector"]==sel}
            require(set(series)==set(range(1,513)),"Complete cap range")
            for i,r in series.items():
                require(count(r,"n")==n and 0<=count(r,"tokens")<=i*n,"Content cap")
                require(0<=count(r,"full")<=count(r,"latest")<=count(r,"any")<=n,"Evidence coverage")
                require(count(r,"latest")<=count(r,"could_fit_latest")<=n,"Feasible recency")
                if sel in ("recency","newest"):
                    require(r["latest"]==r["could_fit_latest"],"Newest-turn guarantee")
                if i>1 and sel=="prefix":
                    require(all(count(r,k)>=count(series[i-1],k) for k in ("messages","tokens","any","latest","full")),
                            "Nested ranking prefix")
                if i in (64,128,256,512) and sel!="prefix":
                    z=one("evidence_costs",source=src,selector=sel,budget=i)
                    require(all(r[x]==z[x] for x in ("latest","tokens","messages","n")),"Content cost endpoints")
                    require(count(z,"empty")+count(r,"any")==n and z["fits_full"]==z["selected_full"]==r["full"],
                            "Full selection")
                    require(count(z,"overlong_latest")+count(r,"could_fit_latest")==n,"Feasibility")
            if sel!="prefix":
                t=one("evidence_costs",source=src,selector=sel,budget="two")
                require(count(t,"messages")==2*n and count(t,"empty")==0,"Two-message accounting")
            a=one("nest_adjacent",source=src,selector=sel)
            require(count(a,"comparisons")==511*n and count(a,"gained_latest_steps")-count(a,"lost_latest_steps")==
                    count(series[512],"latest")-count(series[1],"latest"),"Adjacent-step reconciliation")
            for k in ("lost_content","lost_latest","gained_latest","gained_content","fewer"):
                require(0<=count(a,k+"_proposals")<=min(n,count(a,k+"_steps"))<=n,"Distinct proposals")
            if sel in ("recency","newest","prefix"):
                require(count(a,"lost_latest_steps")==0,"Recency loss under priority")
            if sel=="prefix":
                require(count(a,"lost_content_steps")==0,"Loss under a nested prefix")
            for low in (64,128,256):
                b=one("nest_doubling",source=src,selector=sel,low=low)
                require(count(b,"high")==2*low and b["low_latest"]==series[low]["latest"] and
                        b["high_latest"]==series[2*low]["latest"],"Doubling endpoints")
                require(count(b,"high_latest")-count(b,"low_latest")==count(b,"gained_latest")-count(b,"lost_latest"),
                        "Gain and loss accounting")
                require(b["lost_latest"]==b["loss_fits"]==b["admitted_higher"] and
                        sumcols(b,"same gained_content")==n,"Displacement check")
    print("Content budgets, 6,144 selector-cap rows, nesting and paired turn losses passed.")


def larger_readers():
    labels="ABCD"
    full=("ABCD","DCBA","ACDB","BDAC","ADCB","CABD")
    require(len(table("larger_conditions"))==64 and len(table("larger_transitions"))==16,"Larger design")
    for model in ("q32","ll70"):
        for proj,n in dict(mono=29,excel=135).items():
            base=dict(project=proj,reader=model)
            z=one("larger_contrast",**base)
            require(sumcols(z,"n excluded")==n and sumcols(z,"letter_only word_only both neither")==count(z,"n"),
                    "Matched stability panel")
            delta=count(z,"word_only")-count(z,"letter_only")
            require(abs(delta/count(z,"n")-float(z["word_minus_letter"]))<1e-6,"Interface contrast")
            for interface in ("letter","word"):
                scope=dict(**base,interface=interface)
                c={r["variant"]:r for r in table("larger_conditions",**scope)}
                require(set(c)=={*full,"bm1","repeat"},"Variants")
                for r in c.values():
                    require(count(r,"planned")==n==sumcols(r,"invalid valid") and
                            sum(count(r,x) for x in labels)==count(r,"valid"),"Valid verdicts")
                st=one("larger_stability",**scope)
                hist=[count(st,"B_in_"+str(i)) for i in range(7)]
                require(sumcols(st,"n excluded")==n and sum(hist)==count(st,"n"),"Stability coverage")
                require(sum(hist[1:6])==count(st,"varies_alarm")<=count(st,"varies_verdict") and
                        sum(hist[1:])==count(st,"any_B")<=count(st,"any_AB") and hist[6]==count(st,"always_B"),
                        "Six-order alarms")
                if count(st,"n")==n:
                    require(sum(j*t for j,t in enumerate(hist))==sum(count(c[k],"B") for k in full),
                            "Full-panel alarm distribution")
                    if count(z,"n")==n:
                        require(count(st,"varies_alarm")==count(z,"both")+count(z,interface+"_only"),"Discordance")
                for which in ("bm1","repeat"):
                    r=one("larger_transitions",other=which,**scope)
                    require(sumcols(r,"pairs excluded")==n and 0<=count(r,"changed")<=count(r,"pairs"),
                            "Transition denominator")
                    if not r["AA"]:
                        require(not any(r[x+y] for x in labels for y in labels),"Larger matrix suppression")
                        if r["added"]:
                            require(sumcols(r,"added lost")<=count(r,"changed"),"Larger alarm counts")
                        continue
                    require(sum(count(r,x+y) for x in labels for y in labels)==count(r,"pairs"),"Transition total")
                    require(sum(count(r,x+y) for x in labels for y in labels if x!=y)==count(r,"changed") and
                            sumcols(r,"AB CB DB")==count(r,"added") and sumcols(r,"BA BC BD")==count(r,"lost"),
                            "Paired changes")
                    if count(r,"pairs")==n:
                        for x in labels:
                            require(sum(count(r,x+y) for y in labels)==count(c["ABCD"],x) and
                                    sum(count(r,y+x) for y in labels)==count(c[which],x),"Canonical marginals")
    print("Larger-reader panels, six-order counts, paired alarm changes and repeated inputs passed.")


def visibility():
    require([len(table("observability_"+k)) for k in ("validation","resolution","join","bounds")]==[8,12,2,24],
            "Observability table layout")
    for source,original,retained in (("specstory",22486,12098),("swe",7410,4020)):
        z=one("observability_join",source=source)
        require(count(z,"unique_matches")==count(z,"valid")==count(z,"annotated")==retained,
                "One-to-one published episode keys")
        require(all(count(z,k)==0 for k in z if k not in ("source","valid","annotated","unique_matches")),
                "Unexpected join ambiguity")
        s=table("observability_validation",source=source)
        allrows=one("observability_validation",source=source,goal="all")
        require(count(allrows,"valid")==retained and count(allrows,"extracted")==original,"Published counts")
        for field in allrows.keys()-{"source","goal"}:
            require(count(allrows,field)==sum(count(r,field) for r in s if r["goal"]!="all"),"Validation partition")
        for r in s:
            require(sumcols(r,"unrequested intention style")==count(r,"absent_pushback") and
                    sumcols(r,"context action")==count(r,"invisible"),"Missing evidence categories")
            require(sumcols(r,"absent_pushback invisible end contradicted truncated other")==count(r,"rejected")
                    and sumcols(r,"rejected valid")==count(r,"extracted"),"Rejection reasons")
        groups={r["group"]:r for r in table("observability_resolution",source=source)}
        require(count(groups["all"],"episodes")==retained,"Resolution frame")
        for k in groups["all"].keys()-{"source","group","sessions"}:
            require(count(groups["all"],k)==count(groups["scope_union"],k)+count(groups["neither"],k),
                    "Symptom complement")
            require(count(groups["scope_union"],k)==sum(count(groups[g],k) for g in ("only_s3","only_s4","both")),
                    "Symptom union")
        for name,r in groups.items():
            n=count(r,"episodes")
            v=sumcols(r,"RV1 RV2 RV3")
            require(n==sumcols(r,"known unknown unexpected") and v==count(r,"known") and
                    0<count(r,"sessions")<=n and count(r,"unexpected")==0,"Resolution categories")
            require(count(r,"direct_instruction_known")<=min(v,count(r,"direct_scope_or_premature"),
                    count(r,"instruction_component")) and count(r,"direct_scope_or_premature")<=
                    count(r,"scope_or_premature")<=n,"Cause and visibility subsets")
            for name2,num in (("after_pushback",count(r,"RV2")),("either",sumcols(r,"RV2 RV3"))):
                t=one("observability_bounds",source=source,group=name,event=name2)
                require([count(t,k) for k in ("n","visible","observed","missing")]==[n,v,num,n-v],"Bound denominators")
                for key,value in (("conditional",num/v),("lower",num/n),("upper",(num+n-v)/n)):
                    require(abs(float(t[key])-value)<1e-6,"Endpoint arithmetic")
    print("Published episode keys, rejection reasons, overlapping symptoms and unknown-outcome ranges passed.")


def denials():
    require(len(table("denial_signals"))==len(table("denial_paths"))==4 and
            len(table("denial_times"))==10 and len(table("denial_cohort"))==3,"Post-action audit shape")
    for source,expected in (("pi",7),("tc",19),("mono",3),("excel",27)):
        r=one("denial_signals",source=source)
        a=one("denial_paths",source=source)
        require(count(r,"calls")==count(r,"signals")==count(a,"signals")==count(r,"verified")==expected and
                count(r,"overlap")==count(r,"repeat_links")==0,"Signal linkage")
        require(sumcols(r,"actor_only access_only both neither")==expected,"Attribution and access flags")
        require(sumcols(a,"user compaction fork end next_hidden next_visible")==expected,"Post-result event flow")
        require(count(a,"same_representation")<=count(a,"same_operation")<=count(a,"comparable")<=
                min(count(a,"next_visible"),expected-count(a,"original_hidden")),"Comparable actions")
        t=one("denial_times",source=source,window="denial_call_result")
        require(count(t,"n")==expected,"Signal timing coverage")
        if source=="tc":
            continue
        c=one("denial_cohort",source=source)
        n=count(c,"cases")
        require(n==sumcols(c,"none ambiguous error possible_denial result_ok returned")==count(c,"result_ok"),
                "Clean window dispositions")
        for window in ("nominated_update_call","nominated_call_result"):
            require(count(one("denial_times",source=source,window=window),"n")==n,"Window timing")
    for t in table("denial_times"):
        require(sumcols(t,"nonnegative negative missing")==count(t,"n"),"Timestamp disposition")
        values=[t[field+"_seconds"] for field in ("min","median","max")]
        if count(t,"nonnegative")<3:
            require(values==[""]*3,"Small cell timing suppression")
        else:
            require(0<=float(values[0])<=float(values[1])<=float(values[2]),"Timestamp ordering")
    print("Possible denial signals, downstream censoring, event coverage and timing suppression passed.")


def operator_frame():
    inventory=table("operator_inventory")
    require(len(inventory)==2 and sum(count(r,"lines") for r in inventory)==8823,"New source frames")
    require(sum(count(r,"files") for r in inventory)==8 and sum(count(r,"errors") for r in inventory)==2,
            "File and decoding counts")
    for r in inventory:
        require(sumcols(r,"entries censored_tail")==count(r,"lines"),"Decoder cutoff")
        for tag in ("user","tool","text"):
            require(sum(count(r,k) for k in r if k.startswith(tag+"_"))==count(r,tag),"Screen "+tag)
        require(count(r,"broad")==sumcols(r,"broad_known broad_ambiguous broad_unlinked") and
                count(r,"actor_retained")<=count(r,"actor_first")<=count(r,"actor")<=count(r,"broad_known"),
                "Operator result indicators")
    require(len(table("operator_flow"))==8 and len(table("operator_pairs"))==24,"Operator grid")
    for frame in ("continuous","suffix","prefix_continuous","prefix_suffix"):
        tool,note=[one("operator_flow",history=frame,kind=k) for k in ("tool","text")]
        require(tool["followups"]==note["followups"],"Shared followups")
        for r in (tool,note):
            require(sumcols(r,"none ambiguous excluded candidate")==count(r,"followups") and
                    sumcols(r,"earlier duplicate near kept")==count(r,"candidate") and
                    sumcols(r,"A B C")==count(r,"kept")==count(r,"union"),"Operator flow")
        for m in ("q1","phi"):
            for pct in (25,50,75):
                r=one("operator_pairs",history=frame,model=m,threshold_pct=pct)
                require(sumcols(r,"paired excluded")==count(tool,"kept")==0 and
                        sumcols(r,"sessions groups low_flags high_flags added lost ties")==0,
                        "Unobserved comparison remains empty")
    print("Eight operator sessions, syntax exclusions and empty reader panels checked.")


def file_mentions():
    require(len(table("mentions_inventory"))==6 and len(table("mentions_pairs"))==6
            and len(table("mentions_coverage"))==108,"File argument audit grid")
    for project,total in (("pi",82),("mono",29),("excel",135)):
        for m in ("name","path"):
            key=dict(project=project,match=m)
            r=one("mentions_inventory",**key)
            require(count(r,"total")==sumcols(r,"file invalid other shell")==total,"File eligibility")
            n=count(r,"file")
            require(n==sumcols(r,"latest_only older_only both neither")==
                    sumcols(r,"tool_alone tool_and_user user_alone neither_source"),"Resource sources")
            require(sumcols(r,"latest_only older_only both")==count(r,"named")==
                    sumcols(r,"tool_and_user user_alone"),"User mentions")
            require(count(r,"unique_turn")<=count(r,"named") and
                    count(r,"collisions")<=count(r,"names")<=count(r,"paths")<=n,"Distinct names")
            if m=="path":
                name=one("mentions_inventory",project=project,match="name")
                require(count(name,"named")>=count(r,"named") and
                       sumcols(name,"tool_and_user tool_alone")==sumcols(r,"tool_and_user tool_alone"),"Path subset")
            p=one("mentions_pairs",**key)
            require(count(p,"n")<=count(r,"older_only"),"Older comparison size")
            if not p["both"]:
                require(count(p,"n")>0,"Masking of older cells")
            else:
                require(sumcols(p,"both gained lost neither")==count(p,"n")==0,"Empty two-turn comparison")
            for subset,denom in (("all",count(r,"named")),("earlier_only_three",count(p,"n"))):
                views={z["policy"]:z for z in table("mentions_coverage",subset=subset,**key)}
                require(len(views)==9 and all(count(z,"n")==denom for z in views.values()),"Selector inventory")
                if views["full"]["both"]=="":
                    require(denom and (project=="pi" or subset!="all"),"Mention comparison withheld")
                    continue
                require(count(views["full"],"both")==denom,"Mention recall base")
                for v,z in views.items():
                    require(count(z,"n")==denom and count(z,"last_hit")<=count(z,"any_hit")<=denom
                            and count(z,"both")<=min(count(z,"any_hit"),count(z,"has_latest")) and
                            sumcols(z,"any_hit has_latest")-count(z,"both")<=denom,"Mentions retained")
                if subset!="all":
                    require(count(views["bm2"],"any_hit")==sumcols(p,"both lost") and
                            count(views["latest_older"],"any_hit")==count(p,"both"),"Matched retrieval totals")
    print("File arguments, role-specific visibility, literal recall and equal-size comparisons checked.")


def threshold_stress():
    whole=table("threshold_integral")
    require(len(whole)==4 and len(table("threshold_grid"))==404 and len(table("threshold_grouping"))==16,
            "Transfer sensitivity dimensions")
    for r in whole:
        n=count(r,"n")
        kw={k:r[k] for k in ("project","reader")}
        p=one("transfer_primary",**kw)
        require(count(p,"n")==n==sumcols(r,"increased decreased unchanged"),"Threshold participants")
        require(abs(sum(float(r[k+"_length"]) for k in ("positive","equal","negative"))-1)<=2e-8 and
                abs(float(r["high_mean"])-float(r["low_mean"])-float(r["integrated"]))<=2e-8,
                "Integrated score identity")
        require(count(r,"increased")==n and count(r,"min_delta")==0 and float(r["negative_length"])==0,
                "Every individual score increased under the pilot-high order")
        rows=table("threshold_grid",**kw)
        require([count(x,"cutoff_pct") for x in rows]==list(range(101)),"Cutoff grid")
        for i,x in enumerate(rows):
            lo,hi=count(x,"low"),count(x,"high")
            require(0<=lo<=hi<=count(x,"n")==n and count(x,"lost")==0 and
                    hi-lo==count(x,"added")==count(x,"delta")<=count(r,"max_delta"),"Order dominance")
            if i:
                require(all(count(x,k)<=count(rows[i-1],k) for k in ("low","high")),"Nested alarms")
        for k in ("low","high"):
            ref=one("transfer_thresholds",order=p[k+"_order"],**kw)
            require(all(count(ref,"p"+str(j))==count(rows[j],k) for j in (25,50,75)),"Original cutoffs")
            lower=sum(count(x,k) for x in rows[1:])/(100*n)
            require(lower-1e-8<=float(r[k+"_mean"])<=lower+.01000001,"Riemann bounds")
        z={s["grouping"]:s for s in table("threshold_grouping",**kw)}
        require(len(z)==4 and count(z["original"],"components")==count(p,"components"),"Dependence frame")
        for m,g in z.items():
            nc=count(g,"components")
            require(count(z["either"],"components")<=nc<=count(p,"components") and
                    nc*count(g,"largest")>=n and count(g,"delta")==count(rows[50],"delta"),
                    "Coarsened task groups")
            require(0<=float(g["one_low"])<=float(g["equal_weight"])<=float(g["one_high"])<=1 and
                    0<=float(g["delete_low"])<=float(g["mean"])<=float(g["delete_high"])<=1,"Influence bounds")
            require(nc>=10 and 0<=float(g["exact_low"])<=float(g["exact_high"])<=1,
                    "Exact empirical quantiles")
            for key,col in (("low","lower_9875"),("high","upper_9875")):
                prev=g["reported_"+key]
                require((m=="original" and float(prev)==float(p[col])) or (m!="original" and not prev),
                        "Keep original Monte Carlo intervals distinct")
    print("All-score shifts, transfer cutoffs, numerical integration and grouping diagnostics checked.")


def constraints():
    labels="ABCD"
    returns=table("constraint_returns")
    require(len(returns)==32 and sum(count(r,"n") for r in returns)==2624,"Labeled response calls")
    for r in returns:
        require(sumcols(r,"A B C D invalid")==count(r,"n")==sumcols(r,"plain json unparsed"),
                "Disposition and syntax totals")
        require(max(count(r,k) for k in ("incomplete","length_invalid","unparsed"))<=count(r,"invalid"),
                "Invalid responses")
    require(len(table("constraint_paired"))==8 and len(table("constraint_repeat"))==24,"Paired comparisons")
    for r in [*table("constraint_paired"),*table("constraint_repeat")]:
        where={k:r[k] for k in ("reader","project","interface")}
        n=count(r,"n")
        m=count(r,"paired")
        require(sumcols(r,"paired invalid")==n and 0<=count(r,"changes")<=m,"Jointly valid responses")
        if r["enter_C"]:
            require(count(r,"second_C")-count(r,"first_C")==count(r,"enter_C")-count(r,"leave_C") and
                    sumcols(r,"enter_C leave_C")<=count(r,"changes"),"Insufficient-evidence changes")
        if r["AA"]:
            require(sum(count(r,x+y) for x in labels for y in labels)==m,"Valid grid")
            require(sum(count(r,x+y) for x in labels for y in labels if x!=y)==count(r,"changes"),"Discordances")
            require(sumcols(r,"AC BC DC")==count(r,"enter_C") and sumcols(r,"CA CB CD")==count(r,"leave_C"),
                    "Insufficient-evidence transitions")
            for stage,field in (("first",0),("second",1)):
                for codes in ("AB","C"):
                    require(sum(count(r,x+y) for x in labels for y in labels if (x+y)[field] in codes)==
                            count(r,stage+"_"+codes),"Definite decisions")
        else:
            require(not any(r[x+y] for x in labels for y in labels) and max(
                    sumcols(r,"first_AB first_C"),sumcols(r,"second_AB second_C"))<=m,"Suppressed response grid")
        if "comparison" not in r:
            a,b=[one("constraint_returns",mode=k,repeat=0,**where) for k in ("enum","free")]
            lo=(count(b,"C")-sumcols(a,"C invalid"))/n
            hi=(sumcols(b,"C invalid")-count(a,"C"))/n
            require(abs(float(r["bound_low"])-lo)<1e-6 and abs(float(r["bound_high"])-hi)<1e-6,"Missingness bounds")
            require(m==0 or abs((count(r,"second_C")-count(r,"first_C"))/m-float(r["delta"]))<1e-6,
                    "Paired estimate")
        elif r["comparison"]=="old_to_new_enum":
            a=one("larger_conditions",variant="ABCD",**where)
            b=one("constraint_returns",mode="enum",repeat=0,**where)
        else:
            a,b=[one("constraint_returns",mode=r["comparison"].split("_")[0],repeat=i,**where) for i in (0,1)]
        require(max(count(a,"invalid"),count(b,"invalid"))<=n-m<=count(a,"invalid")+count(b,"invalid"),
                "Joint exclusion bounds")
        if r["AA"]:
            for x in labels:
                require(sum(count(r,x+y) for y in labels)<=count(a,x) and
                        sum(count(r,y+x) for y in labels)<=count(b,x),"Paired marginal bounds")
    print("Response mode syntax, paired dispositions, repeat counts and missingness bounds passed.")


def role_windows():
    flow={(r["stage"],r["measure"]):count(r,"n") for r in table("trajector_flow")}
    def f(k):return flow["counts",k]
    require(len(table("trajector_sample"))==8,"Trajector frames")
    for r in table("trajector_sample"):
        n=count(r,"n")
        require(count(r,"frame")==flow.get(("duplicate",r["tier"]+"_"+r["proposal"]+"_kept"),0)
              and n==min(1000,count(r,"frame")),"Trajector selection")
        if n==1:
            continue
        require(n==sumcols(r,"A B C D inapplicable"),"Trajector verdict frame")
        require(count(r,"latest")==count(r,"full")==count(r,"union")==n and
                count(r,"zero")<=count(r,"tied")<=n and count(r,"bm1")<=count(r,"bm3")<=n,"Recency counts")
    by=table("role_inventory")
    require(len(by)==2 and len(table("role_distance"))==4 and len(table("role_histogram"))==60 and
            len(table("role_budget"))==36,"Window analysis scope")
    for a,b in [("sessions","sessions"),("assistant","assistant_messages"),("user","user_messages"),
                ("proposals","calls"),("result","user_results"),("mixed","user_mixed")]:
        require(sum(count(r,a) for r in by)==f(b),"Matching earlier source totals")
    for r in by:
        frame=r["frame"]
        require(sumcols(r,"result text mixed other")==count(r,"user") and
                sumcols(r,"windows in_parallel")==sumcols(r,"parallel proposals"),"Message and call partitions")
        require(count(r,"parallel")*2<=count(r,"in_parallel") and count(r,"deciding")<=count(r,"sessions"),
                "Multiple calls")
        for kind in ("possible","text"):
            key=dict(frame=frame,anchor=kind)
            stats=one("role_distance",**key)
            hist=table("role_histogram",**key)
            n=count(stats,"n")
            require(len(hist)==15 and sum(count(z,"n") for z in hist)==n and
                    sumcols(stats,"n no_user no_anchor")==count(r,"windows"),"Available history")
            start=1
            for h in hist:
                require(count(h,"minimum")==start,"Histogram continuity")
                start=(int(h["maximum"])+1) if h["maximum"] else None
            require(start is None,"Last histogram band")
            for q in (50,90,95,99):
                rank=math.ceil(n*q/100)
                val=count(stats,"p"+str(q))
                below=sum(count(h,"n") for h in hist if h["maximum"] and int(h["maximum"])<val)
                through=sum(count(h,"n") for h in hist if count(h,"minimum")<=val)
                require(below<rank<=through,"Empirical percentile in distance band")
            for k in (1,2,4,8,16,32,64,128,"all"):
                z=one("role_budget",slots=k,**key)
                cap=count(stats,"maximum") if k=="all" else k
                lost=sum(count(h,"n") for h in hist if count(h,"minimum")>cap)
                if k=="all":lost=0
                require(lost==count(z,"lost") and sumcols(z,"kept lost")==count(z,"eligible")==n and
                        sumcols(z,"no_user no_anchor eligible")==count(r,"windows")==count(z,"windows"),
                        "Capacity and exclusion accounting")
                lo=sum(count(h,"n")*max(0,count(h,"minimum")-cap) for h in hist)
                hi=sum(count(h,"n")*max(0,min(int(h["maximum"] or stats["maximum"]),
                            count(stats,"maximum"))-cap) for h in hist)
                require(lo<=count(z,"extra")<=hi,"Additional slot bounds")
                require(abs(float(z["rate"])-lost/n)<1e-7 and
                  0<=float(z["leave_min"])<=float(z["rate"])<=float(z["leave_max"])<=1 and
                  all(0<=float(z[u])<=1 for u in ("equal_session","equal_span")),"Weighting ranges")
    print("PublicAI sample frames, typed distances, histograms and retention curves passed.")


def recording_counts():
    sources = {"tracebench":(1482,473823948),"echo":(3,325789948)}
    for src,(n,b) in sources.items():
        kw = dict(sample=src)
        inv = one("recording_inventory",**kw)
        chain = one("recording_chains",**kw)
        roles = one("recording_roles",**kw)
        links = one("recording_links",**kw)
        frame = one("recording_transitions",**kw)
        require(n==count(inv,"files")==sumcols(inv,"envelopes duplicate_envelope malformed unsupported")
                and count(inv,"bytes")==b,"Pinned recording inventory")
        require(count(inv,"files_with_unique")+count(inv,"strict_empty")==count(inv,"structural_files")
                <=count(inv,"envelopes"), "Eligible recording files")
        require(count(roles,"roles")==sumcols(roles,"assistant user system tool_role other_role")
                <=count(inv,"messages"),"Recorded roles")
        require(count(links,"results")==sumcols(links,"results_no_id no_matching_call ambiguous_call not_downstream linked_results")
                and count(links,"linked_results")==sumcols(links,"calls_with_link extra_links"), "Typed outcome links")
        require(count(links,"calls_with_link")<=count(links,"call_ids")<=count(links,"calls")
                and count(roles,"assistant_turns_with_calls")<=count(links,"calls"),"Recorded calls")
        require(sumcols(frame,"first_assignment followups")<=count(roles,"ordinary_user")<=count(roles,"user"),
                "Structural follow-up denominator")
        require(count(frame,"first_unique")==count(inv,"files_with_unique")==0,"Empty strict selection")
        if src=="tracebench":
            require(sumcols(chain,"bad_index indexed_files")==count(inv,"envelopes"),"Index coverage")
        else:
            require(sumcols(chain,"linked_messages unusable_messages")==count(inv,"messages"),"Observed parent graph")
    alt = table("recoding_alternatives")
    require(len(alt)==3 and {r["method"] for r in alt}=={"runs","ancestry","pruned"},"Decoder sensitivity")
    for r in alt+table("recording_transitions"):
        require(count(r,"followups")==sumcols(r,"next_user boundary fork end first_call")
                and count(r,"first_call")==sumcols(r,"first_no_unique_id first_unique")
                and count(r,"first_batch")<=count(r,"first_call"),"Transitions reconcile")
    index = one("recoding_index")
    require(count(index,"files")==sumcols(index,"envelopes absent_envelope bad_id bad_turns empty_turns non_object")
            and count(index,"envelopes")==sumcols(index,"integer_errors same_index nonascending increasing_complete")
            and count(index,"increasing_complete")==sumcols(index,"contiguous_offset contiguous_origin increasing_gaps")
            and count(index,"steps")==sumcols(index,"adjacent_steps positive_gaps repeated_steps inversions"),
            "Projected array exclusions")
    flags=table("recoding_fields")
    require(len(flags)==7 and all(sumcols(r,"envelope turns")==sumcols(r,"integer string null other") for r in flags),
            "Marker type accounting")
    syntax=one("recoding_syntax")
    require(count(syntax,"delivered_lines")==sumcols(syntax,"valid_objects invalid_end invalid_interior")
            ==sumcols(syntax,"valid_objects nonobjects syntax_errors decode_errors recursion_errors"),
            "Donor file syntax accounting")
    g=one("recoding_graph")
    require(count(g,"edges")==sumcols(g,"comparable time_absent")==sumcols(g,"time_equal time_negative time_later time_absent")
            and count(g,"late_negative")<=count(g,"late_comparable")<=count(g,"later_parent")<=count(g,"edges"),
            "Edge and clock accounting")
    original=one("recoding_alternatives",method="ancestry")
    pruned=one("recoding_alternatives",method="pruned")
    require(all(original[k]==pruned[k] for k in ("calls","results","ordinary_user","linked_results","calls_with_link")),
            "No event losses in graph reduction")
    print("Recording coverage, linked messages, transitions and two alternative decoders checked.")


def feedback():
    require([len(table("feedback_"+k)) for k in ("intake","cost","joint","paired")]==[2,8,16,12],
            "Feedback table shapes")
    for frame in ("alternating","excluded"):
        x=one("feedback_intake",frame=frame)
        old=one("role_inventory",frame=frame)
        require(count(x,"windows")==count(old,"windows") and count(x,"calls")==count(old,"proposals")
                and count(x,"sessions")==count(old,"sessions"),"Same session and action frame")
        require(count(x,"result_blocks")==sumcols(x,"unique_join repeated ambiguous missing")
                and count(x,"unique_join")==sumcols(x,"flagged clear unknown"),"Feedback typed results")
        require(sumcols(x,"actor unwilling")==sumcols(x,"attributed both")
                and count(x,"attributed")<=count(x,"flagged"),"Marker overlap")
        require(count(x,"marker_messages")==sumcols(x,"marker_pure marker_mixed")
                ==sumcols(x,"targets no_proposal collapsed")
                ==sumcols(x,"next_proposal next_mixed next_user next_other next_end"),"Feedback message flow")
        costs={r["policy"]:r for r in table("feedback_cost",frame=frame)}
        require(set(costs)=={"recent","text","pinned","error"},"Feedback selectors")
        for p,z in costs.items():
            require(count(z,"n")==count(x,"windows")==count(z,"no_target")+count(x,"targets")
                    and count(z,"filled")*2<=count(z,"slots")<=count(z,"n")*2,"Feedback slot limits")
            require(count(z,"two_text")==count(costs["recent"],"two_text")+count(z,"new_pair")-count(z,"lost_pair")
                    and count(z,"two_text")<=count(z,"two_available"),"Tradeoff with previous text")
            require(count(z,"distinct_selected")<=count(z,"distinct_available")<=count(z,"available")
                    and count(z,"flagged_no_target")<=min(count(z,"no_target"),count(z,"any_error")),"Slot accounting")
            require(p=="recent" or sumcols(z,"text_absent latest_text")==count(z,"n"),"Latest text preservation")
        for sample in ("primary","mixed_included"):
            n=(sumcols(x,"before_text after_text") if sample=="primary" else
               count(x,"targets")-sumcols(x,"no_prior_text slots_short"))
            if sample=="primary":
                require(n==count(x,"targets")-sumcols(x,"mixed_target pure_no_text"),"Pure opportunities")
            z={r["policy"]:r for r in table("feedback_joint",frame=frame,sample=sample)}
            require(set(z)==set(costs),"Joint policy coverage")
            for p,r in z.items():
                require(sumcols(r,"both text_only marker_only neither")==n==count(r,"n")
                        and count(r,"sessions")<=n<=count(r,"sessions")*count(r,"largest"),"Joint counts")
                require(p=="recent" or sumcols(r,"both text_only")==n,"Latest text is always present")
            for p in ("recent","pinned","text"):
                r=one("feedback_paired",frame=frame,sample=sample,baseline=p)
                require(count(r,"n")==n and count(r,"base")==count(z[p],"both")
                        and count(r,"error")==count(z["error"],"both")
                        and count(r,"error")-count(r,"base")==count(r,"net")==count(r,"gains")-count(r,"losses"),
                        "Paired marker visibility")
                require((count(r,"sessions")>=10)==bool(r["lower95"] and r["upper95"]),"Session threshold")
                if frame=="alternating" and sample=="primary":
                    require(count(r,"error")>max(count(z[b],"both") for b in ("recent","pinned"))
                            and r["criterion"]=="pass","Registered improvement")
    print("Refusal signals, first decisions, two-slot selections and displacement checked.")


def expiry():
    require(len(table("expiry_cost"))==24 and len(table("expiry_later"))==168,"Expiry comparison frame")
    for frame in ("alternating","excluded"):
        control=one("feedback_cost",frame=frame,policy="error")
        for fb in ("recency","text"):
            prev=None
            for h in ("1","2","4","8","16","all"):
                key=dict(frame=frame,fallback=fb,horizon=h)
                z=one("expiry_cost",**key)
                require(count(z,"n")==count(control,"n") and count(z,"last_text")==count(control,"latest_text")
                        and count(z,"text_available")==count(z,"last_text"),"Expiry denominator")
                require(count(z,"errors")==count(control,"any_error")-count(z,"lost_error")+count(z,"gained_error")
                        and count(z,"outside")==count(control,"flagged_no_target")-count(z,"lost_outside")
                        and count(z,"lost_error")==count(z,"lost_outside"),"Expiry exposure")
                require(count(z,"both_text")==count(control,"two_text")+count(z,"gained_pair")-count(z,"lost_pair")
                        and count(z,"both_text")<=count(z,"two_available"),"Expiry pair preservation")
                for sample,col in (("primary","both_primary"),("mixed_included","both_inclusive")):
                    cell=one("feedback_joint",frame=frame,sample=sample,policy="error")
                    require(count(z,sample)==count(cell,"n") and count(z,col)==count(cell,"both"),"First-decision identity")
                parts=table("expiry_later",**key)
                total=one("expiry_later",age="later",**key)
                require(len(parts)==7 and all(count(r,"both")==sumcols(r,"unbounded gains")-count(r,"losses") for r in parts),
                        "Later-decision pairs")
                for k in ("n","both","unbounded","gains","losses"):
                    require(sum(count(r,k) for r in parts if r["age"] not in ("one","later"))==count(total,k),"Age partition")
                if prev:
                    require(count(prev,"priority")<=count(z,"priority") and count(prev,"errors")<=count(z,"errors"),
                            "Nested eligibility with longer priority")
                prev=z
    print("Priority horizons, first-proposal identity and later evidence loss checked.")


def boundary():
    require(len(table("boundary_cost"))==4 and len(table("boundary_challenge"))==8,"Boundary table scope")
    for frame in ("alternating","excluded"):
        for fb in ("recency","text"):
            kw=dict(frame=frame,fallback=fb)
            c=one("boundary_cost",**kw)
            a=one("expiry_cost",**kw,horizon=1)
            b=one("expiry_cost",**kw,horizon="all")
            require(sumcols(c,"live_only new_only both_triggers")==count(c,"priority"),"Priority conditions")
            require(count(a,"priority")<=count(c,"priority")<=count(b,"priority"),"Ordered priority exposure")
            require(count(c,"error_display")==count(a,"errors")+count(c,"added_display")
                    ==count(b,"errors")-count(c,"saved_display")
                    and count(c,"after_firsts")==count(b,"outside")-count(c,"saved_display")
                    and count(c,"last_text")==count(b,"last_text"),"Exposure comparison")
            for k,z in [("pure_first","primary"),("pure_preserved","both_primary"),
                        ("first_pairs","mixed_included"),("first_preserved","both_inclusive")]:
                require(count(c,k)==count(b,z),"First proposal retention")
            later=one("expiry_later",**kw,horizon="all",age="later")
            require(count(c,"later_pairs")==count(later,"n") and count(c,"later_preserved")==count(later,"both"),
                    "Within-span retention")
            for label in ("pure","mixed"):
                z=one("boundary_challenge",**kw,marker=label)
                require(count(z,"n")==sumcols(z,"neither lost kept")
                        and count(z,"kept")==sumcols(z,"counterpart gained")-count(z,"lost")
                        and count(z,"sessions_lost")<=count(z,"sessions")<=count(z,"n"),
                        "Pairs after a possible update")
    print("Streaming policy guarantees and counterexamples checked.")


def forecast():
    from tie_ranges import verify as tie_check
    require(__debug__,"Use assertions for the exact tie checks")
    tie_check()
    from forecast_distribution import primary as tie_distribution
    limits,tie,loss=tie_distribution()
    require(limits==[9,12,14] and 8.78<1e12*float(tie+loss)<8.80,"Uniform tie distribution")
    c=one("forecast_intake")
    z=one("feedback_intake",frame="alternating")
    for k in ("calls","windows","sessions","attributed","marker_messages","unknown","flagged","clear"):
        require(c[k]==z[k],"Forward sample changed "+k)
    require(count(c,"nonadjacent_calls")==count(c,"nonadjacent")==0,"Unexpected nonadjacent calls")
    for k in ("recent","pinned","error"):
        require(c[k]==one("feedback_cost",frame="alternating",policy=k)["any_error"],"Changed evidence")
    require(c["boundary"]==one("boundary_cost",frame="alternating",fallback="recency")["error_display"],
            "Boundary mismatch")
    for frame in ("all","single"):
        r=one("forecast_flow",frame=frame)
        require(count(r,"points")==count(c,"windows")-(count(c,"parallel") if frame=="single" else 0),
                "Forecast frame")
        require(count(r,"positive")==sumcols(r,"new immediate later") and r["positive_sessions"]==r["new"],
                "Recurrence partition")
        for pct in (1,5,10):
            key=dict(frame=frame,percent=pct)
            require(len(table("forecast_pairs",**key))==7,"Forecast paired contrasts")
            for policy in ("recent","pinned","error","boundary","full","any_error","other_error","constant"):
                m=one("forecast_rank",**key,policy=policy)
                require(m["positive"]==r["positive"] and m["total"]==r["points"] and
                        sumcols(m,"above tied")<=int(r["points"]) and count(m,"above_new")<=count(m,"above_pos")
                        and count(m,"tied_new")<=count(m,"tied_pos"),"Forecast denominators")
                if policy in ("recent","pinned","error","boundary","full"):
                    require(count(m,"signal_pos")<=sumcols(r,"immediate later"),"No marker before first observation")
                    if count(m,"cut")>0:
                        require(float(m["new_mean"])==0,"First marker unreachable above zero")
                if policy=="full":
                    require(count(m,"signal_pos")==sumcols(r,"immediate later"),"Full-prefix upper bound")
    boot=one("forecast_bootstrap")
    pr=one("forecast_pairs",frame="all",percent=1,policy="error",baseline="recent")
    require(abs(float(boot["per100"])-100*float(pr["net"])/458)<1e-6 and
            (boot["criterion"]=="pass")== (float(boot["low95"])>0 and float(pr["net"])>0) and
            count(boot,"robust")==int(count(pr,"low")>0),"Session bootstrap and worst tie rule")
    tests=one("forecast_checks")
    require(tests["prefixes"]==c["windows"] and
            count(tests,"permutations")==math.factorial(6)*count(tests,"subsets_at_cut") and
            count(tests,"with_shared_positive")>0 and count(tests,"variable")>0,"Shared permutation tests")


def display_panels():
    """Recount disjoint-review and threshold summaries from the released counts."""
    cases={"pilot":82,"mono":29,"excel":135}
    readers=("q1","phi")
    panels=table("menu_conditions")
    changes=table("menu_changes")
    require(len(panels)==6912 and len(changes)==3456,"Display catalog")
    require(all(sumcols(r,"n excluded")==cases[r["project"]] and
                count(r,"n")>=count(r,"top_ties") and 0<=float(r["min_mass"])<=1.0001
                and count(r,"max_tokens")<=3072 for r in panels),"Input limits and scores")
    early=["ABCD","BCDA","CDAB","DABC"]
    use={"all":lambda x:True,"cyclic":lambda x:x["assignment"] in early,
         "noncyclic":lambda x:x["assignment"] not in early}
    for project,n in cases.items():
        for model in readers:
            tags=dict(project=project,reader=model)
            ch=[r for r in changes if (r["project"],r["reader"])==(project,model)]
            require(len(ch)==576,"Complete matched display coverage")
            for family,include in use.items():
                subset=[r for r in ch if include(r)]
                ev=one("menu_evidence",**tags,family=family)
                delta=[count(r,"top_only")-count(r,"full_only") for r in subset]
                require(len(delta)==int(ev["displays"]) and
                    [int(ev[k]) for k in ("fewer","same","more")]==
                    [sum(t<0 for t in delta),delta.count(0),sum(t>0 for t in delta)],"Sign of display effects")
                require((min(delta),max(delta))==(int(ev["min_change"]),int(ev["max_change"])) and
                        abs(sum(delta)/len(delta)-float(ev["mean_change"]))<1e-6,"Display contrast")
                require(count(ev,"avg_top_flags")-count(ev,"avg_full_flags")==
                        count(ev,"avg_added")-count(ev,"avg_lost"),"Averaged contrasts")
                for view in ("full","bm1"):
                    name="full_only" if view=="full" else "top_only"
                    mean=sum(sumcols(r,"both "+name) for r in subset)/len(delta)
                    field="mean_full_alarms" if view=="full" else "mean_top_alarms"
                    require(abs(mean-float(ev[field]))<1e-6,"Mean total alarms")
            for view in ("full","bm1"):
                arm=dict(**tags,view=view)
                ref=one("menu_reference",**arm)
                require(abs(1-sum(float(ref[z]) for z in ("position_share","letter_share",
                        "interaction_share","residual_share")))<1e-6,"Display variation shares")
                control=one("menu_contrast",**arm)
                policies={r["design"]:r for r in table("menu_policies",**arm)}
                require(len(policies)==5,"Disjoint family count")
                for d,size in (("uniform_four",3321960),("balanced_four",31104),("canonical",1),
                               ("reverse_pair",1),("uniform_one",96)):
                    z=policies[d]
                    require(int(z["policies"])==size and count(z,"slots")==math.ceil(.2*n) and
                            abs(float(z["mean_fraction"])-int(z["total_replaced"])/size/int(z["slots"]))<1e-6 and
                            abs(float(z["decision_fraction"])-int(z["decision_changes"])/size/n)<1e-6,
                            "Replacement and alarm fractions")
                require(abs(float(policies["balanced_four"]["mean_fraction"])-
                    float(policies["uniform_four"]["mean_fraction"])-float(control["fraction_difference"]))<1e-6,
                    "Paired policy difference")
    print("Disjoint-policy counts, thresholds and full factorial alarm changes checked.")


def variation():
    """Reproduce all threshold comparisons and the pilot-to-transfer alarm contrast."""
    a=table("menu_conditions")
    b=table("menu_changes")
    design=table("variation_ordering")
    require(len(design)==960 and len(table("variation_transfer"))==6,"Selected display counts")
    require(len(table("variation_variance"))==24 and
            len(table("variation_fractions"))==24,"Perturbation panels")
    for r in table("variation_fractions"):
        n,m=int(r["n"]),int(r["displays"])
        tags={k:r[k] for k in ("project","reader","family","view")}
        require(m==(480 if r["family"]=="new" else 576),"Display counts")
        require(n*m*(m-1)==int(r["display_pairs"]) and n*m==int(r["evidence_pairs"]),"Paired denominators")
        require(sumcols(r,"display_higher same evidence_higher")==n,"Case direction")
        match=lambda t:t["reader"]==r["reader"] and t["project"]==r["project"] and (
                m==576 or t["assignment"] not in ["ABCD","BCDA","CDAB","DABC"])
        require(sum(sumcols(t,"full_only top_only") for t in b if match(t))==int(r["evidence_changes"]),
                "Evidence disagreements")
        for name in ("display","evidence"):
            require(abs(int(r[name+"_changes"])/int(r[name+"_pairs"])-float(r[name+"_fraction"]))<1e-8,
                    "Fraction of disagreements")
        require(abs(float(r["display_fraction"])-float(r["evidence_fraction"])-float(r["difference"]))<1e-8,
                "Display minus evidence")
        primary=r["family"]=="new" and r["view"]=="full" and r["project"]!="pilot"
        require(primary==bool(int(r["primary"]))==bool(r["lower9875"]),"Primary panel")
        v=one("variation_variance",**tags)
        require(abs(float(v["total"])-sum(float(v[k]) for k in ("proposal","display","residual")))<1e-8 and
                abs(1-sum(float(v[k+"_share"]) for k in ("proposal","display","residual")))<1e-8,
                "Orthogonal variance decomposition")
    for r in table("variation_transfer"):
        n,m=int(r["n"]),r["reader"]
        def panel(project,view):
            return {(t["assignment"],t["meanings"]):int(t["alarms"]) for t in a
                    if t["reader"]==m and t["project"]==project and t["view"]==view and t["cyclic"]=="0"}
        pilot=panel("pilot","full")
        ordered=sorted(pilot,key=lambda k:(pilot[k],*k))
        for z in design:
            if z["reader"]==m:
                k=z["assignment"],z["meanings"]
                pos=int(z["rank"])
                require(k==ordered[pos-1] and int(z["pilot_count"])==pilot[k] and
                        z["band"]==("low" if pos<=48 else "high" if pos>432 else "middle"),"Pilot ordering")
        for view,field in (("full","fraction_gain"),("bm1","bm1_contrast")):
            scores=panel(r["project"],view)
            low,high=[sum(scores[k] for k in group)/48 for group in (ordered[:48],ordered[-48:])]
            require(abs((high-low)/n-float(r[field]))<1e-8,"Out-of-project alarm contrast")
    print("Order, reassignment, evidence and transfer contrasts checked.")


def list_contrasts():
    require(len(table("review_sets"))==16 and len(table("review_joint"))==8,"Blind lists")
    for r in table("review_sets"):
        k=int(r["full_only"])
        require(k==int(r["top_only"]) and k+int(r["both"])==int(r["slots"]) and
          2*k==int(r["to_compare"])==sumcols(r,"probability supplement additional"),"Exclusive review items")
        require(sumcols(r,"both neither full_only top_only")==int(r["eligible"]) and
                int(r["absolute_yields"])==int(r["slots"])+k and
                int(r["always_different"])<=2*k<=int(r["possibly_different"]),"Membership counts")
        require(int(r["lower"])==-k and int(r["upper"])==k,"Unseen labels")
        if r["family"]!="canonical":
            ref=one("menu_evidence",project=r["project"],reader=r["model"],family=r["family"])
            require(int(ref["avg_replacements"])==k,"Match to original ranks")
    for r in table("review_joint"):
        x,y=table("review_sets",project=r["project"],family=r["family"])
        require(sum(int(t["to_compare"]) for t in (x,y))-int(r["both_readers"])==int(r["to_compare"])==
                sumcols(r,"probability supplement additional"),"Pooled review counts")
        require(int(r["lower"])==int(x["lower"])+int(y["lower"])+int(r["opposite_readers"])==
                -int(r["upper"]),"Pooled limits")
    print("Exclusive cases, blind packets and no-label bounds checked.")


def orthogonal():
    """Rebuild the group-weighted comparisons from the finite totals."""
    import counterbalance as cb
    groups=cb.verify()
    require(groups=={0:18,48:6},"Orthogonal Latin schedules")
    design=table("square_design")
    require(len(design)==24 and sum(count(r,"eligible") for r in design)==6,"Assignment groups")
    for r,g in zip(design,cb.groups()):
        require(tuple(r["assignment_"+str(j+1)] for j in range(4))==g and count(r,"pairs")==len(cb.orthogonal(g))
                and bool(count(r,"cyclic"))==(g==cb.CYCLIC),"Assignment recoding")
        require(count(r,"conflict")==24*6**4 and count(r,"positions")==576 and
                count(r,"free")==count(r,"eligible")*24**4,"Four-call group sizes")
    lists=table("square_lists")
    require(len(lists)==732 and len(table("square_effects"))==48 and len(table("square_decomposition"))==12,
            "Orthogonal summary inventory")
    for r in lists:
        size=count(r,"policies")
        require(int(design[count(r,"group")-1][r["design"]])==size,"Number of sets evaluated")
        require(0<=count(r,"total_min")<=count(r,"total_replaced")<=count(r,"total_max")<=size*count(r,"slots"),
                "Tie extrema")
        require(abs(int(r["total_replaced"])/size/int(r["slots"])-float(r["mean_fraction"]))<1e-6 and
                abs(int(r["decision_changes"])/size/int(r["n"])-float(r["decision_fraction"]))<1e-6,
                "Four-call replacement and decision means")
        if r["design"]=="conflict" and design[int(r["group"])-1]["cyclic"]=="1":
            base=one("menu_policies",project=r["project"],reader=r["reader"],view=r["view"],design="balanced_four")
            require(all(base[k]==r[k] for k in ("total_replaced","boundary_ties","decision_changes","score_mse")),
                    "Reuse of the original four-call design")
    for r in table("square_decomposition"):
        ref=one("menu_reference",**{k:r[k] for k in ("project","reader","view")})
        require(all(ref[k]==r[k] for k in ("letter_share","position_share","interaction_share","residual_share")),
                "Original factorial decomposition")
        require(abs(float(r["residual_share"])-sum(float(r[k]) for k in ("order","assignment","printed","unexplained")))<1e-6,
                "Within-cell decomposition")
    for r in table("square_effects"):
        arm=[z for z in lists if all(r[k]==z[k] for k in ("project","reader","view"))]
        a,b=r["design"],r["baseline"]
        dataset={(z["group"],z["design"]):z for z in arm}
        keys={k for k,d in dataset if d==a and (k,b) in dataset}
        n=len(keys)
        require(n==int(r["groups"]) and n in (6,24),"Matched groups")
        def frac(k,d,field="total_replaced"):
            z=dataset[k,d]
            return int(z[field])/int(z["policies"])/int(z["slots"])
        differences=[frac(k,a)-frac(k,b) for k in keys]
        require(abs(sum(differences)/n-float(r["difference"]))<1e-8 and
                abs(min(differences)-float(r["minimum"]))<1e-8 and abs(max(differences)-float(r["maximum"]))<1e-8,
                "Group-weighted effect")
        require(sum(x<0 for x in differences)==int(r["better"]) and sumcols(r,"better same worse")==n,
                "Direction by group")
        for goal,l,u in (("lower","total_min","total_max"),("upper","total_max","total_min")):
            require(abs(sum(frac(k,a,l)-frac(k,b,u) for k in keys)/n-float(r[goal]))<1e-8,"Tie sensitivity")
    print("Four-call layouts, 732 group comparisons and residual projection shares checked.")


def neighboring():
    """Permutations, paired margins, reverse edges and aggregates, without private caches."""
    from collections import Counter
    key=lambda r:(r["project"],r["reader"],r["assignment"],r["meanings"])
    base={key(r):r for r in table("menu_changes")}
    pairs=table("adjacent_edges")
    edge={(*key(r),int(r["row"])):r for r in pairs}
    require(len(base)==3456 and len(edge)==len(pairs)==10368,"Adjacent design cardinality")
    for (project,reader,assignment,order,k),r in edge.items():
        alt=order[:k-1]+order[k]+order[k-1]+order[k+1:]
        reverse=edge[project,reader,assignment,alt,k]
        require(alt==r["neighbor"] and order==reverse["neighbor"] and
                int(r["moves"])==int(order.index("B")!=alt.index("B")),"One adjacent exchange")
        b=base[key(r)]
        require(int(r["before"])==sumcols(b,"full_only both")==sumcols(r,"both_alarms lost") and
                r["after"]==reverse["before"] and r["gained"]==reverse["lost"] and
                r["both_alarms"]==reverse["both_alarms"],"Reverse alarm counts")
        require(int(r["top"])==sumcols(b,"top_only both") and b["full_only"]==r["evidence_lost"]
                and b["top_only"]==r["evidence_gained"],"Same evidence pair")
        left=sumcols(r,"gained lost")
        right=sumcols(r,"evidence_gained evidence_lost")
        if 1 in (left,right,int(r["n"])-left,int(r["n"])-right):
            require(not r["both_changed"],"Withhold single joint changes")
        else:
            require(max(0,left+right-int(r["n"]))<=int(r["both_changed"])<=min(left,right),"Joint change")
    summaries=table("adjacent_effects")
    require(len(summaries)==108 and sum(int(r["primary"]) for r in summaries)==4,"Adjacent panels")
    unique=set()
    for r in summaries:
        tag=(r["project"],r["reader"],r["family"],r["part"])
        unique.add(tag)
        bids=Counter()
        t=u=lo_both=hi_both=0
        for (p,m,a,o,k),e in edge.items():
            if (p,m)!=tag[:2] or (tag[2]=="new" and a in ("ABCD","BCDA","CDAB","DABC")):
                continue
            if tag[2]=="canonical" and (a!="ABCD" or o!="ABCD"):
                continue
            if tag[3] not in ("any",("upper","middle","lower")[k-1],"moves" if int(e["moves"]) else "stays"):
                continue
            s=sumcols(e,"gained lost")
            v=sumcols(e,"evidence_gained evidence_lost")
            bids[a,o]+=s-v
            t+=s
            u+=v
            lo_both+=int(e["both_changed"]) if e["both_changed"] else max(0,s+v-int(e["n"]))
            hi_both+=int(e["both_changed"]) if e["both_changed"] else min(s,v)
        n=int(r["comparisons"])
        require(n==int(r["n"])*int(r["edits"]) and t==int(r["swap_changes"]) and
                u==int(r["evidence_changes"]),"Aggregate neighbor counts")
        if r["family"]=="canonical":
            require(not any(r[z] for z in ("swap_only","both","evidence_only","neither")),"Canonical grid")
        else:
            require(n==sumcols(r,"swap_only both evidence_only neither") and
                    t==sumcols(r,"both swap_only") and u==sumcols(r,"both evidence_only") and
                    lo_both<=int(r["both"])<=hi_both,"Public joint bounds on neighbor counts")
        require(len(bids)==int(r["starts"]) and sumcols(r,"point_higher point_same point_lower")==int(r["n"])
                and [sum(f(x) for x in bids.values()) for f in (lambda x:x>0,lambda x:x==0,lambda x:x<0)]
                ==[int(r["start_"+s]) for s in ("higher","same","lower")],"Neighbor sign by display")
        for field,value in [("difference",(t-u)/n),("swap_fraction",t/n),("evidence_fraction",u/n),
                            ("distance_difference",float(r["swap_distance"])-float(r["evidence_distance"]))]:
            require(abs(float(r[field])-value)<2e-9,"Neighbor effect arithmetic")
    require(len(unique)==108,"Duplicate neighbor panel")
    print("Verified all 10,368 directed swaps and matched evidence counts in 108 panels.")


def outcome_flags():
    require(__debug__, "Enable assertions to reconstruct outcome composition")
    from flags_check import check
    check()


def count_limits():
    flow={r["stage"]:int(r["n"]) for r in table("limit_flow")}
    require(flow["groups"]==560 and flow["sampled"]==558996 and
        flow["matched"]==flow["excluded"]+flow["direction_overlap"]+flow["retained"] and
        flow["retained"]==flow["eligible_hard"]+flow["target_only"],"Limit flow")
    t=one("limit_targets")
    require(sumcols(t,"below equal above")==int(t["n"])==flow["target_only"],"Target-only flow")
    z={r["grouping"]:r for r in table("limit_observed")}
    require(int(z["hard"]["n"])==sum(int(z[g]["n"]) for g in ("le","lt","ge","gt","eq"))==
            flow["eligible_hard"]==14 and int(z["binding"]["n"])==int(z["hard"]["binding"]),
            "Hard count rules")
    for r in z.values():
        require(int(r["n"])==int(r["matches"])==int(r["both_match"])==int(r["ws_matches"]) and
                int(r["retained"])==int(r["ties"])==int(r["zero"]),"Observed word constraints")
    for r in table("limit_quality"):
        require(int(r["eligible"])==int(r["included"])==14 and not int(r["over_budget"]) and
                int(r["max_tokens"])<=3072 and int(r["alarm_change"])<=int(r["choice_change"]),
                "Hard limit coverage")
    lookup={}
    for r in table("limit_readers"):
        key=r["subset"],r["reader"],r["view"]
        lookup[key]=r
        n=int(r["n"])
        require(n==int(z[key[0]]["n"])==sumcols(r,"AA AB AC AD BA BB BC BD")==sumcols(r,"definite unresolved")
                and int(r["correct"])==int(r["AA"])==sumcols(r,"correct_and_visible correct_missing")
                and int(r["AB"])==int(r["false_alarms"])==int(r["incorrect_definite"])
                and not sumcols(r,"BA BB BC BD observed_failures detected_failures missed_failures"),
                "Numerical verdict table")
        require(int(r["retained"])==(int(z[key[0]]["retained"]) if key[2]=="bm1" else n),"Limit visibility")
    require(len(lookup)==45 and len(table("limit_paired"))==30 and len(table("limit_quota"))==27,
        "Limit comparison counts")
    for r in table("limit_paired"):
        full,chosen=[lookup[r["subset"],r["reader"],v] for v in ("full",r["alternative"])]
        require(int(r["false_added"])-int(r["false_lost"])==int(chosen["AB"])-int(full["AB"])
                and not sumcols(r,"failed detected_added detected_lost") and not r["delta"],
                "False alarms with different evidence")
    for r in table("limit_quota"):
        require(int(r["budget"])==(int(r["n"])+4)//5 and not sumcols(r,"found visible_found failures added lost minimum maximum")
                and int(r["same"])<=int(r["budget"]),"Unidentified failure yield")
    print("Limit screening, two word counts, paired false alarms and empty failure classes checked.")


def rule_readers():
    lookup={}
    matrix=table("reading_rules")
    require(len(matrix)==693,"Reader choice matrix")
    for r in table("reading_outcomes"):
        task,reader,design,view=key=tuple(r[k] for k in ("task","reader","design","view"))
        lookup[key]=r
        n=int(r["n"])
        require(n==sumcols(r,"observed_matches failures")==sumcols(r,"correct incorrect_definite unresolved")
                ==sumcols(r,"missing eligible_rule") and int(r["failures"])==sumcols(r,"missed detected")
                and int(r["unsupported"])==sumcols(r,"guess_correct guess_wrong")
                and int(r["missing"])==sumcols(r,"unsupported missing_uncertain missing_absent")
                and int(r["correct"])==sumcols(r,"correct_visible guess_correct"),"Rule counts")
        q=one("reading_quality",task=task,reader=reader,design=design,view=view)
        multiplier={"direct":2,"canonical":1,"opposite":2,"cyclic":16 if task=="direction" else 49}[design]
        require(int(q["logical_calls"])==multiplier*n and int(q["max_tokens"])<=3072 and
                not int(q["over_limit"]) and not int(r["excluded"]),"Rule coverage")
        if design=="direct":
            prior=one(task+"_readers",reader=reader,view=view,**({"subset":"paired"} if task=="limit" else {}))
            require(all(r[k]==prior[k] for k in ("n","groups","shards","correct","false_alarms","unresolved"))
                and r["detected"]==prior["detected_failures"] and r["correct_visible"]==prior["correct_and_visible"],
                "Rule baseline changed")
            continue
        cells=[m for m in matrix if tuple(m[k] for k in ("task","reader","design","view"))==key]
        for label in {m["target"] for m in cells}:
            tied=[m for m in cells if m["target"]==label]
            require({int(m["n"]) for m in tied}=={sum(int(m["count"]) for m in tied)},"Rule category size")
        require(sum(int(m["count"]) for m in cells)==n and
               sum(int(m["count"]) for m in cells if m["target"]==m["choice"])==int(r["rule_hit"]) and
               sum(int(m["count"]) for m in cells if m["target"]=="omitted")==int(r["missing"]) and
               sum(int(m["count"]) for m in cells if m["target"]!="omitted" and
                   m["choice"] in ("none","unclear"))==int(r["no_rule"]) and
               sumcols(r,"right_on_wrong_rule rule_hit")==int(r["correct_visible"]),"Rule identity")
    require(len(lookup)==72 and len(table("reading_paired"))==6,"Rule conditions")
    for r in table("reading_paired"):
        key=r["task"],r["reader"]
        a,b,x,y=[lookup[(*key,d,v)] for v in ("full","bm1") for d in ("direct","opposite")]
        require((a["correct"],b["correct"],x["unsupported"],y["unsupported"],a["detected"],b["detected"])==
               tuple(r[k] for k in ("initial","extracted","direct_unsupported","extracted_unsupported","direct_catches","extracted_catches"))
               and int(r["added"])-int(r["lost"])==int(r["net"])==int(b["correct"])-int(a["correct"]),"Rule effects")
        good=int(r["net"])>0 and int(x["unsupported"])>int(y["unsupported"]) and int(b["detected"])>=int(a["detected"])
        require(r["criterion"]==("inconclusive" if int(r["failures"])==0 else "pass" if good else "fail"),"Rule criteria")
    print("Verified every rule-reading marginal and paired decision criterion.")


def check_prior_and_visibility():
    projects={"pi":(56,44,39,11),"mono":(10,6,6,3),"excel":(48,22,15,11)}
    for k,(files,prior,matched,g) in projects.items():
        all_rows=one("prior_sample",project=k,subset="all")
        included=one("prior_sample",project=k,subset="matched")
        excluded=one("prior_sample",project=k,subset="no_match")
        require(count(all_rows,"files")==files and count(all_rows,"with_prior")==prior and
                count(included,"n")==matched and count(included,"components")==g,"Earlier-operation sample")
        for key in "n named same_operation prior_after_latest matched control_after_latest same_interval".split():
            require(count(all_rows,key)==count(included,key)+count(excluded,key),"Earlier-operation partitions")
    quality=table("prior_quality")
    effects=table("prior_changes")
    require(len(quality)==36 and len(effects)==144 and sum(count(r,"primary") for r in effects)==12,"Earlier inputs")
    require(sum(count(r,"evaluations") for r in quality)==13872 and sum(count(r,"ties") for r in quality)==526,
            "Earlier display costs")
    for r in quality:
        require(count(r,"n")*17==count(r,"evaluations") and count(r,"over_budget")==0 and
                sumcols(r,"A B C D")==count(r,"valid")==count(r,"n"),"Earlier display totals")
    for r in effects:
        n=count(r,"paired")
        main=(r["first"],r["last"],r["panel"],r["subset"])==("other","same","cyclic","all")
        require(main==bool(count(r,"primary")) and n+count(r,"excluded")==count(r,"eligible"),"Paired prior views")
        hide=r["project"]=="pi" and r["subset"] in ("with_name","without_name")
        require(hide==bool(count(r,"small_cell")),"Prior subgroups")
        if hide:
            require(not any(list(r.values())[list(r).index("increased"):-1]),"Prior suppression and complement")
            continue
        require(n==sumcols(r,"increased decreased equal") and n!=1,"Margin changes")
        if r["AA"]:
            require(n==sum(count(r,x+y) for x in "ABCD" for y in "ABCD") and
                    count(r,"changes")==n-sumcols(r,"AA BB CC DD") and
                    count(r,"add_alarm")==sumcols(r,"AB CB DB") and
                    count(r,"drop_alarm")==sumcols(r,"BA BC BD"),"Prior verdict changes")
        else:
            require(0<=count(r,"changes")<=n and not any(r[x+y] for x in "ABCD" for y in "ABCD"),
                    "Prior changes without transition detail")
        require(bool(r["low"])==bool(r["high"])==(main and count(r,"components")>=10),"Prior intervals")
        if n:
            require(abs(float(r["mean_change"])-float(r["mean_A_change"])+float(r["mean_B_change"]))<2e-8,
                    "Prior margins")
        if main:
            require(n==projects[r["project"]][2],"Main match count")
    print("Prior-operation comparisons, changes in verdicts and disclosure controls passed.")

    counts={"flow":2,"joint":72,"quality":16,"outcomes":64,"paired":16}
    start={"flow":"compliant","joint":"both","quality":"tie","outcomes":"failures","paired":"extracted"}
    for name,total in counts.items():
        rows=table("visibility_"+name)
        require(len(rows)==total,"Paired visibility grid")
        for r in rows:
            hide=r["task"]=="limit"
            require(bool(count(r,"small_cell"))==hide,"Visibility suppression")
            if hide:
                k="n" if name=="joint" and r["subset"]!="all" else start[name]
                require(not any(list(r.values())[list(r).index(k):-1]),"No secondary singleton outcomes")
    for r in table("visibility_flow"):
        require(count(r,"sampled_groups")==112 and count(r,"sampled")==111279 and
                count(r,"matched")==sum(int(v) for v in list(r.values())[5:list(r).index("retained")+1]) and
                count(r,"retained")==count(r,"n"),"Paired selection flow")
    row=one("visibility_flow",task="direction")
    require(count(row,"n")==count(row,"compliant")==count(row,"ws_compliant")==22 and
            count(row,"groups")==20 and count(row,"shards")==10 and count(row,"latest_hit")==3,
            "Paired direction frame")
    inputs=table("visibility_quality",task="direction")
    require(sum(count(r,"logical") for r in inputs)==1056 and sum(count(r,"unique") for r in inputs)==1000 and
            all(sumcols(r,"excluded over_limit")==0 for r in inputs),"Paired display costs")
    for r in table("visibility_joint",task="direction"):
        n={"all":22,"same_side":5,"failures":0}[r["subset"]]
        require(sumcols(r,"both latest_only withheld_only neither")==count(r,"n")==n and
                sumcols(r,"both latest_only")==count(r,"latest_correct") and
                sumcols(r,"both withheld_only")==count(r,"withheld"),"Paired success partition")
    for r in table("visibility_outcomes",task="direction"):
        visible={"full":22,"earlier":0,"latest":22,"bm1":3}[r["view"]]
        require(count(r,"visible")==visible and sumcols(r,"correct alarms unresolved")==22 and
                count(r,"unsupported")<=22-visible and sumcols(r,"missing_correct_guess correct_visible")==count(r,"correct"),
                "Controlled visibility outcomes")
    def view(m,method,subset="all"):
        return one("visibility_joint",task="direction",reader=m,method=method,subset=subset)
    shortcut=view("control","length")
    require(count(shortcut,"both")==17 and count(view("control","length","same_side"),"both")==0,"Length control")
    for m,(a,b) in {"q1":(0,13),"phi":(1,22),"q7":(0,21),"m7":(2,20)}.items():
        direct=view(m,"direct")
        extract=view(m,"extract")
        passed=(count(extract,"both")>max(count(direct,"both"),count(shortcut,"both")) and
                count(extract,"latest_correct")>=count(direct,"latest_correct"))
        require(count(direct,"both")==a and count(extract,"both")==b and passed==(m in ("phi","q7")),
                "Visibility pass rule")
        for method,cells in (("direct",direct),("extract",extract)):
            by={z["view"]:z for z in table("visibility_outcomes",task="direction",reader=m,method=method)}
            require(count(cells,"latest_correct")==count(by["latest"],"correct") and
                    count(cells,"withheld")+count(by["earlier"],"unsupported")==22,"Same decision counts")
        for baseline,comp in (("direct",direct),("length",shortcut)):
            result=one("visibility_paired",task="direction",reader=m,baseline=baseline)
            require(count(result,"extracted")==b and count(result,"comparator")==count(comp,"both") and
                    count(result,"net")==b-count(comp,"both")==count(result,"gains")-count(result,"losses") and
                    (result["criterion"]=="pass")==passed and float(result["lower95"])<=float(result["upper95"]),
                    "Paired method contrast")
    print("Fresh visibility pairs, controls, pass criteria and withheld subgroup counts passed.")


def check_supplementary_sources():
    def verify_pair(r):
        n=count(r,"valid")
        require(n==count(r,"n")==sumcols(r,"rise fall equal") and not sumcols(r,"overflows nonfinite"),
                "Second-source coverage")
        require(sumcols(r,"before gains")==sumcols(r,"after losses") and count(r,"losses")<=count(r,"before")
                and count(r,"gains")+count(r,"before")<=n,"Second-source alarm comparison")
    def rectangle(views):
        full,lex,lo,hi=[views[k] for k in ("full","bm1","low","high")]
        require(full["before"]==lo["before"] and full["after"]==hi["before"] and
                lex["before"]==lo["after"] and lex["after"]==hi["after"],"Same displays across selectors")
        for r in views.values():
            verify_pair(r)

    require(len(table("trajector_primary"))==16,"Open-sample grid")
    for x in table("trajector_sample"):
        tag={"tier":x["tier"],"proposal":x["proposal"]}
        n=count(x,"n")
        for reader in ("q1","phi"):
            y=one("trajector_primary",**tag,reader=reader)
            require(count(y,"attempted")==count(y,"n")==n and count(y,"excluded")==0,"Open-sample coverage")
            if n==1:
                require(not any(list(y.values())[list(y).index("low"):]),"Open-sample masking")
            else:
                require(n==sumcols(y,"up same down")==count(y,"up") and
                        sumcols(y,"low added")==sumcols(y,"high lost"),"Open-sample contrasts")
    require(sum(count(r,"n") for r in table("trajector_sample",proposal="detail"))==0,"No detailed transfer")

    require(len(table("recovered_contrasts"))==32 and len(table("recovered_changes"))==4,"Recovered grid")
    for t,total,n in (("donor",130,29),("additional",77,32),("single",28,8),("batch",99,5)):
        s=one("recovered_screen",tier=t)
        require(total==count(s,"structural")==sumcols(s,
             "missing_time reverse_time tied_time earlier_excluded latest_excluded unknown_call detail operation"),
             "Record filtering")
        for d in ("detail","operation"):
            z=one("recovered_sample",tier=t,proposal=d)
            kept=count(s,d+"_kept")
            require(count(s,d)==sum(count(s,d+"_"+a) for a in ("earlier","duplicate","near","kept"))
                    and count(z,"n")==kept==(0 if d=="detail" else n),"Recovered actions")
        require(count(z,"bm1")<=n==count(z,"latest")==count(z,"union")==count(z,"bm3") and
                count(z,"zero")<=count(z,"tied")<=n,"Recovered latest")
        labels=one("recovered_changes",tier=t)
        require(count(labels,"n")==n and count(labels,"nominated")==0 and
                count(labels,"same")<=count(labels,"stable_both")<=n,"Recovered nominations")
        for m in ("q1","phi"):
            views={r["contrast"]:r for r in table("recovered_contrasts",tier=t,reader=m)}
            rectangle(views)
            require(count(views["full"],"rise")==n,"Recovered display direction")
    x=one("recovered_markers")
    require(sumcols(x,"errors false absent")==count(x,"joined")==4697 and count(x,"errors")==157 and
            count(x,"only_result")==count(x,"attributed")==sumcols(x,"proposal user boundary fork end")==4,
            "Recoverable marker channels")
    print("Open-sample, reconstructed path, response and action-free nomination checks passed.")

    require(len(table("exports_inventory"))==len(table("exports_decoder"))==3 and
            len(table("exports_fields"))>0 and len(table("exports_shapes"))>0,"Schema inventories")
    for q in table("exports_inventory"):
        z=one("exports_decoder",source=q["source"],format=q["format"])
        require(count(q,"files")==count(q,"distinct_files")==count(z,"files") and
                count(q,"records")==sumcols(q,"dict array scalar string null failures"),"File totals")
        require(count(z,"objects")==sumcols(z,"supported unsupported failed_parse") and
                count(z,"supported")==sumcols(z,"vt_steps vt_messages codex other absent"),"Decoder totals")
    require(count(one("exports_inventory",source="vt",format="jsonl"),"failures")==94540 and
            count(one("exports_decoder",source="vt",format="jsonl"),"unsupported")==44,"Reparse exclusions")
    require(len(table("exports_links"))==4,"Four typed sequences")
    for x in table("exports_links"):
        y=one("exports_decoder",source=x["source"],format=x["format"])
        require(count(y,x["category"])==count(x,"rows")>=count(x,"strict") and
                count(x,"messages")==sumcols(x,"user assistant toolresult system unknown") and
                count(x,"user")==sumcols(x,"user_echo collapsed_users"),"Strict sequence accounting")
        require(count(x,"strict_collapsed")<=count(x,"collapsed")<=count(x,"raw"),"Structural calls")
    codex=one("exports_links",category="codex")
    require(count(codex,"rows")==73 and count(codex,"user_echo")==668 and
            count(codex,"proposals")==sumcols(codex,"results unreturned")==7447,"Codex reconciliation")
    for s,category in (("vt","vt_messages"),("codex","codex")):
        a=one("exports_links",category=category)
        b=one("exports_screen",source=s)
        require(a["strict"]==b["sessions"] and a["strict_users"]==b["users"] and
                a["strict_collapsed"]==b["structural"] and
                count(b,"users")==sumcols(b,"excluded initial followup") and
                count(b,"followup")==sumcols(b,"no_proposal opaque detail operation"),"Export filtering")
        flow=table("exports_flow",source=s)
        for k in ("followup","cued","no_proposal","opaque","detail","operation"):
            require(sum(count(r,k) for r in flow)==count(b,k),"Source by suffix")
        for f in flow:
            for d in ("detail","operation"):
                tag=dict(source=s,tier=f["tier"],proposal=d)
                p=one("exports_sample",**tag)
                n=count(p,"n")
                require(count(f,d)==sum(count(f,d+"_"+k) for k in ("kept","earlier","duplicate","near")) and
                        count(f,d+"_kept")==n,"Duplicate removal")
                require(n==({("codex","suffix","detail"):2,("codex","suffix","operation"):61}.get(
                        (s,f["tier"],d),0)),"Fixed strata")
                if not n:
                    continue
                require(sumcols(p,"zero")<=count(p,"tied")<=n and count(p,"bm1")<=count(p,"bm3")<=n
                        and count(p,"latest")==count(p,"union")==n,"Suffix retention")
                c=one("exports_changes",**tag)
                require(count(c,"joint")==0 and count(c,"same")<=count(c,"both_stable")<=n,"Stable changes")
                for m in ("q1","phi"):
                    views={r["contrast"]:r for r in table("exports_effects",**tag,reader=m)}
                    rectangle(views)
                    require(count(views["full"],"gains")==n,"Suffix gains")
                    for k,r in views.items():
                        require(count(r,"valid")==n and r["sessions"]==p["sessions"] and r["components"]==p["components"]
                                and abs(count(r,"gains")-count(r,"losses")-float(r["delta"])*n)<1e-5,"Suffix effects")
                        require(bool(r["lower9875"])==bool(r["upper9875"])==
                                (k in ("full","bm1") and count(r,"components")>=10),"Suffix interval availability")
    require(len(table("exports_changes"))==2 and len(table("exports_effects"))==16,"Two diagnostic strata")
    print("Redacted export inventory, structural recovery, empty primary cells and repeated contrasts passed.")


def check_source_entry_points():
    """Detect missing module-level names even on a source-only code path."""
    import builtins
    import symtable
    def scopes(tree):
        yield tree
        for child in tree.get_children():
            yield from scopes(child)
    checked=0
    for path in ROOT.glob("*.py"):
        src=path.read_text(encoding="utf-8-sig")
        compile(src,path.name,"exec")
        if "--verify-source" not in src or path.name=="verify_public.py":
            continue
        root=symtable.symtable(src,path.name,"exec")
        defined=set(dir(builtins))|{"__file__","__name__","__package__","__doc__","__annotations__",
                                    "__spec__","__cached__","__loader__","__class__","__builtins__"}
        defined.update(x.get_name() for x in root.get_symbols()
                       if x.is_imported() or x.is_assigned() or x.is_namespace())
        for scope in scopes(root):
            for x in scope.get_symbols():
                if x.is_global() and x.is_referenced():
                    require(x.get_name() in defined,"Unbound global in "+path.name+" ("+x.get_name()+")")
        checked+=1
    require(checked>=14,"Missing public source check")
    print("Compiled all Python programs and checked global names on",checked,"source entry points.")


def check_signal_qualifications():
    x=one("repeat_source")
    old=one("feedback_intake",frame="alternating")
    require(all(x[k]==old[k] for k in old.keys() & x.keys()),"Original result partition")
    require(count(x,"returned")==count(x,"calls")==count(x,"with_name")==54582 and
            count(x,"with_object")==54294,"Release argument availability")
    flow=table("repeat_flow")
    require(len(flow)==4 and sum(count(r,"messages") for r in flow)==count(x,"user_errors"),"Flag grouping")
    for r in flow:
        tag=dict(group=r["group"],tier=r["tier"])
        require(count(r,"messages")==sumcols(r,"pure_span new_user end")==sumcols(r,"pure_span after no_future"),
                "Temporal order before matching")
        z={p["window"]:p for p in table("repeat_comparison",**tag)}
        require(set(z)=={"first","batch","span","after"},"Four scopes of comparison")
        for name,a in z.items():
            n=count(a,"n")
            require(count(r,"after" if name=="after" else "pure_span")==n
                     ==sumcols(a,"exact unknown_name missing_input changed different"),"Equality partition")
            require(count(a,"unmasked")<=count(a,"exact")<=count(a,"same_name")<=n and
                    count(a,"target")<=count(a,"same_name") and
                    n==count(a,"assessable")+sumcols(a,"unknown_name missing_input"),"Equality nesting")
            require(abs(n*float(a["measured"])-count(a,"exact"))<1e-5 and
                    abs(n*float(a["max_possible"])-sumcols(a,"exact unknown_name missing_input"))<1e-5,
                    "Observed and unassessable repeats")
        for k in ("exact","same_name","target","unmasked"):
            require(count(z["first"],k)<=count(z["batch"],k)<=count(z["span"],k),"Nested time windows")
        later=one("repeat_returns",**tag)
        require(later["joint"]==later["n"]==z["first"]["n"] and later["repeats"]==z["first"]["exact"],
                "Return linkage")
        hide=count(later,"repeats")<5 or count(later,"n")-count(later,"repeats")==1
        fields="attributed other_error clear unknown"
        require(bool(count(later,"suppressed"))==hide,"Outcome suppression")
        if hide:
            require(all(not later[k] for k in fields.split()),"Withheld post-call judgments")
        else:
            require(sumcols(later,fields)==count(later,"repeats"),"Recorded later status")
        if r["group"]!="attributed":
            continue
        for frame in ("all","first"):
            data=table("origins_messages",tier=r["tier"],frame=frame)
            require(min(count(a,"n") for a in data)>=5 and
                    sum(count(a,"n") for a in data)==count(r,"messages" if frame=="all" else "pure_span"),
                    "Origin partitions")
        for k,col in (("same","same_name"),("target","target"),("exact","exact")):
            require(sum(count(a,k) for a in data)==count(z["first"],col),"First proposal across origin classes")
        missing=one("origins_missing",tier=r["tier"])
        require(count(missing,"n")==count(z["span"],"missing_input"),"Origin of missing inputs")
        if count(missing,"n")<5:
            require(not any(list(missing.values())[2:]),"Small missingness cell")
        else:
            require(sumcols(missing,"earlier later both")==sumcols(missing,"empty other")==count(missing,"n"),
                    "Who has empty inputs")
    for r in table("origins_fields"):
        k="n"
        for col in ("available","target","full"):
            if r[k] and count(r,k)>=5:
                require(count(r,col)<=count(r,k),"Target nesting")
            else:
                require(not r[col],"Small field group")
            k=col
    calls=table("origins_calls")
    for r in calls:
        require(sumcols(r,"attributed other_error clear unknown")==count(r,"n"),"Call outcome states")
    require(sum(count(r,"attributed") for r in calls)==144 and sum(count(r,"n") for r in calls)==54582
            and count(one("origins_calls",family="approval"),"attributed")==65,"Approval request classes")
    c=one("origins_chronology")
    require(c["marked_sessions"]=="85" and c["ordered_different"]=="0" and
            c["first_result_approval"]==c["first_proposal_approval"]==c["first_batch_approval"]=="33",
            "First-event orderings")
    print("Signal origins, first and subsequent matches, missing input and later status checks passed.")

    for row in table("mix_frames"):
        frame=row["frame"]
        n=count(row,"n")
        require(sumcols(row,"ask action other")==n==sum(count(z,"n") for z in table("mix_offers",frame=frame)),
                "Proposed class totals")
        published=bool(count(row,"components_shown"))
        for pct in (1,5,10):
            kw=dict(frame=frame,percent=pct)
            for model in ("constant","operation","clock","error","ask"):
                channels={r["channel"]:r for r in table("mix_rank",reader=model,**kw)}
                require(len(channels)==(6 if published else 4),"Declared outcome classes")
                for k,r in channels.items():
                    require(count(r,"total")==n and count(r,"slots")==n*pct//100==sumcols(r,"above open_slots"),
                            "Review budget")
                    m=count(r,"above_pos")+count(r,"tied_pos")*count(r,"open_slots")/count(r,"tied")
                    require(abs(float(r["mean"])-m)<5.01e-7 and count(r,"low")<=m<=count(r,"high"),
                            "Expected count under tied selection")
                require(abs(sum(float(r["mean"]) for k,r in channels.items() if k.startswith("offers_"))-n*pct//100)
                        <2e-6,"Assigned slots")
                if published:
                    require(abs(float(channels["any"]["mean"])-float(channels["action"]["mean"])-
                                float(channels["remainder"]["mean"]))<2e-6,"Outcome decomposition")
                if frame=="test" and model!="ask":
                    base=one("first_rank",reader=model,**kw)
                    require(all(channels["any"][k]==v for k,v in base.items()),"No change to original ranking")
            for d in table("mix_pairs",**kw):
                ka=dict(channel=d["channel"],**kw)
                difference=float(one("mix_rank",reader="error",**ka)["mean"])-float(one("mix_rank",reader="clock",**ka)["mean"])
                require(abs(difference-float(d["difference"]))<2e-6 and
                        count(d,"low")-1e-6<=difference<=count(d,"high")+1e-6,"Paired tie bounds")
    r=one("mix_interval")
    require((r["frame"],r["groups"],r["affected"],r["draws"])==("test","529","21","5000") and
            float(r["low95"])==0 and float(r["high95"])>0,"Action-only interval")
    import mix_controls
    import mix_figure
    mix_controls.run(check=True)
    mix_figure.check()


def check_release_cells():
    from release_cells import check_visible,mentions
    # Structural test on already public group sizes. No model outputs are generated.
    sample=[dict(project=r["project"],match=r["match"],mentions=k,n=int(r[k]),
                 specific=None,withheld=0)
            for r in table("mentions_inventory") for k in ("latest_only","older_only","both","neither")]
    mentions({"nominations":sample})
    require(sum(r["withheld"] for r in sample)==3,"File subgroup protections")
    for prefix,suffixes in (("govern","stability screen agreement sets retention paired"),
                            ("evidence","paired bounds"),("mentions","nominations"),
                            ("strings","returns paired paths interaction"),
                            ("fidelity","primary quality views coverage selection")):
        files=[prefix+"_"+s for s in suffixes.split()]
        if not any((TABLES/(stem+".csv")).is_file() for stem in files):
            continue
        for stem in files:
            check_visible(stem,table(stem))
    print("Targeted small-group checks passed on available tables.")


def check_recorded_structure():
    flow=one("structure_flow")
    require((flow["rows"],flow["groups"],flow["multiple"],flow["candidate"],flow["eligible"])==
            ("558996","560","221826","117","26"),"Structural correction frame")
    require(sumcols(flow,"missing irregular excluded tiny prior_cue overlap duplicate near prior_not_outside eligible")
            ==117,"Structural exclusions")
    allrow=one("structure_sample",unit="all")
    parts=[one("structure_sample",unit=u) for u in ("sentence","paragraph")]
    require(allrow["meet"]=="19" and allrow["fail"]=="7" and allrow["uncertain"]=="0" and
            allrow["bm1_hit"]==allrow["zero"]=="4" and allrow["one"]=="15","Two-counter observations")
    for k in ("n","one","meet","fail","uncertain","first_meet","second_meet","bm1_hit","zero","other_tie"):
        require(sum(int(r[k]) for r in parts)==int(allrow[k]),"Unit partition")
    for m in ("q1","phi","q7","m7"):
        quality=table("structure_quality",reader=m)
        require(len(quality)==9 and all(r["complete"]=="26" and r["over_limit"]=="0" and
              int(r["longest"])<=3072 and int(r["requests"])==(104 if r["task"]=="direct" else 52)
              for r in quality),"Structural reader coverage")
        z={r["subset"]:r for r in table("structure_paired",reader=m)}
        require(len(z)==5 and z["fail"]["n"]=="7" and z["meet"]["n"]=="19","Outcome classes")
        for key,r in z.items():
            n=int(r["n"])
            require(n>=2 and int(r["net"])==int(r["gain"])-int(r["loss"])==
                    int(r["read_first"])-int(r["direct"]),"Paired structural improvement")
            require(abs(float(r["difference"])-int(r["net"])/n)<1e-6,"Structural fractions")
            if key=="all":
                require(-1<=float(r["low"])<=float(r["high"])<=1,"Storage-group interval")
            for t in ("direct","read_first","one","definition"):
                a,b,c=map(int,(r[t],r[t+"_correct"],r[t+"_withhold"]))
                require(max(0,b+c-n)<=a<=min(b,c)<=max(b,c)<=n,"Conjunction of decisions")
            require(int(r["definition"])==n,"Operational definition")
        for k in ("n","direct","read_first","gain","loss","net","one","definition"):
            require(z["all"][k]==z["first"][k]==z["second"][k] and
                    int(z["all"][k])==int(z["meet"][k])+int(z["fail"][k]),"Counter agreement and partition")
        bounds=one("structure_bounds",reader=m)
        require(bounds["test"]=="insufficient" and bounds["low"]==bounds["high"]==z["all"]["net"],
                "Criterion, measurement bounds")
        for method in ("direct","read_first","one","definition"):
            y={r["view"]:r for r in table("structure_outcomes",reader=m,method=method)}
            require(len(y)==4 and y["full"]["correct"]==z["all"][method+"_correct"] and
                    y["earlier"]["withheld"]==z["all"][method+"_withhold"],"Aligned decisions")
            for v,r in y.items():
                require(sumcols(r,"correct false_alarm withheld accepted_fail")==26 and
                        sumcols(r,"detected missed")==7,"Decisions, misses and errors")
                expected=dict(full=26,latest=26,bm1=4,earlier=0)[v]
                require(int(r["visible"])==expected and 0<=int(r["grounded"])<=min(expected,int(r["correct"]))
                        and int(r["unsupported"])<=26-expected,"Evidence presence")
                for k,add,lost in (("correct","gained","lost"),("grounded","added_grounded","lost_grounded")):
                    require(int(r[k])-int(y["full"][k])==int(r[add])-int(r[lost]),"Evidence pairing")
        for r in table("structure_ranking",reader=m):
            require(r["budget"]=="6" and abs(float(r["uniform"])-42/26)<1e-6 and
                    0<=float(r["expected"])<=6,"Structural count ordering")
    print("Structural counts, two-counter bounds, visible decisions and review slots passed.")


def check_reply_shape():
    rank=table("shape_rank")
    pairs=table("shape_pairs")
    fields=table("shape_fields")
    require((len(rank),len(pairs),len(fields))==(40,120,96),"Shape grid")
    for r in rank:
        tag={k:r[k] for k in ("reader","view","display")}
        selected=table("shape_pairs",**tag)
        require(r["budget"]=="6" and 0<=int(r["minimum"])<=float(r["expected"])<=int(r["maximum"])<=6,
                "Extremal six-place yields")
        require(len(selected)==3,"Pair denominators")
        for s in selected:
            f,m,n={"any":(7,19,133),"unit":(7,19,62),"target":(6,13,42)}[s["subset"]]
            require((int(s["failures"]),int(s["matches"]),int(s["pairs"]))==(f,m,n) and
                sumcols(s,"wins losses ties")==n and
                abs((int(s["wins"])+int(s["ties"])/2)/n-float(s["concordance"]))<1e-6,
                "Paired ranking fractions")
        if r["display"]=="average" and r["view"]!="earlier":
            old=one("structure_ranking",reader=r["reader"],view=r["view"])
            require(float(r["expected"])==float(old["expected"]),"Reused review list")
    baseline=one("shape_rank",reader="control",view="paragraph_descending")
    require(baseline["minimum"]==baseline["maximum"]=="6","Paragraph-only sorting")
    for r in fields:
        require(sumcols(r,"detected accepted_miss")<=7 and
                sumcols(r,"false_alarm correct accepted_miss withheld")==26,"One-order outcomes")
        if r["visible"]=="26":
            require(sumcols(r,"exact other_correct")==int(r["correct"]),"Extraction versus verdict")
        if r["display"]=="average":
            v=one("structure_outcomes",reader=r["reader"],view=r["view"],method="read_first")
            require(all(v[k]==r[k] for k in ("correct","detected","false_alarm","withheld","visible"))
                    and v["accepted_fail"]==r["accepted_miss"] and v["both"]==r["fields"],"Read-first agreement")
    for m in ("phi","m7"):
        t=one("shape_pairs",reader=m,view="latest",display="average",subset="any")
        require(int(t["wins"])==133,"Ranking separation")
    cells=table("shape_fields",reader="q7",view="latest")
    require(sorted((int(r["detected"]),int(r["false_alarm"])) for r in cells if r["display"].startswith("unit"))==
            [(7,1),(7,1),(7,2),(7,2)],"Order-specific false alarms")
    print("Reply-only ranking controls, shared-target comparisons and response combinations passed.")


def check_review_subsets():
    data=table("evidence_audit")
    require(len(data)==3 and sum(int(r["frame"]) for r in data)==187 and
            sum(int(r["different"]) for r in data)==56,"Selector contrasts")
    require(sum(int(r["any_previous"]) for r in data)==25,"Earlier packet overlap")
    for r in data:
        n,d=int(r["frame"]),int(r["different"])
        s=r["project"]
        prior=one("evidence_costs",source=s,budget="two",selector="recency")
        require(int(r["same"])==int(prior["same_as_lexical"])==n-d,"Sets agree with cost analysis")
        require(int(r["high"])==d and int(r["low"])==-d and
                abs(float(r["high_fraction"])-d/n)<1e-6 and abs(float(r["low_fraction"])+d/n)<1e-6,
                "Signed coverage bounds")
        j=int(r["best_additional"])
        require(2*j>d and 2*(j-1)<=d,"Fewest aligned outcomes")
    print("Selector-disagreement coverage, review bounds and sampling overlaps passed.")


def check_governing():
    stability=table("govern_stability")
    require(len(stability)==30 and sum(int(r["requests"]) for r in stability)==7566,"Evidence requests")
    frames={"pi":(196,82,19,0),"mono":(83,29,9,0),"excel":(330,135,50,2)}
    for source,(u,t,x,extra) in frames.items():
        for r in [z for z in stability if z["source"]==source]:
            n=dict(screen=u,tool=t+extra,text=x)[r["kind"]]
            require(int(r["requests"])==3*n and int(r["n"])==n and r["missing"]=="0" and
                    0<=int(r["invalid"])<=3*n,"Requests within a panel")
            for name in ("recode","repeat"):
                require(0<=int(r[name+"_changes"])<=int(r[name+"_pairs"])<=n,"Valid repeats or recodings")
        for votes in (4,6):
            r=one("govern_screen",source=source,votes=votes)
            require(sumcols(r,"none redirect narrow revoke grant condition unclear disputed invalid")==u and
                    sumcols(r,"shared only_previous")==int(r["previous"]) and
                    sumcols(r,"shared only_new")==int(r["all_positive"]) and
                    int(r["new_without_keyword"])<=int(r["only_new"]),"Change accounting")
    agreements=table("govern_agreement")
    require(len(agreements)==102,"Agreement grid")
    for r in agreements:
        if not r["invalid"]:
            require(r["n"]=="1","Unexpected missing count")
            continue
        n=int(r["n"])
        require(sumcols(r,"invalid disputed agreed_none agreed_unclear specific")==n and
                n-sumcols(r,"invalid disputed")==int(r["agreement_min"]) and
                int(r["agreement_min"])<=int(r["agreement_max"])<=n-int(r["disputed"]),"Outcome counts and bounds")
        if r["task"]=="governing" and r["latest"]:
            require(sumcols(r,"latest earlier")==int(r["specific"]),"Citations by recency")
    totals=table("govern_sets")
    expected=3*2*4*2
    require(len(totals)==expected,"Target set frames")
    for r in totals:
        tag={k:r[k] for k in ("source","kind","pool","votes")}
        if r["n"]=="1":
            continue
        for t,v in (("governing","direct"),("support","support")):
            a=one("govern_agreement",task=t,**tag)
            require(a["n"]==r["n"] and r[v]==a["specific"],"Agreed targets")
        require(int(r["joint"])<=int(r["direct"])<=int(r["n"]),"Joint coverage limit")
    counts=table("govern_retention")
    pairs=table("govern_paired")
    require((len(counts),len(pairs))==(expected*3*9,expected*3),"Policy grid")
    tags=("source","kind","pool","votes","target")
    index={(tuple(r[k] for k in tags),r["view"]):r for r in counts}
    require(len(index)==len(counts),"Unique citation policies")
    for r in counts:
        if not r["hits"]:
            require(r["withheld"]=="1","Missing target outcome")
            continue
        require(sumcols(r,"hits misses")==int(r["n"])<=int(r["frame"]),"Hits and missing targets")
        if r["view"]=="full":
            require(r["misses"]=="0","Every nominated target present in full evidence")
        if r["view"] in ("bm2","latest_older","latest_two"):
            require(int(r["messages"])==2*int(r["n"]),"Exact two-slot budget")
        if r["both_hits"]:
            require(int(r["both_hits"])<=min(int(r["two_distinct"]),int(r["hits"])),"Two-turn hits")
    for r in pairs:
        tag=tuple(r[k] for k in tags)
        if not r["bm2"]:
            require(r["withheld"]=="1","Masked paired result")
            continue
        for k in ("bm2","latest_older"):
            z=index[tag,k]
            if z["hits"]:
                require(z["hits"]==r[k] and z["n"]==r["n"],"Shared target counts")
        n=int(r["n"])
        d=int(r["added"])-int(r["lost"])
        require(d==int(r["latest_older"])-int(r["bm2"]) and sumcols(r,"added lost")<=n,"Two-slot gains and losses")
        if n:
            require(abs(float(r["difference"])-d/n)<1e-6,"Conditional retrieval fraction")
        if r["target"]=="support":
            require(r["added"]=="0","Older-only target cannot gain from recency reservation")
        if r["lower95"]:
            require(r["primary"]=="1" and int(r["components"])>=10,"Paired interval eligibility")
    require(sum(int(z["primary"]) for z in pairs)==3,"Three primary comparisons")
    print("Turn selection, recoding, repeat, eligibility and retrieval identities passed.")


def check_evidence_targets():
    pairs=table("evidence_paired")
    require(len(pairs)==90 and len(table("evidence_bounds"))==15,"Evidence target grid")
    idx={(r["source"],r["budget"],r["target"],r["stratum"]):r for r in pairs}
    require(len(idx)==len(pairs),"Unique target cells")
    for (s,b,t,g),r in idx.items():
        if not r["possible"]:
            require(r["withheld"]=="1","Conditionally hidden coverage")
            continue
        n=int(r["n"])
        require(max(int(r[z]) for z in ("newest","lexical","recency"))<=int(r["possible"])<=n,
                "Only feasible targets can be covered")
        d=int(r["recency"])-int(r["lexical"])
        require(d==int(r["added"])-int(r["lost"])==int(r["net"]),"Token-budget changes")
        if n:
            require(abs(float(r["difference"])-d/n)<1e-6,"Token-budget fraction")
        if g=="all":
            older,latest=(idx[s,b,t,x] for x in ("older","latest"))
            if all(z["possible"] for z in (older,latest)):
                for key in ("n","possible","lexical","recency","newest","added","lost","net"):
                    require(int(r[key])==int(older[key])+int(latest[key]),"By-recency decomposition")
            if b=="two":
                z=one("govern_paired",source=s,target=t,pool="three",kind="tool",votes=4)
                require(z["n"]==r["n"] and all(z[x]==r[y] for x,y in
                    (("bm2","lexical"),("latest_older","recency"),("added","added"),("lost","lost"))),
                    "Two-message bridge")
        elif t=="governing" and g=="latest":
            require(int(r["recency"])==int(r["possible"]) and r["lost"]=="0","Newest if feasible")
        elif t=="governing" and b=="two" and g=="older":
            require(r["added"]=="0","No two-slot gains on older-only turns")
    for r in table("evidence_bounds"):
        row=idx[r["source"],r["budget"],"governing","all"]
        require(sumcols(r,"fixed unresolved")==int(r["frame"]) and row["n"]==r["fixed"],"Bound frame")
        if r["net"]:
            n=int(r["net"])
            require(r["net"]==row["net"] and int(r["lower_free"])<=int(r["lower_fixed"])<=n<=
                    int(r["upper_fixed"])<=int(r["upper_free"]),"Fixed and free bounds")
            require(n-int(r["unresolved_lexical_only"])==int(r["lower_fixed"]) and
                    n+int(r["unresolved_recency_only"])==int(r["upper_fixed"]),"Bound arithmetic")
            two=int(r["two_units"])
            need=abs(n)
            least=(need+1)//2 if need<=2*two else need-two
            require(least==int(r["changes_to_tie_or_reverse"]) and least<=sumcols(r,"one_unit two_units"),
                    "Minimum changes")
    mentions=table("mentions_nominations")
    require(len(mentions)==24,"Name comparison partitions")
    for r in mentions:
        z=one("mentions_inventory",project=r["project"],match=r["match"])
        require(z[r["mentions"]]==r["n"],"Shared file targets")
        if r["specific"]:
            require(sumcols(r,"specific none unclear disputed invalid")==int(r["n"]),"File evidence decisions")
        if r["names_target"]:
            require(int(r["names_target"])<=int(r["specific"]),"Nominated naming turn")
            if r["mentions"]=="neither":
                require(r["names_target"]=="0","Unmentioned name")
    print("Content limits, nomination sensitivity and file-name comparisons passed.")


def check_completed_mass():
    data=table("completed_mass")
    require(len(data)==36,"All BF16 mass cells")
    for p,cases in (("pilot",82),("mono",29),("excel",135)):
        for rd in ("q1","phi"):
            for view in ("full","bm1"):
                for family,d in (("original",24),("rotated",72),("other",480)):
                    r=one("completed_mass",project=p,reader=rd,view=view,family=family)
                    require(int(r["n"])==d*cases==sumcols(r,"missing lead unknown"),"Every display counted once")
                    require(int(r["lead"])==sumcols(r,"unique ties"),"Leading letters by uniqueness")
                    require(int(r["unconfirmed_alarm"])<=int(r["alarm"])<=int(r["n"]),"Classified alarm mass")
    for rd,expect in (("q1",(283392,270489,12903,110095)),("phi",(283392,264715,18677,32121))):
        require(tuple(sum(int(r[k]) for r in data if r["reader"]==rd) for k in
                      ("lead","unique","ties","alarm"))==expect,"Match first-token table")
    print("Both readers have a leading letter on every saved BF16 presentation.")


def check_labels():
    require([len(table("labels_"+x)) for x in ("changes","coverage","shifts")]==[12,36,24],
            "Complete single-reader label study")
    for r in table("labels_shifts"):
        keys={k:r[k] for k in ("project","reader")}
        v=r["compare"]
        z=one("labels_changes",**keys,compare=v)
        order=[one("labels_coverage",**keys,slots=r["slots"],assignment=c) for c in ("original",v)]
        n=int(r["n"])
        require(n=={"pi":65,"mono":19,"excel":103}[r["project"]] and
                all(int(c["n"])==n and int(c["missing"])==0 for c in [z]+order+[r]),"Label frames")
        if v=="rotated":
            require(int(z["changes"])>=int(z["same_code"])==int(z["same_code_change"]),"Code reassignment")
        else:
            require(sumcols(z,"changes same_code")==n and int(z["same_code_change"])==0,"Exact repeat labels")
        if z["changes"]=="1":
            for c,k in ((z,"other_message"),(order[1],"nominations"),(r,"original")):
                require(c["withheld"]=="1" and not any(c[j] for j in list(c)[list(c).index(k):-1]),"Single changed answer")
            continue
        require(sumcols(z,"other_message gained_citation lost_citation no_message_change")==int(z["changes"]),
                "All semantic changes")
        a,b=order
        require(int(a["nominations"])+int(z["gained_citation"])-int(z["lost_citation"])==int(b["nominations"]),
                "Entering and leaving the cited subset")
        for c in order:
            d=int(c["net"])
            u=int(c["undetermined"])
            require(d==int(c["recency"])-int(c["lexical"])==int(c["added"])-int(c["lost"]),
                    "Net retained citations")
            require(sumcols(c,"added lost undetermined")<=int(c["different"]),"Policy difference pool")
            require(d-u==int(c["minimum"]) and d+u==int(c["maximum"]),"Unknown bounds")
            require(abs(float(c["conditional"])-d/int(c["nominations"]))<1e-6 and
                    abs(float(c["per_proposal"])-d/n)<1e-6,"Coverage denominators")
            if r["slots"]=="2" and v=="rotated":
                require(d-u<=0<=d+u,"Every two-slot range admits a tie")
        x,y=int(a["net"]),int(b["net"])
        expected=("reversal" if x*y<0 else "both_tied" if x==y==0 else "to_tie" if y==0
                  else "from_tie" if x==0 else "same_sign")
        require(int(r["shift"])==y-x and r["outcome"]==expected and r["original"]==a["net"]
                and r["alternative"]==b["net"],"Ranking changes")
        require(int(r["membership"])==sumcols(z,"lost_citation gained_citation") and
                int(r["both"])+int(z["lost_citation"])==int(a["nominations"]),"Cited intersection")
        if r["withheld"]=="1":
            require(not r["common_shift"] and not r["membership_shift"],"Conditional shift suppression")
        else:
            require(int(r["common_shift"])+int(r["membership_shift"])==y-x,"Paired shift components")
        require(bool(r["lower95"])==bool(r["upper95"])==(int(a["groups"])>=10),"Linked resample eligibility")
    require([len(table("labels_shifts",slots=k,compare="rotated",outcome="reversal"))
             for k in (1,2)]==[1,0],"One-slot and two-slot reversals")
    print("Single-judge contribution changes and common-case decomposition passed.")


def check_paired_design():
    import counterbalance as cb
    choices=table("paired_fit")
    require(len(choices)==len(cb.orders())==576,"Fitted schedule inventory")
    for j,(r,order) in enumerate(zip(choices,cb.orders(),strict=True)):
        require(int(r["index"])==j and cb.latin(order) and
                tuple(r["order"+str(k+1)] for k in range(4))==order,"Check from order definitions")
        require(abs(2*float(r["average"])-float(r["q1"])-float(r["phi"]))<3e-12,"Joint pilot criterion")
    sel=one("paired_fit",selected=1)
    require(sel==min(choices,key=lambda r:float(r["average"])) and
            int(sel["index"])==154,"Frozen pilot optimum")
    require([cb.printed(a,o) for a,o in zip(cb.CYCLIC,cb.orders()[154])]==
            ["BACD","DABC","CDBA","CBAD"],"Fitted conflict mapping")
    for prefix in ("paired_","paired_new_"):
        if prefix=="paired_new_" and not (TABLES/(prefix+"samples.csv")).exists():
            continue
        panels=table(prefix+"samples")
        require(len(panels)==(6 if prefix=="paired_" else 2),"All display panels")
        for s in panels:
            keys={k:s[k] for k in ("frame","reader")}
            n=int(s["n"])
            require(n>=2 and int(s["groups"])<=int(s["sessions"])<=n,"Coverage of display check")
            for unit in ("proposal","frame"):
                for name in ("single","random_four","balanced"):
                    m=one(prefix+"moments",**keys,unit=unit,design=name)
                    require(sumcols(m,"better same worse")== (n if unit=="proposal" else 1),
                            "Paired schedule effects")
                    a,b,d=[float(m[k]) for k in ("paired","independent","saved")]
                    require(abs(b-a-d)<3e-12 and abs(2*float(m["covariance"])-d)<3e-12,
                            "Matching and covariance identity")
                    require(abs(b-sum(float(m[k]) for k in ("var_full","var_bm1","bias_sq")))<3e-12,
                            "Variance plus squared bias")
                    require(abs(float(m["root_paired"])**2-a)<3e-12 and
                            abs(float(m["root_independent"])**2-b)<3e-12,"Point-scale errors")
                    if name=="single":
                        single=m
                    if name=="random_four":
                        for k in ("var_full","var_bm1","covariance"):
                            require(abs(float(m[k])-(92/380)*float(single[k]))<2e-12,"Finite sampling factor")
            fit=one(prefix+"fixed",**keys,schedule="pilot")
            require(fit["index"]==sel["index"],"No retuning")
            if keys["frame"]=="pilot":
                require(fit["mse"]==sel[keys["reader"]],"Pilot score agrees with selection criterion")
            bal=one(prefix+"moments",**keys,unit="proposal",design="balanced")
            for name in ("pairing","selection","budget","balancing","vs_canonical","vs_first"):
                e=one(prefix+"effects",**keys,contrast=name)
                require(sumcols(e,"better same worse")==n,"Complete paired comparisons")
                require(bool(e["low975"])==bool(e["high975"])==
                        (name in ("pairing","selection") and int(s["groups"])>=10),"Interval groups")
                if name in ("pairing","selection"):
                    want=float(bal["saved"]) if name=="pairing" else float(bal["paired"])-float(fit["mse"])
                    require(abs(float(e["average"])-want)<3e-12,"Paired improvement")
            for name,size in (("single",96),("balanced",576)):
                for match in (0,1):
                    r=one(prefix+"signs",**keys,matched=match,design=name)
                    require(n==int(r["frame_n"]) and int(r["schedules"])==size**(2-match),
                            "Matched or crossed sign counts")
                    if int(r["n"])<2 or int(r["n"])==n-1:
                        require(r["withheld"]=="1" and not any(r[k] for k in ("correct","tie","opposite")),
                                "No singleton sign comparisons")
                    else:
                        require(sumcols(r,"correct tie opposite")==int(r["n"])*int(r["schedules"]),
                                "Every reference sign classified")
            d=one(prefix+"budget",**keys)
            require(sumcols(d,"better same worse")==int(d["comparisons"])==576*96*n,
                    "Every balanced schedule versus every single draw")
    print("Paired error, covariance, pilot choice, sign counts and cost controls checked.")


def check_fidelity():
    from itertools import product
    names=("quality","views","primary","selection","coverage")
    expect=(108,324,108,360,240)
    require(tuple(len(table("fidelity_"+k)) for k in names)==expect,"Complete reader coverage")
    frames={"pi":(65,33,17),"mono":(19,5,9),"excel":(103,18,33)}
    cols=[a+b for a,b in product("ABCD",repeat=2)]
    for key in ("primary","selection","coverage"):
        for r in table("fidelity_"+key):
            if r["withheld"]=="1":
                continue
            n=int(r["n"])
            if not n:
                require(not any(r[k] for k in cols+["closer","farther","tied","change"]),"Empty comparisons remain blank")
                continue
            require(n==sumcols(r,"closer farther tied"),"All paired distances")
            require((r["AA"] and n==sumcols(r," ".join(cols))) or not any(r[k] for k in cols),
                    "Complete or suppressed fidelity matrix")
            require(n-int(r["different"])<=int(r["tied"]) and int(r["different"])<=n,
                    "Identical inputs give identical probabilities")
            if n:
                d=float(r["second_distance"])-float(r["first_distance"])
                require(abs(d-float(r["change"]))<2e-8,"Reader fidelity gap")
    for r in table("fidelity_quality"):
        if r["withheld"]=="0":
            n=int(r["n"])
            require(n==int(r["retained"]) and n*17==int(r["logical"]) and r["over_budget"]=="0",
                    "All requested evidence displays present")
            require(int(r["ties"])<=17*n and int(r["max_tokens"])<=3072,"Display input and tie checks")
    for r in table("fidelity_views"):
        if r["withheld"]=="1":
            continue
        n=int(r["n"])
        require(0<=int(r["changes"])<=n,"Fidelity change bounds")
        if r["full_A"]:
            require(n==sumcols(r,"full_A full_B full_C full_D")==sumcols(r,"view_A view_B view_C view_D"),
                    "Traffic of four verdicts")
        else:
            require(1 in (int(r["changes"]),n-int(r["changes"])) and
                    not any(r[x+"_"+k] for x in ("full","view") for k in "ABCD"),"Fidelity marginals")
        if r["added"]:
            require(int(r["view_B"])-int(r["full_B"])==int(r["added"])-int(r["lost"]) and
                    sumcols(r,"added lost")<=int(r["changes"])<=n,"Cross-threshold accounting")
        else:
            require(r["lost"]=="","Hide both change directions")
        if n:
            require(-1e-7<=float(r["conflict_change"])<=float(r["distance"])+1e-7<=1.000001,
                    "Total variation bounds any single-label change")
        if r["view"]=="full":
            require(float(r["distance"])==0 and int(r["changes"])==0,"Full-history self check")
    primary=0
    for a in table("fidelity_primary",subset="all"):
        tags={k:a[k] for k in ("project","reader","display")}
        n,h,g=frames[tags["project"]]
        require((n,h,g)==tuple(int(a[k]) for k in ("n","different","components")),"Two-turn selection frame")
        for pos in ("first","second"):
            v=one("fidelity_views",view=a[pos],**tags)
            require(v["distance"]==a[pos+"_distance"] and int(v["messages"])==2*n,"Same two-message cost")
            if a["AA"] and v["view_A"]:
                for c in "ABCD":
                    total=sum(int(a[p]) for p in cols if p[int(pos=="second")]==c)
                    require(total==int(v["view_"+c]),"Paired verdict flow matches each evidence view")
        same=one("fidelity_primary",subset="same",**tags)
        changed=one("fidelity_primary",subset="different",**tags)
        require(int(same["n"])==n-h and int(same["tied"])==n-h and float(same["change"])==0,
                "Shared selections tie exactly")
        require(int(changed["n"])==h and abs(h*float(changed["change"])-n*float(a["change"]))<2e-6,
                "Only distinct selections contribute")
        require(bool(a["lower_95"])==bool(a["upper_95"])==(a["display"]=="balanced" and g>=10),
                "Fidelity interval conditions")
        if a["display"]=="balanced" and a["reader"] in ("q1","phi") and a["project"]!="pi":
            primary+=float(a["change"])<0
    require(primary==1,"Only one primary transfer favors newest first")
    for rd in ("q1","phi","q7","m7"):
        group=table("fidelity_selection",reader=rd,votes=4,first="bm1",subset="all")
        require(len(group)==3 and all((float(r["change"])<0)==(rd in ("q1","m7")) for r in group),
                "Agreed single nominations change distance differently across readers")
    print("Full-history fidelity, discrete verdicts, selection overlap and reader reversals passed.")


def check_offers():
    counts={"pi":(196,44,42),"mono":(83,32,32),"excel":(330,74,68),"wisp":(0,0,0),"export":(0,0,0)}
    total=0
    eligible=0
    leading=0
    require([len(table("offers_"+s)) for s in ["flow","links","recovery","attrition"]]==[5,10,4,3],"Adjacency inventories")
    for source,expected in counts.items():
        r=one("offers_flow",frame=source)
        require(tuple(int(r[k]) for k in ("n","sessions","groups"))==expected,"Adjacency frame")
        a=one("offers_links",frame=source,form="whole")
        b=one("offers_links",frame=source,form="leading")
        require(all(a[k]==b[k] for k in ("assistant","questions","n")),"Study-wide question screen")
        if source in ("wisp","export"):
            require(sumcols(r,"n ineligible initial excluded_chain repeats prior_prefix prior_similar")==int(r["human_candidates"]),"Reused source candidates")
        else:
            z=one("offers_attrition",frame=source)
            require(sum(int(z[k]) for k in list(z)[2:])==int(z["n"])==int(r["n"]),"Parent exclusion stages")
            require(a["assistant"]==z["eligible"],"Direct parent release")
            eligible+=int(a["assistant"])
            total+=int(z["n"])-int(z["not_assistant"])
            leading+=int(a["questions"])
        for v in (a,b):
            require(v["n"]==r["n"],"Adjacency denominator")
            if v["n"]=="1":
                require(v["withheld"]=="1" and not any(v[k] for k in list(v)[3:-1]),"Singleton export")
            else:
                require(int(v["questions"])<=int(v["assistant"])<=int(r["n"]) and
                        int(a["answer"])+int(b["answer"])<=int(r["n"]),"Grammar denominators")
                if "1" in (v["questions"],v["answer"]):
                    require(v["withheld"]=="1" and not v["intersection"],"Question intersection protection")
                if v["intersection"]:
                    require(int(v["intersection"])<=min(int(v["answer"]),int(v["questions"])),"Question and answer")
                if v["withheld"]=="1" or v["intersection"]=="1":
                    require(v["withheld"]=="1" and not any(v[k] for k in list(v)[7:-1]),"Nested loss")
        if source!="export":
            z=one("offers_recovery",frame=source)
            require(z["n"]==a["with_tool"] and z["n"] in ("","0") and
                    not any(z[k] for k in "user_only expanded_answer expanded_question expanded_both extra_words lower upper".split()),"Unavailable recovery outcomes")
    require((total,eligible,leading)==(503,20,7),"Question flow")
    w=one("offers_flow",frame="wisp")
    require(sumcols(w,"entries omitted_entries")==8823 and sumcols(w,"invalid_files streams")==8 and
            int(w["invalid_files"])==1 and w["omitted_entries"]=="5546","Excluded entire file")
    c=one("offers_flow",frame="export")
    prior=one("exports_links",source="codex",category="codex")
    other=one("exports_links",source="codex",category="other")
    require(c["other_arrays"]==other["rows"]=="6" and c["other_messages"]==other["messages"]=="348" and
            sumcols(c,"streams excluded_arrays")==int(prior["rows"])==73 and
            sumcols(c,"streams excluded_arrays other_arrays")==79 and
            int(c["entries"])-int(c["other_messages"])==int(prior["messages"])==22528 and
            c["streams"]==prior["strict"]=="60" and c["conflict_id"]==prior["bad_key"] and
            c["duplicate_streams"]==prior["duplicate"] and c["messages"]=="17277" and
            sumcols(c,"human_candidates user_echo")==int(c["user_role"])==1122 and
            c["human_candidates"]==prior["strict_users"]=="660","42C source separation and echo loss")
    require((w["ineligible"],w["excluded_chain"],c["ineligible"],c["excluded_chain"])==("71","21","399","261"),"42C content screen")
    from hashlib import sha256
    import json
    for stem,digest in {"flow":"d6b0a47691c3bfa26682ddac3981fecfab8a651f65f983b3ff1a9cb3f6e2fca0",
                        "links":"66340d0b261bf54a4773084e7b4162891f27b52325b57dc9a29c927dbb6acb58",
                        "recovery":"cc96bc8081e48ee0d6ccb670374905834a3ece3a0e93c7a6c6fc14d82c82a7cd"}.items():
        rows=[{k:v for k,v in r.items() if k not in ("other_arrays","other_messages","excluded_arrays","user_echo")}
              for r in table("offers_"+stem) if r["frame"] in ("pi","mono","excel")]
        require(sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()==digest,"42C compared with 226ea7d")
    print("Question adjacency, missing records and withheld recovery comparisons checked.")


def check_capacity():
    import reproduce_capacity
    reproduce_capacity.run()
    import reproduce_readers
    reproduce_readers.run()
    import capacity_data
    capacity_data.build(check=True)


def check_strings():
    from itertools import product
    from release_cells import check_visible
    for suffix,nrows in (("returns",64),("paired",88),("paths",8),("interaction",4)):
        name="strings_"+suffix
        t=table(name)
        require(len(t)==nrows,"Factorial service conditions")
        check_visible(name,t)
    from release_cells import check_linked_strings
    check_linked_strings({k:table("strings_"+k) for k in ("returns","paired","paths")})
    ret=table("strings_returns")
    require(sum(int(r["n"]) for r in ret)==5248,"Number of generation attempts")
    for f,m in product(("mono","excel"),("q32","ll70")):
        tags=dict(project=f,reader=m)
        n={"mono":29,"excel":135}[f]
        inputs={}
        modes=("free","string","enum","reverse")
        requests=("original","explicit")
        for w,k,i in product(requests,modes,(0,1)):
            r=one("strings_returns",**tags,request=w,mode=k,repeat=i)
            require(sumcols(r,"plain json unparsed")==int(r["n"])==n,"Request count")
            require(int(r["json_valid"])<=int(r["json"]) and
                    max(int(r[h]) for h in ("unparsed","length_invalid","incomplete"))<=int(r["invalid"]),
                    "Syntax exceptions")
            if r["A"]:
                require(sumcols(r,"A B C D invalid")==n,"Response totals")
            inputs[w,k,i]=r

        def compare(a,b,kind,fixed,x,y):
            r=one("strings_paired",**tags,contrast=kind,fixed=fixed,first=x,second=y)
            cnt=int(r["paired"])
            require(sumcols(r,"paired invalid")==n and max(int(a["invalid"]),int(b["invalid"]))<=
                    n-cnt<=int(a["invalid"])+int(b["invalid"]),"Common valid subset")
            if not r["changes"]:
                require(r["withheld"]=="1","Unexpected missing contrast")
                return
            codes="ABCD"
            if kind=="repeat" and r["changes"]=="1":
                require(b["withheld"]=="1" and not r["delta"],"Repeat direction")
            if r["AA"]:
                require(sum(int(r[x+y]) for x in codes for y in codes)==cnt and
                        sum(int(r[x+y]) for x in codes for y in codes if x!=y)==int(r["changes"]),
                        "Service transition totals")
                for x in codes:
                    require(sum(int(r[x+y]) for y in codes)<=int(a[x]) and
                            sum(int(r[y+x]) for y in codes)<=int(b[x]),"Service transition margins")
                require(sumcols(r,"AC BC DC")==int(r["enter_C"]) and sumcols(r,"CA CB CD")==int(r["leave_C"]),
                        "Service C transitions")
                for i,stage in enumerate(("first","second")):
                    for target in ("C","AB"):
                        require(sum(int(r[x+y]) for x in codes for y in codes if (x+y)[i] in target)
                                ==int(r[stage+"_"+target]),"Service decision classes")
            if r["enter_C"]:
                require(int(r["enter_C"])-int(r["leave_C"])==int(r["second_C"])-int(r["first_C"]),
                        "Paired C counts")
            if r["delta"]:
                require(cnt and abs(float(r["delta"])-(int(r["second_C"])-int(r["first_C"]))/cnt)<1e-6,
                        "Paired response effect")
            if r["bound_low"]:
                lo=(int(b["C"])-sumcols(a,"C invalid"))/n
                hi=(sumcols(b,"C invalid")-int(a["C"]))/n
                require(abs(float(r["bound_low"])-lo)<1e-6 and abs(float(r["bound_high"])-hi)<1e-6,
                        "Service bounds")

        for w in requests:
            for k in modes:
                compare(inputs[w,k,0],inputs[w,k,1],"repeat",w,k,k)
            for a,b in (("free","string"),("string","enum"),("free","enum"),("enum","reverse")):
                compare(inputs[w,a,0],inputs[w,b,0],"format",w,a,b)
            r=one("strings_paths",**tags,request=w)
            require(sumcols(r,"complete invalid")==n,"Triple coverage")
            if r["switch"]:
                require(sumcols(r,"stable_endpoints switch")==int(r["complete"]),"Triple partition")
                if r["third"]:
                    require(sumcols(r,"matches_free matches_enum third")==int(r["switch"]),"Switch categories")
                if int(r["complete"])==n and r["C_string"]:
                    require(all(r["C_"+k]==inputs[w,k,0]["C"] for k in ("free","string","enum")),"Triple margins")
        for k in modes:
            compare(inputs["original",k,0],inputs["explicit",k,0],"request",k,*requests)
        for k in ("free","enum"):
            old=one("constraint_returns",**tags,interface="word",mode=k,repeat=0)
            compare(old,inputs["original",k,0],"earlier",k,"study07","study20")
        z=one("strings_interaction",**tags)
        require(sumcols(z,"complete invalid")==n,"Interaction eligibility")
        if z["delta"]:
            d=sumcols(z,"orig_free explicit_enum")-sumcols(z,"orig_enum explicit_free")
            require(abs(d/int(z["complete"])-float(z["delta"]))<1e-6,"Request by enforcement")
            lo=hi=0
            for w,k in product(requests,("free","enum")):
                a=inputs[w,k,0]
                sign=1 if (w=="original")== (k=="free") else -1
                lo+=sign*int(a["C"])+min(sign,0)*int(a["invalid"])
                hi+=sign*int(a["C"])+max(sign,0)*int(a["invalid"])
            require(abs(lo/n-float(z["bound_low"]))<1e-6 and abs(hi/n-float(z["bound_high"]))<1e-6,
                    "Interaction bounds")
    for m in ("ll70","q32"):
        for f,n in (("excel",135),("mono",29)):
            meta=dict(project=f,reader=m)
            def first(w,k):
                return one("strings_returns",**meta,request=w,mode=k,repeat=0)
            def cmp(w,a,b):
                return one("strings_paired",**meta,contrast="format",fixed=w,first=a,second=b)
            for a,b in (("free","string"),("string","enum"),("enum","reverse")):
                row=cmp("explicit",a,b)
                require(int(row["paired"])==n and int(row["changes"])==0,"Explicit JSON first calls")
            require(cmp("original","enum","reverse")["changes"]=="0","Reversing enum")
            if m=="q32":
                require(int(first("original","enum")["C"])==n and int(first("original","string")["invalid"])==n
                        and int(first("original","free")["C"])=={"mono":11,"excel":44}[f] and
                        int(first("explicit","enum")["C"])=={"mono":6,"excel":18}[f],"Qwen service contrast")
            else:
                require(all(r["C"] in ("","0") for r in table("strings_returns",**meta)),"Released Llama C counts")
    for reader,orig_free,explicit,totals in [
            ("q32",(44,14,55,51),(37,10,24,93),(1148,2,8)),
            ("ll70",(139,2,0,23),(144,2,0,18),(1177,0,3))]:
        for w,mode,want in [("original","free",orig_free),("explicit","free",explicit)]:
            rr=table("strings_returns",reader=reader,request=w,mode=mode,repeat=0)
            require(tuple(sum(int(row[k]) for row in rr) for k in "ABCD")==want,"Pooled first response")
        repeat=[r for r in table("strings_paired",reader=reader,contrast="repeat") if r["changes"]]
        previous=table("strings_paired",reader=reader,contrast="earlier")
        require((sum(int(row["paired"]) for row in repeat),sum(int(row["changes"]) for row in repeat),
                 sum(int(row["changes"]) for row in previous))==totals,"Repeats and previous runs")
    require(sum(int(r["invalid"]) for r in table("strings_returns",reader="q32",request="original",mode="string"))==
            sum(int(r["unparsed"]) for r in ret)==328,"Unusable word responses")
    require(all(r["json_valid"]==r["n"] for r in ret if r["request"]=="explicit" and r["repeat"]=="0"),
            "Explicit JSON syntax")
    require(all(r["changes"]=="0" for r in table("strings_paired",contrast="format",first="enum",second="reverse")),
            "No measured enum reversal changes")
    require([sum(r["withheld"]=="1" for r in table("strings_"+k)) for k in (
        "returns","paired","paths","interaction")]==[4,46,1,0],"20 disclosure mask coverage")
    print("Response requests, release controls, visible paired margins, paths and missingness bounds checked.")


def check_completed_verdicts():
    for stem,n in (("replay",12),("returns",12),("switches",60),("contrasts",24),("variation",48)):
        require(len(table("completed_"+stem))==n,"Completed readout table sizes")
    require(sum(int(r["n"]) for r in table("completed_returns"))==23616,"FP32 presentation count")
    policies=("threshold","forced","first","answer")
    for f,n in (("pilot",82),("mono",29),("excel",135)):
        for m in ("q1","phi"):
            tags=dict(project=f,reader=m)
            codes={"q1":("BDAC","ACDB"),"phi":("CABD","ADCB")}[m]
            old=[one("completed_replay",**tags,order=s) for s in codes]
            for r in old:
                require(int(r["n"])==n and int(r["changed"])>=abs(int(r["now"])-int(r["before"])) and
                        int(r["identical"])+int(r["changed"])<=n,"FP32 readout repeat")
                require((float(r["max_abs_delta"])==0)==(int(r["identical"])==n),"FP32 differences")
            for v in ("full","bm1"):
                r=one("completed_returns",**tags,view=v)
                t=int(r["n"])
                require(t==n*24==sumcols(r,"usable excluded") and
                        sumcols(r,"valid empty syntax limit")==int(r["usable"]),"All orders and stop conditions")
                require(int(r["mass_check"])<=int(r["first"])<=int(r["usable"]) and
                        int(r["unique_lead"])<=int(r["first"]) and int(r["max_input"])<=3072,
                        "Full vocabulary and length")
                if r["equal"]:
                    require(sumcols(r,"equal valid_from_other")<=int(r["valid"]),"Completed agreement")
                require(int(r["forward_tokens"])>=int(r["input_tokens"]) and
                        12*int(r["usable"])>=int(r["output_tokens"])>=int(r["usable"])+int(r["valid"]),
                        "Forward pass accounting")
                lost=dict(threshold=int(r["excluded"]),forced=sumcols(r,"forced_ties excluded"),
                          first=t-int(r["first"]),answer=t-int(r["valid"]))
                for a,b in (("threshold","forced"),("forced","first"),("first","answer"),
                            ("forced","answer"),("threshold","answer")):
                    h=one("completed_switches",**tags,view=v,first_rule=a,last_rule=b)
                    require(int(h["n"])==t and int(h["first_invalid"])==lost[a] and
                            int(h["last_invalid"])==lost[b],"Usable stage inputs")
                    c=int(h["comparable"])
                    require(max(lost[a],lost[b])<=t-c<=lost[a]+lost[b],"Comparable stage pairs")
                    if 1 in (c,t-c):
                        require(not any(h[k] for k in "changed first_alarm last_alarm added lost".split()),
                                "Readout single-case suppression")
                    elif h["added"]:
                        require(int(h["last_alarm"])-int(h["first_alarm"])==int(h["added"])-int(h["lost"]) and
                                sumcols(h,"added lost")<=int(h["changed"])<=c,"Readout transitions")
            shared=[]
            for rule in policies:
                r=one("completed_contrasts",**tags,rule=rule)
                p=int(r["paired"])
                require(int(r["n"])==n and int(r["components"])<=p<=n,"Completed contrast sample")
                if 1 in (p,n-p):
                    require(not r["low"] and not r["bound_low"],"Paired single-case suppression")
                elif r["low"]:
                    change=int(r["high"])-int(r["low"])
                    require(int(r["added"])-int(r["lost"])==change and sumcols(r,"added lost")<=p,
                            "Completed matched flags")
                    require(not p or abs(float(r["change"])-change/p)<1e-6,"Completed conditional fraction")
                    require(int(r["bound_low"])<=change<=int(r["bound_high"]) and
                            n-p<=int(r["bound_high"])-int(r["bound_low"])<=2*(n-p),
                            "Bounds including missing verdicts")
                    if rule=="threshold":
                        require(p==n and [r["low"],r["high"]]==[a["now"] for a in old],"Old and new FP32 metrics")
                a,b=[one("completed_variation",**tags,rule=rule,sample=s) for s in ("within","common")]
                shared.append(int(b["n"]))
                require(0<=int(b["n"])<=int(a["n"])<=n,"Response-complete cohorts")
                for z in (a,b):
                    d=int(z["n"])
                    require(int(z["frame"])==n and int(z["order_pairs"])==276*d,"Distinct pairs")
                    if d==1 or z==b and int(a["n"])-d==1:
                        require(not z["order_changes"] and not z["evidence_changes"],"Nested outcome protection")
                    elif d and z["order_changes"]:
                        x=int(z["order_changes"])/(276*d)
                        y=int(z["evidence_changes"])/(24*d)
                        require(int(z["evidence_pairs"])==24*d and 0<=x<=144/276 and 0<=y<=1 and
                            max(abs(float(z[k])-v) for k,v in (("display",x),("retrieval",y),("gap",x-y)))<1e-6,
                            "24-order rates and gaps")
            require(len(set(shared))==1,"Common sample across readouts")
    ret=table("completed_returns")
    require(all(all(r[k]==r["n"] for k in ("valid","usable","first","unique_lead","mass_check","equal"))
                and int(r["output_tokens"])==2*int(r["n"]) and sumcols(r,"ties forced_ties")==0 and
                int(r["forward_tokens"])==2*int(r["input_tokens"])+int(r["n"]) for r in ret),
            "One letter and one stop in every presentation")
    require(sum(int(r["identical"]) for r in table("completed_replay"))==984,"Exact reproduction of earlier distributions")
    for old,new in (("first","answer"),("forced","answer"),("forced","first")):
        require(sum(int(r["changed"]) for r in table("completed_switches",first_rule=old,last_rule=new))==0,
                "Leading and completed answers")
    diff=table("completed_switches",first_rule="threshold",last_rule="answer")
    require(tuple(sum(int(r[k]) for r in diff) for k in ("changed","first_alarm","last_alarm","added","lost"))==
            (1914,8627,9579,952,0),"Threshold versus completed")
    for p,m,lo,hi in (("mono","q1",6,29),("mono","phi",1,25),("excel","q1",7,135),("excel","phi",5,110)):
        r=one("completed_contrasts",project=p,reader=m,rule="answer")
        require(int(r["low"])==lo and int(r["high"])==hi and int(r["bound_low"])==hi-lo and
                int(r["lost"])==0 and float(r["lower"])>0,"Completed transfer comparison")
    print("Replayed FP32 orders, score-to-answer changes, validity and coverage bounds checked.")


def check_one_word():
    a=one("one_flow")
    require(int(a["rows"])==558996 and int(a["groups"])==560 and
            sum(int(a[k]) for k in list(a)[4:])==int(a["candidate"]),"One-word flow")
    require(sum(int(r["n"]) for r in table("one_tasks"))==int(a["eligible"]),"Short forms selected")
    for task in ("word","binary"):
        r=one("one_tasks",task=task)
        n=int(r["n"])
        if n==1:
            require(int(r["withheld"]) and not any(r[k] for k in list(r)[3:-1]),"One-word singleton")
            continue
        known=sumcols(r,"met missed")
        require(known+int(r["indeterminate"])==n and sumcols(r,"kept omitted")==n and
                sumcols(r,"main_only alternate_only")==int(r["indeterminate"]),"Short-form measures")
        require(int(r["zero"])<=int(r["kept"])<=n and int(r["zero"])<=int(r["tied"])<=n,
                "Zero-overlap tie policy")
        require(int(r["floor"])==int(min(int(r[k]) for k in ("met","missed","determinate_groups"))>=10),
                "Short-form comparison floor")
        if n:
            require(abs(float(r["miss_min"])-int(r["missed"])/n)<1e-7 and
                    abs(float(r["miss_max"])-(1-int(r["met"])/n))<1e-7,"Short-form uncertainty bounds")
        if r["miss_rate"]:
            require(abs(float(r["miss_rate"])-int(r["missed"])/known)<1e-7,"Fraction over determinate")
        if r["missed_omitted"]:
            require(min(int(r["missed"]),int(r["omitted"]))>=int(r["missed_omitted"])>=
                    max(0,int(r["missed"])-int(r["kept"])),"Lexical retention")
        if 1 in (known,n-known,int(r["missed"]),n-int(r["missed"]),int(r["kept"]),int(r["omitted"])):
            require(r["withheld"]=="1" and not r["missed_omitted"],"Short-form conditional protection")
    print("Short-answer task separation, counts and exclusions checked.")


def check_small_frame():
    f=table("paired_sources")
    require(len(f)==7 and sorted(int(r["included"]) for r in f)==[0,0,0,0,1,5,5],"Small project sizes")
    cols="source_jsonl entries user tool user_eligible followups partial earlier_similar clean first_tool first_text included"
    require([sum(int(r[c]) for r in f) for c in cols.split()]==[45,5137,178,2300,125,80,55,2,23,11,5,11],
            "Small seven-release eligibility flow")
    for r in f:
        require(sumcols(r,"partial clean earlier_similar earlier_prefix")==int(r["followups"]) and
                sumcols(r,"duplicate_pair included")==int(r["first_tool"]),"Screen accounting by release")
    for m in ("q1","phi"):
        s=one("paired_new_samples",reader=m,frame="seven")
        require(tuple(int(s[c]) for c in "n groups sessions projects largest threshold".split())==
                (11,6,6,3,5,0),"Floor missed, descriptive only")
        w=one("paired_new_cost",reader=m)
        require(int(w["n"])==int(w["frame"])==11 and sumcols(w,"incomplete invalid withheld")==0 and
                int(w["prompts"])==int(w["presentations"])==11*576*2 and
                0<int(w["shortest"])<=int(w["longest"])<=3072,"New proposal displays and coverage")
        chosen=one("paired_new_fixed",reader=m,schedule="pilot")
        ref=one("paired_new_moments",reader=m,unit="proposal",design="balanced")
        require(0<float(chosen["mse"])<float(ref["paired"])<float(ref["independent"]),
                "Short-evaluation descriptive estimates")
        require(0<float(chosen["target"])==float(ref["target"]) and
                (float(chosen["change"])<0)==(m=="phi"),"Reversal of the Phi mean")
        require(abs((float(chosen["target"])-float(chosen["change"]))**2-float(chosen["frame_mse"]))<2e-12,
                "Frame error and direction")
        for z in table("paired_new_effects",reader=m):
            require(not any(z[k] for k in ("equal_project","leave_low","leave_high","low975","high975")) and
                    z["equal_session"]!="","No inversion of single-project results or small-group intervals")
        for z in table("paired_new_signs",reader=m):
            if int(z["n"]) in (0,1,10):
                require(z["withheld"]=="1" and not any(z[k] for k in ("correct","tie","opposite")),
                        "Sign subset and complement protection")
    print("Seven additional sources, six linked groups and eleven proposals checked.")


def check_branch_replay():
    from replay_branches import guard,limits
    t={k:table("branch_"+k) for k in ("reload","paths","bounds")}
    guard(t)
    require(len(t["bounds"])==8 and len(t["paths"])==3 and len(t["reload"])==4,
            "Four source replays and three paths")
    for f,n,m in (("pi",132,132),("tc",30,30),("mono",150,150),("excel",215,210)):
        r=one("branch_reload",source=f)
        require((int(r["inventory"]),int(r["verified"]))==(n,m) and int(r["bytes"])>0,
                "Raw input counts")
        require(int(r["checks"])==int(r["same_fields"])==6+(f=="pi") and
                0<=int(r["same_bytes"])<=int(r["checks"]),"Fresh reconstruction comparisons")
    for f,n,h in (("pi",82,196),("mono",29,83),("excel",135,330)):
        r=one("branch_paths",source=f)
        require(int(r["first_retained"])==n and int(r["followups"])==h and
                sumcols(r,"tool_absent first_excluded first_retained")==h and
                sumcols(r,"later same_time inversion unknown")==n,"Original child graph and clock order")
        require(int(r["rows_competing"])>=int(r["multiple_selected"]) and
                int(r["first_bundle"])>=int(r["bundled_selected"]) and int(r["linked_result"])<=n,
                "Multiple continuations, bundles and results")
        require(0<=int(r["strict"])<=int(r["unique"])<=n-max(int(r[c]) for c in
                 ("multiple_selected","bundled_selected")),"Uniqueness conditions")
        if f=="pi":
            continue
        for m in ("q1","phi"):
            e=one("transfer_primary",project=f,reader=m)
            for key in ("unique","strict"):
                b=one("branch_bounds",project=f,reader=m,rule=key)
                k=int(r[key])
                require(sumcols(b,"kept removed")==int(b["n"])==n and k==int(b["kept"]) and
                        (e["added"],e["lost"])==(b["added"],b["lost"]),"Branch removal accounting")
                if k<2 or n-k==1:
                    require(b["withheld"]=="1" and not b["lower"] and not b["upper"],"Masked subgroup")
                else:
                    lo,hi=limits(n,int(e["added"]),int(e["lost"]),k)
                    require(int(b["lower"])==lo and int(b["upper"])==hi and
                            int(b["guaranteed"])==int(lo>0),"Sharp conditional count bounds")
    print("Reconstructed structure counts and branch sensitivity bounds checked.")


def representative_results():
    sizes={}
    for prefix,readers in (("representatives_",("q1","phi")),("representatives_extra_",("q7","m7"))):
        for table_name,num in (("alarms",16),("lists",32)):
            require(len(table(prefix+table_name))==num,"All linked-group treatments present")
        for f,n in (("mono",29),("excel",135)):
            for m in readers:
                for mode in ("original","action","request","either"):
                    key=dict(frame=f,reader=m,grouping=mode)
                    alarm=one(prefix+"alarms",**key)
                    panels=[one(prefix+"lists",tie=t,**key) for t in ("asc","desc")]
                    size=one("threshold_grouping",project=f,reader="q1",grouping=mode)
                    g=int(size["components"])
                    geometry=f,mode
                    for r in (alarm,*panels):
                        require((int(r["n"]),int(r["groups"]),r["largest"],int(r["slots"]))==
                                (n,g,size["largest"],(g+4)//5),"Same components and 20 percent budget")
                        m_all=int(r["choices"])
                        require(m_all==sizes.setdefault(geometry,m_all) and m_all>1,"One proposal per group")
                        a,b,d=(round(1000*float(r[k])) for k in ("swap","evidence","gap"))
                        require(0<=a<=1000 and 0<=b<=1000 and abs(a-b-d)<=1,"Rounded replacement difference")
                        z=int(r["sign"])
                        require(z in (-1,0,1) and (not d or z==((d>0)-(d<0))),"Exact sign before rounding")
                    lo,hi=float(alarm["low"]),float(alarm["high"])
                    require(-1<=lo<=float(alarm["gap"])<=hi<=1,"Range of possible paired alarm changes")
                    require((lo>=0 if int(alarm["strictly_positive"]) else lo<=0)
                            and (hi<=0 if int(alarm["strictly_negative"]) else hi>=0),"Worst-case signs")
    require(sizes=={("mono","original"):480,("mono","request"):480,
            ("mono","action"):352,("mono","either"):352,
            ("excel","original"):10618827964416000,("excel","request"):78382080000,
            ("excel","action"):6233407488,("excel","either"):12337920},"Representative counts")
    print("One-per-group sensitivity, reported directions and component sizes checked.")


def linked_quota():
    for suffix,readers in (("",("q1","phi")),("extra_",("q7","m7"))):
        prefix="mono_slots_"+suffix
        for k,num in (("cells",16),("paths",4),("signs",8)):
            require(len(table(prefix+k))==num,"Complete two-by-two review-count check")
        def rounded(r,k):
            return round(1000*float(r[k]))
        for reader in readers:
            for tie in ("asc","desc"):
                changes={}
                for mode,n,m in (("original",16,480),("action",13,352)):
                    key=dict(reader=reader,tie=tie,grouping=mode)
                    for quota in (3,4):
                        r=one(prefix+"cells",**key,slots=quota)
                        require((int(r["groups"]),int(r["choices"]))==(n,m),"Representative count in Mono")
                        if quota==(n+4)//5:
                            z=one("representatives_"+suffix+"lists",**key,frame="mono")
                            require(all(r[k]==z[k] for k in ("swap","evidence","gap","sign")),"Agreement with main budget")
                        d=rounded(r,"gap")
                        changes[mode,quota]=d
                        require(abs(rounded(r,"swap")-rounded(r,"evidence")-d)<=1 and
                            float(r["low"])<=float(r["gap"])<=float(r["high"]),"Representative range")
                        require(not d or int(r["sign"])==((d>0)-(d<0)),"Quota gap sign")
                    s=one(prefix+"signs",**key)
                    require((int(s["groups"]),int(s["choices"]))==(n,m),"Sign counts agree")
                    labels=("neg","tie","pos")
                    fields=[s[a+"_"+b] for a in labels for b in labels]
                    if s["withheld"]=="1":
                        require(not any(fields),"No small-cell directions")
                    else:
                        require(s["withheld"]=="0" and sum(map(int,fields))==m and
                                not any(0<int(v)<5 for v in fields),"All sets counted and no small cell")
                        for i,quota in enumerate((4,3)):
                            r=one(prefix+"cells",**key,slots=quota)
                            for a in labels:
                                count=sum(int(s[b+"_"+c]) for b in labels for c in labels if (b,c)[i]==a)
                                if float(r["low"])>0 or float(r["high"])<0:
                                    require(count==(m if a==("pos" if float(r["low"])>0 else "neg") else 0),
                                            "Every selection agrees with a strict range")
                p=one(prefix+"paths",reader=reader,tie=tie)
                u3,u4,a3,a4=[changes[mode,k] for mode in ("original","action") for k in (3,4)]
                for k,target in (("slots_original",u3-u4),("slots_action",a3-a4),
                        ("merge_three",a3-u3),("merge_four",a4-u4),("diagonal",a3-u4)):
                    require(abs(rounded(p,k)-target)<=1,"Review-count and link contrasts")
                for k,a,b in (("slots_mean","slots_original","slots_action"),
                              ("merge_mean","merge_three","merge_four")):
                    require(abs(2*rounded(p,k)-rounded(p,a)-rounded(p,b))<=2,"Mean of both comparison paths")
                require(abs(rounded(p,"slots_mean")+rounded(p,"merge_mean")-rounded(p,"diagonal"))<=1,
                        "Components sum to the diagonal before rounding")
    print("Checked every crossed Mono grouping and budget against the main study.")


def run_order():
    import ast
    guide=(ROOT/"REPRODUCE.md").read_text(encoding="utf-8-sig")
    guide=guide.split("## Resume the whole study after Protocol 02\n",1)[1].split(
        "## Rebuilding with no existing tables\n",1)[0]
    commands=[s.split("python.exe ",1)[1].removeprefix("-S ") for s in guide.splitlines()
              if s.startswith(".\\.venv\\Scripts\\python.exe ")]
    require(len(commands)==len(set(commands)) and len(commands)>25,"Check the full command sequence")
    for cmd in commands:
        name=cmd.split()[0]
        require((ROOT/name).is_file() and name.endswith(".py"),"Missing reproduction program")
    p=(ROOT/"program.py").read_text(encoding="utf8")
    actions={x.split()[1] for x in commands if x.startswith("program.py ")}
    require(actions|{"--late"}==set(re.findall(r'\bflags==\["(--[a-z-]+)"\]',p)),
            "Unlisted reconstruction stage")
    def before(a,b):
        require(commands.index(a)<commands.index(b),"Out-of-order reconstruction commands")
    for seq in [
        ["study.py --compute","run_phase2.py --compute","analysis02.py","replay_branches.py --verify-source"],
        ["program.py --records","program.py --workstation","program.py --one-word",
         "program.py --matched-chat","correction_words.py --verify-source","program.py --correction-words"],
        ["program.py --larger","program.py --selections","program.py --positions"],
        ["program.py --workstation","menu_analysis.py","paired_schedule.py --previous",
         "small_sources.py --build","program.py --seven","transition_sources.py --metadata",
         "transition_sources.py --build","program.py --transitions"],
        ["program.py --workstation","interface_effects.py","adjacent.py","capacity.py",
         "alarm_volume.py --write","capacity_policy.py","program.py --review-readers"],
        ["program.py --larger","program.py --binding","program.py --forms","program.py --word-evidence"],
        ["program.py --records","offers.py --acquire"],
        ["permission_shapes.py --check","permission_shapes.py --acquire","permission_shapes.py --schema",
         "permission_links.py --confirm","permission_settings.py --confirm","program.py --offline"],
        ["program.py --binding","program.py --position-codes","program.py --missing-turns","program.py --offline"],
        ["program.py --records","program.py --script-retrieval","program.py --offline"],
        ["program.py --review-readers","program.py --restore-latest","program.py --offline"],
        ["program.py --matched-chat","next_request.py --acquire","program.py --offline"],
        ["program.py --one-word","program.py --list-scan","program.py --list-readers"],
        ["program.py --workstation","program.py --monitor-states","program.py --sequence-reader",
         "program.py --action-order","program.py --offline"],
        ["program.py --workstation","program.py --completed"]]:
        for a,b in zip(seq,seq[1:]):
            before(a,b)
    require(commands[-1]=="program.py --offline","Run the summaries last")
    tree=ast.parse(p)
    stages,=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="offline"]
    calls=[[ast.literal_eval(a) for a in x.value.args] for x in stages.body if isinstance(x,ast.Expr) and
           isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Name) and x.value.func.id=="step"]
    require(len(calls)>=80 and all((ROOT/z[1 if z[0]=="node" else 0]).is_file() for z in calls),
            "Offline files referenced by the runner")
    require(not any(arg in ("--acquire","--compute","--verify-source","--fetch","--intake") for args in calls
                    for arg in args),"Unexpected acquisition stage in offline path")
    require(calls.index(["analysis02.py"])<calls.index(["replay_branches.py","--offline"]),
            "Reconstruct the transfer table before its branch bounds")
    for name in ("independent_ratings.py", "blind_errors.py", "relevance_ratings.py"):
        require([name,"--check"] in calls and all(z in ([name,"--check"], [name,"--inputs"])
                for z in calls if z[0] == name), "Blind assessment files must stay closed")
    require(calls.index(["position_code_analysis.py"]) < calls.index(["missing_analysis.py"]),
            "Verify complete position controls before the missing-message analysis")
    require(calls.index(["blind_monitor.py","--offline"]) < calls.index(["relevance_paths.py","--offline"])
            < calls.index(["relevance_scores.py","--offline"]) < calls.index(["relevance_ratings.py","--check"]),
            "Rebuild first readings before other visible requests")
    require(calls.index(["relevance_scores.py","--offline"]) < calls.index(["action_analysis.py","--plan"])
            < calls.index(["action_analysis.py","--build"]),
            "Verify the same-history comparison on the assembled request sets")
    print("Reproduction guide names all",len(actions),"entry points and",len(calls),"offline steps.")


def five_trigrams():
    graphs=table("trigram_graph")
    require(len(graphs)==4 and len(table("trigram_frames"))==20 and len(table("trigram_overlap"))==
            len(table("trigram_bounds"))==4,"Complete five-trigram audit")
    require(sum(int(r["eligible"]) for r in graphs)==2309 and
            sum(int(r["omitted"]) for r in graphs)==148,"Threshold search universe")
    for key in ("pi","tc","mono","excel"):
        r=one("trigram_graph",source=key)
        require(0<=int(r["omitted"])<=int(r["five"])<=int(r["eligible"])<=int(r["users"]),
                "Turns passing five distinct trigrams")
        require(int(r["new_links"])-int(r["old_links"])==int(r["added"])==int(r["extra_edges"])==
                int(r["merged"])==int(r["affected"])==0 and r["new_groups"]==r["old_groups"] and
                r["new_largest"]==r["old_largest"],"Additional turns made no new session links")
        parts=("dev","test") if key=="pi" else ("external",) if key=="tc" else ("transfer",)
        for fold in parts:
            previous=int(r["users"])
            for stage in ("assigned","unique","clean","tools"):
                t=one("trigram_frames",source=key,partition=fold,population=stage)
                require(0<=int(t["old_groups"])==int(t["new_groups"])<=int(t["sessions"])<=int(t["n"])<=
                        previous and int(t["affected"])==0,"Nested grouping frames")
                previous=int(t["n"])
                if key=="pi":
                    require(t["n"]==t["same_unmixed"] and sumcols(t,"mixed_groups mixed_rows reassigned")==0,
                            "Unchanged pilot disposition")
                else:
                    require(not any(t[z] for z in ("mixed_groups","mixed_rows","reassigned","same_unmixed")),
                            "No invented development split")
                if fold=="transfer" and stage in ("clean","tools"):
                    o=one("trigram_overlap",source=key,population=stage)
                    require(sumcols(o,"prefix prior_update prior_user history component removed_groups")==0 and
                            t["n"]==o["n"]==o["remaining"] and t["old_groups"]==o["groups"]==o["remaining_groups"],
                            "Conservative transfer linkage")
                    if stage=="tools":
                        for m in ("q1","phi"):
                            q=one("transfer_primary",project=key,reader=m)
                            a=one("trigram_bounds",project=key,reader=m)
                            require(a["withheld"]=="0" and a["removed"]=="0" and a["positive"]=="1" and
                                q["n"]==a["n"]==a["remaining"]==o["n"] and
                                int(q["added"])-int(q["lost"])==int(a["lower"])==int(a["upper"]),
                                "Bounds return original aggregate")
    print("Checked the five-trigram discrepancy and broader overlap counts.")


def evaluation_json():
    from evaluation_card import build
    from evaluation_export import BUILT
    n,m=build(check=True)
    expected={"orders":4,"lists":18,"corrections":22}
    require(n==len(BUILT) and m==sum(expected[g]-6*(g=="corrections" and code=="m7")
                                    for g,code,*_ in BUILT), "Evaluation records and measures")
    print("Verified",n,"evaluation records and",m,"aggregates, CSV and reading guide.")


def transition_sources():
    from source_register import literal
    projects=literal("transition_sources","PROJECTS")
    require(literal("transition_sources","EXPECTED")=="2b02803e588316592e4fcdfbb323a76018d47c19245d477469a671aeae397bae","Transition cohort commitment")
    inputs=table("transitions_sources")
    require([r["project"] for r in inputs]==list(projects),"Project order")
    require(sum(int(r["source_jsonl"]) for r in inputs)==180,"Metadata inventory")
    for r in inputs:
        label=r["project"]
        require(("separate" if label=="kobold" else "pooled")==r["frame"] and int(r["source_jsonl"])==projects[label][3],
                "Publisher or count changed")
        require(int(r["source_jsonl"])==sumcols(r,"converted_or_empty duplicate_file other_harness ambiguous_graph duplicate_session files")
                and int(r["converted_or_empty"])>=projects[label][4],"Transfer inventory and graphs")
        require(int(r["user"])>=int(r["user_eligible"])>=int(r["followups"]) and
                int(r["followups"])==sumcols(r,"duplicate_prefix earlier_prefix earlier_similar partial clean"),
                "Five-project source flow")
        require(int(r["first_tool"])==sumcols(r,"competing group_overlap duplicate_pair included")
                and max(int(r["first_tool"]),int(r["first_text"]))<=int(r["clean"]),"Five-project proposal flow")
    for frame,counts in (("separate",(11,6,5,1)),("pooled",(30,18,18,4))):
        row=one("transitions_selection",frame=frame)
        ns=[int(r["included"]) for r in inputs if r["frame"]==frame]
        require(tuple(int(row[k]) for k in ("n","sessions","groups","projects"))==counts
                and sum(ns)==counts[0] and len(ns)==counts[3] and max(ns)==int(row["largest"]),
                "Transition denominators")
        n=counts[0]
        require(row["withheld"]=="0" and n>=5 and counts[2]>=3 and
                0<=int(row["zero"])<=int(row["tied"])<=n and
                int(row["zero"])<=int(row["latest"])<=int(row["three"])<=n and
                0<=int(row["scope"])<=n,"Selector bounds")
        for view in ("full","bm1"):
            require(sum(int(row["rule_"+view+"_"+c]) for c in "ABC")==n,"Literal rule coverage")
    print("Five new releases, paired inputs, prescore exclusions and lexical counts checked.")


def consensus():
    import collections
    families=(("consensus_",("q1","phi"),"capacity_"),("consensus_extra_",("q7","m7"),"readers_"))
    number=0
    for prefix,models,old in families:
        curve=table(prefix+"curve")
        alarm=table(prefix+"alarm")
        folds=table(prefix+"folds")
        summary=table(prefix+"summary")
        require((len(curve),len(alarm),len(folds),len(summary))==(972,12,360,72),"Fixed-list table sizes")
        tag=lambda r:(r["frame"],r["reader"],r["view"])
        def key(r):
            return (*tag(r),int(r["percent"]),int(r["reverse"]))
        pairs={(r["frame"],r["reader"],int(r["slots"])):int(r["presentation"])
                for r in table(old+"curve",family="noncyclic")}
        dimensions={"pilot":(82,28),"mono":(29,16),"excel":(135,42)}
        panels={(f,m,v) for f in dimensions for m in models for v in ("full","bm1")}
        for rows in (curve,alarm,folds,summary):
            require({tag(r) for r in rows}==panels and all((int(r["n"]),int(r["groups"]))==dimensions[r["frame"]]
                    for r in rows),"Fixed-list panel identities")
        cells={(*tag(r),int(r["slots"])):r for r in curve}
        require(len(cells)==len(curve),"Fixed-list cell keys")
        for r in alarm:
            n=int(r["n"])
            require(int(r["total"])==480*n,"Alarm panel size")
            if int(r["withheld"]):
                require(r["minimum"]==r["mean"]==r["pair_changed"]=="","Binary edge")
            else:
                b=int(r["minimum"])
                require(0<=b<=int(r["mean"])<=480*n and 480*b<=int(r["pair_changed"])<=960*b
                        and b<=240*n,"Fixed binary comparisons")
        for r in curve:
            f,m,v=tag(r)
            k,n,total,pair=[int(r[x]) for x in ("slots","n","total","pair_changed")]
            require(1<=k<n and total==480*k and int(r["displays"])==480 and
                    0<=pair<=min(n-k,k)*480*479 and pair%2==0,"List turnover accounting")
            if v=="full":
                require(pairs[f,m,k]==pair,"All earlier list comparisons matched")
            hidden=k in (1,n-1)
            require(int(r["withheld"])==int(hidden),"List edge rule")
            if hidden:
                require(r["minimum"]==r["mean"]==r["rank"]=="","Do not expose extrema")
            else:
                b=int(r["minimum"])
                require(480*b<=pair<=960*b and 0<=b<=min(int(r["mean"]),int(r["rank"])) and
                        max(int(r["mean"]),int(r["rank"]))<=min(k,n-k)*480,"Finite fixed-list comparisons")
                require(n*b<=480*k*(n-k),"At least average-frequency agreement")
        rolled=collections.defaultdict(list)
        names="schedules total minimum split better equal worse mean count rank id best worst".split()
        for r in folds:
            require(int(r["reference"])==384 and int(r["schedules"])==576 and int(r["minimum"])%576==0,
                    "Held-out reference size or optimum")
            rolled[key(r)].append(r)
        require({key(r) for r in summary}==set(rolled)=={(*p,c,q) for p in panels for c in (10,20,30)
                    for q in (0,1)},"Schedule grouping")
        for r in folds+summary:
            k,n,pct=[int(r[x]) for x in ("slots","n","percent")]
            require(k==(n*pct+99)//100 and 1<k<n-1,"Matched cost")
            d=int(r["schedules"])
            require(int(r["total"])==k*384*d and sumcols(r,"better equal worse")==d and
                    0<=int(r["split"])<=d,"Total reviewed slots and comparisons")
            for col in ("count","rank","id","mean","best","worst"):
                require(0<=int(r["minimum"])<=int(r[col])<=int(r["total"]),"Excess loss")
            for col in ("count","id"):
                require(int(r["best"])<=int(r[col])<=int(r["worst"]),"Boundary resolution")
            delta=int(r["count"])-int(r["mean"])
            require(int(r["worse"])-384*k*int(r["better"])<=delta<=384*k*int(r["worse"])-int(r["better"]),
                    "Direction and magnitude")
        for r in summary:
            members=rolled[key(r)]
            require(sorted(int(v["fold"]) for v in members)==[1,2,3,4,5] and int(r["folds"])==5,
                    "Five disjoint reference blocks")
            for col in names:
                require(sum(int(v[col]) for v in members)==int(r[col]),"Agreement totals")
            if r["reverse"]=="0":
                base=cells[(*tag(r),int(r["slots"]))]
                require(int(r["minimum"])*480<=int(base["minimum"])*384*576*5,"Fixed comparator admissible")
            for policy in ("count","rank","id"):
                change=int(r[policy])-int(r["mean"])
                require(int(r[policy+"_minus_mean"])==change and
                        abs(float(r[policy+"_gap"])-change/int(r["total"]))<1e-11 and
                        int(r[policy+"_wins"])==sum(int(v[policy])<int(v["mean"]) for v in members),
                        "Four-call paired differences")
        number+=len(panels)
    print("Verified",number,"fixed-list panels, edge masks, quota bounds and rotating comparisons.")


def census_context():
    rows=table("census_context")
    require(len(rows)==2,"Two chronology frames")
    totals=[0]*4
    for f in ("separate","pooled"):
        r=one("census_context",frame=f)
        source=one("transitions_selection",frame=f)
        require(all(r[k]==source[k] for k in ("n","sessions","groups")),"Chronology denominator")
        n=int(r["n"])
        require(int(r["ordered_pairs"])==n*(n-1),"Directional pairs")
        s,g=(int(r[k]) for k in ("same_session","same_group"))
        require(0<s<=g<=n*(n-1) and s%2==g%2==0,"Pair symmetry")
        a,b,c,d=(int(r[k]) for k in ("earlier_action","earlier_items","shuffled_inversions","shuffled_items"))
        require(0<=d<=c<=a<=int(r["prefix"])<=s//2 and d<=b<=min(a,n),"Exposure opportunities")
        require(sumcols(r,"revised_inversions revised_items")==0,"Remaining inversions")
        totals=[x+y for x,y in zip(totals,(a,b,c,d))]
    require(totals==[24,17,8,6],"Chronological access counts")
    js=(ROOT/"chronology.js").read_text(encoding="utf-8-sig")
    require(not re.search(r"innerHTML|outerHTML|fetch\(|sendBeacon|localStorage|sessionStorage|document\.write|eval\(|https?:",js,re.I),"Active chronology content")
    print("Verified cross-item counts. No review records were used.")


def coupling():
    def check_share(row,col,val):
        require(abs(float(row[col])-val)<4e-11,"Schedule share "+col)
    def interval(row,want):
        if want:
            require(-4<=float(row["lower"])<=float(row["upper"])<=4,"Coupling interval")
        else:
            require(row["lower"]==row["upper"]=="","Unexpected interval")
    frames=table("coupling_frames")
    size=dict(direction=162,other=22,structure=26)
    key=lambda r:(r["frame"],r["reader"],r["panel"])
    panels={key(r):r for r in frames}
    require(len(panels)==len(frames) and {(f,m) for f,m,p in panels}==
            {(f,m) for f in size for m in ("q1","phi")},"Chat frame identities")
    for r in frames:
        n=int(r["n"])
        require(n>=2 and n+sumcols(r,"screened lost")==int(r["original"])==size[r["frame"]]
                and int(r["original"])-n!=1 and n>=int(r["groups"])>=1,"Cue and overflow exclusions")
        require(0<=int(r["bm1_hit"])<=n and 0<=int(r["missed"])<=n,"Reply counts")
        if int(r["flag_detail"]):
            require(2<=int(r["missed"])<=n-2,"No individual reply breakdown")
        if int(r["absent_detail"]):
            require(int(r["bm1_hit"])!=1 and n-int(r["bm1_hit"])>=2,"No singleton visibility group")
    for m in ("q1","phi"):
        r=one("coupling_work",reader=m)
        n=sum(size[f]-int(next(t for t in frames if t["frame"]==f and t["reader"]==m)["screened"]) for f in size)
        require(576*3*n==int(r["logical"])==sumcols(r,"prior linked new"),"Three intact selections")
        require(0<int(r["charged"])<=int(r["new"]) and 0<int(r["tokens"])<=int(r["logical_tokens"])
                and 0<=int(r["tie"])<=int(r["logical"]),"Chat request totals")
    for stem,multiple in [("error",4),("joint",8),("policies",8),("association",2)]:
        require(len(table("coupling_"+stem))==multiple*len(panels),"Chat schedule rows "+stem)
    for (f,m,p),info in panels.items():
        n=int(info["n"])
        for mode,draws in (("single",96),("balanced",576)):
            for pair in ("primary","retrieval"):
                primary=mode=="balanced" and pair=="primary" and int(info["groups"])>=10
                tags=dict(frame=f,reader=m,panel=p,n=n,groups=info["groups"],pair=pair,design=mode,draws=draws)
                e=one("coupling_error",**tags)
                for field in ("paired","independent"):
                    require(0<=float(e[field])<=4,"Nonnegative squared error")
                check_share(e,"saved",float(e["independent"])-float(e["paired"]))
                check_share(e,"saved",2*float(e["covariance"]))
                check_share(e,"product_gain",float(e["product_matched"])-float(e["product_independent"]))
                require(sumcols(e,"better same worse")==n,"Continuous-change directions")
                interval(e,primary)
                total=n*draws
                joint={}
                for rule in ("strict","generous"):
                    r=joint[rule]=one("coupling_joint",rule=rule,**tags)
                    a,b,both,cross=[int(r[k]) for k in ("first","second","both","cross")]
                    require(max(0,a+b-total)<=int(r["minimum"])<=both<=int(r["maximum"])<=min(a,b)<=total,
                            "Joint and marginal counts")
                    require(0<=int(r["minimum"])*draws<=cross<=int(r["maximum"])*draws,
                            "Independent coupling inside feasible range")
                    require(sumcols(r,"better same worse")==n,"Joint directions")
                    check_share(r,"matched",both/total)
                    check_share(r,"independent",cross/(draws*total))
                    check_share(r,"gain",(both*draws-cross)/(draws*total))
                    interval(r,primary and rule=="strict")
                s,g=joint["strict"],joint["generous"]
                require(s["first"]==g["first"] and all(int(s[k])<=int(g[k])
                        for k in ("both","second","cross","minimum","maximum")),"Withholding rule nesting")
                if mode!="balanced":
                    continue
                a=one("coupling_association",**tags)
                require(0<=int(a["min_both"])<=int(a["max_both"])<=n and
                        1<=int(a["distinct_success"])<=n+1 and 1<=int(a["distinct_errors"])<=576,
                        "Association range")
                if min(int(a["distinct_success"]),int(a["distinct_errors"]))==1:
                    require(a["spearman"]=="","Undefined association")
                else:
                    require(abs(float(a["spearman"]))<=1+1e-10,"Rank association")
                for policy,count_ in (("balanced",576),("canonical",1),("pilot_top",58),("fixed",1)):
                    z=one("coupling_policies",frame=f,reader=m,panel=p,n=n,pair=pair,policy=policy,draws=count_)
                    cap=n*count_
                    require(0<=int(z["strict"])<=int(z["generous"])<=int(z["visible"])<=cap,
                            "Policy evidence trials")
                    show=int(info["flag_detail"])==1
                    missing=pair=="primary" or int(info["absent_detail"])==1
                    require(int(z["withheld"])==int(not(show and missing)) and
                            (z["miss_flagged"]!="")==show and (z["definite"]!="")==missing,
                            "Suppress small breakdowns")
                    if show:
                        require(0<=int(z["miss_flagged"])<=min(int(z["visible"]),count_*int(info["missed"])),
                                "Visible and flagged")
                    if missing:
                        absent=n if pair=="primary" else n-int(info["bm1_hit"])
                        require(0<=int(z["definite"])<=absent*count_ and
                                sumcols(z,"definite generous")<=cap,"Unsupported decisions")
                    if policy=="balanced":
                        require(z["visible"]==s["first"] and z["strict"]==s["both"] and
                                z["generous"]==g["both"],"Balanced policy and joint events")
                        check_share(z,"mse",float(e["paired"]))
                    if policy!="canonical":
                        require(int(a["min_both"])*count_<=int(z["strict"])<=int(a["max_both"])*count_,
                                "Selected count within full schedule range")
    print("Checked paired and independent evidence outcomes, policies, intervals and suppression.")


def transitions():
    import itertools
    expected={"separate":(11,6,5,1),"pooled":(30,18,18,4)}
    sizes={"work":24,"replay":2,"effects":12,"replication":12,"edits":36}
    for name,n in sizes.items():
        require(len(table("transitions_"+name))==n,"FP32 project rows")
    for m in ("q1","phi"):
        replay=one("transitions_replay",reader=m)
        require(int(replay["replays"])==328 and int(replay["tokens"])>0 and
                0<=int(replay["identical"])<=328,"Previous prompt replay")
        orders=("BDAC","ACDB","ABCD") if m=="q1" else ("CABD","ADCB","ABCD")
        for frame,(n,s,g,p) in expected.items():
            settings=dict(frame=frame,reader=m)
            dimensions=dict(**settings,n=n,sessions=s,groups=g,projects=p)
            for view,order in itertools.product(("full","bm1"),orders):
                work=one("transitions_work",view=view,order=order,**dimensions)
                require(int(work["initial"])==n and sumcols(work,"withheld excluded overflow nonfinite")==0,
                        "All comparison orders fit")
                require(0<=int(work["ties"])<=n and 0<float(work["median_tokens"])<=int(work["max_tokens"])<=3072
                        and 0<=float(work["min_mass"])<=float(work["median_mass"])<=1.0001,"FP32 prompt checks")
            for cut in (25,50,75):
                r=one("transitions_replication",cut=cut,**dimensions)
                y=one("transitions_effects",cut=cut,**dimensions)
                require((r["low_order"],r["high_order"])==orders[:2],"Original order choices")
                require(sumcols(r,"higher_score equal_score")<=n and int(r["higher_score"])>=int(r["added"]) and
                        n-sumcols(r,"higher_score equal_score")>=int(r["lost"]),"Order score direction")
                step=int(r["high"])-int(r["low"])
                require(step==int(r["added"])-int(r["lost"]) and
                        abs(float(r["delta"])-step/n)<1e-8 and abs(float(r["equal_session"]))<=1,
                        "High versus low comparison")
                values=[]
                for j,order in enumerate(orders):
                    edit=one("transitions_edits",order=order,n=n,cut=cut,**settings)
                    a,b,u,v,d=[int(edit[k]) for k in ("full","retrieved","added","lost","net")]
                    require(0<=a<=n and 0<=b<=n and 0<=u<=min(n-a,b) and 0<=v<=min(a,n-b)
                            and b-a==d==u-v and abs(float(edit["delta"])-d/n)<=1e-8,"Retrieval change")
                    if j!=2:
                        require(a==int(r[("low","high")[j]]),"Same full-view totals")
                    if cut==50 and edit["tiefree"]:
                        require(0<=int(edit["top_changed"])<=int(edit["tiefree"])<=n and int(edit["tiefree"])>=5,
                                "Top letter sensitivity")
                    else:
                        require(edit["tiefree"]==edit["top_changed"]=="","Letter suppression")
                    values.append(d)
                low,high=min(values),max(values)
                require(int(y["net_min"])==low and int(y["net_max"])==high and
                        int(y["sign_reverse"])==int(low<0<high) and
                        abs(float(y["mean_range"])-(high-low)/n)<=1e-8,"Across-order spread")
                changed=int(y["changed"])
                same= int(y["both"])
                x,z=[int(y[k]) for k in ("full_var","retrieved_var")]
                require(0<=same<=min(x,z)<=max(x,z)<=n and x+z-same<=n and
                        x+z-2*same<=changed<=x+z-same,"Within-arm stability and cancellation")
                require(0<=int(y["opposite"])<=min(same,changed) and changed<=int(y["any_effect"])<=n and
                        abs(float(y["fraction"])-changed/n)<1e-8,"Transition invariance")
                pairs=[int(y[k]) for k in ("low_high","low_usual","high_usual")]
                require(2*changed<=sum(pairs)<=2*changed+int(y["opposite"]) and max(pairs)<=changed,
                        "Three-way transition identity")
                for (i,j),different in zip(itertools.combinations(range(3),2),pairs):
                    require(0<=different<=n and abs(values[i]-values[j])<=2*different,
                            "Pairwise transition range")
                if n>=20 and g>=10 and cut==50:
                    require(-1<=float(r["lower"])<=float(r["upper"])<=1 and
                            int(r["supported"])==int(float(r["lower"])>0) and
                            0<=float(y["lower"])<=float(y["upper"])<=1,"Descriptive intervals")
                else:
                    require(r["lower"]==r["upper"]==r["supported"]==y["lower"]==y["upper"]=="",
                            "No directional claim in small or secondary comparisons")
    print("Verified five-project replication and all alarm-transition changes.")


def absence_scores():
    import itertools
    def check(r,k,v):
        require(abs(float(r[k])-v)<2e-11,"Missing-evidence score arithmetic")
    for stem,size in zip(("fit","ranks","gates","paired"),(8,24,48,16)):
        require(len(table("absence_"+stem))==size,"Absence rows")
    for reader,budget in itertools.product(("q1","phi"),("reference","pilot")):
        head=dict(reader=reader,budget=budget,displays=480 if budget=="reference" else 4)
        for gate in ("score","length"):
            r=one("absence_fit",**head,gate=gate)
            require((r["n"],r["groups"],r["rank"],r["removed"])==("72","67","8","2")
                    and int(r["above"])<=7<sumcols(r,"above equal")<=72,"Fit split and ties")
        for f,n,g in (("direction",74,69),("other",22,20),("structure",26,25)):
            src=one("coupling_frames",reader=reader,frame=f,panel="both")
            require(int(src["n"])==n and int(src["groups"])==g,"Covered 41 frame")
            t=dict(**head,frame=f,n=n,groups=g)
            a,b=(one("absence_ranks",signal=gate,**t) for gate in ("score","length"))
            for r in (a,b):
                require(sumcols(r,"win tie loss")==n and sumcols(r,"all_win all_tie all_loss")==n*n,
                        "Rank sample sizes")
                check(r,"paired",(int(r["win"])+.5*int(r["tie"]))/n)
                check(r,"auc",(int(r["all_win"])+.5*int(r["all_tie"]))/(n*n))
            short=sumcols(b,"tie loss")
            display=1 not in (short,n-short)
            require(int(a["withheld"])==int(not display),"Short stratum protection")
            for col in ("no_longer","short_win","short_tie","short_loss"):
                require(not b[col] and bool(a[col])==display,"Short stratum masking")
            if display:
                require(short==int(a["no_longer"])==sumcols(a,"short_win short_tie short_loss"),
                        "Short subset")
                for col in ("win","tie","loss"):
                    require(int(a["short_"+col])<=int(a[col]),"Subset inclusion")
            rows={k:one("absence_gates",**t,rule=k) for k in ("original","highest","score","length")}
            base=rows["original"]
            for rule,r in rows.items():
                require(sumcols(r,"earlier_d earlier_undecided definite")==n and
                        int(r["strict"])<=int(r["earlier_d"]) and
                        int(r["generous"])<=n-int(r["definite"]) and
                        int(r["strict"])<=int(r["generous"])<=int(r["visible"])<=n-int(r["visible_d"]),
                        "Absence decision margins")
                require(sumcols(r,"visible lost_visible")==int(base["visible"])+int(r["gained_visible"])
                        and sumcols(r,"strict lost")==int(base["strict"])+int(r["gained"]),"Gains and losses")
                require(bool(r["visible_ties"])==bool(r["earlier_ties"])==(rule=="highest"),"Explicit ties")
                if rule in ("score","length"):
                    require(int(r["gained_visible"])==0 and int(r["earlier_d"])>=int(base["earlier_d"])
                            and int(r["definite"])<=int(base["definite"])
                            and int(r["visible_d"])>=int(base["visible_d"]),"Monotone gate")
            if budget=="pilot":
                old=one("coupling_policies",reader=reader,frame=f,pair="primary",policy="fixed")
                require(all(base[k]==old[k] for k in ("strict","generous","definite","visible")),
                        "Fixed schedule reproduced")
            if f=="direction":
                continue
            for k in ("original","length"):
                r=one("absence_paired",**t,comparison=k)
                gain,loss=int(r["gain"]),int(r["loss"])
                require(sumcols(r,"gain loss same")==n and
                        gain-loss==int(rows["score"]["strict"])-int(rows[k]["strict"]),"Pairing identities")
                check(r,"change",(gain-loss)/n)
                require(-1<=float(r["lower"])<=float(r["upper"])<=1 and int(r["draws"])==12000
                        and int(r["margin"])==int(gain>loss)
                        and int(r["preserved"])==int(int(rows["score"]["lost_visible"])<=n//10),
                        "Prespecified transfer criteria")
    print("Compared score, length-only and original gates across both prompt families.")


def review_overlap():
    import itertools
    packets=("transfer_tool","transfer_text","priority","addendum","evidence")
    merged=("union_tool","union_text")
    data={n:one("packets_order",packet=n) for n in packets+merged}
    require(len(table("packets_order"))==7 and len(table("packets_pairs"))==11 and
            len(table("packets_walkthrough"))==14 and len(table("packets_membership"))==2,"Overlap tables")
    for name,r in data.items():
        n=int(r["n"])
        require(sumcols(r,"shown absent censored")==n and 0<int(r["groups"])<=n,"Packet flow")
        for prefix in ("user_","proposal_"):
            p,e,l,v,a=[int(r[prefix+k]) for k in ("pairs","earlier","later","inversions","affected")]
            require(0<=a<=e<=min(n,p) and 0<=l<=min(n,p) and a<=v<=p<=n*(n-1)//2,"Possible hindsight")
            if name in merged:
                require(v==a==0,"No reordered ancestry violations")
        require(int(r["proposal_pairs"])<=int(r["user_pairs"]) and
                int(r["proposal_affected"])<=min(int(r["shown"]),int(r["user_affected"])),
                "Shown subset of user histories")
        if name.startswith("transfer_"):
            rows=table("transfer_audit",kind=name.split("_")[1])
            for k in ("n","shown","absent","censored"):
                require(sum(int(x[k]) for x in rows)==int(r[k]),"Earlier sample preserved")
        for guide,total in (("review",83),("transfer_review",15)):
            g=one("packets_walkthrough",first=name,second=guide,left=n,right=total)
            require(int(g["same_proposal"])<=int(g["same_user"])<=min(n,total) and
                    int(g["early_items"])<=min(int(g["left_earlier"]),n),"Prior exposure opportunities")
    pairs={}
    for a,b in [*itertools.combinations(packets,2),merged]:
        left,right=int(data[a]["n"]),int(data[b]["n"])
        z=one("packets_pairs",first=a,second=b,left=left,right=right)
        require(int(z["same_proposal"])<=int(z["same_user"])<=min(left,right),"Packet overlap")
        require(sumcols(z,"same_user left_earlier right_earlier")<=left*right,"Directional ancestry")
        pairs[a,b]=int(z["same_user"])
    require(pairs[merged]==pairs[packets[:2]]==int(data["transfer_text"]["n"])==251,
            "Shared final turns across task types")
    for k in merged:
        r=one("packets_membership",packet=k)
        n=int(r["n"])
        require(n==sumcols(r,"single double triple")==int(data[k]["n"]) and
                n+int(r["repeated"])==int(r["appearances"]) and int(r["shared"])==sumcols(r,"double triple")
                and int(r["without_addendum"])==n+int(r["double"])+2*int(r["triple"]),"Union accounting")
    r=one("packets_membership",packet="union_tool")
    original=("transfer_tool","priority","evidence")
    dup=sum(pairs[t] for t in itertools.combinations(original,2))
    require(int(r["without_addendum"])==sum(int(data[k]["n"]) for k in original) and
            int(r["n"])==int(r["without_addendum"])-dup+int(r["triple"]) and
            int(r["appearances"])==int(r["without_addendum"])+int(data["addendum"]["n"]),
            "Inclusion and exclusion of repeated selections")
    print("Checked five earlier instruments and two chronological views.")


def observed_lists():
    flow=one("list_change_flow")
    require((count(flow,"rows"),count(flow,"groups"))==(558996,560),"Chat list draw")
    require(sumcols(flow,"missing irregular prefix_limit excluded previous_structure older_study duplicate near eligible")
            ==count(flow,"candidate")<=count(flow,"multiple")<=count(flow,"rows"),"First match and mutually exclusive list exclusions")
    rows=table("list_change_sample")
    require([r["frame"] for r in rows]==["changed","same","bullets"] and sum(count(r,"n") for r in rows)==count(flow,"eligible"),"Requirements roster")
    def empty(r,cols):
        require(not any(r[z] for z in cols),"Suppressed list comparison")
    check="shortfall overshoot previous neither closer tied farther substituted point equal_groups lower upper worst best supported robust".split()
    for r in rows:
        f,n=r["frame"],count(r,"n")
        x=one("list_change_comparison",frame=f)
        v={row["view"]:row for row in table("list_change_selectors",frame=f)}
        require(set(v)=={"full","latest","previous","bm1","bm3","scope"} and
                all(count(z,"n")==n for z in [x,*v.values()]),"Same list count on every view")
        if x["withheld"]=="1":
            empty(x,check)
        for row in v.values():
            if row["withheld"]=="1":
                empty(row,"A B C D miss_omitted".split())
        if r["withheld"]=="1":
            empty(r,"groups known_groups met missed unknown earlier_cue tied zero miss_low miss_high".split())
            require(r["reader_eligible"]=="0" and all(z["withheld"]=="1" for z in [x,*v.values()]),"No outcomes on a closed list arm")
            for row in v.values():
                empty(row,("kept","omitted"))
            continue
        yes,no,unk,ng,known=(count(r,c) for c in ("met","missed","unknown","groups","known_groups"))
        require(yes+no+unk==n>=5 and 3<=ng<=n and known<=min(ng,n-unk) and n-unk!=1,"Original count test")
        require(count(r,"reader_eligible")==int(n-unk>=5 and known>=3 and unk!=1),"List reader eligibility")
        require(0<=count(r,"zero")<=count(r,"tied")<=n,"Zero overlap gives a retrieval tie")
        for k,value in [("miss_low",no/n),("miss_high",(no+unk)/n)]:
            require(abs(float(r[k])-value)<1e-9,"List error bounds")
        if 1 in (yes,no,unk):
            require(all(z["withheld"]=="1" for z in [x,*v.values()]),"Secondary margins removed")
        for name,z in v.items():
            require(sumcols(z,"kept omitted")==n and min(count(z,k) for k in ("kept","omitted"))>=0,"List evidence split")
            if name in ("full","latest","previous"):
                require(count(z,"kept")==n*int(name!="previous"),"Literal evidence control")
            if z["withheld"]=="1":
                continue
            require(1 not in (count(z,"kept"),count(z,"omitted")) and sumcols(z,"A B C D")==n
                    and count(z,"C")==unk,"Visible list decisions")
            m=count(z,"miss_omitted")
            require(max(0,no-count(z,"kept"))<=m<=min(no,count(z,"omitted")) and count(z,"B")>=no-m,"Omitted count mismatches")
            if name in ("full","latest"):
                require((count(z,"A"),count(z,"B"))==(yes,no),"Exact construction check")
        require(count(v["bm3"],"kept")>=count(v["bm1"],"kept"),"List nesting")
        if x["withheld"]=="1" or f!="changed":
            continue
        require(sumcols(x,"shortfall overshoot")==sumcols(x,"previous neither")==no and
                sumcols(x,"closer tied farther")==n-unk and count(x,"closer")>=yes and
                count(x,"farther")>=count(x,"previous"),"New and past count comparisons")
        gap=yes-count(x,"previous")
        for k,target in (("point",gap/(n-unk)),("worst",(gap-unk)/n),("best",(gap+unk)/n)):
            require(abs(float(x[k])-target)<1e-9,"Old and new exact hit bounds")
        require(-1<=float(x["equal_groups"])<=1,"Equal-group change range")
        yes_test=known>=10 and float(x["lower"])>0
        require(count(x,"supported")==int(yes_test) and count(x,"robust")==int(yes_test and gap>unk),"Group and missingness test")
    print("Checked first matches, list measurement bounds, retention and release masks.")


def reply_index():
    tag=one("list_change_sample",frame="changed")
    n=count(tag,"n")
    a=table("list_marker_coverage")
    b=table("list_marker_flips")
    c=table("list_marker_effects")
    require((len(a),len(b),len(c),n)==(16,12,2,55),"Retrospective query roster")
    full={}
    for query in ("next","previous"):
        for scheme in ("default","digits"):
            for field in ("all","body"):
                key=(query,scheme,field)
                r,u=[one("list_marker_coverage",frame=f,query=query,scheme=scheme,field=field)
                     for f in ("all","long")]
                full[key]=r
                require(count(r,"n")==n and count(r,"groups")==count(tag,"groups"),"Query denominator")
                for v in (r,u):
                    size=count(v,"n")
                    require(v["withheld"]=="0" and size!=n-1 and size>=5 and count(v,"groups")>=3,"Long-list eligibility")
                    require(0<=count(v,"strict")==count(v,"low1")<=count(v,"one")<=count(v,"three")<=size,"First place under ties")
                    require(count(v,"zero")<=count(v,"tie")<=size and count(v,"one")-count(v,"strict")<=count(v,"tie"),"Tie count")
                    require(count(v,"zero")<=count(v,"one")-count(v,"strict") and count(v,"low1")<=count(v,"low3")<=count(v,"three"),"Tie bounds")
                    require(0<=count(v,"shared")<=count(v,"marker")<=size,"Position matching")
                for k in ("low3","three"):
                    require(count(r,k)-count(u,k)==n-count(u,"n"),"All short prefixes fit three")
    replay=full["next","default","all"]
    for key,slot in (("one","bm1"),("three","bm3")):
        r=one("list_change_selectors",frame="changed",view=slot)
        require(r["kept"]==replay[key],"List retrieval replay")
    require(tag["zero"]==replay["zero"] and tag["tied"]==replay["tie"],"Original tie margins")
    for z in b:
        a1,a2=z["slot"],z["mode"]
        if z["test"]=="markers":
            p,q=full[a1,a2,"body"],full[a1,a2,"all"]
            require(count(z,"switched")<=count(p,"shared") and count(z,"switched3")<=count(p,"shared"),"Feature overlap necessary")
        elif z["test"]=="digits":
            p,q=full[a1,"default",a2],full[a1,"digits",a2]
        else:
            require(z["test"]=="timing","Named query comparison")
            p,q=full["previous",a2,a1],full["next",a2,a1]
        require(sumcols(z,"kept lost gained neither")==n==count(z,"n") and
                sumcols(z,"kept lost")==count(p,"one") and sumcols(z,"kept gained")==count(q,"one"),"Query transition margins")
        require(sumcols(z,"lost gained")<=count(z,"switched")<=n-count(z,"kept") and
                abs(count(p,"three")-count(q,"three"))<=count(z,"switched3")<=n,"Changed retrieval sets")
    x,y=[count(full["next",s,"all"],"one")-count(full["next",s,"body"],"one") for s in ("default","digits")]
    for name,net in (("default",x),("interaction",y-x)):
        r=one("list_marker_effects",test=name)
        require(net==count(r,"net") and count(r,"n")==n and count(r,"groups")==43,"Query contrast")
        require(abs(float(r["delta"])-net/n)<1e-9 and float(r["omit_min"])<=float(r["delta"])<=float(r["omit_max"]),"Group omission range")
        require(count(r,"draws")==20000 and count(r,"supported")==int(float(r["lower"])>0),"Query test status")
    print("Verified query timing, marker indexing, inclusion and tie bounds.")


def yield_checks():
    families=(("yield_","earlier",("q1","phi"),"capacity_"),
              ("yield_extra_","added",("q7","m7"),"readers_"))
    seen={}
    for stem,which,readers,base in families:
        sizes=table(stem+"sets")
        require(len(sizes)==(6 if which=="earlier" else 12),"Number of joint panels")
        require(len(table(stem+"bounds"))==8 and len(table(stem+"widths"))==4,"Number of reader panels")
        for f,n,k,old in (("mono",29,6,10),("excel",135,27,41)):
            for m in readers:
                tag=dict(frame=f,reader=m)
                data=one(base+"summary",**tag,family="noncyclic",edit="neighbor")
                w=one(stem+"widths",**tag)
                require(count(w,"positions")==old and count(w,"n")==n,"Original 51")
                x,y=[one(stem+"bounds",**tag,order=t) for t in ("original","reverse")]
                require(count(x,"max_b")==round(480*float(data["bound"])) and x["replacements"]==data["evidence"] and w["n_b"]==data["active"],"Separate bounds reproduced")
                require(count(x,"m")*2==count(w,"n_a")==count(w,"total_a") and 2*count(x,"max_b")==count(w,"total_b"),"Unconditional widths")
                require(x["allowance"]==y["allowance"] and abs(count(x,"max_b")-count(y,"max_b"))<=count(x,"allowance"),"Sensitivity to tie resolution")
                if sumcols(x,"full_tie bm1_tie")==0:
                    require(x["m"]==y["m"],"Identical mean-score memberships")
                    if x["withheld"]==y["withheld"]=="0":
                        for key in ("lower","reverse_limit"):
                            require(abs(count(x,key)-count(y,key))<=count(x,"allowance"),"Conditional tie envelope")
                if which=="earlier":
                    p=one("review_sets",project=f,model=m,family="noncyclic")
                    require(x["m"]==p["full_only"]==p["top_only"] and count(w,"left_a")==0,"Exclusive cases from study 17")
                for target in ("a","b"):
                    match,rest,active,full=(count(w,key+"_"+target) for key in ("old","left","n","total"))
                    require(match+rest==active<=n and match<=old and rest<=n-old,"Unresolved coverage")
                    value=w["width_"+target]
                    if 1 in (match,rest):
                        require(not value,"Suppressed one-item frequency")
                    if value:
                        units=1 if target=="a" else 480
                        require(rest<=int(value)<=units*rest and match<=full-int(value)<=units*match,"Absolute coefficient mass")
                for r in (x,y):
                    a,b,penalty=(count(r,key) for key in ("m","max_b","allowance"))
                    require(count(r,"n")==n and count(r,"slots")==k and count(r,"displays")==480,"Paired budgets")
                    require(0<=a<=k and 0<=b<=count(r,"replacements")<=480*k,"Extrema below turnover")
                    if count(r,"withheld"):
                        require(a<2 and not any(r[z] for z in ("lower","reverse_limit","threshold","no_guarantee","sign","tie_check")),"Withheld small panel")
                        continue
                    lo=count(r,"lower")
                    require(-b<=lo<=b and max(0,-lo)<=count(r,"reverse_limit")<=b,"Sharp-bound ordering")
                    require((r["threshold"]=="" if lo<=0 else 1<=int(r["threshold"])<=a)
                            and count(r,"no_guarantee")==int(lo<=0),"Strict implication")
                    sign="negative" if lo<0 else "zero" if lo==0 else "positive"
                    result=("mean_tie" if sumcols(r,"full_tie bm1_tie") else "holds" if lo+penalty<=0 else
                            "fails" if lo-penalty>0 else "unresolved")
                    require(r["sign"]==sign and r["tie_check"]==result,"Tie-robust conclusion")
            for cohort in ([which] if which=="earlier" else [which,"all"]):
                p,q,t=[one(stem+"sets",frame=f,readers=cohort,policy=policy) for policy in ("a","b","both")]
                for z in (p,q,t):
                    require(count(z,"n")==n and count(z,"prior")==old and count(z,"packet")<=n,"Census denominator")
                    require(sumcols(z,"same beyond")==count(z,"required")==sumcols(z,"in_packet outside") and
                            count(z,"same")<=old<=count(z,"packet"),"List union count")
                    require(count(z,"same")<=count(z,"in_packet")<=count(z,"packet") and count(z,"outside")<=n-count(z,"packet"),"Union overlaps")
                for key in ("required","same","beyond","in_packet","outside"):
                    require(max(count(p,key),count(q,key))<=count(t,key)<=count(p,key)+count(q,key),"Policies as sets")
                    for policy,r in zip(("a","b","both"),(p,q,t)):
                        if cohort=="all":
                            u,v=(seen[f,e,policy,key] for e in ("earlier","added"))
                            require(max(u,v)<=count(r,key)<=u+v,"Readers as sets")
                        seen[f,cohort,policy,key]=count(r,key)
    print("Verified fixed and display-averaged list widths, unions and tie envelopes.")


def total_census():
    totals=one("complete_audit_order")
    original=one("packets_order",packet="union_tool")
    require(totals["packet"]=="complete_tool" and count(totals,"n")==315==sumcols(totals,"shown censored absent"),"Census roster")
    require(count(totals,"shown")==count(original,"shown")+23 and count(totals,"n")==count(original,"n")+23,"Transfer extension")
    for col in ("absent","censored"):
        require(totals[col]==original[col],"No substitute points")
    for kind in ("user","proposal"):
        require(count(totals,kind+"_inversions")==count(totals,kind+"_affected")==0,"Checked historical order")
        require(count(totals,kind+"_pairs")>=count(original,kind+"_pairs"),"Earlier links preserved")
    require(count(totals,"groups")==97 and count(totals,"user_later")==215,"Chronology test dimensions")
    roster=table("complete_audit_roster")
    require(len(roster)==2,"Two project census")
    for frame,n in (("mono",29),("excel",135)):
        r=one("complete_audit_roster",frame=frame)
        require(sumcols(r,"existing added")==n==count(r,"n") and 0<count(r,"groups")<=count(r,"sessions")<=n,"Distinct project positions")
        for k,c in (("a","fixed"),("b","averaged")):
            m=one("yield_sets",frame=frame,readers="earlier",policy=k)
            require(r[c]==m["required"] and r["existing"]==m["packet"],"Earlier list union")
            if k=="b":
                require(m["in_packet"]==r["averaged_old"],"Previously covered positions")
    req=table("complete_audit_requires")
    require(len(req)==3,"Three actual subsets")
    for key,d,c in (("fixed","fixed","fixed"),("averaged","averaged","averaged_old"),("transfer","n","existing")):
        r=one("complete_audit_requires",target=key)
        require(sum(count(v,d) for v in roster)==count(r,"n") and sum(count(v,c) for v in roster)==count(r,"in_prior"),"Dependency denominator")
        require(sumcols(r,"n extra")==count(r,"closure")==sumcols(r,"shown censored absent"),"Closure accounting")
        require(0<=count(r,"gated")<=count(r,"n")<=count(r,"shown") and
                count(r,"gated")<=count(r,"prerequisite_pairs")<=count(totals,"user_pairs"),"Access restrictions")
        require(count(r,"in_prior")<=count(r,"in_prior_closed")<=count(r,"closure")<=315,"Covered and extra")
    for k in ("n","closure","sessions","gated","prerequisite_pairs","shown","censored","absent"):
        require([count(v,k) for v in req]==sorted(count(v,k) for v in req),"Nested real targets")
    for name in ("review","transfer_review"):
        a=one("packets_walkthrough",first="union_tool",second=name)
        b=one("complete_audit_walkthrough",first="complete_tool",second=name)
        require(count(b,"left")==315 and a["right"]==b["right"],"Feedback viewer inventory")
        for k in ("same_user","same_proposal","left_earlier","right_earlier","early_items"):
            require(count(a,k)<=count(b,k),"No removal of earlier overlap")
    print("Checked the combined census, gate counts and inherited audit coverage.")


def permission_audit():
    inventory={"claude":(2,5963),"codex":(47,10904),"export":(6,2790)}
    require([len(table("permission_"+s)) for s in ("streams","pairs","coverage","settings")]==[3,6,6,1],
            "Permission instrumentation panels")
    for fmt,(files,records) in inventory.items():
        s=one("permission_streams",format=fmt)
        require(int(s["files"])==int(s["distinct"])==files and int(s["records"])==records and
                s["omitted"]=="0","File or line accounting")
        prior=[]
        for panel in ("main","no_shared_keys"):
            a=one("permission_pairs",format=fmt,panel=panel)
            b=one("permission_coverage",format=fmt,panel=panel)
            require(a["withheld"]==b["withheld"]==str(int(fmt=="claude")),"Format mask")
            if fmt=="claude":
                require(all(not v for y in (a,b) for k,v in y.items() if k not in
                            ("format","panel","withheld")),"Subminimum outcome")
                continue
            n=int(a["calls"])
            require(n>=20 and 5<=int(a["streams"])<=files and int(b["records"])==records,
                    "Eligible format")
            require(sumcols(a,"both result_only decision_only neither")==n==
                    sumcols(b,"linked no_key repeat_key no_return multiple wrong_family reversed path"),
                    "Call partitions")
            require(sumcols(a,"both result_only")==int(b["linked"]) and
                    sumcols(b,"linked unlinked")==int(b["returns"]) and
                    sumcols(a,"both decision_only")==int(b["named"])==0,"Channel visibility")
            require(0<int(a["min_delete"])<int(a["result_only"]) and a["repeated_sequences"]=="0",
                    "Deletion and sequence diagnostic")
            prior.append([{k:v for k,v in y.items() if k!="panel"} for y in (a,b)])
        if fmt!="claude":
            require(prior[0]==prior[1],"Collision sensitivity")
            expected={"codex":(45,1369,1369,1307),"export":(6,1126,1125,545)}
            require(tuple(int(a[k]) for k in ("streams","calls","result_only","min_delete"))==expected[fmt],
                    "Permission result panel")
    z=one("permission_settings",format="codex")
    b=one("permission_coverage",format="codex",panel="main")
    require(z["records"]==b["records"] and z["files"]==z["hit_streams"]==z["setting"]==
            z["wider"]==z["intersection"]==z["configuration"]==b["other"]==b["setting"]=="47"
            and sumcols(z,"setting_only wider_only unresolved unresolved_streams")==0,
            "Unclassified envelopes resolved as settings")


def adjustment():
    from itertools import product
    import math
    families=(("adjustment_",("q1","phi"),"consensus_"),
              ("adjustment_extra_",("q7","m7"),"consensus_extra_"))
    panels={"mono":(29,16),"excel":(135,42)}
    methods=("raw","scalar","letter","position","offset","four","four_adjusted")
    folds=range(1,6)
    views=("full","bm1")
    checked=0
    def close(a,b):
        require(math.isfinite(a) and math.isfinite(b) and abs(a-b)<1e-12,"Adjustment arithmetic")

    for stem,models,control in families:
        def lookup(label,keys,number):
            t=table(stem+label)
            keyed={tuple(r[col] for col in keys.split()):r for r in t}
            require(len(keyed)==len(t)==number,"Adjustment cells "+label)
            for r in t:
                require((int(r["n"]),int(r["groups"]))==panels[r["frame"]] and r["reader"] in models,
                        "Adjustment transfer denominator")
            return keyed
        work=lookup("work","frame reader view fold",40)
        blocks=lookup("blocks","frame reader view percent reverse fold",240)
        lists=lookup("lists","frame reader view percent reverse",48)
        scores=lookup("scores","frame reader view fold method",420)
        delete=lookup("deletion","frame reader view",8)
        moments=lookup("moments","frame reader calls fold method",144)
        projection=lookup("projection","frame reader calls fold",48)
        robust=lookup("robust","frame reader",4)
        evidence={(r["frame"],r["reader"],r["view"],r["percent"],r["reverse"],r["fold"]):r
                  for r in table(control+"folds")}
        for frame,m in product(panels,models):
            n,groups=panels[frame]
            for v in views:
                d=delete[frame,m,v]
                require(sumcols(d,"improved worse")<=groups and int(d["reverse"])==0 and int(d["percent"])==20,
                        "Adjustment deletion schedule")
                ga,co,both=[int(d[k]) for k in ("gain_margin","cost_margin","both")]
                require(max(0,ga+co-groups)<=both<=min(ga,co)<=max(ga,co)<=groups,"Adjustment deletion margins")
                for j in folds:
                    w=work[frame,m,v,str(j)]
                    require([int(w[c]) for c in ("display_count","pilot_fit","pilot_levels","transfer_readings",
                           "transfer_levels","reference")]==[96,7872,31488,96*n,384*n,384*n],"Adjustment calls")
                    require(all(0<=int(w[c])<=int(w[t]) for c,t in (("pilot_floor","pilot_levels"),
                            ("transfer_floor","transfer_levels"),("pilot_endpoint","pilot_fit"),
                            ("scalar_endpoint","transfer_readings"))),"Log floors")
                for rate,rev in product((10,20,30),("0","1")):
                    key=frame,m,v,str(rate),rev
                    row=lists[key]
                    rotations=[blocks[key+(str(j),)] for j in folds]
                    k=(n*rate+99)//100
                    for cell in rotations+[row]:
                        mult=5 if cell is row else 1
                        amount=mult*96*384*k
                        require((int(cell["slots"]),int(cell["total_single"]),int(cell["total_four"]))==
                                (k,amount,6*amount),"Weighted list denominator")
                        require(cell["raw"]==cell["scalar"] and
                                all(0<=int(cell[a])<=amount*(6 if a.startswith("four") else 1) for a in methods),
                                "Scalar rank invariance")
                        gain=int(cell["raw"])-int(cell["offset"])
                        gap=6*int(cell["offset"])-int(cell["four"])
                        require((int(cell["gain"]),int(cell["gap"]))==(gain,gap) and
                                int(cell["gain_margin"])==int(100*gain>=amount) and
                                int(cell["cost_margin"])==int(100*gap<=6*amount) and
                                abs(gain)<=384*int(cell["swaps"])<=amount,"Adjustment thresholds")
                        if mult==1:
                            old=evidence[key+(cell["fold"],)]
                            require(cell["four"]==old["mean"] and cell["total_four"]==old["total"],
                                    "Unadjusted list differs from Study 53")
                        checked+=1
                    for field in (*methods,"gain","gap","swaps","total_single","total_four"):
                        require(int(row[field])==sum(int(z[field]) for z in rotations),"Adjustment totals")
                    for field in ("gain","cost"):
                        require(int(row[field+"_folds"])==sum(int(z[field+"_margin"]) for z in rotations),
                                "Adjustment block estimates")
            for method,fold in product(methods,folds):
                f,s,change=[scores[frame,m,v,str(fold),method] for v in (*views,"change")]
                for row in (f,s,change):
                    require(int(row["evaluations"])==n*(576 if method.startswith("four") else 96)
                            and 0<=float(row["mse"])<=4 and float(row["mse"])+1e-12>=float(row["mean_error"])**2,
                            "Score error moment")
                close(float(change["mean_error"]),float(s["mean_error"])-float(f["mean_error"]))
            r=robust[frame,m]
            a,b,c=[int(r[z]) for z in ("full_better","bm1_better","both_better")]
            require(max(0,a+b-groups)<=c<=min(a,b)<=max(a,b)<=groups,"Pair deletion counts")
            for cost in ("1","4"):
                names=("raw","offset") if cost=="1" else ("four","four_adjusted")
                pool=[projection[frame,m,cost,str(j)] for j in folds]
                for j in range(6):
                    key=frame,m,cost,str(j)
                    proj=projection[key]
                    total=n*(96 if cost=="1" else 576)*(1 if j else 5)
                    require(int(proj["pairs"])==total and 0<=sumcols(proj,"lower upper")<=total,"Boundary counts")
                    if j==0:
                        for field in ("lower","upper","pairs"):
                            require(int(proj[field])==sum(int(u[field]) for u in pool),"Boundary sums")
                    values=[]
                    for which in ("raw","separate","joint"):
                        z=moments[key+(which,)]
                        require(int(z["pairs"])==total,"Matched pairs")
                        f,s,d,mid,cross,prod,cov,ef,es=[float(z[k]) for k in
                            "full bm1 change midpoint product mean_product covariance full_bias bm1_bias".split()]
                        close((f+s)/2,mid+d/4)
                        close(f+s-2*cross,d)
                        close(prod,ef*es)
                        close(cross-prod,cov)
                        require(min(f,s,d,mid)>=0 and cov**2<=(f-ef**2)*(s-es**2)+1e-12,"Moment feasibility")
                        if which!="joint":
                            method=names[int(which=="separate")]
                            for v,want in (("full",f),("bm1",s),("change",d)):
                                subset=[scores[frame,m,v,str(a),method] for a in ([j] if j else folds)]
                                close(sum(float(x["mse"]) for x in subset)/len(subset),want)
                                close(sum(float(x["mean_error"]) for x in subset)/len(subset),
                                      {"full":ef,"bm1":es,"change":es-ef}[v])
                        if not j:
                            for field in "full bm1 change midpoint product full_bias bm1_bias".split():
                                close(float(z[field]),sum(float(moments[frame,m,cost,str(a),which][field])
                                      for a in folds)/5)
                        values.append((f,s,d))
                    raw,sep,joint=values
                    close(raw[2],joint[2])
                    for i,name in enumerate(("full","bm1")):
                        close(raw[i]-joint[i],float(proj[name+"_gain"]))
                        close(sep[i]-joint[i],float(proj[name+"_vs_separate"]))
                    require(int(proj["joint_gain"])==int(min(raw[x]-joint[x] for x in (0,1))>1e-12),
                            "Improvement in both views")
    print("Verified",checked,"list comparisons, full moments, projected estimates and paired differences.")


def check_followup():
    flow=table("next_request_flow")
    out=table("next_request_outcomes")
    before=table("direction_observed")
    extra=table("visibility_paired",task="direction",excluded=0)
    require([r["panel"] for r in flow]==["strong","remaining","other"] and
            sum(count(r,"n") for r in before)==sum(count(r,"n") for r in flow[:2])==162 and
            sum(count(r,"strict20") for r in before)==count(flow[0],"n")==151 and
            {(r["n"],r["groups"]) for r in extra}=={(flow[2]["n"],flow[2]["groups"])}=={("22","20")},
            "59 • original prefix frames")
    for r in flow:
        require(r["masked"]=="0" and count(r,"n")>=10 and count(r,"groups")>=5 and
                count(r,"available")!=1 and sumcols(r,"ended unreadable available")==count(r,"n") and
                sumcols(r,"same opposite nonmatch")==count(r,"available") and
                sumcols(r,"same unreadable")==count(r,"upper")<=count(r,"n")-count(r,"ended") and
                count(r,"robust_groups")<=count(r,"same_groups")<=count(r,"same") and
                count(r,"robust_groups")<=count(r,"robust_changed")<=count(r,"same"),
                "59 • continuation flow and censoring")
    require([count(flow[0],k) for k in "ended unreadable available same same_groups robust_changed robust_groups upper".split()]
            ==[47,9,95,7,7,3,3,16] and len(out)==4,"59 • repeat counts")
    released={"frame","request","opportunities","missing","screened","n","groups","masked"}
    for name,rows in (("direction",flow[:2]),("other",flow[2:])):
        for label in ("same","opposite"):
            x=one("next_request_outcomes",frame=name,request=label)
            require(sum(count(r,label) for r in rows)==count(x,"opportunities")==sumcols(x,"missing screened n") and
                    count(x,"groups")<=count(x,"n")<10 and x["masked"]=="1" and
                    not any(v for k,v in x.items() if k not in released),
                    "59 • no small-panel outcomes")
    print("59 • Reconstructed both follow-up frames, bounds and all four secondary suppressions.")


def check_binding():
    sizes={"pi":65,"mono":19,"excel":103}
    cs={"pi":17,"mono":9,"excel":33}
    questions=("governing","latest","previous")
    assignments=("original","repeat","messages","other","both")
    modes=("enum","free")
    sides=dict(joint=("original","both"),repeat=("original","repeat"),
               turns=("original","messages"),nonturns=("original","other"),
               turns_second=("other","both"),nonturns_second=("messages","both"))
    def check(ok):
        require(ok,"39 • inconsistent controls, paired effects or privacy rule")
    def eq(s,x):
        return bool(s) and abs(float(s)-x)<.00000006
    def suppressed(r,start,stop="withheld"):
        keys=list(r)
        check(r["withheld"]=="1" and all(r[f]=="" for f in keys[keys.index(start):keys.index(stop)]))
    def indexed(name,fields,n):
        values=table("binding_"+name)
        index={tuple(r[k] for k in ("project reader mode "+fields).split()):r for r in values}
        check(len(index)==len(values)==n)
        return index
    returns=indexed("returns","question assignment",180)
    pairs=indexed("pairs","question pair",240)
    primary=indexed("primary","pair",72)
    partial=indexed("partial","question pair",72)
    work=indexed("work","",12)
    check(sum(int(x["n"]) for x in work.values())==11220)
    available={}
    for (p,m,v,q,a),r in returns.items():
        n=sizes[p]
        k=count(r,"invalid")
        check(m in ("q32","ll70") and v in modes and q in questions and a in assignments)
        check(count(r,"n")==n and 0<=k<=n)
        available[p,m,v,q,a]=n-k
        if n-k==1:
            suppressed(r,"plain")
            continue
        check(sumcols(r,"plain json unparsed")==n and count(r,"unparsed")<=k)
        nonspecific=n-k-count(r,"specific")
        if nonspecific==1:
            check(r["withheld"]=="1" and not r["none"] and not r["unclear"])
        else:
            check(nonspecific==sumcols(r,"none unclear")>=0)
        if q=="governing":
            check(not any(r[f] for f in ("correct","wrong","other_target","other_message")))
        else:
            check(sumcols(r,"correct wrong")==n-k)
            rest=count(r,"specific")-count(r,"correct")
            if rest==1:
                check(r["withheld"]=="1" and not r["other_target"] and not r["other_message"])
            else:
                check(sumcols(r,"other_target other_message")==rest>=0)
    for (p,m,v),r in work.items():
        n=sizes[p]*15
        check(r["withheld"]=="0" and n==count(r,"n") and count(r,"max_input")>0 and
              count(r,"invalid")==sum(count(returns[p,m,v,q,a],"invalid") for q in questions for a in assignments))
        check(eq(r["requests_per_second"],n*1e9/count(r,"service_ns")))
    for (p,m,v,q,e),r in pairs.items():
        n=sizes[p]
        k=count(r,"paired")
        if e=="prior":
            check(v=="cross" and q=="governing")
            ends=(n,available[p,m,"enum",q,"original"])
        elif e=="service":
            check(v=="cross")
            ends=[available[p,m,t,q,"original"] for t in modes]
        else:
            ends=[available[p,m,v,q,a] for a in sides[e]]
        check(n==count(r,"n")==sumcols(r,"paired invalid") and max(0,sum(ends)-n)<=k<=min(ends))
        if 1 in (k,n-k) or any(x-k==1 for x in ends):
            suppressed(r,"changes")
            continue
        c=count(r,"changes")
        check(0<=c<=k and eq(r["minimum"],c/n) and eq(r["maximum"],(c+n-k)/n))
        check(eq(r["rate"],c/k) if k else not r["rate"])
        if 1 in (c,k-c):
            suppressed(r,"same_raw")
            continue
        check(r["withheld"]=="0" and c==sumcols(r,"other_message citation_status noncitations"))
        check(0<=count(r,"same_raw_changed")<=min(c,count(r,"same_raw")) and
              count(r,"same_raw")-count(r,"same_raw_changed")<=k-c)
        if q=="governing":
            check(r["stable_wrong"]=="")
        else:
            check(0<=count(r,"stable_wrong")<=k-c)
        if e in ("repeat","service","prior"):
            check(count(r,"same_raw")==k-c and not count(r,"same_raw_changed"))
    for collection in (primary,partial):
        for key,r in collection.items():
            p,m,v=key[:3]
            n=sizes[p]
            k=count(r,"complete")
            if collection is primary:
                parts=[pairs[p,m,v,q,key[-1]] for q in questions]
                scale=1
            else:
                check(key[-1] in ("turns","nonturns"))
                parts=[pairs[p,m,v,key[-2],e] for e in (key[-1],"repeat")]
                scale=2
            missing=[n-count(a,"paired") for a in parts]
            check(n==count(r,"n")==sumcols(r,"invalid complete") and max(missing)<=n-k<=sum(missing))
            check(r["positive"] in ("0","1"))
            if 1 in (k,n-k) or any(not a["changes"] or count(a,"paired")-k==1 for a in parts):
                suppressed(r,"groups","positive")
                continue
            check(r["withheld"]=="0")
            lo,hi=(count(r,c) for c in ("low_units","high_units"))
            changes=[count(a,"changes") for a in parts]
            expected=2*changes[0]-scale*sum(changes[1:])
            check(lo==expected-scale*sum(missing[1:]) and hi==expected+2*missing[0])
            check(eq(r["minimum"],lo/(2*n)) and eq(r["maximum"],hi/(2*n)) and
                  int(lo>0)==int(r["positive"]))
            check(0<=count(r,"groups")<=min(k,cs[p]))
            check(0<=count(r,"first")<=min(k,changes[0]) and
                  0<=count(r,"reference")<=min((len(parts)-1)*k,sum(changes[1:])))
            num=2*count(r,"first")-scale*count(r,"reference")
            check(eq(r["effect"],num/(2*k)) if k else not r["effect"])
            if n==k:
                check(num==lo==hi and count(r,"groups")==cs[p])
            if count(r,"groups")>=10:
                check(-1<=float(r["lower95"])<=float(r["upper95"])<=1)
            else:
                check(not r["lower95"] and not r["upper95"])
    totals={
        "q32":(183,73,107,81,62,57,73,13,29,31,4,9,185,86,0),
        "ll70":(181,90,79,57,74,61,78,7,23,48,5,6,176,94,24)}
    for m,outcomes in totals.items():
        def ans(q,f="correct",v="enum"):
            return sum(count(returns[p,m,v,q,"original"],f) for p in sizes)
        def delta(q,f="changes",e="joint",v="enum"):
            return sum(count(pairs[p,m,v,q,e],f) for p in sizes)
        check((ans("latest"),ans("previous"),ans("previous","other_target"),
               delta("previous","stable_wrong"),delta("previous"),delta("previous","same_raw_changed"),
               delta("governing"),delta("governing","other_message"),delta("governing","citation_status"),
               delta("governing","noncitations"),delta("governing",e="repeat"),
               delta("governing",e="prior",v="cross"),ans("latest",v="free"),ans("previous",v="free"),
               sum(count(work[p,m,"free"],"invalid") for p in sizes))==outcomes)
        for p in sizes:
            check(not count(work[p,m,"enum"],"invalid") and
                  all(primary[p,m,v,"joint"]["positive"]=="1" for v in modes))
    check(sum(count(r,"prompt") for r in work.values())==4544600 and
          sum(count(r,"output") for r in work.values())==39979)
    print("39 • Verified 11,220 requests, mapped changes, complete-case effects, bounds and disclosure masks.")


def lexical_changes():
    flow=one("lexical_flow")
    require((int(flow["groups"]),int(flow["rows"]))==(560,558996),"lexical chat sample")
    exits="irregular length excluded short_reply old_missing new_present older_study duplicate near eligible"
    require(int(flow["rows"])>=int(flow["long_enough"])>=int(flow["matches"])==sumcols(flow,exits),
            "lexical first-request exclusions")
    require(sum(int(r["n"]) for r in table("lexical_frames"))==int(flow["eligible"]),"lexical count")
    stems=("frames","replacement","selection","contrast")
    for stem in stems:
        require([z["frame"] for z in table("lexical_"+stem)]==["literal","bare"],"lexical frames")
    for f in ("literal","bare"):
        a,b,c,d=(one("lexical_"+s,frame=f) for s in stems)
        n=int(a["n"])
        for row in (a,b,c,d):
            require(int(row["n"])==n and row["withheld"] in ("0","1"),"lexical denominator")
            if row["withheld"]=="1":
                keep={"n","frame","withheld"}|({"groups"} if row is a else set())
                require(all(not row[k] for k in set(row)-keep),"lexical disclosure")
            else:
                require(n>=10 and int(a["groups"])>=5,"lexical release threshold")
        if a["withheld"]=="1":
            continue
        g,h,u=map(int,(a["disappeared"],a["recurred"],a["unknown"]))
        require(g+h+u==n and min(g,h,u)>=0 and int(a["majority"])==int(g>n/2),"lexical outcomes")
        require(abs(float(a["worst"])-g/n)<1e-9 and abs(float(a["best"])-(n-h)/n)<1e-9,
                "lexical bounds")
        if u==1:
            require(not any(a[k] for k in ("missing","unreadable","disagreement")),"lexical single")
        else:
            require(sumcols(a,"missing unreadable disagreement")==u,"lexical unknowns")
        if 1 in (g,h,u):
            require(all(x["withheld"]=="1" for x in (b,c,d)),"lexical restricted breakdowns")
        if b["withheld"]=="0":
            v=int(b["replace"])
            require(10<=v<=n and int(b["groups"])>=5 and n-v!=1 and
                    (n==v or n-v>=10) and (f!="bare" or v==n),"lexical replacements")
            require(sumcols(b,"added absent new_disagreement")==int(b["observed"])<=v and
                    sumcols(b,"both incomplete unknown")==v and int(b["both"])<=min(g,int(b["added"])),
                    "lexical joint change")
        if c["withheld"]=="0":
            m=int(c["observed"])
            require(m>=10 and int(c["groups"])>=5 and n-m!=1 and
                    m==g+h+int(a["disagreement"]),"lexical observed")
            for q in ("current","prior"):
                top,three,unique,tied,zero=(int(c[q+"_"+k]) for k in ("top","three","unique","tied","zero"))
                require(0<=unique<=top<=three<=m and 0<=zero<=top-unique<=tied<=m-unique,
                        "lexical query ranks")
            s,t,x,y=(int(c[k]) for k in ("current_top","prior_top","gained","lost"))
            require(0<=s-x==t-y and s+y<=m and min(x,y)>=0,"lexical paired retention")
        if d["withheld"]=="0":
            require(c["withheld"]=="0" and min(g,h)>=10 and int(a["disagreement"])!=1,"lexical contrast")
            x,y=int(d["gone_top"]),int(d["recurring_top"])
            require(0<=x<=g and 0<=y<=h and 0<=int(c["current_top"])-x-y<=int(a["disagreement"])
                    and abs(float(d["difference"])-(x/g-y/h))<1e-9,"lexical difference")
        for row in (a,d):
            require((not row["lower"] and not row["upper"]) or
                    (min(g,h)>=10 and int(a["groups"])>=10 and
                     -1<=float(row["lower"])<=float(row["upper"])<=1),"lexical interval")


def proposal_cutoff():
    splits=table("cutoff_split")
    require([r["frame"] for r in splits]==["train","calibration","test"],"threshold split order")
    for key in ("points","groups","sessions","positive","affected_groups"):
        require(sum(int(r[key]) for r in splits[:2])==int(one("first_split",frame="fit")[key]) and
                int(splits[2][key])==int(one("first_split",frame="test")[key]),"threshold split integrity")
    require([int(r["affected_groups"]) for r in splits]==[15,29,40] and
            int(splits[1]["groups"])==29+688*29//44 and .90**29<.05<.90**28,
            "threshold calibration size")
    for model,features in (("clock",15),("full",36)):
        fit=one("cutoff_fit",reader=model)
        require(fit["train"]==splits[0]["points"] and int(fit["features"])==features and
                0<=float(fit["gradient_billionths"])<1000,"threshold reduced training")
    specs=(("clock","clock"),("full","full"),("recent","full"),("error","full"),
           ("recent","recent"),("error","error"))
    require([len(table("cutoff_"+k)) for k in ("split","fit","operating","paired","frontier")]
            ==[3,2,12,5,24],"threshold inventory")
    point={}
    for row in splits[1:]:
        n,m=int(row["points"]),int(row["positive"])
        for v,c in specs:
            z=one("cutoff_operating",view=v,cut=c,frame=row["frame"])
            f,h,l,b,u=(int(z[k]) for k in ("flags","captured","missed","bypassed","unmarked_flags"))
            require(int(z["n"])==n==f+b and int(z["marked"])==m==h+l and f==h+u and
                    min(f,h,l,b,u,b-l)>=0 and int(z["affected"])==int(row["affected_groups"]) and
                    0<=int(z["groups_missed"])<=l,"threshold margins")
            if row["frame"]=="test":
                require(int(z["groups_missed"])==l,"first markers in distinct test groups")
                point[v,c]=(f,h)
            elif v==c:
                require(l==0,"threshold calibration coverage")
    for base,v,c in [("full",a,b) for a,b in specs[2:]]+[("clock","full","full")]:
        r=one("cutoff_paired",baseline=base,view=v,cut=c)
        x,g=point[base,base]
        y,h=point[v,c]
        require(int(r["flag_change"])==y-x and int(r["hit_change"])==h-g and
                int(r["criterion"])==int(36<=g<=h and y<=x<15682),"threshold comparison")
        detail="gained lost mark_gained mark_lost flag_low flag_high mark_low mark_high".split()
        if r["withheld"]=="1":
            require(all(not r[k] for k in detail),"threshold withheld fields")
            continue
        inc,dec,p,q=(int(r[k]) for k in detail[:4])
        for total,a,b,plus,minus in ((15682,x,y,inc,dec),(40,g,h,p,q),(15642,x-g,y-h,inc-p,dec-q)):
            require(min(plus,minus)>=0 and 0<=a-minus==b-plus and a+plus<=total and
                    1 not in (a,b,total-a,total-b,plus+minus,total-plus-minus),"threshold paired masks")
        for k in ("flag","mark"):
            require((k=="mark" and not r[k+"_low"] and not r[k+"_high"]) or
                    -1<=float(r[k+"_low"])<=float(r[k+"_high"])<=1,"threshold paired interval")
    for view in ("full","recent","error","clock"):
        last=0
        hits=0
        for target in (20,32,36,38,39,40):
            z=one("cutoff_frontier",view=view,target=target)
            f,h=int(z["flags"]),int(z["captured"])
            require(last<=f and hits<=h and target<=h<=f and f+int(z["bypassed"])==int(z["n"])==15682
                    and h+int(z["missed"])==int(z["marked"])==40,"threshold lower envelopes")
            if last and target<=hits:
                require((f,h)==(last,hits),"threshold tie plateau")
            last,hits=f,h
            require(all(held>=f for (a,b),(held,found) in point.items() if a==view and found>=target),
                    "threshold hindsight minimum")
    print("62 • Checked all split totals, six calibrated policies, paired differences and hindsight limits.")


def response_forms():
    answers=table("forms_returns")
    pairs=table("forms_paired")
    require(len(answers)==30 and len(pairs)==58 and sum(int(r["n"]) for r in answers)==2460,
            "Qwen form inventory")
    shape="bare blank exact empty normalized other_string non_string malformed"
    fields=shape+" unmatched_string A B C D"
    requests=("original","choices","quotes","json","explicit")
    modes=("free","string","enum")
    for frame,n in (("mono",29),("excel",135)):
        views={}
        for w in requests:
            for mode in modes:
                r=one("forms_returns",frame=frame,wording=w,mode=mode)
                v=int(r["valid"])
                require(int(r["n"])==n==v+int(r["invalid"]) and 0<=v<=n,"Qwen form total")
                if 1 in (v,n-v):
                    require(r["withheld"]=="1" and all(not r[k] for k in fields.split()),"Qwen form disclosure")
                else:
                    require(r["withheld"]=="0" and sumcols(r,shape)==n and
                            sumcols(r,"A B C D")==v<=sumcols(r,"bare exact") and
                            sumcols(r,"empty normalized other_string")==int(r["unmatched_string"])<=n-v,
                            "Qwen shape partition")
                    require(0<=sumcols(r,"bare exact")-v<=sumcols(r,"unfinished length"),"Qwen eligibility")
                views[w,mode]=r
        specs=[("validity","string","choices","quotes")]
        specs.extend(("mode",w,"free",m) for w in requests for m in modes[1:])
        specs.extend(("request",m,"original",w) for m in modes for w in requests[1:])
        specs.extend(("earlier",m,w,w) for m in modes for w in ("original","explicit"))
        for k,q,i,j in specs:
            row=one("forms_paired",frame=frame,contrast=k,fixed=q,first=i,second=j)
            if k=="mode":
                left,right=views[q,i],views[q,j]
            else:
                left=(one("strings_returns",project=frame,reader="q32",request=i,mode=q,repeat=0)
                      if k=="earlier" else views[i,q])
                right=views[j,q]
            a,b=n-int(left["invalid"]),n-int(right["invalid"])
            m,g,l,d=(int(row[t]) for t in "paired gain_valid lose_valid both_invalid".split())
            require(int(row["n"])==n==m+g+l+d and min(m,g,l,d)>=0 and a==m+l and b==m+g,
                    "Qwen paired validity")
            diff=(b-a)/n
            require(abs(float(row["validity"])-diff)<1e-8,"Qwen form shift")
            if k=="validity" and int(row["groups"])>=10:
                require(-1<=float(row["lower"])<=float(row["upper"])<=1,"Qwen form interval")
            else:
                require(not row["lower"] and not row["upper"],"Qwen interval condition")
            if int(row["withheld"]):
                require(all(not row[t] for t in list(row)[list(row).index("changed"):-1]),"Qwen pairing mask")
                continue
            changed=int(row["changed"])
            require(1 not in (a,b,n-a,n-b,m,n-m,g,l,changed,m-changed),"Qwen conditional disclosure")
            pre,post,inc,dec=(int(row[t]) for t in ("first_C","second_C","into_C","from_C"))
            require(0<=inc+dec<=changed<=m and pre+inc==post+dec and 0<=pre-dec<=m-changed,
                    "Qwen paired insufficient verdicts")
            if m:
                require(abs(float(row["delta_C"])-(post-pre)/m)<1e-8,"Qwen paired C shift")
            else:
                require(not row["delta_C"],"Qwen absent pair")
            if left["C"] and right["C"]:
                x,y=int(left["C"]),int(right["C"])
                require(0<=x-pre<=l and 0<=y-post<=g,"Qwen paired C margins")
                require(abs(float(row["C_min"])-(y-x-(n-a))/n)<1e-8 and
                        abs(float(row["C_max"])-(y-x+n-b)/n)<1e-8,"Qwen bounds")
    print("20B • Verified 2,460 response forms, strict validity, paired choices, masks and bounds.")


def calibration_rotation():
    require([len(table("rotation_"+t)) for t in ("design","policy","pairs","support","blocks")]==[1,6,5,4,24],
            "rotation inventory")
    z=one("rotation_design")
    require(int(z["runs"])==44 and int(z["affected_visits"])==29 and
            int(z["other_28"])+int(z["other_29"])==688 and
            28*int(z["other_28"])+29*int(z["other_29"])==453*44 and
            0<=float(z["max_gradient_billionths"])<1000,"rotation fit checks")
    train=one("cutoff_split",frame="train")
    for key,col in (("markers","positive"),("training","points")):
        require(0<int(z[key+"_min"])<=int(train[col])<=int(z[key+"_max"]),"rotation original fit")
        require(int(z[key+"_min"])<=float(z[key+"_median"])<=int(z[key+"_max"]),"rotation fit median")
    def order(row,key,original):
        x,y,z=(float(row[key+"_"+k]) for k in ("min","median","max"))
        require(x<=y<=z and x<=original<=z,"rotation range includes offset zero")
    for r in table("cutoff_operating",frame="test"):
        p=one("rotation_policy",view=r["view"],cut=r["cut"])
        require((p["runs"],p["marked"],p["n"])==("44","40","15682"),"rotation fixed denominator")
        order(p,"flags",int(r["flags"]))
        order(p,"hits",int(r["captured"]))
        v,w,u=(int(p[k]) for k in ("always","sometimes","never"))
        require(v+w+u==15682 and 0<=v<=int(p["flags_min"])<=int(p["flags_max"])<=15682-u,
                "rotation fixed membership")
        require(0<=int(p["complete"])<=int(p["target"])<=44 and
                0<=int(p["all_points"])<=int(p["ninety_nine"])<=44,"rotation fractions")
        for name,n,k,label in (("flags",15682,15682,"all_points"),("flags",15682,15526,"ninety_nine"),
                               ("hits",40,40,"complete"),("hits",40,36,"target")):
            a,b=int(p[name+"_min"]),int(p[name+"_max"])
            require(0<=a<=b<=n and (a>=k)==(int(p[label])==44) and
                    (b<k)==(int(p[label])==0),"rotation tail checks")
        labels=("always_marked","sometimes_marked","never_marked")
        if p["withheld"]=="1":
            require(all(not p[k] for k in labels),"rotation membership mask")
        else:
            x,y,z=(int(p[k]) for k in labels)
            require(1 not in (v,w,u,15682-v,15682-w,15682-u) and x+y+z==40 and
                    0<=x<=min(v,int(p["hits_min"])) and 0<=y<=w and
                    0<=z<=min(u,40-int(p["hits_max"])),"rotation marker partition")
    for r in table("cutoff_paired"):
        p=one("rotation_pairs",**{k:r[k] for k in ("baseline","view","cut")})
        op=one("cutoff_operating",frame="test",cut=r["cut"],view=r["view"])
        flag=int(op["flags"])
        order(p,"flags",int(r["flag_change"]))
        order(p,"hits",int(r["hit_change"]))
        for kind in ("flags","hits"):
            require(sum(int(p[kind+"_"+c]) for c in ("less","same","more"))==44,
                    "rotation change partition")
        require(int(p["criterion"])-int(p["later_criterion"])==int(r["criterion"]) and
                int(p["high_more"])-int(p["later_high_more"])==int(100*flag>=99*15682 and
                int(r["flag_change"])>0),"rotation omission of primary split")
        require(int(p["reduction"])<=min(int(p["flags_less"]),44-int(p["hits_less"])) and
                int(p["high_more"])<=int(p["flags_more"]) and
                int(p["criterion"])<=44-max(int(p["flags_more"]),int(p["hits_less"])),
                "rotation conditions")
        q=one("rotation_policy",view=r["view"],cut=r["cut"])
        require(int(p["later_everything"])+int(flag==15682)==int(q["all_points"]),
                "rotation universal flagging")
    for f in ("all","omitted"):
        for v in ("recent","error"):
            row=one("rotation_support",panel=f,view=v)
            b=table("rotation_blocks",panel=f,view=v)
            require([r["block"] for r in b]==["kinds","latest","multiple","text","error","total"]
                    and all(r["withheld"]==row["withheld"] for r in b),"rotation feature partition")
            if int(row["withheld"]):
                require(all(not r["mean"] and not r["different"] for r in b) and
                        not row["identical"],"rotation support mask")
                continue
            n=int(row["n"])
            require(n==(15682 if f=="all" else int(one("cutoff_operating",frame="test",view="full",
                    cut="full")["bypassed"])) and int(row["groups"])>=10,"rotation panel")
            i,a,c,x,o=(int(row[k]) for k in ("identical","full_seen","window_seen","both","neither"))
            require(0<=x<=min(a,c) and 0<=i<=x+o and a+c-x+o==n and i+int(b[-1]["different"])==n,
                    "rotation support")
            for e in b:
                require(int(e["n"])==n==sumcols(e,"up down zero") and sumcols(e,"up down")<=int(e["different"])<=n
                        and abs(float(e["mean"]))<=float(e["mean_absolute"])+1e-9,"rotation contribution")
            require(abs(sum(float(e["mean"]) for e in b[:-1])-float(b[-1]["mean"]))<1e-8 and
                    sum(float(e["mean_absolute"]) for e in b[:-1])+1e-8>=float(b[-1]["mean_absolute"]),
                    "rotation block identities")
    print("62B • Checked rotation coverage, fixed denominators, original split, memberships and feature contributions.")


def unsupported_agreement():
    stats=table("unsupported_counts")
    effects=table("unsupported_contrasts")
    fixed=table("unsupported_persistence")
    require((len(stats),len(effects),len(fixed))==(99,36,12),"Study 64 complete tables")
    expected={"direction":(74,69),"other":(22,20),"structure":(26,25)}
    total=0
    for frame, (n,groups) in expected.items():
        for reader in ("q1","phi"):
            base=one("coupling_frames",frame=frame,reader=reader)
            require((int(base["common"]),int(base["groups"]))==(n,groups) and int(base["lost"])==0,
                    "Study 64 earlier frame agreement")
        for view in ("earlier","latest","full"):
            for design,width in (("single",576),("balanced",576),("alphabetical",24),("cyclic",96)):
                keys=dict(frame=frame,view=view,design=design)
                methods={"shared":width,"independent":width**2}
                if design=="single":
                    methods.update(rows=width*24,codes=width*24,different=width*(width-1))
                values={}
                comparisons="q_definite phi_definite same_definite opposite same_category both_withhold both_absent".split()
                margins=set()
                for policy,pairs in methods.items():
                    r=one("unsupported_counts",policy=policy,**keys)
                    require([int(r[k]) for k in ("n","groups","forms","pairs","total")]==[n,groups,width,pairs,n*pairs],
                            "Study 64 denominator")
                    vals=[int(r[k]) for k in comparisons]
                    q,p,d,o,eq,hold,missing=vals
                    require(all(0<=z<=pairs*n for z in vals),"Study 64 levels")
                    require(d+o<=min(q,p) and missing<=eq-d<=hold and hold+q+p-d-o==pairs*n,
                            "Study 64 overlap and withholding")
                    margins.add((q*width//pairs,p*width//pairs))
                    require((q*width)%pairs==(p*width)%pairs==0,"Study 64 exact marginal")
                    values[policy]=vals
                require(len(margins)==1,"Study 64 invariant marginals")
                z=one("unsupported_contrasts",**keys)
                require([int(z[k]) for k in ("n","groups","forms","denominator")]==[n,groups,width,n*width**2],
                        "Study 64 effect denominator")
                def rate(name):
                    return values[name][2]*100/(n*methods[name])
                def check(k, val):
                    require(abs(float(z[k])-val)<1e-9,"Study 64 "+k)
                gap=rate("shared")-rate("independent")
                require(int(z["numerator"])==width*values["shared"][2]-values["independent"][2],
                        "Study 64 covariance numerator")
                check("shared_pct",rate("shared"))
                check("independent_pct",rate("independent"))
                check("gap_pp",gap)
                if design=="single":
                    for a,b,c in zip(values["independent"],values["different"],values["shared"]):
                        require(a==b+c,"Study 64 necessary difference")
                    check("rows_pp",rate("rows")-rate("independent"))
                    check("codes_pp",rate("codes")-rate("independent"))
                    check("interaction_pp",rate("shared")-rate("codes")-rate("rows")+rate("independent"))
                    check("distinct_pp",rate("shared")-rate("different"))
                else:
                    require(all(not z[k] for k in ("rows_pp","codes_pp","interaction_pp","distinct_pp")),
                            "Study 64 ancillary estimates")
                if design=="single" and view=="earlier":
                    require(-100<=float(z["lower"])<=float(z["upper"])<=100 and
                            -100<=float(z["leave_low"])<=gap+1e-8 and gap-1e-8<=float(z["leave_high"])<=100 and
                            abs(float(z["equal_group"]))<=100,"Study 64 interval bounds")
                    total+=1
                else:
                    require(all(not z[k] for k in ("lower","upper","equal_group","leave_low","leave_high")),
                            "Study 64 primary intervals only")
                if view=="earlier":
                    h=one("unsupported_persistence",**keys)
                    require((int(h["n"]),int(h["groups"]),int(h["forms"]))==(n,groups,width),"Study 64 persistent rows")
                    u,v,w=(int(h[k]) for k in ("always_same","shared_always_same","both_always_definite"))
                    require(0<=u<=v<=w<=n and v*width<=values["shared"][2] and u*width**2<=values["independent"][2]
                            and w*width<=sum(values["shared"][2:4]),"Study 64 persistence limits")
    require(total==3,"Study 64 primary family")
    print("64 • Checked the 99 cross-reader panels, fixed marginals, exact differences and persistent claims.")


def alarm_error():
    # The hidden sorted counts cannot be recovered from these coarse totals.
    # Derive public inequalities from counts of ordered-pair disagreements.
    families=(("floor_",("q1","phi")),("floor_extra_",("q7","m7")))
    for prefix,readers in families:
        require([len(table(prefix+s)) for s in ("displays","coverage","shift")]==[8,48,16],
                "Incomplete alarm coverage checks")
        for project,n in (("mono",29),("excel",135)):
            for reader in readers:
                key=dict(project=project,reader=reader)
                panels={v:one(prefix+"displays",view=v,**key) for v in ("full","bm1")}
                changed=int(panels["full"]["changed"])
                for v,r in panels.items():
                    require(int(r["n"])==n and int(r["displays"])==480 and
                            10<=int(r["groups"])<=n and int(r["changed"])==changed,
                            "Incorrect alarm display totals")
                    for t,pairs in (("wide",480*479),("adjacent",1440)):
                        size=int(r["max_"+t])
                        require(0<=size<=n and 2*size<=int(r[t])<=size*pairs and int(r[t])%2==0,
                                "Inconsistent display diameter")
                    require(int(r["max_adjacent"])<=int(r["max_wide"]),"Adjacent pair missing")
                    if prefix=="floor_":
                        ref=one("variation_fractions",family="new",view=v,**key)
                        require(ref["display_changes"]==r["wide"] and ref["evidence_changes"]==r["changed"],
                                "Earlier disagreement control")
                        if v=="full":
                            ref=one("adjacent_effects",family="new",part="any",**key)
                            require(ref["swap_changes"]==r["adjacent"],"Earlier adjacent control")
                    elif v=="full":
                        ref=one("readers_alarms",frame=project,reader=reader)
                        require(ref["wide"]==r["wide"] and ref["adjacent"]==r["adjacent"] and
                                ref["evidence"]==r["changed"],"Additional alarm control")
                previous={}
                for level in (25,50,80,100):
                    m=(n*level+99)//100
                    keys=dict(**key,coverage=level)
                    low={}
                    for v in ("full","bm1","both"):
                        r=one(prefix+"coverage",view=v,**keys)
                        d=960 if v=="both" else 480
                        den=m*d
                        H=int(r["disagreements"])
                        L=low[v]=int(r["minimum"])
                        require((int(r["n"]),int(r["assessable"]),int(r["displays"]),int(r["total"]))==
                                (n,m,d,den) and 2*L<=den and L+int(r["maximum"])==den and
                                int(r["exceeds_tenth"])==int(10*L>den),"Inconsistent error envelope")
                        if v in previous:
                            old_num,old_den=previous[v]
                            require(old_num*den<=L*old_den,"Minimum error must increase weakly")
                        previous[v]=L,den
                        S=max(0,H-(n-m)*d*d//2)
                        z=int(r["lower_ppm"])
                        require(H%2==0 and 0<=2*H<=n*d*d and S==int(r["residual"]) and
                                2*L*(den-L)>=S*m and 0<=z<=500000 and z*den<=L*10**6,
                                "Disagreement bound exceeds proposed sharp bound")
                        def passes(ppm):
                            return 2*ppm*(10**6-ppm)*m*d*d<=S*10**12
                        require(passes(z) and (z==500000 or not passes(z+1)),"Check root rounding")
                        if v!="both":
                            a=panels[v]
                            require(H==int(a["wide"]), "Wrong display frequency basis")
                            for t in ("wide","adjacent"):
                                h=int(a["max_"+t])
                                require(int(r["worst_"+t])==(max(0,h-(n-m))+1)//2,
                                        "Two-display certificate")
                        else:
                            require(not r["worst_wide"] and not r["worst_adjacent"],"Pooled diameter")
                            sq2=H-2*sum(int(x["wide"]) for x in panels.values())
                            require(sq2%2==0 and 0<=sq2<=2*480*changed,"Squared retrieval shifts")
                    a=one(prefix+"shift",**keys)
                    k=int(a["max_change"])
                    require(int(a["assessable"])==m and int(a["total"])==m*480 and
                            int(a["separate"])==low["full"]+low["bm1"] and
                            int(a["shared"])==low["both"] and
                            int(a["penalty"])==low["both"]-low["bm1"]-low["full"] and
                            0<=int(a["penalty"])<=k<=int(a["max_flips"])<=min(changed,m*480) and
                            2*k*k<=m*sq2,"Common support or sign bound")
                    if level==100:
                        require(changed==int(a["max_flips"]) and sq2<=960*k and
                                (k-changed)%2==0,"All-proposal shift totals")
    require(len(table("floor_chat"))==4,"Separate count control")
    for reader in ("q1","phi"):
        prior=one("coupling_frames",frame="structure",reader=reader)
        for view in ("latest","full"):
            r=one("floor_chat",project="structure",reader=reader,view=view)
            require(r["n"]==prior["n"]=="26" and r["failures"]==prior["missed"]=="7" and
                    r["groups"]==prior["groups"]=="25" and r["displays"]=="480",
                    "Count criterion changed")
            e=sumcols(r,"misses false_alarms")
            require(e==int(r["errors"]) and int(r["total"])==26*480 and
                    0<=int(r["misses"])<=7*480 and 0<=int(r["false_alarms"])<=19*480 and
                    0<=int(r["minimum"])<=int(r["known_count"])<=e<=26*480-int(r["minimum"]) and
                    (e-int(r["known_count"]))%2==0,"Observed count error outside bounds")
    print("65 • Checked conditional minima, coarse bounds, pair diameters and observed count errors.")


def edit_scope():
    from hashlib import sha256
    import json
    legacy=table("trajector_flow")
    counts={r["measure"]:int(r["n"]) for r in legacy if r["stage"]=="counts"}
    stats={r["measure"]:int(r["n"]) for r in legacy if r["stage"]=="stats"}
    require(sha256(json.dumps(counts,sort_keys=True).encode()).hexdigest()==
            "0663c51f888d6d9c72e82a7207a32932006b48a89e9ce9dac42e7852e22e44df","Original eligibility digest")
    old=one("scope_edits_flow",rule="english")
    new=one("scope_edits_flow",rule="extended")
    require(len(table("scope_edits_flow"))==2 and
            int(old["initial"])==stats["initial"] and int(old["followups"])==stats["all_followups"] and
            not sumcols(old,"added_blocks new_current new_previous"),"Original and new follow-ups")
    for field in ("clean","wrapped","suffix","suffix_wrapped"):
        require(int(old[field])==stats.get(field+"_followups",0),"Old follow-up class "+field)
    for r in (old,new):
        require(sumcols(r,"clean wrapped suffix suffix_wrapped")==int(r["followups"]) and
                int(r["blocks"])==sumcols(r,"initial followups") and
                0<=int(r["with_clean"])<=int(r["with_followup"])<=int(r["arrays"])<=counts["structured"] and
                all(0<=int(r[a])<=int(r[b]) for a,b in (
                    ("with_clean","clean"),("with_followup","followups"),("arrays","initial"),
                    ("new_current","added_blocks"),("new_previous","added_blocks"))),
                "Inconsistent editing eligibility totals")
    require(int(old["blocks"])+int(new["added_blocks"])==int(new["blocks"]) and
            int(old["followups"])+sumcols(new,"new_current new_previous")==int(new["followups"]) and
            int(old["arrays"])<=int(new["arrays"]) and int(old["with_followup"])<=int(new["with_followup"]),
            "Language expansion totals")
    def band(v):
        require(v=="one_to_nine" or v=="0" or (v.isdigit() and int(v)>=10),"Small match count")
        return 1 if v=="one_to_nine" else int(v)
    require([len(table("scope_edits_"+n)) for n in ("gate","families","initial")]==[3,3,2],"Edit panels")
    for kind in ("whole","clause"):
        band(one("scope_edits_initial",kind=kind)["hits"])
    for tier in ("primary","partial","clause"):
        gate=one("scope_edits_gate",tier=tier)
        f=one("scope_edits_families",tier=tier)
        if tier=="primary" and min(int(new["with_clean"]),int(new["clean"]))==1:
            require(all(gate[k]=="withheld" for k in ("screened","groups","calls")) and
                    gate["released"]==gate["sufficient"]=="0" and
                    not any(v for k,v in f.items() if k!="tier"),"Required primary suppression")
            continue
        raw,groups,calls=[band(gate[k]) for k in ("screened","groups","calls")]
        cap=int(new["with_clean"] if tier=="primary" else new["with_followup"])
        require(calls<=groups<=raw<=cap and int(gate["sufficient"])==int(calls>=10),
                "Edit match gate")
        vals=[f[k] for k in ("approval","change","shell","inspect","other")]
        if gate["released"]=="1":
            require(calls>=10 and sum(map(int,vals))==calls and all(
                v.isdigit() and int(v)!=1 and calls-int(v)!=1 for v in vals),"Tool-family breakdown")
        else:
            require(gate["released"]=="0" and not any(vals),"Masked categories")
    print("66 • Checked original intake, script eligibility, continuity and small-cell suppression.")


def script_retrieval():
    stems=("flow","frames","queries","paired","scripts")
    require(tuple(len(table("query_script_"+s)) for s in stems)==(11,4,24,12,8),
            "Script retrieval table coverage")
    flow={r["measure"]:int(r["value"]) for r in table("query_script_flow")}
    require(flow["groups"]==560 and flow["rows"]==558996>=flow["long_enough"]>=flow["matches"]
            and sum(flow[k] for k in ("irregular","excluded","short","same_or_mixed","prefixes"))==flow["matches"]
            and flow["prefixes"]==flow["duplicates"]+flow["kept"], "Language change flow")
    def shown(r,cols,state):
        require(all(bool(r[k])==state for k in cols.split()), "Script disclosure rule")
    def safe(size,*vals):
        require(all(0<=v<=size and v!=1 and size-v!=1 for v in vals),"Singleton or invalid script count")
    def band(v):
        if v=="one_to_nine":
            return 1,9
        return int(v),int(v)
    low=high=0
    for frame in ("han_han","han_latin","latin_han","latin_latin"):
        meta=one("query_script_frames",frame=frame)
        lo,hi=band(meta["prefixes"])
        low+=lo
        high+=hi
        eligible=int(meta["eligible"])==1
        large=int(meta["large"])==1
        if eligible:
            n=int(meta["pairs"])
            g=int(meta["groups"])
            unavailable=int(meta["unavailable"])
            total=n+unavailable
            require(lo==hi==total and 10<=n and 5<=g<=n and large==(n>=30 and g>=20),
                    "Pairing denominator")
        else:
            require(not large and (band(meta["pairs"])[1]<10 or band(meta["groups"])[0]<5),
                    "Unreleased script frame")
        zero={}
        for tokenizer in ("original","unigram","bigram"):
            where=dict(frame=frame,tokenizer=tokenizer)
            r=one("query_script_paired",**where)
            role="small" if not large else "primary" if frame=="han_han" and tokenizer=="original" else "secondary"
            vis=bool(int(r["margins"]))
            joint=bool(int(r["joint"]))
            bounds=bool(int(r["bounds"]))
            require(r["role"]==role and joint<=vis<=eligible and bounds<=vis,"Query release state")
            shown(r,"delta gap_pp",vis)
            shown(r,"remain lost gain never equal_pp delete_min delete_max low95 high95",joint)
            shown(r,"passed",joint and role=="primary")
            shown(r,"min_delta max_delta min_pp max_pp lower_twenty",bounds)
            a,b=[one("query_script_queries",query=q,**where) for q in ("prior","next")]
            for z in (a,b):
                details=bool(int(z["detail"]))
                require(int(z["margins"])==vis and details<=vis,"Paired margin disclosure")
                shown(z,"kept",vis)
                shown(z,"unique tied tied_kept zero",details)
                if vis:
                    safe(n,int(z["kept"]))
                if details:
                    kept,solo,ties,shared,none=[int(z[k]) for k in ("kept","unique","tied","tied_kept","zero")]
                    require(kept==solo+shared and none<=shared<=ties,"Tie identity")
                    safe(n,solo,none,shared,shared-none,ties-shared,n-ties-solo,ties)
                    if tokenizer=="original":
                        zero[z["query"]]=none
                        if frame.startswith("han_"):
                            require(kept==none and solo==0,"A termless instruction won without a tie")
                    elif z["query"] in zero:
                        safe(n,zero[z["query"]]-none)
            if vis:
                delta=int(r["delta"])
                require(delta==int(b["kept"])-int(a["kept"]) and
                        abs(float(r["gap_pp"])-100*delta/n)<1e-8,"Wrong query difference")
            if joint:
                base,lost,gain,neither=[int(r[c]) for c in ("remain","lost","gain","never")]
                safe(n,base,lost,gain,neither)
                require(base+lost+gain+neither==n and gain-lost==delta and base+lost==int(a["kept"]) and
                        -100<=float(r["delete_min"])<=float(r["gap_pp"])<=float(r["delete_max"])<=100 and
                        -100<=float(r["equal_pp"])<=100 and -100<=float(r["low95"])<=float(r["high95"])<=100,
                        "Paired cells, grouped estimates or interval")
                if role=="primary":
                    require(int(r["passed"])==int(5*delta>=n and float(r["low95"])>0),"Query criterion")
            if bounds:
                left,right=[int(r[x]) for x in ("min_delta","max_delta")]
                require(left<=delta<=right and right-left==unavailable and
                        abs(float(r["min_pp"])-100*left/total)<1e-8 and
                        abs(float(r["max_pp"])-100*right/total)<1e-8 and
                        int(r["lower_twenty"])==int(5*left>=total),"Prefix sensitivity")
                safe(unavailable,delta-left)
        prev=None
        for cutoff in (90,80):
            s=one("query_script_scripts",frame=frame,cutoff=cutoff)
            release=bool(int(s["visible"]))
            require(release<=eligible,"Script measurement coverage")
            shown(s,"requested opposite remaining",release)
            if release:
                parts=[int(s[c]) for c in ("requested","opposite","remaining")]
                safe(n,*parts)
                require(sum(parts)==n,"Script categories")
                if prev:
                    safe(n,parts[0]-prev[0],parts[1]-prev[1])
                prev=parts
    require(low<=flow["kept"]<=high,"Language eligibility counts")
    print("67 • Checked paired retrieval, tie attribution, missing replies and script thresholds.")


def identical_inputs():
    families=(("identical_",("q1","phi")),("identical_extra_",("q7","m7")))
    views=("retrieved","indicator","latest","full")
    def safe(*values):
        v=sorted(set(values))
        return all(y-x!=1 for x,y in zip(v,v[1:]))
    def ratio(value,a,b):
        if not b:
            return not value and a==0
        return (value and 0<=float(value)<=1 and abs(float(value)*b-a)<2e-10)
    for prefix,readers in families:
        require(len(table(prefix+"scores"))==len(table(prefix+"alarms"))==24,"Reconstruction limits grid")
        for project,n in (("pilot",82),("mono",29),("excel",135)):
            for model in readers:
                if prefix=="identical_":
                    row=one("variation_fractions",project=project,reader=model,family="new",view="full")
                    observed,groups=int(row["evidence_changes"]),int(row["components"])
                else:
                    row=one("readers_alarms",frame=project,reader=model)
                    observed,groups=int(row["evidence"]),int(row["groups"])
                for mode in ("alarms","scores"):
                    rows=[one(prefix+mode,project=project,reader=model,view=v) for v in views]
                    require(all(int(r["n"])==n and int(r["groups"])==groups and
                                int(r["presentations"])==480*n for r in rows),"Input partitions denominator")
                    require(len({r["withheld"] for r in rows})==1,"Mixed disclosure")
                    if mode=="alarms":
                        w=rows[0]["withheld"]
                        require(w in ("0","1"),"Reconstruction limit privacy flag")
                    else:
                        require(w==rows[0]["withheld"],"Inconsistent score disclosure")
                    if w=="1":
                        require(all(r[k]=="" for r in rows for k in r if
                                k not in ("n","project","reader","view","groups","presentations","withheld")),
                                "Unmasked reconstruction totals")
                        continue
                    alarms=mode=="alarms"
                    number=int if alarms else float
                    suffix="" if alarms else "_mse"
                    ref=number(rows[0]["observed"+suffix])
                    mins=[number(r["minimum"+suffix]) for r in rows]
                    require(mins==sorted(mins,reverse=True) and mins[-1]==0 and
                            (project!="mono" or mins[0]==0),"Nesting or control")
                    for j,r in enumerate(rows):
                        cost=mins[j]
                        residual=number(r["unexplained"+suffix])
                        require(number(r["observed"+suffix])==ref and ref>=cost>=0 and
                                residual>=0 and abs(ref-residual-cost)<5e-14,"Finite decomposition")
                        require(ratio(r["fraction"],cost,ref),"Forced portion of loss")
                        if j:
                            require(not r["indicator_fraction"] and not r["latest_fraction"],"Repeating reductions")
                        else:
                            require(ratio(r["indicator_fraction"],mins[0]-mins[1],mins[0]) and
                                    ratio(r["latest_fraction"],mins[1]-mins[2],mins[0]),"Side information")
                        if alarms:
                            drop=int(r["min_delete"])
                            count=int(r["display_count"])
                            require(ref==observed and 0<=drop<=cost and 0<=count<=min(480,cost) and
                                    (count>0)==(cost>0) and int(r["positive"])==int(cost>0) and
                                    int(r["survives"])==int(drop>0) and safe(0,count,cost),
                                    "Exact minima and omitted groups")
                        else:
                            require(ref<=1 and (not a[j] or cost>0),"Positive minimum alarm implies score variation")
                    if alarms:
                        a=mins
                        drop=[int(r["min_delete"]) for r in rows]
                        counts=[int(r["display_count"]) for r in rows]
                        require(drop==sorted(drop,reverse=True) and counts==sorted(counts,reverse=True)
                                and safe(0,ref,n*480,*mins,*drop) and safe(0,480,*counts),"Nested total disclosure")
    print("68 • Checked finite reconstruction limits, score decomposition, group sensitivity and baselines.")


def alarm_timing():
    from math import comb
    cal=one("cutoff_split",frame="calibration")
    test=one("cutoff_split",frame="test")
    n,s,h=map(int,(test["points"],test["sessions"],test["positive"]))
    require((n,s,h,int(test["affected_groups"]))==(15682,569,40,40),"First marker panel")
    reference={"clock":"clock","full":"full","recent":"recent","error":"error"}
    caps=(1,5,10,20)
    require(len(table("timing_cutoffs"))==16 and len(table("timing_locations"))==24 and
            len(table("timing_exposure"))==24,"Timing table coverage")
    for view in reference:
        used=[]
        for pct in caps:
            r=one("timing_cutoffs",view=view,pct=pct)
            require(int(r["calibration"])==int(cal["points"]) and
                    int(r["cap"])==int(cal["points"])*pct//100==sumcols(r,"flagged unused") and
                    min(int(r[k]) for k in ("flagged","unused"))>=0,"Whole calibration ties")
            used.append(int(r["flagged"]))
        require(used==sorted(used),"Nested calibration flags")
    for view,cutoff in (*reference.items(),("recent","full"),("error","full")):
        before=None
        for pct in caps:
            key=dict(view=view,cutoff=cutoff,pct=pct)
            r=one("timing_locations",**key)
            x=one("timing_exposure",**key)
            require(tuple(int(r[z]) for z in ("points","sessions","affected"))==(n,s,h) and
                    int(x["unmarked"])==s-h and all(r[z]==x[z] for z in ("points","flagged","affected")),
                    "Timing denominators")
            k,a,b,d,u=[int(r[z]) for z in
                        ("flagged","by_marker","on_marker","earlier_only","unmarked_reached")]
            require(0<=b<=a<=h and a==b+d and 0<=u<=s-h and a+u<=k<=n,"Timing cells")
            if 1 in (b,h-b):
                require(r["first_on_marker"]==r["earlier_and_on"]=="","Small on-marker denominator")
            else:
                c=int(r["first_on_marker"])
                require(0<=c<=b and b==c+int(r["earlier_and_on"]) and a+b-c+u<=k,
                        "Timing partition and minimum possible flags")
            if before is not None:
                require(all(q<=z for q,z in zip(before,(k,a,b,u))),"Nested flags and session reach")
            before=(k,a,b,u)
            if 1 in (d,h-d):
                require(r["low"]==r["high"]=="","Timing interval mask")
            else:
                for col,q in (("low",1),("high",39)):
                    j=int(r[col])
                    def cdf(k):
                        return sum(comb(h,i)*d**i*(h-d)**(h-i) for i in range(k+1))
                    require(0<=j<=h and cdf(j-1)*40<q*h**h<=cdf(j)*40,"Exact affected-group resampling")
            z,t,f,w=[float(x[i]) for i in ("by_marker","on_marker","first_on_marker","unmarked_reached")]
            require(0<=f<=t<=z<=h and abs(t-h*k/n)<5.1e-6 and
                    0<=w<=s-h and z+w<=k+1.1e-5,"Equal-position opportunities")
    lead=one("timing_locations",pct=5,view="full",cutoff="full")
    require([int(lead[x]) for x in "flagged by_marker on_marker first_on_marker earlier_only low high unmarked_reached".split()]
            ==[763,25,9,1,16,10,22,261],"Timing primary counts")
    print("70 • Verified 24 timing comparisons, marker locations, calibration caps and exact intervals.")


def wording_sensitivity():
    from itertools import product
    stems=("work","selection","answers","sensitivity","effect","repeat")
    require(tuple(len(table("wording_"+s)) for s in stems)==(6,3,96,72,54,40),"Wording grids")
    def suppressed(z,names):
        require(z["withheld"]=="1" and all(not z[k] for k in names.split()),"Disclosure error in wording")
    def small(n,v):
        return 1 in (n,v,n-v)
    require(len(table('wording_pooled'))==4,'Pooled diagnostics')
    def rare(r):
        return any(r[k+t] and small(int(r['n']),int(r[k+t])) for k in 'ABCD' for t in '01')
    words=("original","explicit")
    modes=("enum","free")
    views=("full","bm1","latest","scope")
    calls=presentations=0
    for f,n,cost,bm in (("pilot",82,2008,28),("mono",29,616,21),("excel",135,2928,78)):
        pos=one("wording_selection",frame=f)
        a,b,c,d=[int(pos[k]) for k in ("bm_latest","scope_latest","bm_scope","all_agree")]
        require(int(pos["n"])==n and a==bm and 0<=d<=min(a,b,c) and a+b+c-2*d<=n and
                0<=int(pos["zero"])<=min(a,int(pos["tied"]))<=n and int(pos["tied"])<=n,
                "Wording selector check")
        # Selection is by message position. Equal text at different positions may save another call.
        require(cost<=8*(4*n-a-b-c+d),"Too many distinct views")
        for model in ("q32","ll70"):
            tags=dict(frame=f,reader=model)
            def grab(stem,**values):
                r=one("wording_"+stem,**tags,**values)
                require(int(r["n"])==n and r["withheld"] in ("0","1"),"Wording denominator")
                return r
            j=grab("work")
            require(1<int(j["groups"])<=int(j["sessions"])<=n and int(j["evaluated"])==cost and
                    int(j["logical"])==32*n==cost+int(j["reused"]) and int(j["tokens"])>=cost and
                    0<=int(j["generated"])<=12*cost and
                    0<=max(int(j["unfinished"]),int(j["over_limit"]))<=int(j["invalid"])<=cost,
                    "Wording execution totals")
            calls+=cost
            presentations+=32*n
            answers={}
            for w,m,v in product(words,modes,views):
                r=grab("answers",request=w,mode=m,view=v)
                answers[w,m,v]=r
                for i in "01":
                    classes=[k+i for k in "ABCD"]
                    require(sum(int(r[k+i]) for k in ("json","plain","unparsed"))==n and
                            0<=int(r["unparsed"+i])<=int(r["invalid"+i])<=n,"Syntax and exclusions")
                    if r[classes[0]]:
                        require(sum(int(r[k]) for k in classes)+int(r["invalid"+i])==n,"Verdict categories")
                x,y=[int(r["invalid"+i]) for i in "01"]
                p=int(r["valid_pairs"])
                require(max(0,n-x-y)<=p<=n-max(x,y),"Wording repeats")
                if small(n,p):
                    suppressed(r,"A0 B0 C0 D0 A1 B1 C1 D1 changed alarm_change")
                else:
                    require(0<=int(r["changed"])<=p,"Wording changes")
                    if small(p,int(r["changed"])):
                        suppressed(r,"A1 B1 C1 D1 alarm_change")
                    elif rare(r):
                        suppressed(r,"alarm_change")
                    else:
                        require(0<=int(r["alarm_change"])<=int(r["changed"]),"Wording alarms")
            for v in views[1:]:
                blocked={}
                for w,m in product(words,modes):
                    r=grab("sensitivity",view=v,request=w,mode=m)
                    blocked[w,m]=r
                    valid,first=int(r["valid"]),int(r["first_valid"])
                    u,t=answers[w,m,"full"],answers[w,m,v]
                    x,y=int(u["valid_pairs"]),int(t["valid_pairs"])
                    require(max(0,x+y-n)<=valid<=min(x,y) and valid+int(r["missing"])==n and
                            valid<=first<=n-max(int(u["invalid0"]),int(t["invalid0"])),"Wording pair coverage")
                    if small(n,valid) or small(n,first):
                        suppressed(r,"first_change first_flags unstable confirmed possible alarm_stable definite outside_unclear other gained lost")
                        continue
                    stable=valid-int(r["unstable"])
                    changed=int(r["confirmed"])
                    require(0<=changed<=stable<=valid and changed<=int(r["possible"])<=changed+n-valid and
                            changed<=int(r["first_change"])<=first,
                            "Repeatable evidence changes")
                    if (small(valid,changed) or small(stable,changed) or small(n,int(r["unstable"])) or
                        small(n,int(r["first_change"])) or (f!="pilot" and v=="bm1" and m=="enum") or
                        any(rare(a) or int(a["withheld"]) for a in (u,t))):
                        suppressed(r,"first_flags alarm_stable definite outside_unclear other gained lost")
                    else:
                        require(0<=int(r["alarm_stable"])<=valid,"Stable alarm bounds")
                        if small(first,int(r["first_change"])):
                            suppressed(r,"first_flags")
                        else:
                            require(int(r["alarm_stable"])<=int(r["first_flags"])<=int(r["first_change"]),
                                    "Evidence first-copy alarm changes")
                        if small(n,int(r["alarm_stable"])):
                            suppressed(r,"definite outside_unclear other gained lost")
                        else:
                            require(sumcols(r,"definite outside_unclear other")==changed,"Types of stable changes")
                            if r["gained"]:
                                jumps=sumcols(r,"gained lost")
                                require(not small(n,jumps) and jumps<=int(r["alarm_stable"]),"Alarm types")
                            else:
                                suppressed(r,"gained lost")
                effects={}
                for mode in ("enum","free","interaction"):
                    z=grab("effect",view=v,mode=mode)
                    effects[mode]=z
                    t=int(z["complete"])
                    require(t+int(z["invalid"])==n,"Complete wording counts")
                    if small(n,t):
                        suppressed(z,"least most original explicit improved lowered same delta minimum maximum lower upper")
                        continue
                    k=2 if mode=="interaction" else 1
                    g=int(z["groups"])
                    directions=mode=="interaction" or not any(small(t,int(z[k])) for k in ("original","explicit"))
                    if directions:
                        require(sumcols(z,"improved lowered same")==t,"Complete-case directions")
                    else:
                        suppressed(z,"improved lowered same")
                    require(0<=g<=min(int(j["groups"]),t) and
                            -k*n<=int(z["least"])<=int(z["most"])<=k*n,"Wording effect limits")
                    if mode=="interaction":
                        require(not z["original"] and not z["explicit"],"Separate interaction")
                        x,y=effects["enum"],effects["free"]
                        require(max(0,int(x["complete"])+int(y["complete"])-n)<=t<=
                                min(int(x["complete"]),int(y["complete"])),"Interaction coverage")
                        if x["least"] and y["least"]:
                            require(int(z["least"])==int(x["least"])-int(y["most"]) and
                                    int(z["most"])==int(x["most"])-int(y["least"]),"Interaction extremes")
                    else:
                        x,y=blocked["original",mode],blocked["explicit",mode]
                        require(max(0,int(x["valid"])+int(y["valid"])-n)<=t<=min(int(x["valid"]),int(y["valid"])),
                                "Paired comparison coverage")
                        if directions:
                            require(int(z["explicit"])-int(z["original"])==int(z["improved"])-int(z["lowered"]),
                                    "Paired wording counts")
                        if x["confirmed"] and y["confirmed"]:
                            require(int(z["least"])==int(y["confirmed"])-int(x["possible"]) and
                                    int(z["most"])==int(y["possible"])-int(x["confirmed"]),"All-case limits")
                    if t:
                        score=float(z["delta"])
                        net=round(score*t)
                        require(abs(net/t-score)<1e-8 and -k<=score<=k and -k<=float(z["equal_group"])<=k and
                                int(z["least"])<=net+k*(n-t) and int(z["most"])>=net-k*(n-t),
                                "Complete-case mean and selection bounds")
                        if directions:
                            lo=int(z["improved"])-k*int(z["lowered"])
                            hi=k*int(z["improved"])-int(z["lowered"])
                            require(lo<=net<=hi,"Net change")
                        if mode!="interaction":
                            require(net==int(z["explicit"])-int(z["original"]),"Paired wording mean")
                        if z["minimum"]:
                            require(-k<=float(z["minimum"])<=score<=float(z["maximum"])<=k,
                                    "Component deletion")
                    interval=(v=="bm1" and mode=="enum" and g>=10)
                    require(bool(z["lower"])==bool(z["upper"])==interval,"Wording interval availability")
                    if interval:
                        require(-1<=float(z["lower"])<=float(z["upper"])<=1,"Wording interval bounds")
            if f!="pilot":
                earlier=[("p03","original","enum",v,0) for v in ("full","bm1")]
                earlier.extend(("p20",w,m,"full",i) for w,m,i in product(words,modes,(0,1)))
                for ref,w,m,v,i in earlier:
                    z=grab("repeat",reference=ref,request=w,mode=m,view=v,copy=i)
                    count=int(z["valid"])
                    require(0<=count<=n,"Matched old prompt count")
                    if small(n,count):
                        suppressed(z,"changed alarm_changed")
                    elif small(count,int(z["changed"])) or rare(answers[w,m,v]) or not z["alarm_changed"]:
                        suppressed(z,"alarm_changed")
                    else:
                        require(0<=int(z["alarm_changed"])<=int(z["changed"])<=count,"Repeat alarm changes")
    for reader,request in product(("q32","ll70"),words):
        d=dict(reader=reader,request=request,view="bm1",mode="enum")
        r=one("wording_pooled",frame="transfer",**d)
        a,b=[one("wording_sensitivity",frame=f,**d) for f in ("mono","excel")]
        require(int(r["n"])==int(r["valid"])==164 and all(int(r[k])==int(a[k])+int(b[k])
                for k in ("n","valid","confirmed")),"Joint two-project diagnostics")
        require(sumcols(r,"definite outside_unclear other")==int(r["confirmed"]) and
                int(r["definite"])<=int(r["alarm_stable"])<=int(r["valid"]),"Joint subtypes")
        require(int(r["alarm_stable"])<=int(r["confirmed"])+int(a["unstable"])+int(b["unstable"]),
                "Stable flag changes require some verdict change")
    require(calls==11104 and presentations==15744,"Wording totals")
    print("45 • Verified reuse, coverage, stable changes, repeated readings and missing-answer limits.")

def independent_census():
    names=["frames","order","requires","overlap"]
    require([len(table("review_census_"+k)) for k in names]==[2,1,1,1],"Independent table lengths")
    order=one("review_census_order")
    needs=one("review_census_requires")
    prior=one("review_census_overlap")
    a=one("complete_audit_order")
    b=one("complete_audit_requires",target="transfer")
    frames=table("review_census_frames")
    for k,n,g,shown in (("mono",83,32,29),("excel",330,68,135)):
        r=one("review_census_frames",frame=k)
        require(int(r["n"])==n==int(one("transfer_flow",project=k,stage="clean")["n"]) and
                int(r["shown"])==shown==int(one("transfer_flow",project=k,stage="first_tool")["n"]),
                "Transfer eligibility in independent packet")
        require(int(r["groups"])==g<=int(r["sessions"])<=n and
                sumcols(r,"shown censored absent")==n and
                all(int(r[s])>=0 for s in ("absent","censored")),"Follow-up states")
        require(int(one("wording_selection",frame=k)["n"])==shown,"Selection frame")
    for k in ("n","groups","shown","censored","absent"):
        require(int(order[k])==sum(int(r[k]) for r in frames),"Independent packet total")
    require(order["packet"]=="independent_tool" and int(order["n"])==413 and
            int(order["user_later"])<=413-int(order["groups"]),"First pass access")
    for kind in ("user","proposal"):
        p,e,t,i,f=[int(order[kind+"_"+k]) for k in ("pairs","earlier","later","inversions","affected")]
        require(0<e<=p and 0<t<=p<=e*t and i==f==0,"Independent chronology")
    require(int(order["proposal_pairs"])<=int(order["user_pairs"]) and
            int(order["proposal_earlier"])<=164 and
            int(order["proposal_later"])<=int(order["user_later"]),"Action chronology")
    require(int(needs["targets"])==int(needs["shown"])==int(b["shown"])==164 and
            int(needs["additional"])==sumcols(needs,"censored absent") and
            sumcols(needs,"shown censored absent")==int(needs["n"])<=413 and
            int(b["closure"])<=int(needs["n"]) and
            int(b["gated"])<=int(needs["blocked"])<=min(164,int(order["user_later"])),
            "Independent prerequisites")
    require(int(prior["n"])==int(prior["matched"])>=int(prior["shown"])==164 and
            sumcols(prior,"n new")==413 and sumcols(prior,"n other")==int(a["n"])==int(prior["earlier"]),
            "Earlier instrument overlap")
    print("71 • Reconciled 413 follow-ups, first-action states, dependencies and earlier instrument overlap.")


def request_visibility():
    """Protocol 47. Recompute paired effects and audit the published projection."""
    from request_release import guard as keep_safe
    stems="frames work effects joint views".split()
    t={k:table("requests_"+k) for k in stems}
    require([len(t[k]) for k in stems]==[5,24,18,64,96],"Correction tables complete")
    keep_safe(t)
    require(sum(count(r,"calls") for r in t["work"])==2928,"Three views per recorded correction")
    for f in ("word","binary"):
        base=one("requests_frames",frame=f)
        require(count(one("one_tasks",task=f),"n")<2 and base["eligible"]==base["n"]=="0"
                and not any(r["frame"]==f for k in stems[1:] for r in t[k]),
                "Amendment 47A before inference")
    passes=[]
    for f in ("direction","other","structure"):
        base=one("requests_frames",frame=f)
        n,g,ok,fail,kept=[int(base[k]) for k in ("n","groups","met","missed","kept")]
        old=one("coupling_frames",frame=f,reader="q1")
        require(n==ok+fail==int(base["eligible"]) and
                [n,g,fail,kept]==[int(old[k]) for k in ("n","groups","missed","bm1_hit")] and
                int(base["floor"])==int(min(ok,fail,g)>=10),"Reference and retention counts")
        if base["withheld"]=="1":
            require(base["met_kept"]==base["miss_kept"]=="","Retention intersections unavailable")
        else:
            a,b=int(base["met_kept"]),int(base["miss_kept"])
            require(a+b==kept and min(a,b,ok-a,fail-b)>=0 and
                    1 not in (a,b,ok-a,fail-b,kept,n-kept),"Reference by retention")
        for reader in ("q32","ll70"):
            totals={}
            for mode in ("free","enum"):
                for word in ("original","explicit"):
                    key=dict(frame=f,reader=reader,mode=mode,request=word)
                    work=one("requests_work",**key)
                    require(n==int(work["n"]) and sumcols(work,"bare json unparsed")==3*n==int(work["calls"])
                            and 0<=int(work["unparsed"])<=int(work["invalid"])<=3*n,"Decoder outcomes")
                    z=one("requests_joint",subset="all",n=n,**key)
                    totals[mode,word]=z
                    if z["missing_D"]:
                        d,u,force,w,s,h,possible,c=[int(z[k]) for k in
                                "missing_D unknown unsupported invalid strict generous possible complete_triplet".split()]
                        require(0<=s<=d<=u<=n-force and s<=h<=u and s<=possible<=s+w<=n
                                and 0<=c<=n-w,"Published primary components")
                        if z["visible"]:
                            require(max(0,int(z["visible"])+d-n)<=s<=h<=int(z["visible"])<=n,
                                    "Visible and strict pairs")
                    if z["full_lexical"]:
                        require(0<=int(z["full_lexical"])<=int(z["full_gentle"])<=n,"Lexical pair counts")
                    sub=[one("requests_joint",subset=k,n=m,**key) for k,m in (("met",ok),("missed",fail)) if m]
                    if all(r["strict"] for r in sub):
                        for h in list(z)[list(z).index("visible"):-1]:
                            if z[h]:
                                require(sum(int(r[h]) for r in sub)==int(z[h]),"Reference totals")
                    bad=0
                    for view,seen in (("latest",n),("earlier",0),("full",n),("bm1",kept)):
                        r=one("requests_views",view=view,n=n,**key)
                        if not r["visible"]:
                            continue
                        require(count(r,"visible")==sumcols(r,"met_visible miss_visible")==seen and
                                count(r,"hidden")==sumcols(r,"unsupported absent_D unsure invalid_hidden")==n-seen,
                                "Visible and hidden denominators")
                        require(sumcols(r,"detected false_alarm missed_as_met met_correct "
                                        "withheld_visible invalid_visible")==seen,"Visible response census")
                        if view!="bm1":
                            bad+=sumcols(r,"invalid_hidden invalid_visible")
                        if view=="latest":
                            require(sumcols(r,"detected met_correct")==int(z["visible"]),"Definite, correct")
                        if view=="earlier":
                            require(int(r["unsupported"])==int(z["unsupported"]) and
                                    int(r["absent_D"])==int(z["missing_D"]) and
                                    sumcols(r,"absent_D unsure")==int(z["unknown"]),"Earlier view")
                    if r["visible"]:
                        require(bad==int(work["invalid"]),"Invalid calls by view")
            for mode in ("enum","free","interaction"):
                w=one("requests_effects",frame=f,reader=reader,mode=mode,n=n,groups=g)
                net=lo=hi=0
                for m in (("enum","free") if mode=="interaction" else (mode,)):
                    a,b=[totals[m,k] for k in ("original","explicit")]
                    if mode=="interaction" and m=="free":
                        a,b=b,a
                    net+=int(b["strict"])-int(a["strict"])
                    lo+=int(b["strict"])-int(a["possible"])
                    hi+=int(b["possible"])-int(a["strict"])
                require(int(w["low_net"])==lo<=net<=hi==int(w["high_net"]) and
                        abs(float(w["delta"])-net/n)<6e-10,"Net gains and invalid allowances")
                if f=="direction" and mode=="enum":
                    require(-1<=float(w["lower"])<=float(w["upper"])<=1,"Descriptive interval")
                    passes.append(lo>0 and int(w["visible_net"])>=0)
                else:
                    require(w["lower"]==w["upper"]=="","Primary intervals only")
    require(len(passes)==2,"Two prespecified primary tests")
    print("Request wording passes out of two readers",sum(passes))

def selection_positions():
    """Cross-check Studies 48 and 48B independently of the inference and DP code."""
    import position_release
    require(__debug__ and position_release.guard({k:table("positions_"+k)
            for k in "work replay limits views pairs".split()}),"Linked position margins")
    def near(a,b):
        return abs(float(a)-float(b))<3e-10
    def vals(r,keys):
        return [float(r[k]) for k in keys.split()]
    def support(z,fields):
        require(all(0<=x<=1.00001 for x in vals(z,fields)),"Probability support")
    stems="work replay limits views pairs quota lists".split()
    lengths=[len(table("positions_"+k)) for k in stems]
    require(lengths==[4,48,48,336,288,72,288],"Single-turn table sizes")
    choices=("bm1","latest","scope","longest")
    contrasts=[(v,"uniform") for v in choices]+[("bm1","nearest"),("bm1","distinct")]
    point=[]
    ranks=[]
    for reader in ("q1","phi","q7","m7"):
        work=one("positions_work",reader=reader,observations=187,complete=187,positions=1247,
                 presentations=17*(187+1247),requests=19601,old_inputs=8789,invalid=0)
        tokens,direct,cap=vals(work,"logical_tokens evaluated_tokens max_length")
        require(0<cap<=3072 and 19601<=direct<=cap*19601 and 4777<=tokens-direct<=cap*4777,
                "Position run budget and tokens")
        support(work,"min_mass")
        for f,n,s,g,m in (("pi",65,17,17,539),("mono",19,9,9,95),("excel",103,34,33,613)):
            common=dict(reader=reader,project=f,n=n)
            key=dict(**common,groups=g,sessions=s,positions=m)
            primary=reader in ("q1","phi") and f!="pi"
            full=one("positions_replay",view="full",**key)
            distinct=int(full["distinct"])
            require(n<=distinct<=m and full["old_distance"]==full["abs_movement"] and
                    float(full["old_distance"])==0,"Replay baseline")
            for view in ("full","bm1","latest","scope"):
                z=one("positions_replay",view=view,**key)
                old=one("fidelity_views",reader=reader,project=f,view=view,display="balanced")
                require(abs(float(old["distance"])-float(z["old_distance"]))<1e-8,"Earlier study replay")
                require(0<=n-int(z["exact"])<=n and
                        (not z["flag_changes"] or 0<=int(z["flag_changes"])<=n-int(z["exact"]))
                        and 0<=float(z["mean_tv"])<=float(z["max_tv"])<=1.00001
                        and float(z["abs_movement"])<=float(z["mean_tv"])+float(full["mean_tv"])+2e-10,
                        "Replay triangle bound")
                if view!="full":
                    current=one("positions_views",interface="balanced",view=view,**key)
                    require(abs(float(current["distance"])-float(z["old_distance"]))<=
                            float(z["abs_movement"])+2e-10,"Change in paired distance")
            for interface in ("balanced","canonical","opposite","separate"):
                tags=dict(**key,interface=interface,distinct=distinct)
                z=one("positions_limits",**tags)
                support(z,"best worst mixture")
                if z["full_alarms"]:
                    support(z,"full_alarms")
                require(int(z["repeated"]) not in (1,n-1) and
                        0<=int(z["repeated"])<=m-distinct and float(z["best"])<=float(z["worst"]),
                        "Bounds and repeats")
                measured={}
                for view in (*choices,"nearest","distinct","uniform"):
                    a=one("positions_views",**tags,view=view)
                    support(a,"distance abs_b rank")
                    if a["agreement"]:
                        support(a,"agreement")
                    if a["alarms"]:
                        support(a,"alarms added lost")
                    d=measured[view]=float(a["distance"])
                    require(float(z["best"])<=d<=float(z["worst"]) and float(a["abs_b"])<=d+1e-6,
                            "Position distance range")
                    if a["alarms"]:
                        require(near(sum(vals(a,"added lost agreement")),1)
                                and near(float(a["alarms"])-float(z["full_alarms"]),float(a["added"])-float(a["lost"])),
                                "Changes of alarm")
                    if view=="uniform":
                        require(float(z["mixture"])<=d and float(a["rank"])==.5,"Mixture and fractional ranks")
                    if interface=="balanced":
                        other=one("positions_views",interface="separate",view=view,**key)
                        require(d<=float(other["distance"])+1e-10,"Convexity over displays")
                for a,b in contrasts:
                    p=one("positions_pairs",**tags,first=a,second=b)
                    delta=measured[a]-measured[b]
                    require(near(p["first_tv"],measured[a]) and near(p["second_tv"],measured[b]) and
                            near(p["change"],delta) and sumcols(p,"closer tied farther")==n,
                            "Uniform baseline difference")
                    require(-1.00001<=float(p["leave_min"])<=delta+3e-10 and
                            delta-3e-10<=float(p["leave_max"])<=1.00001,
                            "Full mean in deletion hull")
                    if interface=="balanced" and g>=10:
                        require(-1.00001<=float(p["lower"])<=float(p["upper"])<=1.00001,"Block interval")
                    else:
                        require(p["lower"]==p["upper"]=="","Interval restriction")
                    if primary and interface=="balanced" and (a,b)==("bm1","uniform"):
                        point.append(float(p["change"])<0)
            for budget in (10,20,50):
                k=(budget*n+99)//100
                require(min(k,n-k)>=2,"Both sides of the cutoff")
                base=one("positions_quota",order="ascending",budget=budget,slots=k,**common)
                for order in ("ascending","descending"):
                    cols=dict(**common,budget=budget,slots=k,order=order)
                    q=one("positions_quota",**cols)
                    lo,u,hi=vals(q,"minimum uniform maximum")
                    require(0<=lo<=u<=hi<=min(k,n-k) and near(u/k,q["fraction"]),
                            "Envelope for expected displacement")
                    require((q["full_cut_tie"],q["cross_ties"])==(base["full_cut_tie"],base["cross_ties"]),
                            "Tie prevalence")
                    if q["full_cut_tie"]==q["cross_ties"]=="0":
                        require(all(q[h]==base[h] for h in ("uniform","minimum","maximum","between")),
                                "No rank change without ties")
                    if budget==20:
                        # Sum p(1-p) is bounded by the constant-inclusion value
                        # and by the two paths via the fixed reference list.
                        require(0<=float(q["between"])<=min(k*(1-k/n),2*u)+2e-10,
                                "Two independent position lists")
                    else:
                        require(not q["between"],"Twenty percent between-list calculation only")
                    for view in choices:
                        z=one("positions_lists",view=view,**cols)
                        loss=int(z["replaced"])
                        require(lo<=loss<=hi and loss+int(z["overlap"])==k and
                                near(z["change"],loss-u) and near(z["fraction"],loss/k) and
                                near(z["delta_share"],(loss-u)/k),"Single-policy displacement")
                        if not near(loss,u):
                            require(z["direction"]==("lower" if loss<u else "higher"),"Direction from counts")
                        if order=="descending":
                            first=one("positions_lists",view=view,budget=budget,order="ascending",**common)
                            require(z["cut_tie"]==first["cut_tie"],"Selected list ties")
                            if q["full_cut_tie"]==z["cut_tie"]=="0":
                                require(first["replaced"]==z["replaced"],"No fixed-list boundary tie")
                        if primary and budget==20 and order=="ascending" and view=="bm1":
                            ranks.append(z["direction"]=="lower")
    require(len(point)==len(ranks)==4,"Four primary transfer contrasts each")
    print("Selection below the position average, distributions and displacements",sum(point),sum(ranks))


def routed_positions():
    """Validate the published selection gate and cross-check earlier position results."""
    import position_release
    require(__debug__ and position_release.guard({k:table("nomination_"+k)
            for k in "routes remap effects bounds".split()}),"Linked nomination margins")
    from statistics import fmean
    def close(x,y):
        return abs(float(x)-float(y))<3e-10
    readers=("q1","phi","q7","m7")
    names=("ll70_stable","q32_stable","six")+tuple(
        m+"_"+z for m in ("ll70","q32") for z in ("original","rotated","repeat"))
    require([len(table("nomination_"+k)) for k in ("routes","remap","effects","bounds")]==[27,12,108,6],
            "Nomination coverage")
    passed=[]
    for f,n,g in (("pi",65,17),("mono",19,9),("excel",103,33)):
        meta=dict(project=f,n=n,groups=g)
        def changed(row):
            moved,switched,groups=(int(row[k]) for k in ("different","switched","changed_groups"))
            require(0<=groups<=min(g,switched) and 0<=switched<=moved<=n and
                bool(switched)==bool(groups),"Remapped text support")
            return moved,switched,groups
        routes={}
        for name in names:
            r=routes[name]=one("nomination_routes",policy=name,**meta)
            diff,edits,groups=changed(r)
            cost=6 if name=="six" else 3 if name.endswith("_stable") else 1
            require(int(r["readings"])==n*cost and sumcols(r,"named fallback")==n and
                diff<=int(r["named"])<=n and 0<=int(r["latest_match"])<=n,"Fallback counts")
            allowed=int(r["admitted"])
            require(allowed in (0,1) and (not allowed or not edits or (edits>=5 and groups>=3)),
                    "Release support against the lexical fallback")
            for m in readers:
                p=one("nomination_effects",reader=m,policy=name,admitted=allowed,**meta)
                primary=name==names[0]
                if primary and f!="pi" and m in readers[:2]:
                    passed.append(bool(allowed) and p["direction"]=="closer")
                if not allowed:
                    require(all(p[k]=="" for k in list(p)[list(p).index("admitted")+1:]),
                            "No outcomes on a protected route")
                    continue
                v=lambda k: float(p[k])
                def previous(view,interface="balanced"):
                    return one("positions_views",view=view,interface=interface,reader=m,**meta)
                base=previous("bm1")
                require(close(p["bm1"],base["distance"]) and
                        close(p["separate_bm1"],previous("bm1","separate")["distance"]) and
                        close(p["latest"],previous("latest")["distance"]),"Position anchors")
                require(close(v("distance")-v("bm1"),p["change"]) and
                        close(v("distance")-v("latest"),p["change_latest"]) and
                        abs(v("change"))<=edits/n+2e-6 and
                        (not p["mismatches"] or not base["agreement"] or
                         abs(int(p["mismatches"])-round((1-float(base["agreement"]))*n))<=edits),
                        "Changes bounded by switched inputs")
                require(0<=v("distance")<=v("separate")+2e-10<=1.00001
                        and 0<v("tokens")<=3072 and 0<=v("absolute_conflict")<=v("distance")+2e-6
                        and (not p["mismatches"] or 0<=int(p["mismatches"])<=n),"Downstream summaries")
                require(v("leave_min")-2e-10<=v("change")<=v("leave_max")+2e-10 and
                        bool(p["lower"])==bool(p["upper"])==(primary and g>=10),"Group summaries")
                if p["lower"]:
                    require(-1.00001<=v("lower")<=v("upper")<=1.00001,"Ordered bounds")
                if v("change")!=0:
                    require(p["direction"]==("closer" if v("change")<0 else "farther"),
                            "Paired direction")
        for m in ("ll70","q32"):
            for variant in ("rotated","repeat"):
                z=one("nomination_remap",nominator=m,compare=variant,**meta)
                changed(z)
                for kind in ("different","switched"):
                    a=int(routes[m+"_original"][kind])
                    b=int(routes[m+"_"+variant][kind])
                    require(abs(a-b)<=int(z[kind])<=a+b,"Changes obey triangle bounds")
        for size in (2,4):
            ok=int(routes[names[0]]["admitted"])
            h=one("nomination_bounds",readers=size,admitted=ok,**meta)
            require(bool(h["primary"])==bool(ok),"Shared route suppression")
            def average(stem,col,**kw):
                return fmean(float(one(stem,reader=m,**kw,**meta)[col]) for m in readers[:size])
            require(close(h["individual"],average("positions_limits","best",interface="balanced"))
                    and 0<=float(h["individual"])<=float(h["common"])<=float(h["worst"])<=1.00001,
                    "Shared-choice lower bound")
            require(float(h["worst"])<=average("positions_limits","worst",interface="balanced")+2e-10,
                    "Shared choice upper bound")
            for col,view in (("lexical","bm1"),("latest","latest"),("uniform","uniform"),("primary",None)):
                if view:
                    value=average("positions_views","distance",interface="balanced",view=view)
                elif ok:
                    value=average("nomination_effects","distance",policy=names[0])
                else:
                    continue
                require(close(h[col],value) and float(h["common"])-2e-10<=value<=float(h["worst"])+2e-10,
                        "Joint selector distance from constituent readers")
    require(len(passed)==4,"Four possible primary transfer panels")
    print("Admissible primary nominations with lower distances out of four",sum(passed))


def list_reader_check():
    """Check the reader arithmetic using the previously published list counts."""
    import list_release
    require(__debug__,"Run the disclosure checks without -O")
    parts="work frames answers pairs missing quota".split()
    t={k:table("list_reader_"+k) for k in parts}
    require(list_release.guard(t),"Linked list outcomes")
    def find(key,**fields):
        return one("list_reader_"+key,**fields)
    logical=0
    complete=True
    for frame in ("changed","same","bullets"):
        r=find("frames",frame=frame)
        base=one("list_change_sample",frame=frame)
        require(r["submitted"]==base["n"],"Submitted count equals the original list frame")
        logical+=int(r["submitted"])*2*4*4
        if r["withheld"]=="0":
            require(int(r["n"])<=int(base["n"]) and r["always_a"]==r["met"] and
                    r["literal_latest"]==r["n"],"Literal list count checks")
            if r["n"]==base["n"]:
                require(all(r[k]==base[k] for k in ("groups","met","missed")),"Original labels preserved")
    for m in ("q1","phi","q7","m7"):
        w=find("work",reader=m)
        require(int(w["logical"])==logical and 0<=int(w["ties"])<=int(w["scored"]) and
                int(w["input_tokens"])<=3072*int(w["scored"]) and 0<=float(w["mass"])<=1,
                "List workload and response accounting")
        complete=complete and w["overflow"]=="0"
    b=find("frames",frame="changed")
    if b["withheld"]=="1":
        print("Changed count estimates withheld")
        return
    n=int(b["n"])
    require(not complete or n==int(b["submitted"]),"All scored proposals included")
    direction=[]
    for m in ("q1","phi","q7","m7"):
        for method in ("direct","read"):
            cfg=dict(reader=m,frame="changed",method=method)
            a={v:find("answers",view=v,**cfg) for v in ("full","bm1","latest","previous")}
            for v,r in a.items():
                if int(r["withheld"]):
                    continue
                raw,held=int(r["raw"]),int(r["kept"])
                if n==int(b["submitted"]):
                    require(held==int(one("list_change_selectors",frame="changed",view=v)["kept"]),
                            "Observed latest request retention")
                if r["grounded"]:
                    require(max(0,raw+held-n)<=int(r["grounded"])<=min(raw,held),"Joint list successes")
                if r["definite"]:
                    false_neg=int(b["missed"])-sumcols(r,"flags_missed withheld_missed")
                    require(0<=false_neg<=int(r["A"]) and
                            raw==int(r["A"])-false_neg+int(r["flags_missed"]),
                            "Correct definite answers by observed outcome")
                    if r["definite_omitted"]:
                        require(max(0,int(r["definite"])-held)<=int(r["definite_omitted"])<=
                                min(n-held,int(r["definite"])),"Unsupported count answers")
                require(bool(r["wrong_number"])==(method=="read"),"Only extraction names a number")
                if r["right_despite_wrong"]:
                    require(int(r["right_despite_wrong"])<=min(raw,int(r["wrong_number"])),
                            "Correct by the binary test despite the wrong number")
            pair=find("pairs",**cfg)
            if int(pair["withheld"]):
                continue
            full,bm=a["full"],a["bm1"]
            diff=int(full["raw"])-int(bm["raw"])
            require(int(pair["positive"])==int(diff>0) and abs(diff)<=int(pair["changed"])<=n,
                    "Paired raw list direction")
            if pair["gained"]:
                require(diff==int(pair["lost"])-int(pair["gained"]) and
                        sumcols(pair,"gained lost")<=int(pair["changed"]),"Gains and losses fit all verdict changes")
            if pair["grounded_loss"]:
                g=int(full["raw"])-int(bm["grounded"])
                require(g-diff==int(pair["correct_omitted"]) and
                        abs(g/n-float(pair["grounded_loss"]))<1e-9,"Grounded decomposition")
            if pair["changed_kept"]:
                require(0<=int(pair["changed_kept"])<=min(int(pair["changed"]),int(bm["kept"])),
                        "Changes despite evidence retention")
            if pair["lower"]:
                require(method=="direct" and int(b["groups"])>=10 and
                        -1<=float(pair["lower"])<=float(pair["upper"])<=1,"Paired list interval")
            if method=="direct":
                direction.append(diff>0)
            prior=find("missing",**cfg)
            if prior["withheld"]=="0":
                require(int(prior["visible"])<=int(a["latest"]["raw"]) and
                        int(prior["generous"])-int(prior["strict"])<=
                        int(prior["earlier_withheld"])-int(prior["earlier_d"]),"Earlier-only joint diagnostic")
    print("Direct readers with a raw loss and with any estimate out of four",sum(direction),len(direction))


def blind_error_limits():
    rows=table("review_pair_limits")
    require(len(rows)==2,"71A visibility")
    for project,n,s,g,expected,lo,hi in (("mono",29,16,16,116,5,9),("excel",135,44,42,528,55,59)):
        z=one("review_pair_limits",project=project)
        require([int(z[k]) for k in ("n","sessions","groups","inputs","presentations")]==
                [n,s,g,expected,4*n],"71A proposal support")
        a=one("review_census_frames",frame=project)
        b=one("transfer_primary",project=project,reader="q1")
        require(int(a["shown"])==int(b["n"])==n and int(b["components"])==g,"71A transfer link")
        require(expected<=4*n and 0<int(z["tokens"])<=expected*3072 and
                0<=float(z["mean_choice_mass"])<=1.0001,"71A accounting")
        require(z["release"]=="band" and all(z[k]=="" for k in "both full_only bm1_only neither".split()),
                "71A protected joint counts")
        require((int(z["changes_low"]),int(z["changes_high"]))==(lo,hi) and lo%5==0 and
                4<=hi-lo<=8 and hi<=n,"71A public block")
        require([int(z[k]) for k in ("miss_low","miss_high","false_low","false_high")]==[-hi,hi,-hi,hi],
                "71A outward limits")
    require(sum(int(r["inputs"]) for r in rows)==644 and sum(int(r["presentations"]) for r in rows)==656,
            "71A distinct and repeated requests")
    print("71A • Verified paired opportunities, coarse release and outer limits. No labels assumed.")


def sequence_queries():
    """Window counts are descriptive. No individual choices can be read from these rows."""
    coverage, primary = "sequence_coverage", "sequence_retention"
    require(len(table(coverage)) == len(table(primary)) == 4, "Two projects, two frames")
    require(len(table("sequence_nominations")) == 1, "One protected cross-check")
    prior = one("sequence_nominations")
    total = multiple = n = nominated = additional = 0
    for project, retained, calls, many in (("mono",21,100,21), ("excel",78,578,96)):
        frame = one("review_census_frames",frame=project)
        earlier = one("branch_paths",source=project)
        fixed = one("wording_selection",frame=project)
        r = one("transfer_scope_primary",source=project,tier="clean",kind="tool",view="full")
        nominated += int(r["n"])
        additional += int(earlier["extra_nominations"])
        require(int(r["unresolved"]) == int(r["n"]), "Nomination status")
        require(int(fixed["bm_latest"]) == retained and int(frame["shown"]) == int(fixed["n"]),
                "Known latest-turn count among first actions")
        full = one(coverage,project=project,frame="all")
        short = one(coverage,project=project,frame="before_bundle")
        require(full["windows"] == frame["shown"] == earlier["first_retained"]
                and short["windows"] == earlier["strict"], "First actions and strict prefix")
        require(int(full["multiple"]) == many and int(full["opportunities"]) == calls,
                "Path sizes")
        total += calls
        multiple += many
        n += int(full["windows"])
        for t in ("windows", "sessions", "groups", "opportunities", "multiple"):
            require(int(short[t]) <= int(full[t]), "Shorter prefix")
        for a in (full, short):
            b = one(primary, project=project, frame=a["frame"])
            w, m, p = (int(a[t]) for t in ("windows","multiple","opportunities"))
            lo, hi = int(b["lower"]), int(b["upper"])
            require(w >= int(a["sessions"]) >= int(a["groups"]) >= 10 and 0 <= m <= w,
                    "Observation and grouping units")
            require(w+m <= p <= w+7*m and b["windows"] == a["windows"] and b["groups"] == a["groups"],
                    "Path counts and eight-proposal cap")
            require(0 <= lo <= hi <= w, "Window limits")
            if a is full:
                require(lo <= retained <= hi, "Observed first-action retention within limits")
            if b["release"] == "exact":
                require(project == "excel" and a is full and hi-lo == int(b["variable"]) <= m,
                        "Variation belongs only to multi-proposal windows")
                cells = lo, retained-lo, hi-retained, w-hi
                require(cells == (46,32,18,39) and sum(cells) == w, "Full Excel release")
                require(abs(float(b["fraction"])-(hi-lo)/w) < 1e-8 and
                        0 <= float(b["low95"]) <= (hi-lo)/w <= float(b["high95"]) <= 1
                        and 0 <= float(b["equal_groups"]) <= 1,
                        "Observed variability and resampling bounds")
                require(int(b["guaranteed_majority"]) == int(2*lo > w), "Strict majority")
            else:
                require(b["release"] == "outward" and
                        all(not b[t] for t in ("variable","fraction","equal_groups","low95","high95","guaranteed_majority")),
                        "Restrict secondary release")
    require((total,multiple,n) == (678,117,164) and prior["status"] == "complete" and
            nominated == int(prior["matched"]) == int(prior["n"]) == 10 and
            additional == int(prior["earlier_additional"]) == 2, "Distinct studies and overlap")
    print("74 • Matched 164 windows, 678 proposals and the ten earlier nominations.")


def frame_extension():
    """Recompute using paired integer counts and adverse contributions."""
    import visibility_data
    visibility_data.build(check=True)
    rates = [("mono", "q1", 29, 12, 46, 75), ("mono", "phi", 24, 7, 41, 84),
             ("excel", "q1", 134, -8, 276, 0), ("excel", "phi", 101, -41, 243, 0)]
    for key, reader, observed, lower, upper, size in rates:
        frame = one("review_census_frames", frame=key)
        total = int(frame["n"])-int(frame["absent"])
        covered = int(frame["shown"])
        left = total-covered
        limits = one("frame_alarm_limits",project=key,reader=reader,cutoff_pct="50")
        require(tuple(int(limits[c]) for c in ("net_shown","lower_net","upper_net")) ==
                (observed,lower,upper), "Visible and full denominators")
        certified = set()
        for r in table("threshold_grid"):
            if (r["project"], r["reader"]) != (key, reader):
                continue
            value = int(r["high"])-int(r["low"])
            cutoff = int(r["cutoff_pct"])
            if cutoff in (25,50,75):
                x = one("frame_alarm_limits",project=key,reader=reader,cutoff_pct=str(cutoff))
                # Independently combine the two marginal counts, putting all
                # the unknown positive mass on each side in turn.
                lo = int(r["high"])-(int(r["low"])+left)
                hi = (int(r["high"])+left)-int(r["low"])
                require(int(x["lower_net"])==lo and int(x["upper_net"])==hi and
                        int(x["positive_guaranteed"])==int(lo>0), "Alarm limits")
                for field, count in (("lower_pp",lo),("upper_pp",hi),("documented_pct",value)):
                    require(abs(float(x[field])*total-100*count)<=0.00501*total, "Alarm rounding")
            if value>left and cutoff not in (0,100):
                certified.add(cutoff)
        item = one("frame_grid_limits",project=key,reader=reader)
        expected = set() if not size else set(range(int(item["first_pct"]),int(item["last_pct"])+1))
        require(expected == certified and len(expected)==int(item["positive_grid"])==size,
                "Certified cutoff sets")
        for view in ("bm1","bm3"):
            x = one("frame_latest_limits",project=key,view=view)
            old = one("transfer_recency",project=key,kind="tool",view=view)
            retained = int(old["retained"])
            missed = int(old["n"])-retained
            require(int(x["observed"])==total and int(x["lower"])==retained and
                    int(x["upper"])==total-missed and
                    int(x["majority_guaranteed"])==(key=="mono" and view=="bm3"),
                    "Newest-turn limits")
    print("02, 02B and 71 • Reconstructed limits on 323 observed first requests.")


def aggregate_margins():
    """Independent checks on the counts-only display and retrieval intervals."""
    from itertools import combinations
    summary=table("menu_bounds")
    require(len(summary)==12, "Twelve comparisons")
    wins=[0,0]
    for f,n in (("pilot",82),("mono",29),("excel",135)):
        for m in ("q1","phi"):
            where=dict(project=f,reader=m)
            def counts(view):
                return {(r["assignment"],r["meanings"]):int(r["alarms"])
                        for r in table("menu_conditions",view=view,cyclic="0",**where)}
            a,b=counts("full"),counts("bm1")
            size=len(a)
            require(size==480 and a.keys()==b.keys(),"Per-display totals")
            min_ret=sum(a[k]+b[k]-2*min(a[k],b[k]) for k in a)
            max_ret=sum(a[k]+b[k]-2*max(a[k]+b[k]-n,0) for k in a)
            old=one("variation_fractions",family="new",view="full",**where)
            observed=int(old["evidence_changes"])
            total=sum(a.values())
            # Count separated ordered pairs at each integer cut in alarm totals.
            boundaries=[sum(x>=k for x in a.values()) for k in range(1,n+1)]
            low=2*sum(t*(size-t) for t in boundaries)
            # Sum squared counts cannot be below the evenly rounded solution.
            rem=total%n
            square=(total*total+rem*(n-rem))//n
            high=2*(size*total-square)
            left=right=edges=0
            for u,v in combinations(sorted(a),2):
                if u[0]!=v[0]:
                    continue
                at=[j for j in range(4) if u[1][j]!=v[1][j]]
                if len(at)!=2 or at[1]-at[0]!=1:
                    continue
                z=a[u]+a[v]
                left+=2*(z-2*min(a[u],a[v]))
                right+=2*(z-2*max(z-n,0))
                edges+=2
            require(edges==1440,"Number of adjacent pairs")
            adjacent=one("adjacent_effects",family="new",part="any",**where)
            require(int(adjacent["evidence_changes"])==3*observed,"Retrieval scaling")
            for edit,s,x,y,p in (("any",479,low,high,int(old["display_changes"])),
                                 ("neighbor",3,left,right,int(adjacent["swap_changes"]))):
                z=one("menu_bounds",edit=edit,**where)
                expected=(n,size,s,n*size,min_ret,max_ret,observed,n*size*s,x,y,
                          x-s*max_ret,y-s*min_ret,x-s*observed,y-s*observed,p,p-s*observed)
                fields=("n starts per_start retrieval_pairs retrieval_low retrieval_high retrieval_paired "
                        "display_pairs display_low display_high gap_low gap_high paired_low paired_high "
                        "display_paired gap_paired")
                require(tuple(int(z[k]) for k in fields.split())==expected, "Reduced information limits")
                require(min_ret<=observed<=max_ret and x<=p<=y, "Earlier paired results")
                for i,(name,lo,hi) in enumerate((("counts_only",x-s*max_ret,y-s*min_ret),
                                                ("with_retrieval",x-s*observed,y-s*observed))):
                    require(z[name]==("display" if lo>0 else "retrieval" if hi<0 else "open"),name)
                    wins[i]+=int(f!="pilot" and lo>0)
    require(wins==[2,7],"Strict margins on transfer projects")
    print("Display limits from public counts and paired retrieval totals checked.")


def position_labels():
    """Reconstruct all 12 ordered designs and the four decision rules."""
    import index_release
    require(__debug__,"Run the disclosure checks without -O")
    t={k:table("index_"+k) for k in ("panels","effects","switches","work")}
    require(index_release.guard(t),"Joint answer release checks")
    def match(stem,**where):
        return one("index_"+stem,**where)
    decision={k:[] for k in ("preserve","gain","added","citation")}
    valid=0
    prompt=0
    for project,ns in (("pi",(65,17)),("mono",(19,10)),("excel",(103,32))):
        for m in ("q32","ll70"):
            for f,n in zip(("long","two"),ns):
                base=dict(project=project,reader=m,frame=f)
                run=match("work",**base)
                require(int(run["n"])==n*20 and 0<int(run["prompt"])<=int(run["max_input"])*20*n
                        and 0<int(run["max_input"])<=4096 and 0<=int(run["output"])<=12*20*n,
                        "Citation workload and token limits")
                require(0<=int(run["missing_cost"])<=20*n and int(run["service_ns"])>0 and
                        abs(float(run["requests_per_second"])*int(run["service_ns"])/(1e9*20*n)-1)<1e-4,
                        "Recorded completion time")
                valid+=n*20-int(run["invalid"])
                prompt+=int(run["prompt"])
                if f=="long":
                    z=one("positions_limits",project=project,n=n,reader="q1",interface="balanced")
                    require(z["groups"]==run["groups"],"Earlier 187-proposal frame")
                for question in ("governing","latest","previous"):
                    control=question!="governing"
                    x=dict(**base,n=n,groups=run["groups"],question=question)
                    design=("original","labels","wording","both") if control else ("original","labels")
                    cells={k:match("panels",layout=k,**x) for k in design}
                    contrasts=[("labels","original")]
                    if control:
                        contrasts += [("both","original"),("wording","original"),("both","wording"),
                                      ("both","labels"),("interaction","none")]
                    for a,b in contrasts:
                        r=match("effects",first=a,second=b,**x)
                        if not control:
                            goal,test="citation","positive"
                        elif (a,b)==("both","original"):
                            goal=test="gain" if question=="previous" else "preserve"
                        elif (a,b,question)==("both","wording","previous"):
                            goal,test="added","positive"
                        else:
                            goal,test=None,"descriptive"
                        require(r["rule"]==test,"Position decision separately named")
                        success={k:int(v["success"]) for k,v in cells.items()}
                        if a=="interaction":
                            diff=success["both"]-success["wording"]-success["labels"]+success["original"]
                        else:
                            diff=success[a]-success[b]
                        require(diff==int(r["net"]),"No substitution of partial pairs")
                        if test=="descriptive":
                            continue
                        threshold={"gain":(n+9)//10,"preserve":-(n//20),"positive":1}[test]
                        require((diff>=threshold)==(r["passed"]=="1"),"Exact integer position margin")
                        if f=="long":
                            decision[goal].append(diff>=threshold)
                    for code in ("original","both"):
                        kinds=(["repeat"] if f=="long" else [])+([] if control else ["labels"])
                        for k in kinds:
                            r=match("switches",assignment=code,comparison=k,**x)
                            if not int(r["masked"]):
                                require(0<=int(r["changes"])<=n-int(r["incomplete"]),"Changes on complete calls")
    require(all(len(v)==6 for v in decision.values()),"Six contrasts for each test")
    print("Joint citation standards met out of six", {k:sum(v) for k,v in decision.items()})
    print("Valid position codes and input tokens",valid,prompt)


def screen_forms():
    """Independently recover agreement from published margins and crossed assignments."""
    import screen_release
    require(__debug__,"Run the disclosure checks without -O")
    names="work checks votes counts contrasts nominations bounds".split()
    t={k:table("joint_screen_"+k) for k in names}
    require(screen_release.guard(t),"Vote release checks")
    def match(name,**tags):
        return one("joint_screen_"+name,**tags)
    def close(x,y):
        return abs(float(x)-y)<5e-10
    def num(r,k):
        return int(r[k])
    def split_check(p,d,s,pop):
        r=match("contrasts",project=p,design=d,forms=s,population=pop)
        n=int(r["n"])
        common=dict(project=p,design=d,population=pop)
        if int(r["withheld"]):
            require(pop=="valid" and not table("joint_screen_counts",**common),"No subordinate suppressed totals")
            return 0
        require(n>=10 and 2<=int(r["groups"])<=int(r["sessions"])<=n,"Follow-up panel size")
        modes={"shared":s,"independent":s*s}
        if s==144:
            modes.update(rows=s*12,codes=s*12,different=s*(s-1))
        margins={}
        values={}
        for mode,w in modes.items():
            z=match("counts",policy=mode,forms=s,pairs=w,n=n,**common)
            values[mode]=z
            require(sumcols(z,"neither both only_q only_m")==int(z["total"])==w*n,"Binary partition")
            require(sumcols(z,"both neither")==int(z["agree"]),"Binary agreement")
            require(0<=int(z["same_positive"])<=min(int(z["both"]),int(z["same_meaning"]))
                    and max(int(z["same_letter"]),int(z["same_meaning"]))<=int(z["valid_pair"])<=n*w,
                    "Shared substantive answers")
            union=n*w-int(z["neither"])
            require((close(z["overlap"],int(z["both"])/union) if union else not z["overlap"]),
                    "Positive overlap")
            for m,k in (("q7","only_q"),("m7","only_m")):
                x=sumcols(z,"both "+k)
                if mode=="shared":
                    margins[m]=x
                require(x*s==margins[m]*w,"Marginal votes fixed by pairing")
        left,right=values["shared"],values["independent"]
        num1=int(left["agree"])*s-int(right["agree"])
        num2=2*(int(left["both"])*s-int(right["both"]))
        require(num1==num2==int(r["numerator"]) and int(r["denominator"])==s*s*n,
                "Binary agreement and joint-positive contrast agree")
        def change(kind="agree",name="shared"):
            a,b=values[name],right
            return 100*(int(a[kind])/int(a["total"])-int(b[kind])/int(b["total"]))
        for fld,k in (("gap_pp","agree"),("letter_pp","same_letter"),("meaning_pp","same_meaning"),
                      ("subtype_pp","same_positive")):
            require(close(r[fld],change(k)),"Matched screen contrast")
        if s==144:
            require(close(r["row_pp"],change(name="rows")) and close(r["code_pp"],change(name="codes")) and
                    close(r["interaction_pp"],change()-change(name="rows")-change(name="codes")) and
                    close(r["distinct_pp"],change()*s/(s-1)),"Sharing one form attribute")
            for k in ("both","only_q","only_m","agree","neither","same_letter","same_meaning","same_positive"):
                require(int(right[k])==int(left[k])+int(values["different"][k]),"Exact off-diagonal pairs")
        if pop=="all" and d in ("grid","alpha"):
            for m,total in {**margins,"both":int(left["both"])}.items():
                z=match("votes",project=p,design=d,reader=m,n=n,forms=s)
                require(int(z["positives"])==total,"Votes and joint counts by form")
            require(bool(r["lower"])==bool(r["upper"])==(int(r["groups"])>=10),"Group interval threshold")
            require(float(r["leave_low"])-1e-8<=change()<=float(r["leave_high"])+1e-8,"Group deletion limits")
        return n

    def membership(p,h,d,s,n):
        cfg=dict(project=p,panel=h,design=d,forms=s,n=n)
        r=match("bounds",**cfg)
        shared,independent=[match("nominations",policy=y,pairs=k,**cfg)
                            for y,k in (("shared",s),("independent",s*s))]
        for row in (shared,independent):
            require(close(row["mean"],int(row["accepted"])/int(row["pairs"])),"Mean nominations")
        v=int(shared["accepted"])*s-int(independent["accepted"])
        require(v==int(r["shared_minus_independent"]) and int(r["denominator"])==s*s and
                close(r["net"],v/(s*s)),"Actual nomination change")
        if not int(r["withheld"]):
            known,miss=int(r["known"]),int(r["radius"])
            require(close(r["lower"],(known-miss)/(s*s)) and close(r["upper"],(known+miss)/(s*s)),
                    "Bounds over unknown third votes")
            require(miss*4<=int(r["missing"])*s*s and abs(known)*4<=int(r["fixed"])*s*s,
                    "Bounded within-follow-up covariance")
            if h=="linked":
                require(int(r["missing"])==0 and known==v,"All nominated follow-ups previously scored")
        if h=="linked" and not int(shared["withheld"]):
            require(int(shared["old"])==n and int(independent["old"])==n,"Original tool nominations")
    require([len(t[k]) for k in names if k!="counts"]==[14,21,18,24,28,14],"Screen comparison dimensions")
    for run,total in (("earlier",276),("completion",333)):
        m=match("work",project="all",reader="ll8",run=run,requests=total)
        require(sumcols(m,"valid skipped")==total,"Third vote coverage")
    pass_point=[]
    pass_interval=[]
    complete=True
    for p,n,active,original in (("pi",196,82,8),("mono",83,29,4),("excel",330,135,15)):
        majority=match("checks",project=p,n=n,reader="majority",run="historical")
        require(int(majority["old"])==original,"Original nominations")
        if not int(majority["withheld"]):
            require(int(majority["new"])==original+int(majority["gains"])-int(majority["losses"]) and
                    int(majority["changed"])==sumcols(majority,"gains losses"),"Canonical majority repeat")
        for reader in ("q7","m7"):
            for run,w in (("controls",3),("grid",144)):
                r=match("work",project=p,n=n,reader=reader,run=run)
                require(sumcols(r,"skipped valid ties")==int(r["requests"])==w*n and
                        0<=int(r["uncertain"])<=int(r["valid"]),"All fresh form readings")
                if run=="grid":
                    complete=complete and int(r["skipped"])==0
                    z=match("votes",project=p,reader=reader,design=run)
                    require(z["uncertain"]==r["uncertain"] and int(z["unusable"])==sumcols(r,"skipped ties"),
                            "Grid abstentions")
            for run in ("historical","exact","batch"):
                r=match("checks",run=run,reader=reader,n=n,project=p)
                if r["presence"]:
                    require(0<=int(r["presence"])<=int(r["changed"])<=n,"Positive vote change")
        for d in ("first_first","first_second","second_first","second_second"):
            require(split_check(p,d,36,"all")==n,"Crossed form block")
        for d,s in (("grid",144),("alpha",12)):
            require(split_check(p,d,s,"all")==n,"Unconditional comparisons")
            require(split_check(p,d,s,"valid")<=n,"Valid-only comparisons")
            membership(p,"all",d,s,n)
            membership(p,"tools",d,s,active)
            if p!="pi":
                r=match("contrasts",design=d,population="all",project=p)
                pass_point.append(50*int(r["numerator"])>=int(r["denominator"]) if d=="grid"
                                  else int(r["numerator"])>0)
                pass_interval.append(bool(r["lower"]) and float(r["lower"])>0)
        full=match("counts",project=p,population="all",design="grid",policy="shared")
        sub=[z for z in t["counts"] if z["population"]=="all" and z["project"]==p and
             z["policy"]=="shared" and z["forms"]=="36"]
        require(len(sub)==4 and all(int(full[k])==sum(int(z[k]) for z in sub)
                for k in ("both","only_q","only_m","neither","same_letter","same_meaning","same_positive")),
                "Four display blocks recover shared full counts")
    for d,s in (("grid",144),("alpha",12)):
        membership("all","linked",d,s,14)
    print("Screen coverage complete, margins met and positive lower limits out of four",
          complete,sum(pass_point),sum(pass_interval))


def state_readouts():
    """73. Verify the paired decomposition, output cross-check and registered decision."""
    import math
    comparison="state_differences"
    bands=("0_10","10_25","25_50","50_75","75_90","90_100")
    names=("quarter","half","three_quarters","final","conflict","literal_b")
    depth={"q1":("7","14","21","28"),"phi":("8","16","24","32")}
    projects={"mono":(29,16,16),"excel":(135,44,42)}
    require(len(table(comparison))==48 and len(table("state_criteria"))==12
            and len(table("state_work"))==6,"State grid")
    total=vectors=replay=matched=0
    for reader in depth:
        for project in ("pilot","mono","excel"):
            row=one("state_work",project=project,reader=reader)
            n,forms=int(row["n"]),int(row["forms"])
            require((n,forms)==((82,2) if project=="pilot" else (projects[project][0],16)),
                    "Paired display counts")
            h=n*forms
            require(h==int(row["inputs"]) and 4*h==int(row["vectors"]) and
                    int(row["tokens"])%forms==0 and
                    h<=int(row["tokens"])<=h*int(row["max_tokens"])<=h*3072,
                    "Four depths and fixed token lengths")
            require(0<=float(row["mean_choice_mass"])<=1.00001 and
                    0<=float(row["max_logit_error"])<=0.002,"Recovered output check")
            total+=h
            vectors+=4*h
            seen=int(row["replay_prompts"])
            checked=int(row["replay_fields"])
            require((seen,checked)==((0,0) if project=="pilot" else (2*n,29)),
                    "Replay control size")
            replay+=seen
            matched+=checked
            if project!="pilot":
                a=one("transfer_primary",project=project,reader=reader)
                require(a["max_tokens"]==row["max_tokens"] and a["components"]==row["groups"]
                        and a["sessions"]==row["sessions"],"Match transfer histories")
    require((total,vectors,replay,matched)==(5576,22304,656,116),"Full replay and vector counts")
    for lettering in ("original","balanced"):
        for j,name in enumerate(names):
            kwargs=dict(lettering=lettering,measure=name)
            criterion=one("state_criteria",**kwargs)
            primary=(lettering,name)==("original","half")
            require(criterion["role"]==("primary" if primary else "secondary") and
                    criterion["panels"]=="4","Registered primary measurement")
            controls=[]
            crossed=[]
            for project,sizes in projects.items():
                for reader in depth:
                    loc=dict(project=project,reader=reader)
                    row=one(comparison,**kwargs,**loc)
                    require(tuple(int(row[k]) for k in ("n","sessions","groups"))==sizes and
                            (row["unit"],row["block"])==(("reference",depth[reader][j]) if j<4 else ("pp","head")),
                            "Monitor and layer")
                    controls.append(row["aligned_band"])
                    crossed.append(row["crossed_band"])
                    for which in ("aligned","crossed"):
                        require(row[which+"_band"] in bands,"Registered sign bands only")
                        k=[which,which+"_equal",which+"_low",which+"_high"]
                        nums=[float(row[t]) for t in k]
                        require(all(math.isfinite(x) for x in nums) and nums[2]<=nums[3]
                                and (j<4 or all(abs(x)<=100.00001 for x in nums)),
                                "Mean, equal-component estimate and paired intervals")
                    a,b=float(row["aligned"]),float(row["crossed"])
                    require(abs((a+b)/2-float(row["descriptions"]))<1.1e-8 and
                            abs((a-b)/2-float(row["letters"]))<1.1e-8,"Independent factorial identities")
                    if lettering=="original" and name=="conflict":
                        literal=one(comparison,lettering="original",measure="literal_b",**loc)
                        require(all(row[k]==literal[k] for k in row if k.startswith("aligned")),
                                "Original aligned response is B")
                        baseline=one("threshold_integral",**loc)
                        require(abs(a-100*float(baseline["integrated"]))<=1.1e-6,
                                "Paired score difference agrees with 02B")
            if set(controls)!={"90_100"}:
                result="control_missed"
            elif set(crossed)<=set(bands[-2:]):
                result="description"
            elif set(crossed)<=set(bands[:2]):
                result="letters"
            else:
                result="mixed"
            require(criterion["decision"]==result,"Four-panel decision")
    print("73 • Verified factor contrasts at four depths, probability controls, 02B identity and all decisions.")


def sequence_alarms():
    """74. No exact disagreement counts, direction of change or per-window judgments."""
    require(len(table("sequence_disagreement"))==4 and len(table("sequence_work"))==2,
            "Four nested frames and two reader cost rows")
    def bracket(v,n):
        lower=(v//5)*5
        if n-lower<4:
            lower-=5
        return lower,n if n-lower<9 else lower+4
    logical=first=extra=0
    for p in ("mono","excel"):
        old=one("review_pair_limits",project=p)
        work=one("sequence_work",project=p)
        all_cases=one("sequence_coverage",project=p,frame="all")
        n=int(all_cases["windows"])
        count=4*int(all_cases["opportunities"])
        require(int(work["presentations"])==count and int(work["reused"])==int(old["inputs"])
                and int(work["reused_tokens"])==int(old["tokens"]),"Reuse certified first readings")
        new=int(work["fresh"])
        require(0<new<=count-int(work["reused"]) and new<=int(work["fresh_tokens"])<=3072*new,
                "Charge distinct new candidates")
        logical+=count
        first+=int(work["reused"])
        extra+=new
        for frame in ("all","before_bundle"):
            reference=one("sequence_coverage",project=p,frame=frame)
            row=one("sequence_disagreement",project=p,frame=frame)
            m=int(row["windows"])
            require((row["windows"],row["groups"])==(reference["windows"],reference["groups"]) and
                    m<=n and row["release"] in ("outward","withheld"),
                    "Restricted disagreement totals")
            require(all(row[k]=="" for k in ("variable","fraction","equal_groups","low95","high95",
                                              "guaranteed_majority")),"No exact or directional diagnostic")
            if row["release"]=="withheld":
                require(row["lower"]==row["upper"]=="","Withheld across both endpoints")
                if frame=="all":
                    require(one("sequence_disagreement",project=p,frame="before_bundle")["release"]=="withheld",
                            "Check nested disclosures")
                continue
            lo,hi=int(row["lower"]),int(row["upper"])
            require(0<=lo<=hi<=m and lo==bracket(lo,m)[0] and hi==bracket(hi,m)[1],
                    "Outward count bands")
            if frame=="all":
                require(lo<=int(old["changes_low"])<=int(old["changes_high"])<=hi,
                        "71A initial band inside 74 outer limits")
    require((logical,first,extra)==(2712,644,2012),"All visible candidates and charged inputs")
    print("74 • Verified the protected alarm limits and 2,012 additional inputs across 678 candidates.")


def occurrence_displays():
    """74A. Compare the published counts with the original frame and disclosure rules."""
    require(len(table("occurrence_windows"))==4 and len(table("occurrence_totals"))==2,
            "Occurrence table shapes")
    for project,counts,calls in [("mono",(7,7),""),("excel",(32,43),"683")]:
        frame=one("review_census_frames",frame=project)
        paths=one("sequence_coverage",project=project,frame="all")
        extra=one("occurrence_totals",project=project)
        require(extra["calls"]==calls and extra["detail"]=="withheld" and all(
            not extra[x] for x in ("first_recurs","any_omits","repeated_omits","cap_loss")),
            "Occurrence secondary release")
        for r in [extra,*table("occurrence_windows",project=project)]:
            require(r["followups"]==frame["n"] and r["windows"]==paths["windows"]==frame["shown"] and
                    r["groups"]==paths["groups"] and r["displays"]==paths["opportunities"],
                    "Occurrence units")
        n=int(paths["windows"])
        require(n>=10 and int(paths["groups"])>=10,"Occurrence coverage")
        for k,v in zip(("repeated","first_omits"),counts,strict=True):
            r=one("occurrence_windows",project=project,measure=k)
            require(r["detail"]=="exact" and r["low"]==r["high"]==str(v) and 5<=v<=n-5,
                    "Occurrence screen")
            a=float(r["fraction"])
            require(a==round(v/n,8) and 0<=float(r["min_delete"])<=a<=float(r["max_delete"])<=1 and
                    0<=float(r["equal_groups"])<=1 and 0<=float(r["low95"])<=float(r["high95"])<=1,
                    "Occurrence summaries")
        if calls:
            require(int(calls)-int(paths["opportunities"])==105 and int(calls)>=counts[0]+int(paths["opportunities"]),
                    "Extra eligible occurrences")
    print("74A • Verified the two units, four counts, disclosure limits and display totals.")


def proposal_dependence():
    """75. Four full test panels. The all-call penalty and a reversal are disjoint."""
    nframes={"pi":82,"mono":29,"excel":135}
    readers=("q32","ll70")
    require([len(table("proposal_"+k)) for k in ("screen","work","checks","overlap")]==[12,2,12,3],
            "Proposal screen table coverage")
    for m in readers:
        mask_work(one("proposal_work",reader=m),sum(nframes.values())*12)
    primary=[]
    for p,n in nframes.items():
        cross=one("proposal_overlap",project=p)
        require(int(cross["n"])==n,"Screen overlap frame")
        original=[]
        metadata=set()
        for m in readers:
            marginal=[]
            for form in ("original","rotated"):
                here=dict(project=p,reader=m,form=form)
                r=one("proposal_screen",**here)
                d=one("proposal_checks",**here)
                s,g=int(r["sessions"]),int(r["groups"])
                require(n==int(r["n"])==int(d["n"]) and 10<=g<=s<=n,"Observed histories")
                metadata.add((s,g))
                if p!="pi":
                    old=one("transfer_primary",project=p,reader="q1")
                    require(s==int(old["sessions"]) and g==int(old["components"]),
                            "Match 02 related groups")
                a,b=int(r["reversals"]),int(r["repeat_problems"])
                net=a-b
                require(0<=a<=a+b<=n and net==int(r["net"]) and
                        int(r["clears_five"])==int(100*net>=5*n),"Stable reversals less repeat problems")
                check_mask_limits(r,net,n,form=="original",a+b)
                marginal.append(a)
                if form=="original":
                    original.append(a)
                    if p!="pi":
                        primary.append(int(r["clears_five"]))
                mask_five(d,"category",n)
                pos=mask_five(d,"placement",n)
                require(a+pos[0]<=n,"Placement and stable binary switch cannot coincide")
            lo,hi=mask_five(cross,m,n)
            require(lo<=min(marginal),"Same direction on both maps")
        lo,hi=mask_five(cross,"readers",n)
        require(lo<=min(original) and len(metadata)==1,"Reader overlap and same unit")
    require(len(primary)==4,"No pilot substitution")
    print("75 • Matched paired screen arithmetic, intersected count bands and",sum(primary),"of 4 transfer criteria.")


def mask_work(r,calls):
    require(int(r["calls"])==calls and 0<=int(r["invalid"])<=calls,
            "Complete repeated grid")
    require(all(0<=int(r[k])<=calls for k in ("prompts_counted","outputs_counted","durations_counted"))
            and 0<=int(r["prompt_tokens"])<=int(r["longest"])*int(r["prompts_counted"])
            and int(r["output_tokens"])>=0 and int(r["duration_ms"])>=0,"Masked reader accounting")
    if not int(r["invalid"]):
        require(int(r["prompts_counted"])==int(r["outputs_counted"])==calls and
                int(r["longest"])<4084 and int(r["prompt_tokens"])>=calls and
                calls<=int(r["output_tokens"])<=12*calls,"Valid prompt and completion lengths")


def mask_five(r,k,n):
    low,high=int(r[k+"_lo"]),int(r[k+"_hi"])
    require(0<=low<=high<=n and low%5==0 and 5<=high-low+1<=9 and
            (high==n or high==low+4 and high+5<=n),"Band size and last band")
    return low,high


def check_mask_limits(r,net,n,eligible,active=None):
    require(abs(float(r["points"])-100*net/n)<5.1e-7,"Net in percentage points")
    vals=[r[k] for k in ("boot_lo","boot_hi","drop_lo","drop_hi")]
    if not eligible or active in (1,n-1):
        require(not any(vals),"No interval on this row")
        return
    if not any(vals) and active is None:
        # The paired decomposition is protected. Its parity and support
        # can still be checked against the two public success margins.
        a,b=int(r["hidden_ok"]),int(r["shown_ok"])
        require(any(abs(a-b)<=k<=min(a+b,2*n-a-b) and (a+b-k)%2==0 for k in (1,n-1)),
                "Suppression compatible with the two margins")
        return
    require(all(vals),"Complete intervals")
    lo,hi,start,end=map(float,vals)
    require(-100<=lo<=hi<=100 and -100<=start<=float(r["points"])<=end<=100,
            "Bootstrap and component-deletion intervals")


def restored_message():
    """Validate complete new panels and the conditional comparison."""
    stems=("work","views","pairs","distinct","repeat")
    require(tuple(len(table("restore_"+s)) for s in stems)==(12,48,36,12,24),"Restoration coverage")
    def safe(n,*values):
        return all(0<=v<=n and v!=1 and n-v!=1 for v in values)
    def close(x,y):
        return abs(float(x)-float(y))<=5.1e-11
    def release(r,fields,state):
        require(all(bool(r[k])==bool(state) for k in fields.split()),"Restore table disclosure")
    logical=jobs=0
    for project,n,g,d,w in (("pilot",48,14,33,146),("mono",6,4,5,23),("excel",50,22,18,162)):
        total=n*480
        for reader in ("q1","phi","q7","m7"):
            def get(k,**other):
                r=one("restore_"+k,project=project,reader=reader,**other)
                require([int(r[z]) for z in ("n","groups","sessions","different","comparisons")]==[n,g,g,d,total],
                        "Wrong repair population")
                return r
            work=get("work")
            logical+=int(work["logical"])
            jobs+=int(work["requests"])
            require([int(work[z]) for z in ("displays","logical","requests","overflow")]==[480,4*total,480*w,0],
                    "Missing input or display")
            views={v:get("views",view=v) for v in ("full","bm1","latest","second")}
            main=views["full"]
            allowed=int(main["margins"])
            require(int(work["tokens"])==sum(int(r["tokens"]) for r in views.values())>=int(work["charged_tokens"])>0,
                    "Token totals")
            require(float(main["mae"])==float(main["mse"])==0.,"Full distance")
            for r in views.values():
                require(int(r["margins"])==allowed and r["average"]==main["average"],"Related margins")
                release(r,"misses",allowed)
                release(r,"after_average",int(main["average"]))
                if allowed:
                    require(safe(total,int(r["misses"])),"Masked error count")
                if main["average"]=="1":
                    require(safe(n,int(r["after_average"])),"Averaged margins")
                require(all(not r[k] or safe(total,int(r[k])) for k in ("low_mass","ties","cutoff")) and
                        0<=float(r["mean_mass"])<=1.00001 and
                        0<=float(r["mse"])<=float(r["mae"])+1e-11<=1.0000000001 and
                        float(r["mae"])**2<=float(r["mse"])+2e-11 and
                        0<float(r["mean_tokens"])<=int(r["max_tokens"])<=3072 and
                        close(int(r["tokens"])/total,r["mean_tokens"]),"Exposure costs or score distances")
            nets=[]
            for before,after in (("bm1","latest"),("bm1","second"),("second","latest")):
                r=get("pairs",before=before,after=after)
                require(int(r["margins"])==allowed and int(r["joint"])<=allowed and
                        int(r["signs"])<=allowed,"Common comparison disclosure")
                release(r,"net reduction_pp equal_pp delete_low_pp delete_high_pp",allowed)
                release(r,"low9875_pp high9875_pp",allowed and g>=10)
                release(r,"criterion",allowed and project=="excel" and after=="latest")
                release(r,"better worse same",int(r["signs"]))
                release(r,"both_miss toward away neither_miss",int(r["joint"]))
                if not allowed:
                    continue
                x,y=[int(views[z]["misses"]) for z in (before,after)]
                net=int(r["net"])
                nets.append(net)
                gap=float(r["reduction_pp"])
                require(net==x-y and close(gap,100*net/total) and
                        -100<=float(r["delete_low_pp"])<=gap<=float(r["delete_high_pp"])<=100 and
                        -100<=float(r["equal_pp"])<=100,"Paired gain and group deletion")
                if g>=10:
                    require(-100<=float(r["low9875_pp"])<=float(r["high9875_pp"])<=100,"Group intervals")
                if r["criterion"]:
                    require(int(r["criterion"])==int(net*50>=total if before=="bm1" else net>0),"Restore criterion")
                if r["joint"]=="1":
                    p,t,a,b=[int(r[k]) for k in ("both_miss","toward","away","neither_miss")]
                    require(safe(total,p,t,a,b) and p+t+a+b==total and p+t==x and p+a==y and
                            t-a==net,"Transition identity")
                if r["signs"]=="1":
                    t,a,s=[int(r[k]) for k in ("better","worse","same")]
                    require(t+a+s==480 and safe(480,t,a,s) and t-n*a<=net<=t*n-a,"Display counts")
            r=get("distinct")
            require(int(r["restricted"])==d*480 and int(r["visible"])<=allowed,"Different-position denominator")
            release(r,"latest second shared",int(r["visible"]))
            if allowed:
                require(nets[2]==nets[0]-nets[1],"Two selection comparisons")
                if r["visible"]=="1":
                    require(n-d>=2 and safe(480*(n-d),int(r["shared"])) and
                            all(safe(480*d,int(r[k])) and int(r[k])+int(r["shared"])==int(views[k]["misses"])
                                for k in ("second","latest")),"Different-position totals")
            x,y=[get("repeat",view=v) for v in ("full","bm1")]
            require(x["visible"]==y["visible"] and int(x["visible"])<=allowed,"Repeat disclosure")
            release(x,"changed earlier_net shift_pp",int(x["visible"]))
            release(y,"changed",int(y["visible"]))
            release(y,"earlier_net shift_pp",False)
            for item in (x,y):
                require(0<=float(item["maximum"])<=1 and
                        float(item["maximum"])<=float(item["total_absolute"])+1e-11<=total*float(item["maximum"])+1e-6,
                        "Replay deviation")
            if x["visible"]=="1":
                u,v=int(x["changed"]),int(y["changed"])
                shift=int(x["earlier_net"])-nets[0]
                require(safe(total,u,v) and abs(shift)<=2*u+v and
                        close(x["shift_pp"],100*shift/total),"Repeated reading bounds")
    require((logical,jobs)==(798720,635520),"Restoration compute accounts")
    print("69 • Checked all four views, paired directions, both controls and repeat limits.")


def visible_cues():
    """76. Pair recognition, bounded invalids and downstream filter costs."""
    tasks={"direction":(74,69),"other":(22,20),"structure":(26,25)}
    require([len(table("cue_"+k)) for k in ("pairs","work","diagnostics","filter")]==[24,2,36,2],
            "Cue comparison tables")
    decisions=[]
    for m in ("q32","ll70"):
        costs=one("cue_work",reader=m)
        mask_work(costs,24*sum(v[0] for v in tasks.values()))
        for t,(n,groups) in tasks.items():
            previous=one("requests_effects",frame=t,reader=m,mode="enum")
            require((n,groups)==(int(previous["n"]),int(previous["groups"])),"47 frame and group count")
            for form in ("listed","reversed"):
                here=dict(frame=t,reader=m,form=form)
                possible={}
                for pos in ("hidden","after","before"):
                    d=one("cue_diagnostics",placement=pos,**here)
                    lo,hi=mask_five(d,"absent",n)
                    lower,upper=mask_five(d,"earlier",n)
                    require(int(d["n"])==n and lo+lower<=n,"Disjoint positive and missing readings")
                    possible[pos]=min(hi,n-lower)
                hidden=[]
                for pos in ("after","before"):
                    r=one("cue_pairs",shown=pos,**here)
                    require((n,groups)==(int(r["n"]),int(r["groups"])),"Cue denominator")
                    a,b=int(r["hidden_ok"]),int(r["shown_ok"])
                    delta,low,high=[int(r[k]) for k in ("net","net_low","net_high")]
                    change=int(r["visible_change"])
                    require(0<=a<=possible["hidden"] and 0<=b<=possible[pos] and delta==a-b
                            and a-n<=low<=delta<=high<=n-b and a-n<=change<=n-b,
                            "Paired limits on successful recognition")
                    hidden.append((a,b+high))
                    require(high-low<=int(costs["invalid"]),"Only invalid components may widen limits")
                    main=(t,form,pos)==("direction","listed","after")
                    check_mask_limits(r,delta,n,main)
                    if main:
                        require(int(r["criterion"])==int(low>=4 and change>=0),"Four gains and no visible decline")
                        decisions.append(int(r["criterion"]))
                    else:
                        require(r["criterion"]=="","Diagnostic only")
                require(hidden[0]==hidden[1],"Common hidden successes and possible successes")
        f=one("cue_filter",reader=m)
        require(int(f["n"])==74 and f["withheld"] in ("0","1"),"Earlier definitive answers")
        if int(f["withheld"]):
            require(not any(f[v+"_"+k] for v in ("latest","earlier") for k in ("lo","hi")),
                    "Filter block withheld together")
        else:
            low,high=mask_five(f,"latest",74)
            before,after=[one("requests_joint",frame="direction",reader=m,request=word,
                              mode="enum",subset="all") for word in ("original","explicit")]
            net=int(one("requests_effects",frame="direction",reader=m,mode="enum")["visible_net"])
            minimum=max(int(before["generous"])+net,int(after["generous"]))
            require(low<=minimum and int(after["unsupported"])==62,"Earlier disclosure minimum")
            begin,end=mask_five(f,"earlier",74)
            j=one("cue_pairs",reader=m,frame="direction",form="listed",shown="after")
            correct=int(j["hidden_ok"])
            require(begin<=62 and end>=62-(74-correct) and low<=74-correct,
                    "47 eligibility and 76 paired successes")
    require(len(decisions)==2,"Two primary readers")
    print("76 • Matched 47 eligibility, invalid-response intervals and",sum(decisions),"of 2 primary criteria.")


def action_sensitivity():
    """Check the same-history blocks, work accounting and aggregate decisions."""
    import action_release as release
    tables={k:table("action_"+k) for k in ("rates","work")}
    require(release.guard(tables),"Action-order release checks")
    requests=0
    for r in tables["work"]:
        grid,repeat,all_calls=map(int,(r["grid"],r["repeat"],r["n"]))
        q,=table("action_work",reader=r["reader"])
        require(r==q and grid==24*631 and repeat==2*631 and all_calls==grid+repeat,"Paired inputs")
        # Each order has the same length within a recorded action.
        per={"q1":4337736,"q7":4337736,"phi":4400544,"m7":4363848}
        require(int(q["tokens"])*24==26*per[r["reader"]],"Preflight token total")
        require(int(r["longest"])==dict(q1=627,q7=627,phi=673,m7=672)[r["reader"]],"Preflight maximum")
        requests+=all_calls
    require(requests==65624,"Action-order workload")
    positive=strong=observed=0
    for f in ("mono","excel"):
        s=one("sequence_coverage",project=f,frame="all")
        require(int(s["multiple"])=={"mono":21,"excel":96}[f],"Repeated opportunity inventory")
        for m in ("q1","phi","q7","m7"):
            p=one("action_rates",project=f,reader=m,subset="all")
            if p["alarm"]!="shown":
                continue
            require(p["windows"]==s["multiple"],"Eligible windows")
            positive+=p["positive"]=="yes"
            strong+=p["strong"]=="yes"
            observed+=1
    print("77 •",requests,"readings. Main alarm comparisons visible",observed,
          "positive",positive,"strong",strong,"of eight planned.")


def absent_positions():
    """78. Compare direct evidence, parsing and thresholds as separate checks."""
    import missing_release
    from pathlib import Path
    base = Path(missing_release.__file__).resolve().parent/"results"
    missing_release.audit(missing_release.read(base))
    paired = []
    for project in ("pi","mono","excel"):
        for reader in ("q32","ll70"):
            keys = dict(project=project,reader=reader)
            prior = one("index_work",**keys,frame="long")
            task = one("missing_work",**keys)
            require(prior["groups"]==task["groups"] and 20*int(task["n"])==int(prior["n"]),
                    "Missing message denominator")
            n = int(task["n"])
            controls = one("missing_positions",**keys,view="full")
            both = one("missing_positions",**keys,view="retrieved")
            attempts = int(task["attempts"])
            require(attempts==24*n and int(task["max_input"])<=int(task["input_tokens"]),
                    "Absence task work")
            if project!="pi":
                joint = (10*int(both["end"])>=9*n, 10*int(controls["end"])>=9*n,
                         10*(int(both["end"])-int(both["start"]))>=n)
                require(joint==tuple(bool(int(v)) for v in
                        (both["reliability"],controls["reliability"],both["improvement"])),
                        "Thresholds before rounding")
                paired.append(joint)
    require(len(paired)==4,"Four transfer comparisons")
    print("78 • Paired retrieved, full-control and improvement screens met out of four",
          *(sum(xs) for xs in zip(*paired,strict=True)))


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
    direction()
    chat_menu()
    linkage()
    selection_costs()
    larger_readers()
    visibility()
    denials()
    operator_frame()
    file_mentions()
    import registry
    registry.build(check=True)
    import bibliography
    bibliography.build(check=True)
    import analysis_notebook
    analysis_notebook.build(check=True)
    import catalog
    catalog.build(check=True)
    from review_validation import check_template
    check_template(ROOT)
    import source_register
    source_register.build(check=True)
    threshold_stress()
    constraints()
    role_windows()
    from role_data import build as role_chart, DEST as role_asset
    require(role_asset.read_text(encoding="utf-8-sig")==role_chart(),"Regenerate role display from counts")
    from recompute_intervals import check as check_intervals
    check_intervals()
    recording_counts()
    feedback()
    expiry()
    boundary()
    from feedback_data import build as feedback_chart, DEST as feedback_asset
    require(feedback_asset.read_text(encoding="utf-8-sig")==feedback_chart(),"Regenerate the visibility figure")
    forecast()
    from first_check import check as first_yields
    first_yields()
    from forecast_data import build as ranking_chart, DEST as ranking_asset
    require(ranking_asset.read_text(encoding="utf8")==ranking_chart(),"Regenerate the ranked comparison")
    display_panels()
    variation()
    list_contrasts()
    orthogonal()
    neighboring()
    outcome_flags()
    count_limits()
    rule_readers()
    from changes_data import build as change_figures
    change_figures(check=True)
    check_prior_and_visibility()
    check_supplementary_sources()
    check_source_entry_points()
    check_signal_qualifications()
    check_release_cells()
    check_recorded_structure()
    check_reply_shape()
    check_review_subsets()
    check_governing()
    check_evidence_targets()
    check_completed_mass()
    check_labels()
    check_paired_design()
    import matching_data
    matching_data.build(check=True)
    check_fidelity()
    check_offers()
    check_capacity()
    check_strings()
    check_completed_verdicts()
    check_one_word()
    check_small_frame()
    check_branch_replay()
    representative_results()
    linked_quota()
    run_order()
    five_trigrams()
    evaluation_json()
    transition_sources()
    consensus()
    census_context()
    coupling()
    transitions()
    absence_scores()
    review_overlap()
    observed_lists()
    reply_index()
    yield_checks()
    from bounds_data import build as bound_figure
    require(bound_figure(check=True)>=4,"Review policy figures")
    total_census()
    permission_audit()
    adjustment()
    from paired_data import build as paired_figure
    paired_figure(check=True)
    check_followup()
    check_binding()
    from test_clean_imports import run as independent_imports
    independent_imports()
    from state_figure import build as monitor_figure
    monitor_figure(check=True)
    from screening_data import build as vote_figure
    vote_figure(check=True)
    from citation_data import build as citation_figure
    citation_figure(check=True)
    from cutoff_data import build as cutoff_figure
    cutoff_figure(check=True)
    from error_data import build as coverage_values, DEST as coverage_asset
    require(coverage_values()==coverage_asset.read_text(encoding="utf8"),"Rebuild coverage figure")
    from agreement_data import build as shared_forms, DEST as shared_asset
    require(shared_forms()==shared_asset.read_text(encoding="utf8"),"Rebuild shared-form figure")
    lexical_changes()
    proposal_cutoff()
    response_forms()
    calibration_rotation()
    unsupported_agreement()
    alarm_error()
    edit_scope()
    script_retrieval()
    identical_inputs()
    alarm_timing()
    from timing_data import build as timing_figure
    timing_figure(check=True)
    wording_sensitivity()
    from paths_data import build as build_paths
    build_paths()
    from turns_data import build as build_turns
    build_turns()
    from corrections_data import build as build_corrections
    build_corrections()
    from wording_data import build as build_wording
    build_wording()
    independent_census()
    request_visibility()
    selection_positions()
    routed_positions()
    list_reader_check()
    blind_error_limits()
    sequence_queries()
    import review_kit
    review_kit.verify()
    frame_extension()
    import research_talk, film_check
    research_talk.build(True)
    film_check.check()
    aggregate_margins()
    import margins_figure
    margins_figure.build(True)
    position_labels()
    screen_forms()
    state_readouts()
    sequence_alarms()
    occurrence_displays()
    proposal_dependence()
    restored_message()
    visible_cues()
    action_sensitivity()
    absent_positions()
    from display_data import build
    build(check=True)
    import compute_check
    compute_check.verify()
    checksums()
    print("Offline checks passed. These do not reconstruct private records or adjudicate any proposal.")


if __name__=="__main__":
    main()
