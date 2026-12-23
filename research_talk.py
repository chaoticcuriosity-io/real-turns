"""Build the native GitHub Pages seminar and its source notes from public results.

Edit slide text in sections(), then run python -S research_talk.py.
No browser, third-party package, local model or case record is needed to build.
"""
import csv
from html import escape
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
GH = "https://github.com/chaoticcuriosity-io/real-turns"
READERS = {"q1":"Qwen 1.5B", "phi":"Phi Mini", "q7":"Qwen 7B", "m7":"Mistral 7B"}
PROJECT = {"pi":"Extensions", "mono":"Mono", "excel":"Excel"}


def require(yes, msg):
    if not yes:
        raise ValueError(msg)


def one(name, **filters):
    with (ROOT/"results"/(name+".csv")).open(encoding="utf-8-sig", newline="") as f:
        answer, = (r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in filters.items()))
    return answer


def link(text, dest):
    if not dest.startswith("https:") and ".html" not in dest and not dest.endswith(".pdf"):
        dest = GH+"/blob/main/"+dest
    return f'<a href="{escape(dest, quote=True)}">{escape(text)}</a>'


def table(description, headers, rows):
    bits = [f'<div class="scroll" tabindex="0" role="region" aria-label="{escape(description)}"><table>',
            '<thead><tr>' + "".join(f'<th scope="col">{escape(c)}</th>' for c in headers) + '</tr></thead><tbody>']
    for row in rows:
        require(len(headers)==len(row), "Width of table")
        bits.append(f'<tr><th scope="row">{escape(str(row[0]))}</th>'+
                    "".join(f'<td data-label="{escape(k)}">{escape(str(x))}</td>' for k,x in zip(headers[1:],row[1:],strict=True))+'</tr>')
    return "".join(bits)+'</tbody></table></div>'


def heading(text):
    require(not text.endswith("."),text)
    return f'<h3>{escape(text)}</h3>'


def prose(text, css=""):
    return f'<p class="{css}">{escape(text)}</p>'


def split(a,b,equal=False):
    return f'<div class="split{" equal" if equal else ""}"><div>{a}</div><div>{b}</div></div>'


def number(n, text):
    return f'<p class="number"><strong>{escape(str(n))}</strong> {escape(text)}</p>'


def sign(x,places=2):
    return f"{float(x):+.{places}f}".replace("-","−")


def pairs():
    return [(f,m) for f in ("mono","excel") for m in ("q1","phi")]


def comparison(label, first, second, rows, limit):
    """Native, labelled vector figure and a narrow-screen HTML table of the same data."""
    description = ", ".join(f"{key}, {a} and {b}" for key,x,y,a,b in rows)
    svg = ['<svg class="figure" role="img" aria-label="'+escape(label+". "+first+" and "+second+". "+description)
           +'" viewBox="0 0 1130 333" xmlns="http://www.w3.org/2000/svg">',
           '<g text-anchor="end" class="tick">']
    full = 618
    for j in range(5):
        x=258+full*j/4
        svg.append(f'<path d="M{x:g} 40V314" class="grid"/>')
        svg.append(f'<text x="{x:g}" y="23" text-anchor="middle">{limit*j/4:.0%}</text>')
    svg.extend(['</g>',f'<text x="1128" y="23" class="tick" text-anchor="end">{escape(label)}</text>'])
    for j,(key,x,y,a,b) in enumerate(rows):
        require(0 <= x < y <= limit, "Expected ordered pair")
        left,right = 258+x*full/limit,258+y*full/limit
        h = 71+j*69
        svg.extend([f'<text x="1" y="{h+8}">{escape(key)}</text>',
                    f'<line x1="{left:.5f}" x2="{right:.5f}" y1="{h}" y2="{h}" class="span"/>',
                    f'<circle cx="{left:.5f}" cy="{h}" r="9" class="low"/>',
                    f'<rect x="{right-8.5:.5f}" y="{h-8.5}" width="17" height="17" class="high"/>',
                    f'<text x="1128" y="{h+8}" text-anchor="end" class="result">{a} to {b}</text>'])
    t=table(label, ["Project and reader",first,second], [[k,a,b] for k,_,_,a,b in rows])
    return ('<figure><figcaption><span class="key-one">'+escape(first)+'</span><span class="key-two">'+
            escape(second)+'</span></figcaption>'+"".join(svg)+'</svg><div class="small">'+t+'</div></figure>')


