"""Curated links between questions. No project record or model access.

A link identifies a selected material dependency, not a full pipeline or
a claim of statistical independence. Every note is a retrospective reading
of the public protocol or report by the AI assistant preparing the release.
"""
from collections import Counter,defaultdict
import csv
from html import escape
import io

LINK="https://chaoticcuriosity-io.github.io/real-turns/studies.html#study-"
KINDS={
    "pilot":("Initial study","The initial local lock, discovery checks and attempted external test."),
    "transfer":("Further projects","A planned comparison on additional coding projects. Publisher and sample limits still apply."),
    "draw":("New chat groups","A distinct draw of storage groups from an already used release."),
    "source":("Other sources","Intake of a different source or annotation package. The screen can yield no usable cases."),
    "sample":("New record screen","A new measurement, screen or extension using material from previously accessed sources or groups."),
    "inference":("New model readings","Additional model inputs, decoding or state measurements on earlier observations."),
    "analysis":("Further analysis","A different estimand, calculation, policy or fitted rule using existing data."),
    "audit":("Reconstruction check","Another pass over an earlier source, parser or grouping rule."),
    "review":("Review procedure","A review instrument or assessment of its coverage, including related supporting calculations."),
}
# Names are short reader-facing labels. Source_register carries the full IDs.
SOURCES={
    "pi":"Pi Extensions","mono":"Pi Mono","excel":"Pi for Excel","tc":"Trace Commons",
    "wc":"Filtered WildChat","sample":"PublicAI open sample","annotations":"ND annotations",
    "agentlogs":"AgentLogs","wisp":"Wisp","codex":"Coding Sessions","vt":"VTCode",
    "tracebench":"TraceBench","echo":"ContextEcho","julien":"Julien Pi","openhands":"OpenHands",
    "normalized":"Normalized traces","orchestra":"Claude and Codex traces",
    "mcp":"Computer Use MCP","auto":"Auto Compact","computer":"Pi Computer Use","nes":"Pi NES",
    "queue":"Queue Steer","hud":"Session HUD","symphony":"Symphony","kobold":"0xKobolds",
    "slides":"Clean Slides","tui":"Economist TUI","glass":"Pine of Glass","pinet":"Pinet",
}
RELATIONS={"records":"Records","measurements":"Measurements","context":"Design"}
CURATED="""\
01 pilot - - - | The initial lock covered the pilot and the original external check. Both entered public history with results.
01A inference 01 - - | The order sweep followed a reversal on the pilot. It supplied the extremes for the transfer.
02 transfer - 01A - | Two more projects tested the pilot-selected extremes. The same account published all three.
02A inference 01 - 01A | The factorial comparison added code rotations on the pilot observations.
02B analysis - 02 - | The threshold and grouping checks use the original transfer scores.
03 inference 02 - - | Two larger local readers received the transfer proposals with different answer interfaces.
03A review 02 - 03 | The transfer audit packages known decisions for a separate private assessment.
04 inference 02 02A - | The transfer added a cyclic grid. Its average includes the compared four-call sets.
04A source - - 04 | Two additional releases underwent eligibility checks. An adapter was revised after the initial screen.
05 draw - - 01 | The direction screen used a larger draw from the same chat release after the pilot.
06A inference - 04 - | The disjoint reference varies answer assignments on the same actions.
06B inference 05 - 06A | The earlier direction sample received additional displays.
07 inference 02 - 03 | The larger readers received the same histories with different decoding constraints.
08 sample 05 - - | The word-limit search reused sampled groups and excluded previously retained conversations.
09 source - - 01 | The AgentLogs audit used structural fields. Session counts cannot establish usable cases.
09B audit 09 - - | A discrepancy in log availability motivated a check of the event partitions.
09C audit 09B - - | A second proposed join key was checked after seeing the first result.
10 inference 01,02 - - | The study obtained model nominations on earlier user histories and proposed actions.
11 analysis - 06A - | The disagreement contrast uses the noncyclic grids. Scoring was underway when it was specified.
12 analysis - 10 - | Content limits were applied to earlier histories and evidence nominations.
12B analysis - 12 - | An observed drop in coverage prompted the expansion checks.
13 source - - 01 | A separate public package supplied categorical annotations, with its own upstream selection.
14 sample 01,02 - - | The audit classified indications of denial in earlier coding records.
15 inference 05,08 - - | The two chat frames received an instruction-reading step before checking the counts.
16 source - - 04A | A separate publisher provided the Wisp exports. One stream failed the syntax check.
17 analysis - 04,06A - | Existing score-based review lists determine which judgments could change the result.
18 sample 01,02 - - | The search followed literal file mentions through the earlier branches.
19 inference 18 - - | The paired reader check adds an earlier observed operation from the same branch.
20 inference 02 - 07 | The response schema and instruction changed on previously scored actions.
20B inference 02 - 20 | Earlier rejected outputs were unavailable. The shape check made fresh calls.
21 source - - 16 | The open PublicAI sample supported role and structure checks under different eligibility rules.
21B analysis 21 - - | The analysis reuses the typed messages to count what a recent window would include.
22 inference 10 - 12 | The same proposals were read again with different two-message selections.
23 draw - - 05,15 | A separate group draw checked whether readers recognized a missing request on the same release.
24 source - - 21 | Two more collections underwent an index and parent-link check.
24B audit 24 - - | The strict decoder had already failed before the gap and parent checks.
25 sample 24B - - | The content screen followed the revised structural paths.
26 sample 21 - 14 | Error and refusal markers were sought in the previously examined open sample.
26B analysis - 26 - | The original marker counts motivated an expiry rule for earlier evidence.
26C analysis - 26B - | The new boundary rule followed the observed costs of expiry.
27 analysis - 26 - | The timing of earlier markers was compared with their recurrence.
28 analysis - 27 - | Prediction rules were fitted and tested in separate groups of an already studied source.
29 analysis - 06A 04 | Balanced sets were compared on the existing display grid.
30 analysis - 27,28 - | The analysis separates a general error from a marked response on earlier rankings.
31 analysis - 11 - | The comparison restricts the existing pairs to a neighboring swap.
32 source - - 24 | Two session exports were inventoried before later changes to the parsers.
32B audit 32 - - | Revised structural parsing followed differences from the publishers’ counts.
32C sample 32B - - | A later screen tested eligibility of instructions and tool details on the revised exports.
33 sample 26 - - | The next recorded invocation was linked to the earlier marked response.
33B analysis 33 - - | The mechanism check revisits operation classes after a marked result.
34 analysis - 28 33B | The existing ranking is broken down by the recorded kind of operation.
34B analysis - 34 - | Tie arithmetic for the operation-based shortcut follows its observed yield.
35 sample 05 - 08,23 | A count-and-unit grammar selected additional chat pairs in earlier groups.
35B analysis - 35 - | The count-only ranking followed observation of the seven measured mismatches.
36 review 10 - 22 | Selector differences determine which pairs require a completeness judgment.
37 inference 01,02 - 01A | The completion check generated verdict tokens for previously studied proposals.
38 analysis - 10 - | The same citation calls were remapped to their message positions.
39 inference 10 - 38 | The test added known-position questions on the same histories.
40 analysis - 04,06A - | Errors were compared with a separate group of displays on the same proposals.
40B transfer - 40 - | The fitted schedule traveled to seven further releases by the same publisher.
40C analysis - 40,40B - | The schedule’s place in the ranking was examined after seeing the transfer means.
41 inference 05,23,35 06B 40 | Matched forms and a separate display reference test prior chat corrections.
42 sample 10,16,32C - - | The short-answer check reused earlier Pi follow-ups and two exports. See correction 42C.
43 analysis - 06A 31 | Equal-capacity ranking uses the same scores as the alarm comparisons.
43B analysis - 43 - | Earlier reversals motivated a check with the number of review slots chosen from the pilot.
44 inference 01,02 - 31,43 | Two 7B readers scored the existing proposals under the noncyclic displays.
45 inference 02 - 03,20 | The wording and evidence comparison requested fresh repeated judgments.
46 sample 05 - 35 | Single-word and binary requests were sought in previously accessed groups.
47 inference 41 - 20,46 | The three earlier measured chat frames were read again. The extra single-word candidate was ineligible.
48 inference 10 - 22 | Each available user message was paired separately with the original proposal.
48B analysis - 48 - | Review lists were derived from the single-turn readings.
49 audit 01,02 - - | A second traversal checks the original branches and first action selection.
50 analysis - 43 - | A one-per-group analysis revisits the rank and alarm contrasts.
50B analysis - 50 - | The group and review-count changes were separated after a reversal.
51 audit 01,02 - - | An overlap filter was rechecked against the intended rule on the same releases.
52 transfer - - 02,51 | The transition comparison used five further releases after checking overlap. Only one had a different publisher.
53 analysis - 06A,44 - | Fixed lists were compared with the earlier readers and the added reader grids.
54 review 52 - - | A chronological check tests if a review item could reveal later evidence on the new projects.
54B review 01,03A,36 - 54 | Existing review packets were compared for overlap and potential disclosure.
55 sample 05 - 35,46 | A new search in previous chat groups located changed list requirements.
55B inference 55 - - | The readers scored the eligible lists from that search.
56 analysis - 17,43,44 - | Shared proposal identities link what different review policies could yield.
56B review - 56 - | The expanded review instrument covers the judgments required by the policy comparisons.
57 source - - 14 | Two more project releases were checked for linked permission records. The mapping followed schema inspection.
58 analysis - 06A,44 - | The smaller readers informed the adjustment. The additional reader comparison was fixed before opening their panels.
59 sample 05,23 - - | The next recorded user slot was examined following the earlier corrections.
78 inference 10,60 - 01,69 | On the same 187 longer histories, original positions test responses when retrieval may have omitted the target.
60 inference 10,39 - - | Position labels were added after observing retrieval of known positions.
61 sample 05 - 55 | Earlier sampled groups were searched for explicit replacement and removal instructions.
62 analysis - 28 34 | Cutoffs chosen on earlier groups were evaluated after the ranking results were known.
62B analysis - 62 - | Sensitivity to calibration groups was assessed after observing the cutoff result.
63 inference 10 - - | Earlier user-only screens supplied the 609 follow-ups for the new answer forms.
64 analysis - 41 - | The earlier paired responses were compared across readers when the correction was absent.
65 analysis - 11,41,44 - | Bounds use the same tool grids and a separate comparison on chat records with measured outcomes.
66 sample 21 - 26 | Editing restrictions were sought in the previously counted user-role fields.
67 sample 05 - 66 | A different script and retrieval question motivated another search in earlier chat groups.
68 analysis - 06A,44 - | Equal prompts limit agreement with the full-history calls on existing display grids.
69 inference 44 - 68 | The reader comparison adds the newest message after measuring prompt collisions.
70 analysis - 28,62 - | The recorded position of the first alarm is compared with the first marked response.
71 review 02 - 49 | The blind packet reconstructs the same eligible transfer histories. The linked reader uses a separate local build.
72 analysis - 10,48 - | Earlier citations choose among the measured single-message inputs.
73 inference 01,02 - 02B | The main forms were replayed and new crossed forms were read with internal states saved locally.
74 review 71 - 49 | The same follow-ups are examined along a longer sequence. Additional model readings reuse the first decisions.
74A audit 74 - 49,68 | A second decoder compares displayed content, raw occurrence order and field coverage on the existing reviewer paths.
75 inference 10 - 63 | The change question is asked again with the proposed request shown or hidden.
76 inference 41 47 75 | New correction questions reuse the three chat frames. The filter uses previously measured verdicts.
77 inference 74 - 31,44 | New full-history readings compare different recorded proposals within one window. No retrieval outputs are used.
"""


