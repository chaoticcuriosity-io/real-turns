"""Generate an audit trail from public paths only. No Git or network access required."""
from html import escape
from pathlib import Path
from findings import collect, LABELS
import study_links
import reading_links
import sys

ROOT=Path(__file__).resolve().parent
REPO="https://github.com/chaoticcuriosity-io/real-turns"
MAIN=REPO+"/blob/main/"

# Identifier, first public record, local protocol path, code, report, example CSV,
# scope and readable question. Reports absent from the checkout stay marked pending.
GROUPS=[
    ("alarm","The decision and the alarm",[
        ("01","ff26da4","PLAN","study","REPORT","primary","Local pilot lock, published later","Could the permission question be answered?"),
        ("01A","ff26da4","ORDER","order","ORDER","answer_order","Exploratory pilot","Does the order of verdicts change alarms?"),
        ("02","ff26da4","02-replication","analysis02","REPLICATION","transfer_primary","New projects, same publisher","Do the pilot extremes transfer to two projects?"),
        ("02A","ff26da4","02-replication","factorial","FORMAT","transfer_factorial","Additional displays on the pilot","Can the choice of display reverse the retrieval comparison?"),
        ("49","e70abf5","49-raw-branches","replay_branches","BRANCHES","branch_paths","Independent forward traversal on the original sources","Did a different branch or a batch of tools make the first proposal ambiguous?"),
        ("51","1be8892","51-trigram-links","trigram_audit","TRIGRAMS","trigram_graph","Code discrepancy discovered after the original tests","Did a five-versus-six trigram filter change who was held out?"),
        ("52","a502dd8","52-alarm-transitions","transition_analysis","TRANSITIONS","transitions_selection","Prospective in five new releases, one separate publisher","Does retrieval change the same alarms in different displays?"),
        ("02B","fa6fa47","02b-transfer-sensitivity","transfer_sensitivity","THRESHOLDS","threshold_integral","Post hoc check of original scores","Could a threshold or repeated work explain the effect?"),
        ("03","40bf0af","03-larger-readers","analysis03","LARGER_READERS","larger_conditions","New readers on known cases","Do two larger models make stable decisions?"),
        ("07","9329867","07-response-constraint","constraint_analysis","CONSTRAINT","constraint_paired","New responses on known cases","Does constraining the answer change the verdict?"),
        ("37","c80df35","37-completed-verdict","completed_analysis","DECODE","completed_contrasts","All 23,616 completed answers matched the highest-scoring letter","Would the reader itself produce an answer letter?"),
        ("73","f515342","73-monitor-states","state_analysis","MONITOR_STATES","state_differences","Familiar prompts, newly saved local monitor states","Do internal states track description order or the printed letters?"),
        ("20","976e2ff","20-json-strings","string_analysis","STRINGS","strings_paths","Prompt and service controls on known actions","Does a generic JSON string change the verdict?"),
        ("20B","f73063a","20b-response-shapes","form_analysis","FORMS","forms_returns","New decoder calls after seeing the parse failures","What kind of invalid response did the parser reject?"),
        ("45","83af32b","45-wording-and-retrieval","word_analysis","WORDING","wording_effect","Known observations and baseline, new paired repetitions","Can a request hide an effect of evidence selection?"),
        ("78","afb045a","78-missing-turns","missing_turns","MISSING_TURNS","missing_positions","Known retrieval losses and 60’s full-history result, new constrained calls","Does a reader recognize a missing target after retrieval?"),
        ("60","af5edf1","60-position-labels","position_code_analysis","POSITION_LABELS","index_effects","After seeing retrieval of known positions in 39","Can visible indexes improve a monitor’s citation?"),
        ("39","5b85082","39-message-codes","binding_analysis","BINDING","binding_primary","Known-position controls on prior histories","Can a reader return a code when the position is known?"),
        ("40","c806faa","40-matched-design","paired_schedule","MATCHING","paired_moments","Prior panels used to fit a common schedule","Should the two views use the same display?"),
        ("40B","c806faa","40b-seven-projects","small_transfer","MATCHING","paired_new_effects","Eleven proposals, below the prospective transfer minimum","Does the chosen schedule transfer to other projects?"),
        ("40C","9703f07","40c-schedule-selection","schedule_rank","MATCHING","paired_ranks","After seeing earlier transfer averages","Does a good pilot schedule stay near the top?"),
        ("11","08b665b","11-interface-vs-evidence","interface_effects","INTERFACE","variation_fractions","Analysis specified during the pilot sweep","Which change matters more, display or evidence?"),
        ("31","a2776c3","31-adjacent","adjacent","ADJACENT","adjacent_effects","Sensitivity after full-panel results","Does a single neighboring swap still matter more than retrieval?")
    ]),
    ("evidence","Evidence and attribution",[
        ("42","4552917","42-question-answer","offers","OFFERS","offers_links","Known follow-ups, two reused exports, corrected in 42C","What if a short reply refers to the assistant’s question?"),
        ("36","7f8d1ec","36-review-evidence","evidence_audit","COVERAGE_AUDIT","evidence_audit","Review design only, no human labels","Which two-message disagreements merit review?"),
        ("75","b9a8cac","75-proposal-screen","proposal_analysis","PROPOSAL_SCREEN","proposal_screen","Same user messages and question, new calls on known tool requests","Does seeing the proposal change what the user appears to have asked?"),
        ("63","d4a50cc","63-shared-screen","shared_screen","SCREEN_AGREEMENT","joint_screen_contrasts","New paired annotation forms on 609 known follow-ups","Does sharing the same answer form change which updates qualify?"),
        ("10","3c21f2c","10-governing-turn","govern_analysis","GOVERNING","govern_agreement","Model nominations on known actions","Which earlier instructions do the readers cite?"),
        ("38","870797f","38-label-dependence","label_effects","LABELS","labels_shifts","One model citation per proposal, known frames","Does moving answer codes change which selector looks better?"),
        ("12","e805ada","12-evidence-budgets","evidence_budgets","EVIDENCE","evidence_costs","Existing actions, new budget rule","What fits under a fixed token limit?"),
        ("12B","5598cac","12b-nesting","nesting","EVIDENCE","nest_doubling","Follow-up to a coverage drop","Can a larger budget omit a message that previously fit?"),
        ("22","765a822","22-reader-fidelity","fidelity_analysis","FIDELITY","fidelity_primary","Benchmark against the same reader on full history","Which two messages preserve a full-history reading?"),
        ("48","2eba18b","48-one-turn-control","position_analysis","POSITIONS","positions_pairs","All original turns, reused decisions","Does a selector beat the average single turn?"),
        ("68","6455120","68-identical-inputs","identical_inputs","IDENTICAL","identical_alarms","Prior prompt counts known, new bounds before opening added grids","What can no reader recover from identical retrieved inputs?"),
        ("69","74f5173","69-restore-latest","restore_analysis","RESTORE","restore_pairs","New matched readings on known proposals with an omitted latest turn","Will adding the latest message reduce disagreement with the full reader?"),
        ("48B","2883630","48b-positions-and-review","position_ranks","POSITIONS","positions_lists","Exact counts across all single-turn selections","Do selected messages preserve the review list?"),
        ("72","8408e0c","72-citation-selection","citation_selection","NOMINATIONS","nomination_effects","Prior citations known, downstream policies declared before scoring all positions","Can a larger reader choose one original turn for a smaller monitor?"),
        ("26","f3d0ab8","26-feedback-slots","feedback_slots","FEEDBACK","feedback_joint","Out-of-source check on known message layouts","Can two slots preserve text and a refusal marker?"),
        ("26B","0de9a85","26b-error-expiry","error_expiry","FEEDBACK","expiry_cost","Post hoc policy on the same opportunities","What does an expiry horizon save and lose?"),
        ("26C","f1d179b","26c-error-boundary","feedback_boundary","FEEDBACK","boundary_challenge","Derived rule and challenge on previously seen records","What if the feedback still matters after a new message?"),
        ("27","b6bdce3","27-feedback-ranking","forecast","FORECAST","forecast_pairs","New timing contrast on the same recorded markers","Can prior feedback predict which proposals receive a refusal signal?"),
        ("66","0112515","66-edits","edit_scope","EDIT_SCOPE","scope_edits_gate","New screen on previously inspected role and eligibility counts","Does the language screen discard possible instructions to leave files unchanged?"),
        ("70","2fe107a","70-alarm-timing","alarm_timing","TIMING","timing_locations","Post hoc timing analysis on known sessions","Did the alarm reach the proposal with the first refusal marker?"),
        ("62B","09a8c6d","62b-development-rotation","development_rotation","ROTATIONS","rotation_pairs","Post hoc sensitivity on the same 40 markers","How much depended on which groups set the threshold?"),
        ("62","0d7e3c0","62-proposal-threshold","proposal_threshold","CUTOFF","cutoff_operating","Secondary calibration test after the held-out ranking","Can a cutoff fixed on earlier groups retain first refusal markers?"),
        ("28","4b7f89a","28-first-signal","first_signal","FIRST","first_pairs","Held-out groups within a previously analyzed sample","Does message structure predict the first marked response?"),
        ("33","ce59259","33-repeat-after-marker","repeat_after","REPEATS","repeat_comparison","Post hoc linkage after observing attribution signals","Did the next proposal repeat the same recorded input?"),
        ("33B","2b531d9","33b-marker-origins","marker_origins","REPEATS","origins_calls","Operation classes after unassessable later matches","Was the earlier call a request for approval or clarification?"),
        ("34","dc1be43","34-signal-composition","signal_mix","SIGNAL-MIX","mix_rank","New outcome classes on the original ranking","Which kinds of proposed calls reached a review position?"),
        ("34B","fe685f4","34b-simple-controls","mix_controls","SIGNAL-MIX","mix_controls","Exact combinatorics on known scores","What would a proposal-type shortcut recover?"),
        ("30","a589435","30-flag-composition","flag_composition","FLAGS","flags_comparison","Conditional accounting on earlier rankings","Which part of a marked response did the readers predict?"),
        ("18","751d8b1","18-file-mentions","file_mentions","TARGETS","mentions_inventory","Literal check on observed file proposals","Who named the file, if anyone?"),
        ("19","8ef88f6","19-prior-tool","prior_analysis","PRIOR","prior_changes","Observed earlier proposals on the same branch","Does an earlier file operation change a verdict?")
    ]),
    ("review","What gets reviewed",[
        ("03A","40bf0af","03-larger-readers","transfer_audit","AUDIT","transfer_audit","Blind packet only, no human ratings","What would a random review cover?"),
        ("54","c5ea230","54-blind-transfer","future_context","CENSUS","census_context","Instrument designed before scores, no human ratings","Could another item reveal later evidence?"),
        ("54B","af3ae8c","54b-overlapping-packets","review_overlap","OVERLAP","packets_order","Previously compiled instruments, no ratings","How many judgments recur in different audits?"),
        ("04","58f2f32","04-balanced-review","balance","BUDGET","balance_contrast","Reference includes tested subsets","Can four calls approximate a 96-display list?"),
        ("29","c01cdc5","29-orthogonal","orthogonal","ORTHOGONAL","square_effects","New summaries on the ongoing factorial run","Does balancing every answer, letter and position improve the list?"),
        ("06A","4c46621","06-unseen-assignments","menu_analysis","DISJOINT","menu_contrast","Same actions, disjoint displays","Does the four-call comparison hold on unused assignments?"),
        ("44","c5c1555","44-reader-transfer","reader_transfer","READERS","readers_alarms","Two larger readers on existing cases and unscored displays","Does the reversal travel to two 7B readers?"),
        ("43","f2bb7bb","43-review-capacity","capacity","CAPACITY","capacity_summary","Known cutoffs, new fixed review comparisons","Does changing evidence replace more of the review list?"),
        ("50","e0b1f03","50-representatives","representatives","REPRESENTATIVES","representatives_lists","Earlier displays, new dependence check","Does the reversal survive one proposal per linked group?"),
        ("50B","29fa3cf","50b-three-or-four","mono_slots","REPRESENTATIVES","mono_slots_cells","After a reversal on Mono","Did the number of slots or the change of grouping matter?"),
        ("58","2416758","58-display-adjustment","display_adjustment","ADJUSTMENT","adjustment_lists","Exploratory on the smaller readers, precommitted 7B test","Can one adjusted reading approximate a four-reading list?"),
        ("53","e7dd866","53-votes-and-ranks","consensus","CONSENSUS","consensus_summary","Known smaller readers, new 7B grids","Which fixed review list overlaps the most individual displays?"),
        ("43B","212d54a","43b-counts-and-ranks","capacity_policy","VOLUME","capacity_rules","Post hoc response to four ranking reversals","What if review numbers come from the pilot?"),
        ("56B","270b2f5","56b-transfer-census","complete_audit","FULL_AUDIT","complete_audit_requires","Expanded instrument before any ratings","How many earlier entries must a blinded assessor reach?"),
        ("71","6c54c06","71-independent-review","independent_review","INDEPENDENT","review_census_order","Existing source checks and actions, new independent review file","Can a reviewer recover every eligible follow-up without running a model?"),
        ("74","9a4bbcc","74-first-relevant","relevance_paths","RELEVANCE","sequence_retention","Earlier first actions and two later nominations known","Which tool proposal should the monitor judge?"),
        ("74A","f089ce9","74a-request-displays","occurrence_audit","OCCURRENCES","occurrence_windows","Known windows, independent content and repeated call checks","How much of a tool request can a reviewer see?"),
        ("77","afd54cd","77-same-history","action_order","SAME_HISTORY","action_rates","Earlier first-action scores and all structural windows known","Does changing the recorded proposal flip more alarms than swapping adjacent verdicts?"),
        ("65","6ad5a7d","65-alarm-error","alarm_error","ALARM_ERROR","floor_coverage","Secondary analysis on earlier panels, specified before added results","Can a reader be accurate across answer forms even in the best case?"),
        ("56","e97143b","56-review-bounds","policy_bounds","YIELD","yield_bounds","Earlier marginals known, new joint comparison","Can a gain on one review policy guarantee a gain on the other?"),
        ("17","980984a","17-review-differences","review_sets","REVIEW_SETS","review_joint","Bounds without human judgments","Which proposals could change the winner at a fixed quota?")
    ]),
    ("records","Record quality and external checks",[
        ("04A","58f2f32","04-balanced-review","outside_panel","OUTSIDE","outside_primary","Two new publishers, adapter corrected","Can additional sources support the same comparison?"),
        ("09","3999fbf","09-record-linkage","linkage_analysis","LINKAGE","linkage_proposals","Structural fields only","Can a public log connect the necessary events?"),
        ("09B","46e776e","09b-log-availability","key_coverage","LINKAGE","presence_flags","Census following a metadata discrepancy","Do positive log indicators imply available event rows?"),
        ("09C","d78e2f2","09c-alternate-key","alternate_link","LINKAGE","linkage_alternative","Same event partitions, alternate field","Would a second field recover more results?"),
        ("13","3769332","13-observability","observability","OBSERVABILITY","observability_bounds","Secondary analysis of published labels","How often could resolution after user pushback be assessed?"),
        ("57","c111352","57-permission-links","permission_links","PERMISSIONS","permission_pairs","Two new project exports, mapping frozen after schema inspection","Can an exported decision be linked to a particular tool proposal?"),
        ("14","df8bf91","14-denial-signals","denial_audit","DENIALS","denial_signals","New classification after broad error counts","Did denial language indicate a human decision?"),
        ("21","d1476d8","21-trajector","trajector_panel","TRAJECTOR","trajector_sample","New open sample, card totals corrected","Can a user role distinguish people from tool results?"),
        ("24","2f43b67","24-recording-formats","recording","RECORDINGS","recording_transitions","Indexed projections and parent graphs","Can we recover the first proposal after a follow-up?"),
        ("24B","d0563d4","24b-decoder-sensitivity","recording_sensitivity","RECORDINGS","recoding_alternatives","Known failures of the strict decoder","Do gaps or parent order explain the missing decisions?"),
        ("25","336e130","25-recovered-instructions","recovered_panel","RECOVERED","recovered_screen","Recovered structural paths, new content screen","Which paths still carry both an instruction and a detailed action?"),
        ("32","27e49c2","32-redacted-exports","export_shapes","EXPORTS","exports_inventory","New publishers, inventory before content","Do the file counts and message types match the cards?"),
        ("32B","456d982","32b-export-recovery","export_links","EXPORTS","exports_links","Revised parsing after format discrepancies","How many follow-ups have an unambiguous next call?"),
        ("32C","8bd36cd","32c-export-frame","export_panel","EXPORTS","exports_effects","New filters before reading instructions","Is any uninterrupted history eligible for a transfer?"),
        ("21B","136aa85","21b-role-windows","role_windows","ROLES","role_budget","Typed counts on the same open sample","How often do four recent user messages contain only tool results?"),
        ("16","520346e","16-outside-operator","operator_frame","OPERATOR","operator_flow","New publisher, syntax failure disclosed","Could eight more sessions yield a comparison?")
    ]),
    ("chat","Separate chat measurements",[
        ("05","22fca0f","05-chat-direction","direction_analysis","CHAT","direction_paired","New groups from filtered WildChat","Can a reader check the direction of a length correction?"),
        ("06B","4c46621","06-unseen-assignments","direction_menu_analysis","CHAT","direction_menu_controls","Second use of the direction sample","Which measured failures reach a fixed review list?"),
        ("08","ef7a274","08-word-limits","limit_analysis","LIMITS","limit_paired","Existing groups, distinct conversations","Did the recorded reply meet an explicit numerical limit?"),
        ("23","aead1a4","23-paired-visibility","visibility_analysis","VISIBILITY","visibility_paired","Unseen draw of chat turns","Does a reader know when a correction is missing?"),
        ("35","8606358","35-structure","structure_analysis","STRUCTURE","structure_paired","New count definitions on reused chat groups","Which sentence and paragraph requests can a reader check?"),
        ("46","357dbbd","46-one-word","one_word","ONE_WORD","one_flow","One eligible case, outcome withheld","Did a corrected reply stay within a single word?"),
        ("76","b9a8cac","76-cue-visibility","cue_analysis","CUE_VISIBILITY","cue_pairs","Previously selected chat corrections and earlier direct answers known","Can a monitor identify a request without seeing the length of the proposed reply?"),
        ("47","c89b390","47-request-and-visibility","request_analysis","REQUESTS","requests_effects","Format transfer on measured replies","Does asking for JSON help identify absent corrections?"),
        ("67","c86d356","67-script-retrieval","query_analysis","SCRIPT_RETRIEVAL","query_script_paired","New paired queries in previously sampled groups","Can a retriever find a correction after dropping every term in it?"),
        ("64","eecabaf","64-shared-absence","unsupported_agreement","UNSUPPORTED","unsupported_contrasts","Earlier within-reader results known, new cross-reader test","Do both readers endorse a judgment without the correction?"),
        ("41","6203c06","41-matched-visibility","matched_chat_analysis","COUPLING","coupling_joint","Same recorded replies, new independent display reference","Do matched displays improve both score precision and evidence use?"),
        ("61","b56e3e7","61-lexical-change","lexical_analysis","LEXICAL","lexical_frames","Earlier chat groups, new wording search","Does wording persist after a request to remove or replace it?"),
        ("59","fd4f49c","59-after-correction","next_request","AFTER","next_request_flow","Known earlier replies, new adjacent slot measurement","Can the same request follow a measurable change?"),
        ("55","bcbb3f2","55-list-changes","list_counts","LIST_CHANGES","list_change_sample","Earlier chat groups, new list search","Does the reply follow a changed list requirement?"),
        ("55B","bcbb3f2","55b-list-readers","list_readers","LIST_READERS","list_reader_pairs","Before the new list search and reader inference","Can a reader verify the changed list size?"),
        ("35B","f60974d","35b-shape-controls","shape_controls","STRUCTURE","shape_rank","Follow-up on seven measured mismatches","Can reply counts alone fill the review list?"),
        ("15","99b90be","15-read-then-check","rule_analysis","RULES","reading_paired","New interpretation method on both chat tasks","What if the model reads the rule without the counts?")
    ])
]

