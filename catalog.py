"""Build the public table locator using only published CSV headers and file bytes.

The study and analysis mapping is curated. Counts, field names and digests
come from disk. Release-tree privacy checks run before source publication.
Run with python -S catalog.py or python -S catalog.py --check.
"""
from collections import defaultdict
import csv
import hashlib
from html import escape
from io import StringIO
from pathlib import Path
import re
import sys

import registry
import public_counts
import paired_release

PUBLIC_MASKS=public_counts.RELEASE|paired_release.RELEASE
ROOT=Path(__file__).resolve().parent
SITE=ROOT/"docs"
RESULTS=ROOT/"results"
MAIN=registry.MAIN
RAW=registry.REPO.replace("github.com","raw.githubusercontent.com")+"/main/"

# Each rule assigns output tables to a study and its analysis entry point.
# A later more specific full name wins over prefixes. A dash uses the
# script in registry.py. Identifiers and choices are manually reviewed.
RULES="""
01 tables events screening windows primary reference_order recency sensitivity permutations chat chat_flow
01A figures answer_order
02 frame_limits frame_alarm_limits frame_latest_limits frame_grid_limits
02 - transfer_primary transfer_thresholds transfer_budgets transfer_allocation transfer_flow transfer_recency transfer_scope_*
02A analysis02 transfer_marginals transfer_factorial transfer_decomposition transfer_paired
02B - threshold_grid threshold_grouping threshold_integral
02B threshold_deposit threshold_frequencies
03 - larger_*
03A - transfer_audit transfer_outcomes
04 - balance_*
04 tie_analysis balance_ties
04A - outside_*
05 - direction_*
06A - menu_*
06B - direction_menu_*
06B direction_cutoffs direction_menu_ties direction_menu_repeat
07 - constraint_*
08 - limit_*
09 - linkage_*
09B - presence_*
09C - linkage_alternative linkage_role
10 - govern_*
11 - variation_*
11 menu_bounds menu_bounds
12 - evidence_costs evidence_paired evidence_bounds
12B - nest_*
13 - observability_*
14 - denial_*
15 - reading_*
16 - operator_*
17 - review_sets review_joint
18 - mentions_*
19 prior_tool prior_sample
19 - prior_quality prior_changes
20 - strings_*
20B - forms_*
21 - trajector_*
21B - role_*
22 - fidelity_*
23 - visibility_*
24 - recording_*
24B - recoding_*
25 recovered recovered_screen recovered_markers recovered_sample
25 - recovered_changes recovered_contrasts
26 - feedback_*
26B - expiry_*
26C - boundary_*
27 - forecast_*
28 - first_*
62 - cutoff_*
62B - rotation_*
70 - timing_*
66 - scope_edits_*
29 - square_*
30 - flags_*
31 - adjacent_*
32 - exports_inventory exports_fields
32B - exports_decoder exports_links exports_shapes
32C export_frame exports_flow exports_sample exports_screen
32C - exports_changes exports_effects
33 - repeat_*
33B - origins_*
34 - mix_*
34B - mix_controls mix_weights mix_mass
35 - structure_*
35B - shape_*
36 - evidence_audit
37 - completed_*
38 - labels_*
39 - binding_*
60 - index_*
63 screen_agreement joint_screen_*
64 - unsupported_*
67 - query_script_*
65 - floor_*
40 - paired_budget paired_effects paired_fit paired_fixed paired_moments paired_samples paired_signs
40B small_sources paired_sources
40B - paired_new_*
40C - paired_ranks paired_schedules paired_new_ranks paired_new_schedules
41 - coupling_*
41 absence_scores absence_*
42 - offers_*
42 offer_loss offers_attrition
43 - capacity_*
43B alarm_volume capacity_volume
43B - capacity_load capacity_starts capacity_rules
44 - readers_*
45 - wording_*
46 - one_*
47 - requests_*
48 - positions_*
48B - positions_quota positions_lists
72 - nomination_*
73 - state_*
68 - identical_*
69 - restore_*
49 - branch_*
50 - representatives_*
50B - mono_slots_*
51 - trigram_*
52 - transitions_*
53 - consensus_*
54 - census_context
54B - packets_*
55 - list_change_*
55 list_markers list_marker_*
55B - list_reader_*
59 - next_request_*
61 - lexical_*
56 - yield_*
56B - complete_audit_*
71 - review_census_* review_pair_*
74 - sequence_*
74 relevance_scores sequence_work sequence_disagreement
74A - occurrence_*
57 - permission_*
58 - adjustment_*
75 - proposal_screen proposal_work proposal_overlap proposal_checks
76 - cue_work cue_pairs cue_diagnostics cue_filter
77 action_analysis action_rates action_work
78 missing_analysis missing_*
All workload compute_ledger
""".strip()