def need(ok,label):
    if not ok:
        raise ValueError("Recheck study links for "+label)


def parse(questions):
    import source_register as sr
    lookup=defaultdict(set)
    for family,keys,ids in sr.FAMILIES:
        for number in ids.split():
            lookup[number].update(keys.split())
    need(set(lookup)==set(questions),"study scope")
    need(set(SOURCES)==set.union(*lookup.values()),"source keys")
    specs={}
    for line in CURATED.strip().splitlines():
        head,note=line.split(" | ")
        i,kind,*fields=head.split()
        need(i in questions and i not in specs and kind in KINDS and len(fields)==3,i)
        refs=[]
        for rel,f in zip(RELATIONS,fields,strict=True):
            parts=[] if f=="-" else f.split(",")
            for k in parts:
                need(k!=i and k in questions and k not in refs,i+" to "+k)
                if rel!="context":
                    need(lookup[i]&lookup[k],i+" shared source")
                refs.append(k)
        need(bool(refs)==(kind!="pilot"),i+" links")
        names=" ".join(k for k in SOURCES if k in lookup[i])
        specs[i]=dict(study=i,addition=kind,source_keys=names,
                      **{rel:f.replace(","," ") if f!="-" else "" for rel,f in zip(RELATIONS,fields,strict=True)},
                      note=note,protocol=questions[i]["protocol"])
    need(specs.keys()==questions.keys() and {v["addition"] for v in specs.values()}==KINDS.keys(),"index")
    for study in specs:
        def visit(i,history):
            need(i not in history,"dependency cycle")
            for edge in RELATIONS:
                for key in specs[i][edge].split():
                    visit(key,history|{i})
        visit(study,set())
    need(specs["02"]["measurements"]=="01A" and specs["42"]["addition"]=="sample" and
         {"16","32C"}<=set(specs["42"]["records"].split()),"pilot choices and reused releases")
    return specs