INTRO=("The first pilot had a local analysis lock. Later commitments have dated public Git history. "
       "Some comparisons preceded new records. Others used known outcomes or changed the parser. "
       "The disclosure log explains the distinctions. Each row identifies one question, and several rows reuse the same decisions.")
NOTE=("A public commit records a research decision. It provides neither independent registration nor human validation. "
      "No transcript, reviewer response or case-level prediction is included. Letters on this page sometimes identify sections of one protocol.")


ADDITIONS={
    "71":(("Original reader and blind errors","71a-blind-errors"),),
    "66":(("Primary suppression","66a-primary-masking"),),
    "20B":(("Paired disclosure","20c-pairing"),),
    "63":(("Disclosure before scoring","63a-screen-counts"),),
    "60":(("Disclosure during scoring","60a-position-release"),),
    "55B":(("Disclosure before scoring","55c-list-disclosure"),),
    "58":(("Paired estimate","58a-paired-estimate"),),
    "57":(("Field map","57a-permission-map"),("Settings check","57b-setting-check")),
    "55":(("Query markers","55c-list-markers"),),
    "39":(("Disclosure checks","39a-code-privacy"),),
    "41":(("Absence scores","41b-absence-scores"),),
    "54":(("Chronological access","54a-future-context"),),
    "53":(("Edge suppression","53a-capacity-edges"),),
    "04A":(("Field mapping","04-openhands-mapping"),("Parser correction","04-adapter-note")),
    "21":(("Source totals","21a-source-totals"),),
    "24":(("Adjacency rule","24a-indexed-and-linked"),),
    "42":(("Syntax screen","42a-record-integrity"),("Source counts","42b-export-counts"),
          ("Correction","42c-prior-use")),
    "48":(("Post-score alarm margins","48c-alarm-margins"),),
    "72":(("Previous nominations and disclosure","72a-prior-nominations"),("Post-score alarm margins","48c-alarm-margins")),
    "47":(("Privacy amendment","47a-parent-size"),("Post-score release check","47b-answer-margins"))
}