def declarations():
    sections={tag:title for tag,title,_ in registry.GROUPS}
    sections["work"]="Computation"
    studies={}
    for tag,title,group in registry.GROUPS:
        for code,sha,plan,program,report,example,scope,question in group:
            protocol=("" if plan.isupper() else "protocols/")+plan+".md"
            if code in studies or not (ROOT/protocol).is_file():
                raise ValueError("Invalid registration "+code)
            studies[code]=dict(section=tag,study=code,question=question,report=report+".md",
                plan=protocol,amendments=" ".join("protocols/"+m+".md" for _,m in registry.ADDITIONS.get(code,())),
                first_commit=sha,entry=program)
    studies["All"]=dict(section="work",study="All",question="How much computation did the recorded runs use?",
        report="COMPUTE.md",plan="",amendments="",first_commit="",entry="workload")
    return sections,studies


def rules(studies):
    fixed={}
    groups={}
    for line in RULES.splitlines():
        code,program,*items=line.split()
        assert code in studies and items
        if program=="-":
            program=studies[code]["entry"]
        assert (ROOT/(program+".py")).is_file(),program
        for item in items:
            table=groups if item.endswith("*") else fixed
            name=item.removesuffix("*")
            assert name and name not in table
            table[name]=(code,program+".py")
    return fixed,groups