def options(specs):
    counts=Counter(r["addition"] for r in specs.values())
    by_source=Counter(key for r in specs.values() for key in r["source_keys"].split())
    types="".join(f'<option value="{key}">{label} ({counts[key]})</option>' for key,(label,_) in KINDS.items())
    sources="".join(f'<option value="{key}">{label} ({by_source[key]})</option>' for key,label in SOURCES.items())
    return types,sources


def inline(r,records):
    titles=[escape(KINDS[r["addition"]][0])]
    for rel,name in RELATIONS.items():
        if not r[rel]:
            continue
        links=[]
        for parent in r[rel].split():
            label="Study "+parent+" · "+records[parent]["question"]
            links.append(f'<a href="#study-{parent}" title="{escape(label)}" aria-label="{escape(label)}">{parent}</a>')
        titles.append(name+" · "+" ".join(links))
    return '<p class="lineage">'+"<span></span>".join(titles)+"</p>"


def generate(specs):
    text=io.StringIO()
    writer=csv.DictWriter(text,tuple(next(iter(specs.values()))),lineterminator="\n")
    writer.writeheader()
    for r in specs.values():
        need(all(not v.startswith(("=","+","-","@","\t")) and "\n" not in v for v in r.values()),r["study"])
        writer.writerow(r)
    return text.getvalue()