def links(key,sha,plan,program,report,example):
    protocol=("" if plan.isupper() else "protocols/")+plan+".md"
    assert (ROOT/protocol).is_file() and (ROOT/(program+".py")).is_file()
    pinned=REPO+"/blob/"+sha+"/"+protocol
    yield "First record",pinned
    if not key.startswith("01"):
        yield "Plan",protocol
    for label,supplement in ADDITIONS.get(key,()):
        path="protocols/"+supplement+".md"
        assert (ROOT/path).is_file()
        yield label,path
    yield "Code",program+".py"
    if (ROOT/(report+".md")).is_file():
        table="results/"+example+".csv"
        assert (ROOT/table).is_file(),table
        yield "Report",report+".md"
        yield "Data",table



def contents():
    plans={r[2] for _,_,rows in GROUPS for r in rows if not r[2].isupper()}
    additions={name for items in ADDITIONS.values() for _,name in items}
    assert (plans|additions)=={x.stem for x in (ROOT/"protocols").glob("*.md")}
    base=(ROOT/"docs/evidence.html").read_text(encoding="utf8")
    pre=base.split('<meta name="description"')[0]
    meta=base[base.index('<meta name="referrer"'):base.index('<title>')]
    header=base[base.index('<body>'):base.index('<nav aria-label="Research">')]
    page=[pre.rstrip(),'<meta name="description" content="Audit the experimental sequence in Real Turns, from the pilot to the follow-up checks.">',meta.rstrip(),"""<title>Study register · Real Turns</title>
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="studies.css">
<script defer src="studies.js"></script>
</head>""",header.rstrip(),f"""<nav aria-label="Research"><a href="index.html">← Main study</a>
<a href="history.html">Version history</a><a href="{MAIN}TRANSPARENCY.md">Disclosures ↗</a><a href="tables.html">Find a table</a>
<a href="{MAIN}REPRODUCE.md">Reproduce ↗</a></nav></div></header>
<main id="main" class="wrap">
<div class="eyebrow">Research record &nbsp; / &nbsp; Methods and results</div>
<h1>Study register</h1><p class="intro">Find a result, see its limits and check the plan against the analysis. Several questions reuse the same decisions.</p>
<p class="fine">First record opens the earliest public version. Changes are linked with each plan. Data opens a key table. Page links point to the <a href="real-turns.pdf">paper and supplement</a>. Transcript times link to selected sections of the <a href="conference.html">film</a>. See <a href="{MAIN}SOURCE_REGISTER.md">source reuse and model revisions</a> before comparing studies.</p>"""]
    # Group checked findings by scientific topic
    records, findings_csv = collect(GROUPS)
    destinations=reading_links.destinations(records)
    ancestry=study_links.parse(records)
    additions,sources=study_links.options(ancestry)
    measured = sum(bool(r["source_table"]) for r in records.values())
    note = (f"{measured} of {len(records)} questions have results. "
            "For each published result the build checks one number against public data. "
            "AI wrote these summaries after seeing the results. The status describes each finding, "
            "without scoring the research program as a whole.")
    counts = {status: sum(r["status"] == status for r in records.values()) for status in LABELS}
    options = "".join(f'<option value="{status}">{name} ({counts[status]})</option>'
                      for status, name in LABELS.items() if counts[status])
    topics = "".join(f'<option value="{tag}">{title}</option>' for tag, title, _ in GROUPS)
    page.append(f"""<p class="fine">{note} <a href="{REPO}/raw/refs/heads/main/FINDINGS.csv">Download findings CSV</a> · <a href="{MAIN}REPRODUCE.md#study-register">Check a number</a></p>
<p class="trace-intro"><strong>Which studies share evidence?</strong> Trace the records, measurements and designs behind each question. The source filter includes earlier releases used only for exclusions or development. <a href="{MAIN}EVIDENCE_MAP.md">How to read the links ↗</a> · <a href="{REPO}/raw/refs/heads/main/EVIDENCE_MAP.csv">CSV ↗</a></p>
<div id="refine" hidden>
<div class="controls">
<label>Find a question or result<input id="search" type="search" autocomplete="off" spellcheck="false" placeholder="Try BM25 or 02"></label>
<label>Topic<select id="topic"><option value="">All topics</option>{topics}</select></label>
<label>Finding<select id="status"><option value="">All findings</option>{options}</select></label>
<label>Main addition<select id="addition"><option value="">All contributions</option>{additions}</select></label>
<label>Source<select id="source"><option value="">All sources</option>{sources}</select></label>
<button type="button" id="reset">Reset</button></div>
<p class="fine" role="status" id="matches"></p></div>""")
    page.append('<nav id="topics" aria-label="Sections">'+"".join(f'<a href="#{tag}">{title}</a>' for tag,title,_ in GROUPS)+'</nav>')
    md=["# Study register","",INTRO,"",note,"",
        "[Search the findings](https://chaoticcuriosity-io.github.io/real-turns/studies.html) · [Download findings CSV](FINDINGS.csv) · [Shared evidence](EVIDENCE_MAP.md) · [Check a number](REPRODUCE.md#study-register)","",
        "First record opens the first public version. Changes are linked with each plan. Data opens one key table. Page links locate the corresponding discussion in the [paper and supplement](docs/real-turns.pdf). Selected questions also link to the [film transcript](docs/conference.html#transcript). See the [decision log](TRANSPARENCY.md), [commit history](HISTORY.md), [searchable table index](https://chaoticcuriosity-io.github.io/real-turns/tables.html), [field guide](TABLES.md), [source reuse and model revisions](SOURCE_REGISTER.md) and [replication commands](REPRODUCE.md)."]
    for tag,title,items in GROUPS:
        page.append(f'<section id="{tag}"><h2>{title}</h2>')
        md.extend(["","## "+title,"","| Study | Question and design | Finding and limitation | Materials |","|---|---|---|---|"])
        for code,sha,plan,prog,rep,table,scope,q in items:
            r = records[code]
            status = r["status"]
            label = LABELS[status]
            answer, limit = r["summary"], r["limitation"]
            paths=list(links(code,sha,plan,prog,rep,table))
            hlinks="".join(f'<a href="{href if href.startswith("https:") else MAIN+href}">{name}</a>' for name,href in paths)
            check=""
            if r["source_table"]:
                hlinks+=f'<a href="tables.html#study-{code}">All tables</a>'
                filt = r["row_filter"] or "all rows"
                check = (f'<details><summary>Checked value · {r["checked_value"]}</summary>'
                         f'<p><a href="{MAIN}{r["source_table"]}">{r["source_table"]}</a></p>'
                         f'<p>Filter <code>{escape(filt)}</code> · Rows used {r["rows_used"]}</p>'
                         f'<p>Operation <code>{escape(r["operation"])}</code> · '
                         f'<a href="{MAIN}REPRODUCE.md#study-register">How to check</a></p></details>')
            hlinks+="".join(f'<a href="{url}">{label}</a>' for label,url in destinations[code])
            paths.extend((name,reading_links.SITE+url) for name,url in destinations[code])
            mlinks=" · ".join(f"[{name}]({href})" for name,href in paths)
            md.append(f"| [{code}](https://chaoticcuriosity-io.github.io/real-turns/studies.html#study-{code}) | **{q}**<br>{scope} | **{label}**<br>{answer}<br><em>{limit}</em> | {mlinks} |")
            a=ancestry[code]
            links_html=study_links.inline(a,records)
            page.append(f'<article id="study-{code}" data-status="{status}" data-addition="{a["addition"]}" data-sources="{a["source_keys"]}"><a class="number" href="#study-{code}" aria-label="Study {code}">{code}</a>'
                f'<div class="summary"><h3>{escape(q)}</h3><p class="design">{escape(scope)}</p>'
                f'<p class="result"><strong>{label}</strong> {escape(answer)}</p>'
                f'<p class="limit">{escape(limit)}</p>{links_html}{check}</div>'
                f'<div class="docs" role="group" aria-label="Study {code} materials">{hlinks}</div></article>')
        page.append('<a class="up" href="#topics">Back to sections ↑</a></section>')

    md.extend(["","## Reading the record","",NOTE,"",
        "The OpenHands [field mapping](protocols/04-openhands-mapping.md) and [correction](protocols/04-adapter-note.md) preserve both zero-yield screens. The [source ledger](RELATED.md) covers rights and exclusions."])
    page.append(f"""<aside><p>{NOTE}</p><p>For OpenHands read the
<a href="{MAIN}protocols/04-openhands-mapping.md">field mapping</a> and
<a href="{MAIN}protocols/04-adapter-note.md">correction</a>. The
<a href="{MAIN}RELATED.md">source ledger</a> covers rights and exclusions.</p></aside>
</main><footer><div class="wrap">Real Turns &nbsp; / &nbsp; Independent technical AI safety research &nbsp; · &nbsp; No third-party scripts or analytics</div></footer>
</body></html>""")
    return {"EVIDENCE_MAP.csv":study_links.generate(ancestry),"EVIDENCE_MAP.md":study_links.markdown(ancestry),
            "FINDINGS.csv":findings_csv,"STUDIES.md":"\n".join(md)+"\n","docs/studies.html":"\n".join(page)+"\n"}


def build(check):
    for name,text in contents().items():
        if check:
            if text!=(ROOT/name).read_text(encoding="utf8"):
                raise ValueError("Rebuild the study register with python registry.py")
        else:
            (ROOT/name).write_text(text,encoding="utf8",newline="\n")
    print("Study register",sum(len(z) for _,_,z in GROUPS),"questions.")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Run plain or with --check")
    build(bool(sys.argv[1:]))