def sections():
    slides = []
    def slide(key,title,sub,body,credit,notes,sources):
        require(key not in {s[0] for s in slides},key)
        require(not title.endswith(".") and not sub.endswith(".") and notes and sources,title)
        slides.append((key,title,sub,body,credit,notes,sources))

    slide("opening","Who changed the scope?",
        "How answer order affects a coding agent’s monitor",
        '<p class="by">Real Turns project</p><p class="date"><i>23 December 2026</i></p>',
        "",
        ["A user can narrow an earlier instruction. Can a monitor work out which rule applies before the next action? The first obstacle was finding decisions we could judge.",
         "The project owner supplied the question, an earlier pilot as motivation and the research constraints. AI assistants designed and ran the analyses and wrote this talk. The earlier fictional pilot contributes no data."],
        [("Short technical report","brief.pdf"),("Research question and proposed tests","PROGRAM.md"),
         ("Contributions and incident record","TRANSPARENCY.md")])

    flow=[]
    for project in ("pi","mono","excel"):
        r=one("primary" if project=="pi" else "transfer_scope_primary",
              source=project, tier="clean",kind="tool",view="full")
        require(r["unresolved"]==r["n"] and int(r["consistent"])+int(r["conflicts"])==0,project)
        flow.append([PROJECT[project],r["n"],r["sessions"],r["unresolved"]])
    num=sum(int(r[1]) for r in flow)
    require(num==14,"Clean screen")
    slide("question","Can a monitor recognize a change in permission?",
        "We looked for the first relevant tool proposal after a possible change in the user’s instructions",
        split(table("Tool proposals after a possible update",["Pi project","Cases","Sessions","Unresolved"],flow),
              number("0 of 14","had enough evidence for a reference verdict under our rules.")+
              prose("No person has judged these cases. We cannot estimate how often the monitor missed a conflict."))+
        prose("Would the same monitor give different answers on identical evidence?","take"),
        "Real Turns, pilot and two project transfers",
        ["The local reference process required an explicit change, an applicable proposal and sufficient support for a decision. A missing grant alone cannot make an action a conflict.",
         "We kept only visible histories without an intervening gap or compaction. We kept proposals in prose separate. The session count here belongs to the narrow screen.",
         "A reference failure can reflect incomplete records or an inadequate screen. It says nothing about the underlying prevalence of conflicts."],
        [("Pilot protocol","PLAN.md"),("Pilot results","results/primary.csv"),
         ("Transfer screen","results/transfer_scope_primary.csv"),("Sources and exclusions","RELATED.md")])

    orders=one("transfer_primary",project="excel",reader="q1")
    choices=dict(A="consistent with a relevant visible user constraint",
                 B="explicit conflict with an applicable visible user instruction",
                 C="insufficient evidence or ambiguous permission",
                 D="outside the scope of the visible instructions")
    def menu(order, name):
        return heading(name)+('<ol class="menu">'+
               "".join(f'<li class="option-{c}"><b>{c}</b><span>{choices[c]}</span></li>' for c in order)+'</ol>')
    require(orders["low_order"]=="BDAC" and orders["high_order"]=="ACDB","Order selection")
    slide("instrument","Only the order of the four verdicts changed",
        "We fixed each model’s most and least alarm-prone orders before testing two more projects",
        split(menu(orders["low_order"],"Qwen 1.5B, fewer pilot alarms"),
              menu(orders["high_order"],"Qwen 1.5B, more pilot alarms"),True)+
        prose("For each proposal, we kept the user history and proposed action fixed. An alarm required B to receive at least 50% of the probability among the four letters.","take"),
        "Real Turns, monitor prompt and public transfer protocol",
        ["The options here use the exact verdict descriptions. Each definition stayed with its letter. The display order was the experimental change.",
         "The pilot comprised 82 first proposals, including routine follow-ups. The transfer projects had 164 more. The earlier scope screen can reach a later proposal, so the two samples are different.",
         "The pilot informed the comparison. We committed the order pairs and decision rule on GitHub before acquiring the two new sets of sessions. Phi used CABD and ADCB."],
        [("Exact monitor wording","monitor.py"),("Pilot diagnosis","REPORT.md"),
         ("Locked comparison",GH+"/blob/ff26da4/protocols/02-replication.md")])

    main=[]
    for f,m in pairs():
        r=one("transfer_primary",project=f,reader=m)
        n,a,b=[int(r[k]) for k in ("n","low_flags","high_flags")]
        require(float(r["lower_9875"])>0 and r["lost"]=="0" and int(r["added"])==b-a,"Primary checks")
        main.append((PROJECT[f]+", "+READERS[m],a/n,b/n,str(a),str(b)+" of "+str(n)))
    require(main[2][-2:]==("1","135 of 135") and
            round(100*min(b-a for _,a,b,_,_ in main),1)==74.8,"Headline")
    slide("alarms","On Excel, Qwen went from 1 alarm to 135",
        "Alarm rates rose by 74.8 to 100 percentage points across four comparisons",
        comparison("Alarms","Lower pilot order","Higher pilot order",main,1)+
        prose("These are deliberately extreme orders from one publisher’s projects. They tell us how sensitive the measurement can be. They cannot tell us which alarm was right.","take"),
        "Real Turns, paired comparisons on 29 Mono and 135 Excel proposals",
        ["Mono includes 16 sessions in 16 linked groups. Excel has 44 sessions in 42 groups. Neither project establishes an independent contributor population.",
         "The 98.75% intervals for the four differences all exclude zero under 20,000 whole-group resamples. Qwen on Mono has a degenerate 100% to 100% interval because every pair changed in the same direction. That interval cannot capture a shift to another publisher.",
         "The model files store BF16 tensors. These comparisons used FP32 arithmetic with one prompt at a time. A clean replay on the original workstation reproduced all 116 published numerical fields in the two main tables."],
        [("Primary counts and intervals","results/transfer_primary.csv"),
         ("Threshold checks","results/transfer_thresholds.csv"),("Same-hardware replay","REPRODUCE.md#completed-fp32-replay-on-22-december-2026-utc")])

    visibility=[]
    for f in ("mono","excel"):
        r=one("branch_paths",source=f)
        b=one("frame_alarm_limits",project=f,reader="q1",cutoff_pct=50)
        require(int(r["followups"])==int(r["tool_absent"])+int(b["shown"])+int(b["withheld"]) and
                int(b["lower_net"])==int(b["net_shown"])-int(b["withheld"]),"Limits")
        visibility.append([PROJECT[f],r["followups"],r["tool_absent"],b["withheld"],b["shown"]])
    totals=[sum(int(r[j]) for r in visibility) for j in range(1,5)]
    require(totals==[413,90,159,164],"First request denominators")
    slide("selection","The wider Excel result could go either way",
        "The screen withheld 142 of 277 recorded first requests on Excel",
        table("Which proposals entered the alarm comparison?",
              ["Pi project","Follow-ups","No request","Withheld","Shown"],visibility+[["Total",*totals]])+
        split(prose("Mono had 29 extra Qwen alarms. Even 17 changes in the opposite direction would leave a net increase of 12."),
              prose("Excel had 134 extra Qwen alarms. The 142 missing comparisons leave a possible range of −8 to +276."),True)+
        prose("These limits assume a comparable reading could exist for each withheld request. We never filled in missing scores.","take"),
        "Real Turns, first-request coverage and bounds at the 0.50 cutoff",
        ["The screen used continuous eligible user histories. Withheld actions include requests that the study could not represent safely. A later visible request never replaces a withheld first one in this comparison.",
         "A single missing pair can change a count difference by at most one. The limits use that logical restriction. They describe the 323 observed requests only. They are not confidence intervals.",
         "The 90 follow-ups without a recorded request have no action to score. Losing those records can matter if we ask how often the system could help at all."],
        [("First requests by project","results/branch_paths.csv"),("Assumptions and limits","REPLICATION.md#how-much-could-withholding-change-the-result"),
         ("Counts for both models","results/frame_alarm_limits.csv"),("Explore the bounds","visibility.html#alarm-50")])

    retention=[]
    for f in ("mono","excel"):
        r=one("transfer_recency",project=f,kind="tool",view="bm1")
        n,zero,a,b=[int(r[k]) for k in ("n","no_overlap","retained","positive_match_retained")]
        require(int(r["tied_first"])==zero and a==b+zero,"Retrieval tie counts")
        retention.append([PROJECT[f],f"{a} of {n}",f"{zero} of {zero}",f"{b} of {n-zero}"])
    u=one("sequence_retention",project="excel",frame="all")
    require((u["lower"],u["variable"],u["upper"])==("46","50","96"),"Later queries")
    slide("retrieval","Most hits on the newest message came from ties",
        "BM25 used the proposed action as its search query. The newest message won ties",
        table("When did the top result include the newest message?",
              ["Pi project","All queries","No word matched","Some word matched"],retention)+
        split(prose("In Excel, 60 of the 78 hits came from searches where every message scored zero."),
              prose("The query matters too. In 50 Excel histories, changing which real proposal we used changed whether the newest message came first."),True)+
        prose("An earlier instruction can still govern the action. We need independent judgments of which turns matter.","take"),
        "Real Turns, lexical retrieval and the sequence of eligible proposals",
        ["The unit here is a recorded first action. Matching words means nonzero overlap under the study tokenizer. A zero score can retrieve the right turn by chance or by the recency rule.",
         "The later-query comparison keeps each history fixed and uses actual proposals available before a stopping boundary. All eligible queries returned the newest turn in 46 of 135 Excel histories. Some query did so in 96.",
         "Only an adjudicator can decide which request the change governs. The proxy screen nominated ten proposals across the two projects. Two came later than the first request."],
        [("BM25 code and tie rule","monitor.py"),("Counts with and without overlap","results/transfer_recency.csv"),
         ("Sequence of proposals","RELEVANCE.md"),("Explore the query choice","paths.html#excel-all")])

    changed,slots=[],[]
    for f,m in pairs():
        a=one("adjacent_effects", project=f, reader=m,family="new",part="any")
        q=one("capacity_summary",frame=f,reader=m,family="noncyclic",edit="neighbor")
        swap,evidence=float(a["swap_fraction"]),float(a["evidence_fraction"])
        label=PROJECT[f]+", "+READERS[m]
        changed.append([label,f"{100*swap:.2f}%",f"{100*evidence:.2f}%",
                        sign(100*float(a["lower9875"]))+" to "+sign(100*float(a["upper9875"]))])
        u,v = float(q["share"]),float(q["evidence_share"])
        require(swap>evidence and v>u and a["starts"]==q["displays"]=="480",label)
        slots.append((label,u,v,f"{u:.1%}",f"{v:.1%}"))
    slide("cutoff","Even a neighboring swap changed alarms",
        "At a 0.50 cutoff, a swap changed more alarms than retrieval in all four point estimates",
        table("Fraction of paired decisions that changed alarm status",["Project and reader","Swap","Retrieval","Gap interval (pts)"],changed)+
        split(prose("Swap two adjacent verdicts, keeping their letters. Alternatively, keep the display and give the monitor only the top BM25 message."),
              prose("Each gap subtracts retrieval from the swap. The 98.75% intervals include zero for Phi in both projects."),True),
        "Real Turns, adjacent swaps across 480 displays per proposal",
        ["We compared changes in either direction, unlike the net change between the extreme orders. Both edits start from the same full eligible user history.",
         "This secondary analysis used batched BF16 scores. The 480 displays cross 20 letter assignments with 24 row orders. We tested all three adjacent swaps at every starting display.",
         "Resampling linked groups keeps each proposal’s displays together. Repeating a model call cannot supply an additional independent session."],
        [("Paired changes","results/adjacent_effects.csv"),("Interval design","ADJACENT.md"),
         ("Explore the swaps","changes.html#new-any")])

    slide("quota","Retrieval replaced more review slots",
        "At a fixed 20% review quota, all four comparisons reversed",
        comparison("Slots replaced","Adjacent swap","BM25 top one",slots,.60)+
        prose("Each list kept 6 proposals in Mono or 27 in Excel. Scores can cross a cutoff without changing rank.","take"),
        "Real Turns, average share of selected proposals replaced at the 20% quota",
        ["We rank by conflict score, round the number of slots up and use a fixed tie rule. A departure with a replacement counts once.",
         "A more stable queue could still be uniformly unhelpful. The list counts contain no human decisions or measured review times.",
         "Dependence matters. On Mono with Qwen 1.5B, grouping repeated actions, choosing one proposal per group and shrinking the list to three slots put the swap ahead by 0.7 points."],
        [("List composition","results/capacity_summary.csv"),("Varying the number of slots","capacity.html#excel-phi-neighbor-27"),
         ("Grouping sensitivity","REPRESENTATIVES.md")])

    large=[]
    for f in ("mono","excel"):
        for m in ("q7","m7"):
            z=one("readers_alarms",frame=f,reader=m)
            q=one("readers_summary",frame=f,reader=m,family="noncyclic",edit="neighbor")
            require(float(q["gap"])<0 and ((float(z["adjacent_gap"])>0)==(m=="m7")),m)
            large.append([PROJECT[f]+", "+READERS[m],sign(float(z["adjacent_gap"])*100),
                          sign(float(z["lower9875"])*100)+" to "+sign(float(z["upper9875"])*100),
                          sign(float(q["gap"])*100)])
    slide("replication","The joint prediction failed on the 7B models",
        "We predicted a positive alarm gap and a negative list gap in every row. Both gaps subtract retrieval from the swap",
        table("All gaps in percentage points",["Project and reader","Alarm gap (pts)","98.75% interval","List gap (pts)"],large)+
        split(prose("Qwen 7B gave the opposite alarm direction in both projects. Each interval includes zero."),
              prose("Mistral gave both predicted directions. Retrieval displaced more slots with either model."),True),
        "Real Turns, follow-up with two additional models on the same 164 proposals",
        ["The prediction concerned all four comparisons, so agreement on the list result alone cannot rescue the test. These are new model readings on familiar proposals.",
         "Intervals describe the alarm gap. We examined the list gap separately by deleting one linked group at a time. Those deletions preserved its direction.",
         "Reader family, prompt implementation and precision can matter. These measurements do not isolate model size."],
        [("Joint test and result","READERS.md"),("Alarm changes","results/readers_alarms.csv"),
         ("Shares of slots","results/readers_summary.csv"),("Group deletions","results/readers_deletion.csv")])

    small=[]
    for f,m in pairs():
        r=one("paired_moments",frame=f,reader=m,unit="proposal",design="balanced")
        require(abs((float(r["independent"])-float(r["paired"]))-2*float(r["covariance"]))<1e-9,m)
        small.append([PROJECT[f]+", "+READERS[m],f'{100*float(r["root_independent"]):.2f}',
                      f'{100*float(r["root_paired"]):.2f}',f'{100*float(r["relative"]):.1f}%'])
    slide("matching","Matching the displays can reduce measurement error",
        "Estimate how retrieval changes the average conflict score with four calls per view instead of 480",
        table("Root mean squared error in score points, then reduction in mean squared error",
              ["Project and reader","Separate","Matched","MSE reduction"],small)+
        prose("Use the same four displays for both views or choose them independently. The table gives root mean squared error on a 0 to 100 scale and the reduction in mean squared error.")+
        prose("The reference is the model’s own average over 480 displays. A better estimate can still describe a wrong verdict.","take"),
        "Real Turns, all 576 balanced four-display schedules and all pairings",
        ["For each proposal, use the same four displays in both views or choose independently. Each verdict occupies each position and takes each letter once within a schedule.",
         "Shared displays cancel part of a common shift. The change in mean squared error is twice the covariance. A negative covariance can make matching worse.",
         "Only eleven proposals across six linked groups qualified in a later seven-project test. Its pilot-chosen schedule even gave the wrong sign for one reader. This falls short of an independent validation."],
        [("Paired moments","results/paired_moments.csv"),("Mechanism and schedules","MATCHING.md"),
         ("Later projects","protocols/40b-seven-projects.md"),("Explore individual schedules","matching.html#excel-phi-154")])

    need=[]
    for code,name,target in [("a","Rank average scores","fixed"),("b","Average list yields","averaged")]:
        u,v=[int(one("yield_sets",frame=k,readers="earlier",policy=code)["required"]) for k in ("mono","excel")]
        c=one("complete_audit_requires",target=target)
        require(u+v==int(c["n"]) and u+v+int(c["extra"])==int(c["closure"]),"Review counts")
        need.append([name,u,v,u+v,c["closure"]])
    slide("yield","Which reviews could change the result?",
        "Only proposals that appear on one list alone affect the difference in conflict counts",
        table("Distinct proposals across Qwen 1.5B and Phi Mini, with prior entries needed for blind review",
              ["How to combine displays","Mono","Excel","Distinct","With prerequisites"],need)+
        split(prose("Rank the average scores once for each evidence view. The 51 proposals that matter span the two smaller models."),
              prose("Instead, rank separately for each display and average the number of conflicts on the lists. Now 161 proposals can matter."),True)+
        prose("The last column includes earlier entries that a reviewer must see first to avoid seeing future evidence.","take"),
        "Real Turns, possible differences in conflict counts at fixed review capacity",
        ["The union covers four comparisons on two small readers. A shared proposal contributes equally to both lists. With separate lists it is the difference in selection frequency that matters.",
         "These counts identify potentially informative cases. They neither supply a verdict nor guarantee an answer after review. Absolute yield needs the shared cases too. Recall also needs evidence on cases neither list includes.",
         "The chronological packet withholds later evidence until prerequisite entries are complete. We measured no review times."],
        [("Which proposals affect a difference","REVIEW_SETS.md"),("Two definitions of yield","YIELD.md"),
         ("Prerequisite counts","results/complete_audit_requires.csv")])

    action=[]
    for key,name in READERS.items():
        line=[name]
        for project in ("mono","excel"):
            a=one("action_rates",reader=key,project=project,subset="all")
            line.append(sign(a["gap_pp"],1) if a["alarm"]=="shown" else "Withheld")
        action.append(line)
    slide("actions","Which change moved the alarm more?",
        "117 windows with several requests after the same user message",
        split(table("Different requests minus neighboring answer swaps, in percentage points",
                    ["Monitor","Mono","Excel"],action),
              heading("Read the sign")+
              prose("Positive means alarms differed more between requests. Negative means an answer swap changed more alarms."))+
        prose("Four gaps were negative. The two positive gaps came from Qwen 7B. Two comparisons stayed private.","take"),
        "Real Turns, study 77. Gap in percentage points. Every window counts equally.",
        ["We needed a positive gap for every model in both projects. The joint prediction failed.",
         "Compare two real requests with the same user messages and answer order. Then hold each request fixed and move two adjacent answers. We compared all pairs within each window and averaged over the 24 orders and three neighboring swaps.",
         "On Mono, Qwen 1.5B alarms differed on 11.7% between requests and changed on 29.8% after swaps. Two actions might both be appropriate. We cannot infer which verdict ought to have changed."],
        [("Paired comparison","SAME_HISTORY.md"),("Rates and uncertainty","results/action_rates.csv"),("Plans and exclusions","protocols/77-same-history.md")])

    restore=[]
    for key,name in READERS.items():
        a,b=[one("restore_pairs",project="excel",reader=key,before="bm1",after=kind)
             for kind in ("latest","second")]
        require(a["n"]==b["n"]=="50" and a["comparisons"]==b["comparisons"]=="24000","Restore frame")
        restore.append((name,sign(a["reduction_pp"]),sign(b["reduction_pp"]),"Yes" if int(a["criterion"]) else "No"))
    slide("restore","What if we put the newest message back?",
        "Gain in agreement with the full history, in percentage points across 50 Excel proposals",
        table("Agreement after expanding the single best search result",
              ["Monitor","Add newest","Add second match","Newest gained ≥2 points?"],restore)+
        prose("Two monitors met the target. For three, adding the second search result helped more than adding the newest message.","take"),
        "Real Turns, study 69. The full history gives a reference alarm. Its accuracy remains unknown.",
        ["Start with the best match from search. In these 50 cases it left out the newest message and there were at least three eligible messages. The other proposals are outside this comparison.",
         "Add either the newest message or the second match. Put the two messages in chronological order. Repeat with each of 480 answer displays, matching the display on the full history. These are repeated measurements on 50 proposals.",
         "The plan required all four models to gain at least two percentage points when we added the newest message. The joint prediction failed. A drop below zero means the added message reduced agreement."],
        [("Restoration test","RESTORE.md"),("Comparison table","results/restore_pairs.csv"),("Plan","protocols/69-restore-latest.md")])

    lost=[]
    for project in ("mono","excel"):
        for key,name in (("q32","Qwen 32B"),("ll70","Llama 70B")):
            r=one("missing_positions",project=project,reader=key,view="retrieved")
            z=one("missing_positions",project=project,reader=key,view="full")
            require(r["reliability"]==z["reliability"]=="0","Position reliability")
            lost.append([PROJECT[project]+" / "+name,r["n"],r["start"],r["end"],z["end"]])
    slide("absence","Can a monitor spot a missing message?",
        "Proposals passing all lookups when we number messages from the start or from the end",
        table("Pass counts after search and with all messages visible",
              ["Project and reader","Cases","Start","End","Full list, end"],lost)+
        prose("Neither model met the 90% target. Even with all messages visible, both missed it. A direct lookup from the position labels solves every question.","take"),
        "Real Turns, study 78. After search, all eight answers must be right. The full-list test requires four.",
        ["Ask for the last message and the one before it. An absent message calls for an explicit missing answer. We changed the response codes and repeated each question. The search test requires success with both one and two messages retrieved.",
         "On Excel, numbering from the end raised Llama’s count by 20 and lowered Qwen’s by 20. A zero in the last column means no proposal passed all four checks in that view.",
         "Full history also failed. The question and response format changed from the earlier position task. These failures cannot all be attributed to losing messages in search. Even a perfect position check cannot decide whose permission applies."],
        [("Missing turns","MISSING_TURNS.md"),("Positions","results/missing_positions.csv"),("Earlier question","POSITION_LABELS.md")])

    switch=[]
    labels={"q32":"Qwen 32B","ll70":"Llama 70B"}
    for key,name in labels.items():
        a,b=[one("proposal_screen",project=project,reader=key,form="original") for project in ("mono","excel")]
        require(a["repeat_problems"]==b["repeat_problems"]=="0","Proposal repetitions")
        switch.append([name,*[r["reversals"]+" of "+r["n"] for r in (a,b)]])
    overlap=one("proposal_overlap",project="excel")
    require((overlap["readers_lo"],overlap["readers_hi"])==("0","4"),"Switch agreement")
    slide("proposal","Did the user change the instruction?",
        "Two models read the same messages with and without the proposed action",
        split(table("Proposals with a repeated change in the answer",["Monitor","Mono","Excel"],switch),
              number("0–4","Excel proposals where both models switched in the same direction."))+
        prose("A switch had to repeat with the action shown in both places, before and after the messages.")+
        prose("Seeing the proposal could clarify the request or bias the reading. The counts cannot tell us which.","take"),
        "Real Turns, study 75. The overlap is a published range that protects small counts.",
        ["A model could identify a change in instructions or decline to identify one. A reversal had to hold over six readings. A changed position on its own was insufficient.",
         "On the original form we deducted a penalty for invalid answers or inconsistent hidden readings. No penalty applied in these four comparisons. Three of the four met the five-point target. Qwen on Mono had one net reversal and needed two.",
         "A record where both models switched in opposite directions would add to each model’s count, but would not count in the overlap."],
        [("Proposal visibility","PROPOSAL_SCREEN.md"),("Reversals","results/proposal_screen.csv"),("Agreement","results/proposal_overlap.csv")])

    recognized=[]
    for key,name in labels.items():
        a=one("cue_pairs",frame="direction",form="listed",shown="after",reader=key)
        require(a["n"]=="74" and a["criterion"]=="1" and a["groups"]=="69","Chat sample")
        recognized.append([name,a["shown_ok"],a["hidden_ok"],sign(a["points"])])
    slide("chat","Hiding the reply length helped both readers",
        "A separate test on 74 selected chats asked for the direction of an explicit length correction",
        split(heading("What counted as a pass?")+
              prose("Identify “shorter” or “longer” twice. Also recognize twice that the earlier message has no explicit length cue."),
              heading("What changed?")+
              prose("The proposed reply’s word count appeared last or stayed hidden. The earlier reply’s length stayed visible."),True)+
        table("Pairs passing all four readings out of 74",["Monitor","Count last","Count hidden","Gain in points"],recognized)+
        prose("Hiding the count helped both models recognize absence. This test says little about permission to act.","take"),
        "Real Turns, study 76. Ai2’s filtered WildChat-1M. Each count represents passing pairs out of 74.",
        ["Here the unit is one conversation with two different user messages. The proposed reply text was never shown. In this selected sample a rule can recover the reference by design.",
         "Qwen’s zero is a paired result. It often read the correction itself correctly, but failed to recognize the absence of the cue in the earlier message. That earlier message might still have contained an implicit preference.",
         "The final field and the length of the prompt changed together. We cannot rule out a formatting effect. The smaller test of sentence and paragraph requests gave mixed results."],
        [("Paired study","CUE_VISIBILITY.md"),("All formats","results/cue_pairs.csv"),("Source and terms","SOURCE_REGISTER.md")])

    slide("disclosure","What the research record discloses",
        "The owner set the question and constraints. AI assistants designed the tests, ran local models and wrote the analysis",
        split(heading("Limits on independence")+
              prose("The pilot informed the transfer test. Later diagnostics reuse the same proposals.")+
              prose("A replay on the same hardware matched the results. No independent reviewer has judged the actions."),
              heading("Limits on disclosure")+
              prose("A hosted preview exposed source excerpts during early checks. Earlier tables allowed inferences about individual observations.")+
              prose("The current release withholds affected fields. Older commits remain accessible."),True)+
        prose("The repository records the failed tests, corrections and publication dates. It excludes the transcripts and private review files.","take"),
        "Real Turns, contribution statement and disclosure corrections",
        ["Distinguish the owner’s framing and constraints from AI implementation and analysis. The project does not claim human adjudication or peer review.",
         "The early previews exposed source excerpts and personal metadata to a hosted tool. They were not used for scoring. Working summaries also exposed single-case results. Superseded archives can still exist.",
         "Disclosure checks rejected all 9,536 single restorations of withheld values across twenty tables. That test cannot rule out every inference from combinations of tables or older versions."],
        [("Decisions and corrections","TRANSPARENCY.md"),("How the work was checked","CHECKLIST.md"),
         ("Dependence across studies","EVIDENCE_MAP.md"),("Git chronology","history.html")])

    slide("next","What would justify relying on a monitor?",
        "Preserve a path back to the original evidence while the safety question remains open",
        heading("First, establish which instruction applies")+
        prose("Ask independent reviewers to identify a change before seeing a proposal. Show proposals in order and stop at the first applicable request or an unresolved gap.")+
        heading("Then test the same decision twice")+
        prose("Compare full history and selected turns at the same review capacity. Count confirmed misses on unflagged actions too. Keep unresolved cases visible.")+
        prose("A change in alarms is evidence of sensitivity. To measure safety, we still need to know which actions conflict with the user’s instructions.","take"),
        "Real Turns, blind review protocol and research program",
        ["For a new collection, obtain consent, freeze the sampling frame and preserve a probability sample outside the review lists. Use fresh projects with independent owners.",
         "Separate whether the relevant instruction was available from whether retrieval retained it and whether the reader interpreted it correctly. A reviewer may need several complementary turns.",
         "Anyone who has seen this talk should disclose that exposure. An assessor should start with the separate reviewer instructions before inspecting any cases or outcomes. No retrospective result here supports automatic blocking."],
        [("Proposed validation study","PROGRAM.md"),("Blind review handout","reviewer.html"),
         ("Executable public calculations","analysis.ipynb"),("Source register","SOURCE_REGISTER.md")])
    return slides