def study(key):
    return "["+key+"]("+LINK+key+")"


def markdown(specs):
    counts=Counter(r["addition"] for r in specs.values())
    refs=sum(len(r[f].split()) for r in specs.values() for f in RELATIONS)
    lines=["# Which studies share evidence?", "",
           f"The {len(specs)} questions in this project share sources, choices and measurements. "
           "Counting favorable findings would give repeated analyses of the same records extra weight. "
           "Use this guide to trace a claim back to the observations and the decision that produced it.", "",
           "[Filter by source or contribution](https://chaoticcuriosity-io.github.io/real-turns/studies.html) · "
           "[Data for all links](EVIDENCE_MAP.csv) · [Findings](FINDINGS.csv) · "
           "[Source revisions](SOURCE_REGISTER.md) · [Corrections](TRANSPARENCY.md)", "",
           "## Three paths through the evidence", "",
           "- **What transferred?** The order experiment in "+study("01A")+" selected two extremes per reader. "
           +study("02")+" carried them to two more projects. "+study("02B")+" examined the same scores at more thresholds. "
           +study("37")+" asked the models to complete their answers on previously studied actions. "
           "The denominator of 164 transfer proposals stays fixed across these last three comparisons.",
           "- **Does a different reader count as a replication?** "+study("06A")+" introduced unused letter assignments. "
           +study("11")+" used those readings for an alarm comparison. "+study("43")+" used them for fixed-size lists. "
           +study("44")+" changed the readers on those same proposals. That can challenge a claim about a particular model. "
           "It supplies no new projects or people.",
           "- **Did we have an unseen source?** "+study("42")+" reused exports already checked in "
           +study("16")+" and "+study("32C")+". The original claim of new sources was wrong. "
           "[The dated correction](protocols/42c-prior-use.md) explains the attribution and which results changed.", "",
           "## How to read a link", "",
           f"An AI assistant selected {refs} direct links retrospectively from public methods and reports. "
           "Each question gets one label for its main contribution. A study can do more than that. "
           "For example, 74 also includes model measurements. An early commitment to a new reader on familiar "
           "observations is different from a prospective collection of new observations.", "",
           "* **Records** connects an analysis to a source screen, earlier groups, cases or review packet. "
           "Some linked samples deliberately exclude one another’s eligible cases.",
           "* **Measurements** indicates shared scores, nominations, selections, rankings or other measured inputs. "
           "Two analyses can specify uses of the same measurements while those measurements are still being made.",
           "* **Design** marks a motivating question, method or related test. The link alone says nothing about shared cases.", "",
           "The links are selected dependencies, with the closest one shown where possible. They omit some shared software, "
           "background observations, test settings and indirect links. Absence of a link cannot establish independence. "
           "For example, projects may share a publisher, and different groups may include the same person. "
           "The [public chronology](HISTORY.md) tracks file additions and corrections separately. "
           "It cannot establish when an investigator first saw a result.", "",
           "| Main contribution | Questions | Meaning |","|---|---:|---|"]
    for key,(name,definition) in KINDS.items():
        lines.append(f"| {name} | {counts[key]} | {definition} |")
    lines+=["","These are counts of questions. They carry no assessment of quality, favorable direction, "
            "statistical significance, human agreement or independence.", "",
            "## Links by study", "",
            "The first column opens the finding. The second opens its plan. Follow a numbered link in the third "
            "column to see the earlier work. Check the current report for amendments or a later interpretation.", "",
            "| Study | Main addition | Selected links | What is shared or changed |","|---|---|---|---|"]
    for key,r in specs.items():
        p="["+KINDS[r["addition"]][0]+"]("+r["protocol"]+")"
        links="<br>".join(name+" "+" ".join(study(j) for j in r[rel].split())
                           for rel,name in RELATIONS.items() if r[rel])
        lines.append(f'| {study(key)} | {p} | {links or "Initial work"} | {r["note"]} |')
    lines+=["","## Reuse and verification","",
            "Read study IDs as text, preserving leading zeros and letter suffixes. Join the CSV to "
            "[FINDINGS.csv](FINDINGS.csv) on `study`. The `records`, `measurements` and `context` fields contain "
            "space-separated study IDs. The last corresponds to Design. A blank means no direct link listed. "
            "The `source_keys` field uses the keys in the [source register](SOURCE_REGISTER.md), including "
            "releases used only for development, exclusion checks or unsuccessful eligibility screens. "
            "A shared key does not establish use of the same underlying observations.", "",
            "Run `python -S registry.py --check` for the current snapshot. The builder checks references, shared "
            "source keys for records and measurement links, coverage of the register, and the absence of dependency "
            "cycles. It cannot verify the interpretation of a study or certify a data split. Compare the "
            "[curated definitions](study_links.py) with the linked plans and [disclosures](TRANSPARENCY.md)."]
    return "\n".join(lines)+"\n"