def inventory():
    sections,studies=declarations()
    fixed,groups=rules(studies)
    by_study=defaultdict(list)
    for f in sorted(RESULTS.glob("*.csv")):
        name=f.stem
        assert re.fullmatch("[a-z][a-z0-9_]+",name)
        matches=sorted([k for k in groups if name.startswith(k)],key=len,reverse=True)
        if name in fixed:
            study,program=fixed[name]
        elif matches:
            study,program=groups[matches[0]]
        else:
            raise ValueError("Unassigned public table "+name)
        definition=studies[study]
        assert (ROOT/definition["report"]).is_file(),(name,definition["report"])
        raw=f.read_bytes()
        reader=csv.reader(StringIO(raw.decode("utf-8-sig"),newline=""))
        fields=next(reader)
        n=sum(1 for _ in reader)
        assert n>0 and len(fields)==len(set(fields))
        assert all(re.fullmatch("[A-Za-z_][A-Za-z0-9_]*",key) for key in fields),name
        by_study[study].append(dict(table="results/"+f.name,rows=n,columns=len(fields),
            **{k:v for k,v in definition.items() if k!="entry"},analysis=program,
            extra_public_mask=("paired_release.py" if name in paired_release.RELEASE else
                               "public_counts.py" if name in public_counts.RELEASE else ""),
            fields=" ".join(fields),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    for code,meta in studies.items():
        if (ROOT/meta["report"]).exists() and code!="All":
            assert code in by_study,"Report without assigned table "+code
    out=[x for k in studies for x in by_study.get(k,())]
    assert len(out)==len(set(r["table"] for r in out))==len(list(RESULTS.glob("*.csv")))
    assert {Path(r["table"]).stem for r in out if r["extra_public_mask"]}==PUBLIC_MASKS
    return out,sections


def as_csv(rows):
    dst=StringIO(newline="")
    w=csv.DictWriter(dst,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return dst.getvalue()


def study_card(code,group):
    first=group[0]
    intro=escape(first["question"])
    title=('Study '+code) if code!="All" else "Program"
    material=(f'<a href="studies.html#study-{code}">{title}</a>'
              if code!="All" else f'<span>{title}</span>')
    part=[f'<article id="study-{code}" data-section="{first["section"]}" data-study="{code}">',
          f'<div class="record">{material}<h3>{intro}</h3><a href="{MAIN+first["report"]}">Report ↗</a></div>']
    for r in group:
        stem=Path(r["table"]).stem
        extra=f'<a href="{MAIN}{r["extra_public_mask"]}" class="mask">Extra masking</a>' if r["extra_public_mask"] else ""
        fields=" ".join(f'<code>{escape(s)}</code>' for s in r["fields"].split())
        unit="row" if r["rows"]==1 else "rows"
        part.append(f'<div class="file" id="table-{stem}">'
            f'<div class="name"><a href="{MAIN+r["table"]}">{stem}.csv</a>{extra}</div>'
            f'<div class="size">{r["rows"]:,} {unit} <span>×</span> {r["columns"]} fields</div>'
            f'<a class="program" href="{MAIN+r["analysis"]}">{r["analysis"]}</a>'
            f'<div class="access"><a href="{RAW+r["table"]}" aria-label="Raw CSV for {stem}">Raw ↗</a>'
            f'<a href="#table-{stem}" aria-label="Link to {stem} in this index">#</a></div>'
            f'<details><summary>Field names</summary><div class="keys">{fields}</div></details></div>')
    part.append('</article>')
    return "\n".join(part)


def as_page(rows,sections):
    layout=(SITE/"evidence.html").read_text(encoding="utf8")
    head=layout.split('<meta name="description"')[0]
    policy=layout[layout.index('<meta name="referrer"'):layout.index('<title>')]
    header=layout[layout.index('<body>'):layout.index('<nav aria-label="Research">')]
    out=[head.rstrip(),'<meta name="description" content="Search the public Real Turns aggregate tables, field names, reports and analysis scripts.">',
         policy.rstrip(),'<title>Aggregate tables · Real Turns</title>',
         '<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="tables.css">',
         '<script defer src="tables.js"></script></head>',header.rstrip(),
         f'<nav aria-label="Research"><a href="index.html">← Main study</a><a href="studies.html">Study register</a>'
         f'<a href="{MAIN}TABLES.md">Field guide ↗</a><a href="{MAIN}REPRODUCE.md">Reproduction ↗</a></nav></div></header>',
         f"""<main class="wrap" id="main">
<div class="eyebrow">Research materials &nbsp; / &nbsp; Public aggregates</div>
<h1>Find a table</h1>
<p class="intro">Trace the numbers in a report to the underlying table and analysis code. One proposal can appear in many rows. Use each study’s eligibility rules to identify the sample.</p>
<p id="downloads"><a href="{RAW}CATALOG.csv">Full index as CSV ↗</a><a href="{MAIN}SOURCE_REGISTER.md">Sources and revisions ↗</a><a href="{MAIN}TRANSPARENCY.md">Privacy corrections ↗</a></p>
<div id="filter" hidden>
<label>Search <input autocomplete="off" type="search" id="term" placeholder="Study, file, field or question" maxlength="160"></label>
<label>Research area <select id="area"><option value="">All areas</option>"""]
    for tag,title in sections.items():
        if any(r["section"]==tag for r in rows):
            out.append(f'<option value="{tag}">{escape(title)}</option>')
    out.extend(['</select></label><button id="reset" type="button">Clear</button></div>',
        f'<p id="found" role="status" aria-live="polite">{len(rows)} tables</p>',
        '<p class="fine">Row counts exclude the header. The script column gives the main analysis entry point. '
        'Some outputs also pass through shared writers or a separate masking step. Empty fields can indicate suppressed, missing or undefined values. '
        'Search stays in your browser.</p>'])
    for tag,title in sections.items():
        groups=defaultdict(list)
        for r in rows:
            if r["section"]==tag:
                groups[r["study"]].append(r)
        if not groups:
            continue
        out.append(f'<section id="{tag}"><h2>{escape(title)}</h2>')
        for code,items in groups.items():
            out.append(study_card(code,items))
        out.append('<a class="back" href="#main">Back to search ↑</a></section>')
    out.append(f'<p id="none" hidden>Try a shorter term or clear the research area.</p><p class="fine">Manual table assignments are checked for coverage. '
        f'File hashes in the CSV index identify the exact table bytes in this version. '
        f'<a href="{MAIN}catalog.py">Inspect how the index was built ↗</a></p></main></body></html>')
    return "\n".join(out)+"\n"


def build(check=False):
    if not __debug__:
        raise SystemExit("Assertions are required.")
    rows,sections=inventory()
    for path,content in ((ROOT/"CATALOG.csv",as_csv(rows)),(SITE/"tables.html",as_page(rows,sections))):
        if check:
            if not path.is_file() or path.read_bytes()!=content.encode("utf8"):
                raise ValueError("Rebuild "+path.name+" with python -S catalog.py")
        else:
            path.write_text(content,encoding="utf8",newline="\n")
    print("Public table catalog",len(rows),"files",sum(r["rows"] for r in rows),"data rows.")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check or no options.")
    build("--check" in sys.argv)