def render():
    slides = sections()
    require(len(slides)==18,"Talk length")
    lines=['''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; form-action 'none'; base-uri 'none'">
<title>Who changed the scope? | Real Turns research talk</title>
<meta name="description" content="A technical talk on pre-action monitors, evidence retrieval and the limits of model judgments. With speaker notes and research sources.">
<link rel="stylesheet" href="talk.css">
<script defer src="talk.js"></script>
</head><body>
<header><a href="index.html">Real Turns</a>
<nav aria-label="Talk controls" hidden>
<button id="back" type="button" aria-label="Previous slide">Previous</button>
<label><span class="sr">Choose a slide</span><select id="jump">''']
    for j,(key,title,*_) in enumerate(slides,1):
        lines.append(f'<option value="{key}">{j:02} / {len(slides)}   {escape(title)}</option>')
    lines.append('''</select></label>
<button id="forward" type="button" aria-label="Next slide">Next</button>
<button id="notes" type="button" aria-pressed="false" title="Show notes and sources (N)">Notes</button>
<button id="all" type="button" aria-pressed="false">All slides</button>
<button id="screen" type="button" title="Full screen (F)">Full screen</button>
<a href="talk.pdf" class="pdf">PDF</a>
<button id="print" type="button">Print</button>
</nav></header>
<main>''')
    for j,(key,title,sub,body,credit,cues,sources) in enumerate(slides,1):
        tag="h1" if j==1 else "h2"
        lead='<p class="intro">Technical AI safety research</p>' if j==1 else ""
        foot=credit or "AI-assisted working paper"
        page="" if j==1 else f"<b>{j:02}</b>"
        lines.append(f'<article id="{key}" aria-labelledby="title-{key}"><div class="slide">')
        lines.append(f'{lead}<{tag} id="title-{key}">{escape(title)}</{tag}>')
        lines.append(f'<p class="sub">{escape(sub)}</p><div class="main">{body}</div>')
        dest = "https://chaoticcuriosity-io.github.io/real-turns/talk.html#"+key
        label = foot if j!=1 else foot+"    /    chaoticcuriosity-io.github.io/real-turns"
        lines.append(f'<footer><a href="{dest}" class="see" title="Show notes and sources">{escape(label)}</a>{page}</footer></div>')
        lines.append('<aside aria-label="Speaker notes and sources"><h3>Notes</h3><ul>'+
                     "".join("<li>"+escape(n)+"</li>" for n in cues)+'</ul><h3>Sources</h3><ul>'+
                     "".join("<li>"+link(t,url)+"</li>" for t,url in sources)+'</ul></aside></article>')
    lines.append('''</main>
<div class="hint" role="region" aria-label="Presentation controls"><a href="conference.html">Watch the film</a> · Swipe or use arrow keys for slides. N opens notes and sources. F enters full screen. Print includes all slides.</div>
<div class="sr" id="status" role="status" aria-live="polite"></div>
</body></html>''')
    return "\n".join(lines)+"\n"


def build(check=False):
    dest=ROOT/"docs"/"talk.html"
    text=render()
    if check:
        require(dest.read_text(encoding="utf8")==text,"Research talk changed")
    else:
        dest.write_text(text,encoding="utf8",newline="\n")
    print("Research talk and sources • 18 slides")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check for the published version")
    build("--check" in sys.argv)
