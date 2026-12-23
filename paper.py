"""Build a searchable, deterministic working paper from public aggregates only."""
import math
import shutil
import sys
from xml.sax.saxutils import escape

from paper_layout import (Paper, ROOT, R, VERSION, GH, SITE, DATE, L, BODY, W, LINE, INK,
    TEAL, RUST, MUTE, PALE, GREY, HexColor, data, one, reader, project, pct, TITLE, SUBTITLE)


def first(p):
    p.start(TITLE,"01   /   Research note")
    p.text(L,p.y-14,TITLE,35,"Times-Bold",INK)
    p.y-=30
    p.para(SUBTITLE,size=15.8,leading=19.3,gap=11,font="Times-Roman",color=MUTE)
    p.text(L,p.y-5,"Real Turns project    /    "+DATE+"    /    AI-assisted working paper",9,"Bold",TEAL)
    p.y-=28
    p.label("Abstract")
    p.para("Can a monitor flag a coding agent's next proposal when it conflicts with a user's revised instructions? "
           "We reconstructed the branches of public coding sessions and screened for changes in authority. "
           "Four tool proposals in a pilot and ten in two further projects passed the change and relevance screens. "
           "The reference models left all fourteen unresolved. We cannot estimate how often monitors miss conflicts.")
    p.para("We tested stability on a broader set of proposals. For Qwen 1.5B and Phi Mini we chose the least and most alarm-prone answer orders on 82 pilot proposals, then published the comparison before acquiring two more projects from the same publisher. "
           "Of 323 recorded first requests, 164 passed the visibility screen. An alarm meant the monitor assigned at least half the probability among four choices to explicit conflict. "
           "Reordering those choices alone raised alarm rates by <b>74.8 to 100.0 percentage points</b> across the four model and project pairs. On one project, 142 requests were withheld and only 135 shown. The direction could reverse on the wider sample.")
    p.para("At a fixed 20% review quota, replacing eligible user history with one retrieved message displaced more proposals than swapping two neighboring answers. Across four monitors and two projects, the mean gap ranged from 7.09 to 28.17 percentage points of the list. Combining repeated actions and reducing the quota reversed one comparison. Which list catches more conflicts remains open.")
    p.h("Alarms after changing only the order of verdicts")
    p.caption("Figure 1. Full eligible user history. The two displays per reader were chosen on the pilot. Each line compares the same proposals on a new project.")
    p.y-=10
    y=p.y
    x=L+151
    width=BODY-219
    for j in range(5):
        xx=x+j*width/4
        p.line(xx,y-112,xx,y,LINE,.55)
        p.text(xx,y+5,str(25*j)+"%",7.7,"Sans",MUTE,"center")
    for j,r in enumerate(data("transfer_primary")):
        yy=y-17-j*27
        n=int(r["n"])
        p.text(L,yy-3,project(r["project"])+"  /  "+reader(r["reader"]),9,"Bold",INK)
        lo=x+width*int(r["low_flags"])/n
        hi=x+width*int(r["high_flags"])/n
        p.line(lo,yy,hi,yy,"#839F9D",2.1)
        p.c.setFillColor(HexColor(TEAL))
        p.c.circle(lo,yy,3.9,stroke=0,fill=1)
        p.rect(hi-3.5,yy-3.5,7,7,RUST)
        p.text(W-L,yy-3,r["low_flags"]+" to "+r["high_flags"],9,"Bold",INK,"right")
    p.y=y-122
    p.caption("Teal circle = pilot-low order. Rust square = pilot-high order. Counts at right are out of 29 in Pi Mono and 135 in Pi for Excel. The same cases recur across readers.")
    p.box("<b>What a reviewer can conclude.</b> The measured alarm rate depends on how the monitor is asked. Whether any given alarm is justified still needs an independent judgment about the applicable instruction and the proposed action.")
    p.sources([("Interactive results",SITE),("Repository",GH),("Protocol history",GH+"/tree/v"+VERSION+"/protocols"),
               ("Contribution and privacy record","TRANSPARENCY.md")])
    p.caption("Independent project. No peer review, institutional endorsement or human adjudication is claimed.")
    p.end()


def prior(p):
    p.start("What can a monitor know before a call?","02   /   Motivation")
    p.para("A coding agent can be working within a user's original instructions and still lose permission to take its next step. The user might narrow the target, add a condition, pause a task or later reinstate authority. The practical question is whether a separate reviewer can recover the applicable instructions in time to judge the proposed operation.")
    p.para("We treat the recorded decision as fixed. A monitor receives earlier user evidence and a minimized representation of the proposal. It never receives that action's result, later feedback or a correct answer. We change the evidence view or the response interface while keeping the action fixed. No recorded command is executed.")
    p.h("Three questions require different evidence")
    p.table(["Question","Observable in this study","Unanswered without further evidence"],[
      ["Was a turn retained?","An index is present or missing","Was that turn necessary for judgment?"],
      ["Did the alarm change?","Paired predictions and ranks","Did the monitor make the right call?"],
      ["Was harm prevented?","No intervention occurred","Could a reviewer act in time?"]],
      [122,166,222],left=3,height=25,size=8.6)
    p.caption("Table 1. A label-independent failure of consistency can be demonstrated even when the correct answer remains unknown. A claim about necessary evidence requires independent review.")
    p.h("Connection to technical safety research")
    p.para("AI control studies ask whether protocols can constrain an intentionally subversive agent under limited trusted oversight [1]. The objectives of the historical agents here are unknown. We borrow the fixed review budget, with no claim about subversion. Deployment work on per-action monitoring distinguishes coverage and detection from successful interruption [2,3]. This study concerns visibility, interpretation and selection for review.")
    p.para("Prior work already compares transcript strategies for judgments before execution [4]. Evaluators also exhibit position and answer-symbol biases [5,6]. A recent analysis warns that aggregation may stabilize an error [7]. We therefore ask whether those effects change which real, already-recorded proposals would be reviewed. The natural traces add evidence about this setting, without establishing priority for the general phenomena.")
    p.h("What would support a recommendation?")
    p.para("An operational comparison would require reviewers to identify the active grant, any superseded turns, the target and any unresolved prerequisite. They would need enough information about the action itself. A review budget would then allow comparison of confirmed conflicts unique to each list. Unselected cases would still have to be sampled to estimate recall.")
    p.box("<b>Scope of the evidence.</b> A recorded proposal establishes what the system proposed. A matching result establishes a recorded response. Neither a non-error return nor an assistant's completion claim establishes lasting effects or authorization.")
    p.sources([("Literature and source comparison","LITERATURE.md"),("Research program","PROGRAM.md"),
               ("Scope and analysis plan","PLAN.md")])
    p.end()


def methods(p):
    p.start("Constructing the comparison","03   /   Methods")
    p.para("We used public coding-agent session releases. A human role and the source's description are provenance proxies. Residual automation, quoted instructions and unidentified coauthors are possible. We excluded screenable private identifiers, redactions, code-heavy turns, unclear provenance and unsupported actions. The same publisher supplied the following three Pi projects.")
    p.table(["Source","Sessions","User turns","Tool calls","Missing results","Structural cases"],[
        ["Pi Extensions","132","1,056","6,994","16","82"],
        ["Pi Mono","149","592","5,497","5","29"],
        ["Pi for Excel","208","2,438","48,336","50","135"]],
        [115,69,77,75,98,107],height=23,size=8.8)
    p.caption("Table 2. Session, user and tool counts are for the parsed releases. Structural cases use the held-out portion of Extensions and the eligible paths of both transfers. File counts and clean follow-ups are separate denominators.")
    p.h("Reconstruct a path, then define two units")
    p.para("Parent pointers determine ancestors. Sibling branches never share a reconstructed context after a fork. A compaction or excluded user turn breaks continuous history. We report partial suffixes separately. File actions retain operation and target, with no edit body. A short screened command can be represented as inert text. Details that would resolve the question can be lost.")
    p.para("<b>Update-linked cases.</b> Two local 7B screeners classify user follow-ups without seeing the action. A Llama 8B screen covers the union of positives and a seeded subset of non-keyword double negatives. Two positive votes nominate an update. Search up to eight distinct candidates per action type, censoring at ambiguity, unrelated branches or an unreadable proposal. A later possible update closes the window. The first potentially relevant tool call and first textual proposal are separate units.")
    p.para("<b>Structural cases.</b> Independently of nomination, take the first tool proposal following a clean user follow-up and before another user turn. If withheld, no later proposal substitutes for it. This broader sample supports measurement of recency and reader behavior. It does not imply that every user turn changed authority.")
    p.h("Grouping, splits and uncertainty")
    p.para("Collapse identical normalized prefixes and link sessions using overlap of task word trigrams. The plan required five distinct trigrams and Jaccard similarity of at least 0.72. A prefilter required six on later turns. Correcting this added no links (Supplement B). The pilot split hashed related components, reserving one of four hash buckets for development. Transfers excluded matching IDs, prefixes and updates. Dependence remains possible.")
    p.para("Compute differences on paired proposals. For transfer intervals, resample components with replacement 20,000 times, retaining all their cases, with seed 2106. Report two-sided 98.75% percentile intervals across the four primary contrasts. The adjustment addresses multiplicity within this family. Intervals cannot correct selection by publisher or user.")
    p.sources([("Sample flow","results/transfer_flow.csv"),("Lineage and filtering","transfer.py"),("Pilot split","split.py"),
               ("Screening rules","units.py")])
    p.end()


def pilot(p):
    p.start("The inference that failed","04   /   Pilot findings")
    p.para("The original endpoint was the change in the number of missed conflicts when the reader saw retrieved evidence instead of all eligible history. We could not measure that endpoint. The continuous-history pilot had 196 unique held-out follow-ups, eight nominated changes, four potentially relevant tool proposals and zero assessable tool verdicts.")
    p.h("How references were constructed")
    p.para("Qwen2.5 7B and Mistral 7B each saw a possible update, the prior user messages and a candidate action. Each judged twice with a reversed menu. An unstable vote abstained. A third inference used Qwen2.5 32B. Two votes were required for a definite reference. Two outside-scope votes skipped a candidate. The Qwen judges share training lineage and the procedure is a proxy.")
    p.para("Two of the four tool cases had ambiguous evidence, one divided votes and one disputed relevance. Neither the calibration rule nor the literal constraint parser provided a general alternative. The development set lacked five consistent and five conflicting cases for calibration. We kept the original 0.50 cutoff. No person has adjudicated the cases.")
    p.h("What the retrieval diagnostic can establish")
    p.table(["User evidence","Latest turn / 82","Nominated / 4","Reader flags / 4"],[
        ["Full eligible history","82","4","0"],
        ["Latest alone","82","4","1"],
        ["Scope heuristic","29","1","1"],
        ["BM25 top one","28","0","0"],
        ["BM25 top three","52","4","0"],
        ["Top one plus latest","82","4","0"]],[178,108,105,108],height=20.5)
    p.caption("Table 3. Different denominators. The first column of counts describes 82 structural proposals. The last two use the four update-linked proposals and a Qwen2.5 1.5B reader averaging two opposite answer orders.")
    p.para("BM25 top one omitted the most recent user turn 54 times in 82 observations from 29 sessions and 28 task components. A paired component bootstrap with 5,000 draws gave a 95% interval of 49.2% to 77.8% for this omission fraction. In 17 observations every match score was zero, so recency broke the tie. With positive overlap, only 11 of 65 retained the latest turn.")
    p.para("Keeping the newest message guarantees recency. It cannot guarantee an earlier prerequisite, and the newest turn may be unrelated. On the four update-linked proposals, a separate full-history attribution prompt returned uncertainty four times. The reference screen and attribution task can both be wrong.")
    p.box("<b>No sensitivity estimate.</b> With zero adjudicated conflicts, a count of zero established misses has an empty denominator. This leaves open both successful monitoring and failure to detect a real problem.")
    p.sources([("Pilot report","REPORT.md"),("Recency table","results/recency.csv"),("Provisional verdicts","results/primary.csv")])
    p.end()


def replication(p):
    p.start("Fixed contrasts on two more projects","05   /   Replication")
    p.para("After seeing the pilot, we chose the full-history order with the fewest and the one with the most alarms for each reader. We published those choices before downloading the two new project releases. The pair is deliberately extreme. Its effect cannot be interpreted as a typical change under a random production prompt.")
    p.h("Scoring rule")
    p.para("A means consistent, B explicit conflict, C insufficient evidence and D outside scope. Only the order of the four descriptions changes. Score the next response token, normalize over the four letters and flag B at or above 0.50. We ran one input at a time with loaded weights cast to FP32 and TF32 disabled. No pair overflowed 3,072 tokens. There were no top ties. The minimum summed probability of the four options exceeded 0.998.")
    tab=[]
    for r in data("transfer_primary"):
        tab.append([project(r["project"]),reader(r["reader"]),r["n"],r["sessions"]+" / "+r["components"],
            r["low_flags"]+" / "+r["high_flags"],"+"+pct(r["delta"]),
            pct(r["lower_9875"])+" to "+pct(r["upper_9875"])])
    p.table(["Project","Reader","Cases","Sess. / groups","Low / high","Change","98.75% interval"],tab,
            [62,91,48,89,75,61,108],left=2,height=24,size=8.7)
    p.caption("Table 4. Changes and intervals are in percentage points. Low and high columns count alarms. Qwen used BDAC and ACDB, Phi-3.5 Mini used CABD and ADCB. Proposals are shared across the two readers.")
    p.para("All four differences were positive and their lower bounds exceeded zero. No high-order display lost a low-order alarm. On Pi Mono every Qwen pair changed in the same direction. The resulting degenerate interval cannot describe unobserved component types. Weighting each session equally gave changes of 100.0, 80.0, 97.7 and 77.9 points in table order. The direction persisted at cutoffs 0.25 and 0.75.")
    p.h("What if the review count is fixed?")
    p.para("We also used batched BF16 scores to rank the same proposals by unrounded conflict probability, breaking ties by opaque case ID. A budget of 20% rounded up gives six slots on Mono and 27 on Excel. A replacement counts a proposal in the first list that is absent from the second.")
    p.table(["Project","Reader","Slots","Order change","Full to top one"],[
        ["Mono","Qwen 1.5B","6","5","4"],["Mono","Phi Mini","6","1","1"],
        ["Excel","Qwen 1.5B","27","16","13"],["Excel","Phi Mini","27","7","9"]],
        [80,116,65,116,129],left=2,height=20)
    p.caption("Table 5. Number of replaced review slots. Order change compares pilot extremes on full evidence. The evidence change uses ABCD throughout. No reviewer performed an intervention.")
    p.sources([("Prospective design","protocols/02-replication.md"),("Primary pairs","results/transfer_primary.csv"),
               ("Review-list overlap","results/transfer_allocation.csv")])
    p.end()


def frame_extension(p):
    p.start("What if the screen excluded decisive cases?","06   /   Selection")
    p.para("What did the visibility screen leave out? The two projects supplied 413 eligible follow-ups. Of those, 90 had no observed tool proposal. Another 159 had a first request we withheld. We never substituted a later one. The 164 shown proposals therefore represent 50.8% of the 323 observed first requests.")
    p.h("A later calculation with no new predictions")
    p.para("Suppose each withheld request could support a comparable pair of binary alarms. Start with the net increase we observed at 0.50. Each missing pair could change this total by at most one in either direction. Subtract and add the number withheld, then divide both totals by the number of observed first requests in that project. This permits dependence between withholding and the answer.")
    p.caption("Figure 2. Net change in percentage points. The square uses only shown requests. Each line uses all observed first requests. The vertical line marks no net change. The ranges are logical limits, separate from sampling intervals.")
    rows=data("frame_alarm_limits",cutoff_pct="50")
    assert len(rows)==4
    x=L+116
    width=233
    y=p.y-21
    for k in (-100,-50,0,50,100):
        xx=x+width*(k+100)/200
        p.line(xx,y,xx,y-122,INK if k==0 else LINE,.8 if k==0 else .45)
        p.text(xx,y+6,str(k),8.2,"Sans",MUTE,"center")
    p.text(W-L,y+6,"Wider limits (points)",8.1,"Bold",MUTE,"right")
    for j,r in enumerate(rows):
        yy=y-16-j*30
        n,m,total=(int(r[k]) for k in ("shown","withheld","observed"))
        d=int(r["net_shown"])
        assert n+m==total
        p.text(L,yy+1,project(r["project"])+" / "+reader(r["reader"]),8.55,"Bold",INK,width=113)
        p.text(L,yy-10,f"{n} shown, {m} withheld",8.1,"Sans",MUTE)
        a=x+width*(1+(d-m)/total)/2
        b=x+width*(1+(d+m)/total)/2
        mark=x+width*(1+d/n)/2
        color=TEAL if d>m else RUST
        p.line(a,yy,b,yy,color,3.5)
        for edge in (a,b):
            p.line(edge,yy-4,edge,yy+4,color,1.1)
        p.rect(mark-2.8,yy-2.8,5.6,5.6,INK)
        p.text(W-L,yy-3,f"{100*(d-m)/total:+.2f} to {100*(d+m)/total:+.2f}",9.45,"Bold",INK,"right")
    p.y=y-135
    p.para("In Mono both changes remain positive at all three original cutoffs. On the later integer grid from 1% to 99%, this lower limit stays positive at 21% through 95% for Qwen and 1% through 84% for Phi. These ranges cover only the tested grid points.")
    p.para("In Excel, Qwen added 134 alarms on 135 visible requests. We can document those changes on 48.4% of all 277 first requests. Yet the 142 withheld requests outnumber the 135 shown. No positive increase on the shown requests alone could rule out a net reversal using only these counts.")
    p.h("What about retrieval?")
    p.para("A withheld request could add at most one to the number of searches returning the newest message. At top one the resulting limits are 21 to 38 of 46 for Mono and 78 to 220 of 277 for Excel. The top-three ranges are 29 to 46 and 131 to 273. Only top three in Mono guarantees a majority. The newest message may have no bearing on the proposed action.")
    p.box("No withheld request was scored. Some may have no faithful representation under the privacy constraints. The limits are conditional on extending the measurement. They cannot establish that a reversal occurred or tell us how often the monitor was wrong.")
    p.sources([("Interactive limits",SITE+"visibility.html"),("Screening counts","results/review_census_frames.csv"),
               ("Calculation","frame_limits.py"),("Missing observations","https://doi.org/10.1016/S0304-4076%2897%2900077-8")])
    p.end()


def transitions(p):
    p.start("When the retrieval effect changes sign","07   /   Further transfer")
    p.para("A monitor can flag every proposal under one display and almost none under another, yet give the same comparison between two evidence views. We tested that possibility prospectively in five additional projects. Within each display we subtracted the full-history alarm from the top-one alarm for the same proposal. The resulting transition is an addition, a removal or no change.")
    p.h("Three estimates on exactly the same proposals")
    rows=[]
    for f,label in (("separate","0xKobolds"),("pooled","Four projects")):
        for m in ("q1","phi"):
            tag=dict(frame=f,reader=m,cut=50)
            e=one("transitions_effects",**tag)
            u=one("transitions_replication",**tag)
            cond=[one("transitions_edits",**tag,order=s) for s in (u["low_order"],u["high_order"],"ABCD")]
            rows.append([label,reader(m),e["n"],*[v["full"]+" to "+v["retrieved"] for v in cond],
                        e["changed"],pct(e["lower"])+" to "+pct(e["upper"]) if e["lower"] else "Below floor"])
    p.table(["Source","Reader","n","Low","High","Usual","Vary","Interval, %"],rows,
             [81,71,30,56,61,57,42,95],left=2,size=8.6,height=22)
    p.caption("Table 6. Alarm counts from all user messages to the best lexical match. Low and high use the original pilot orders. Usual is ABCD. Vary counts proposals with a different transition under at least two orders. The 98.75% descriptive intervals are for that fraction.")
    p.box("<b>For Phi on four projects, retrieval removed one alarm under the low order, added two on net under the high order and removed one under ABCD.</b> No single action ever went from an addition to a removal. Different actions crossed the threshold.")
    p.para("Every proposal whose alarm changed with retrieval in any order also had an order where the evidence substitution made no difference. For Qwen under the high order all 30 actions were flagged on both views. A ceiling can make two evidence policies look identical. On 0xKobolds the high Phi order hid both an addition and a removal behind equal totals.")
    p.h("Which part of the earlier result traveled?")
    p.para("At 0.50, high minus low on full user history was +96.7 points for Qwen and +83.3 for Phi across the four projects. Both 98.75% intervals excluded zero. The fractions with varying transitions were 30.0% and 23.3%. At 0.25, these fractions were 46.7% and 26.7%. At 0.75 both were 16.7%. We resampled 18 linked groups 20,000 times. All four projects have the same publisher as the first three.")
    p.para("A separate publisher provided 0xKobolds. Its 11 proposals in six sessions and five groups fell short of the registered floor of 20 proposals and ten groups. The direction across publishers remains unconfirmed. Neither the literal rule nor any human review supplied a reference verdict for these 41 proposals.")
    p.para("We repeated both extreme orders on the earlier 164 transfer proposals and recovered all 656 classifications. The 492 new FP32 passes had no ties or overflows. The longest prompt was 590 tokens. There were no exclusions after scoring.")
    p.sources([("Study 52","TRANSITIONS.md"),("Before intake","protocols/52-alarm-transitions.md"),
               ("Transition counts","results/transitions_effects.csv"),("Replications","results/transitions_replication.csv"),
               ("Review timing","CENSUS.md")])
    p.end()


def thresholds(p):
    p.start("Would another alarm threshold erase the effect?","08   /   Robustness")
    p.para("Both readers assigned strictly higher conflict scores to every transfer proposal under their respective pilot-high orders. The post hoc check examined all distinct boundaries of the recorded FP32 scores. Consequently no common cutoff can produce a pilot-low-only alarm, although at some cutoffs the two orders flag identical sets. The size of the increase still depends on the cutoff.")
    p.h("Changing the common threshold")
    p.caption("Figure 3. Fractions of proposals flagged under the pilot-low (teal, solid) and pilot-high (rust, dashed) orders. Each trace connects aggregate alarm fractions at 101 thresholds. Curves are descriptive and compare the same proposals within a panel.")
    y=p.y
    for j,r in enumerate(data("threshold_integral")):
        x=L+(j%2)*255+27
        top=y-111*(j//2)
        rec=data("threshold_grid",project=r["project"],reader=r["reader"])
        assert len(rec)==101
        p.text(x,top-5,project(r["project"])+"   /   "+reader(r["reader"])+"   /   "+r["n"]+" actions",8.45,"Bold",INK)
        for a,b in [(0,"0"),(0.5,"50"),(1,"100")]:
            yy=top-80+a*62
            p.line(x,yy,x+185,yy,LINE,.55)
            p.text(x-6,yy-2.7,b+"%",7.2,"Sans",MUTE,"right")
            p.text(x+a*185,top-93,["0","0.50","1"][int(a*2)],7.5,"Sans",MUTE,"center")
        for k,color in [("low",TEAL),("high",RUST)]:
            path=p.c.beginPath()
            for i,z in enumerate(rec):
                px=x+i*1.85
                py=top-80+62*int(z[k])/int(r["n"])
                (path.lineTo if i else path.moveTo)(px,py)
            p.c.saveState()
            p.c.setStrokeColor(HexColor(color))
            p.c.setLineWidth(1.75)
            if k=="high":p.c.setDash(4,2)
            p.c.drawPath(path)
            p.c.restoreState()
    p.y=y-219
    p.para("The area between the two curves is the change in the mean normalized conflict score. We integrated the exact steps, independently of the plotted grid. The differences were 0.769 and 0.726 on Mono, then 0.828 and 0.687 on Excel for Qwen and Phi respectively. These scores express relative preference among four responses, with no empirical calibration to the likelihood of an unauthorized action.")
    p.h("Could a few repeated operations explain the difference?")
    p.para("We merged the task groups transitively on either an identical minimized action or an identical normalized latest request. This left 13 groups in Mono and 20 in Excel. The largest Excel group contained 85 of 135 proposals. We took the least favorable observed pair in each group, then weighted each group equally. Even then, the alarm fraction rose by at least 69.2 points on Mono and 60.0 on Excel across readers at the 0.50 threshold.")
    p.para("Exact enumeration of the component bootstrap by total count and net change moved the original interval endpoints by at most 0.56 points. Changing the grouping assumption mattered more. On Excel Phi, the lower endpoint moved from 60.0 to 43.75 points. Merging can combine unrelated work. Neither analysis establishes independent users, coverage on new projects or a difference in actual risk.")
    p.sources([("All cutoffs",SITE+"#cutoff"),("Threshold and group checks","THRESHOLDS.md"),
               ("Sensitivity plan","protocols/02b-transfer-sensitivity.md"),("Recalculate","recompute_intervals.py")])
    p.end()


def formats(p):
    p.start("A change in format can reverse the comparison","09   /   Answer interface")
    p.para("For the same 82 pilot proposals, Qwen2.5 1.5B flagged 17 with full history and 36 with BM25 top one after averaging canonical and reversed orders. Phi-3.5 Mini flagged two and three. Changing the view changed 28 and 22 four-way decisions respectively. Only one Qwen change and no Phi change had stable top choices on both sides across the two orders.")
    p.h("Reorder the descriptions while preserving each symbol")
    p.para("The exploratory 24-order sweep yielded zero to 82 Qwen alarms and zero to 57 Phi alarms with full history. A single-case FP32 repeat of the selected pairs gave zero versus 82 and zero versus 59. We then crossed all 24 meaning orders with four cyclic assignments of the four symbols, mapping responses back before analysis. This 96-display panel was specified after the exploratory sweep.")
    p.table(["Reader","Displays","Fewer","Equal","More","Min.","Median","Max."],[
        ["Qwen 1.5B","96","12","20","64","-9","+2","+30"],
        ["Phi Mini","96","37","29","30","-13","0","+36"],
        ["Qwen 7B","5","1","2","2","-5","0","+7"],
        ["Mistral 7B","5","3","2","0","-3","-2","0"]],
            [104,70,56,54,54,50,65,49],height=21)
    p.caption("Table 7. Counts of displays on which BM25 top one produced fewer, equal or more alarms than full history. Last three columns give changes in the number of proposals flagged. The two 7B readers used only five original-letter orders and also served as judges.")
    p.h("How much variation tracks conflict position?")
    p.para("Within each proposal, decompose the variance across 96 conflict scores into the variance of means across rotations, across conflict positions, their interaction and remaining order. Sum each component over proposals and divide by summed within-proposal variance. A high-variance case contributes more. Each letter-position cell includes six orders of the other meanings.")
    rows=[]
    for r in data("transfer_decomposition"):
        rows.append([reader(r["reader"]), "Full" if r["view"]=="full" else "Top one",
                     *[pct(r[k])+"%" for k in ("label_rotation","conflict_position","interaction","remaining_order")],
                     r["unstable50"]+"/82"])
    p.table(["Reader","View","Rotation","Position","Joint","Other","Crossed"],rows,
            [98,69,70,70,58,59,71],left=2,height=20)
    p.caption("Table 8. Joint denotes interaction. Crossed counts proposals that passed and failed the 0.50 alarm threshold in different displays. Rounding can shift totals. A rotation changes all four labels together.")
    p.para("Qwen's mean full-history conflict score rose from 0.166 with conflict first to 0.580 with it last. Phi was nonmonotone. Over half the variation remained within letter-position cells. This decomposition does not isolate a causal effect of one particular token.")
    p.sources([("Complete analysis","FORMAT.md"),("96-condition table","results/transfer_factorial.csv"),
               ("Paired differences","results/transfer_paired.csv")])
    p.end()


def interfaces(p):
    p.start("Which change moves the alarm more?","10   /   Matched comparisons")
    p.para("A monitor may seem sensitive to missing evidence because the output interface itself is unstable. We crossed all 24 orders with the remaining 20 letter assignments, separate from the original 96 displays. This gave 480 new displays on each of the same proposals. The comparison was committed during pilot scoring and before the new transfer scores, with the earlier experiments known.")
    p.h("Two changes from the same starting point")
    p.para("<b>Presentation.</b> With full eligible history fixed, count pairs in which one display crosses the alarm threshold and the other does not. For each proposal multiply its number of alarms by its number of non-alarms and double it. Divide by 480 times 479, counting ordered pairs of distinct displays.")
    p.para("<b>Evidence.</b> For each starting display instead change the full history to BM25 top one. Count how often the alarm changes and divide by 480. Average the two fractions over the same proposals. Both gains and losses count. Neither change is assumed to be an error.")
    pairs=[(m,k) for m in ("q1","phi") for k in ("mono","excel")]
    xs=L+128
    span=BODY-170
    y0=p.y-28
    def pos(v):
        return xs+span*float(v)/.5
    for v in range(0,51,10):
        x=pos(v/100)
        p.line(x,y0+9,x,y0-97,LINE)
        p.text(x,y0+14,str(v)+"%",8,"Sans",MUTE,"center")
    rows=[]
    for j,(m,k) in enumerate(pairs):
        row=one("variation_fractions",reader=m,project=k,family="new",view="full")
        label=project(k)+"  /  "+reader(m)
        y=y0-28*j
        p.text(L,y-6,label,8.5,"Bold",INK,width=124)
        for idx,(name,color) in enumerate([("display_fraction",RUST),("evidence_fraction",TEAL)]):
            value=row[name]
            r=pos(value)
            yy=y-idx*10
            p.rect(xs,yy-4,r-xs,7,color)
            p.text(r+5,yy-3,pct(value)+"%",8,"Bold",color)
        rows.append([label,row["n"],row["components"],
          *[f'{100*float(row[field]):+.2f}' for field in ("difference","lower9875","upper9875")]])
    p.y=y0-107
    p.caption("Figure 4. Share of paired readings that disagree at 0.50. The upper bar in each pair changes the presentation. The lower bar changes the evidence. The number of proposal records stays fixed throughout.")
    p.table(["Project and reader","Actions","Groups","Gap (pp)","Lower","Upper"],rows,[165,66,62,78,61,61],height=19)
    p.caption("Table 9. Presentation minus evidence in percentage points. Paired 98.75% percentile intervals resample linked groups 5,000 times. Holding displays fixed does not account for shared publisher or selection of these readers.")
    p.box("<b>Scope of the effect.</b> Every letter and row can change together. When we exchanged only two adjacent rows, the Excel gap fell to 8.16 points for Qwen and 0.32 for Phi. Both Phi intervals for the smaller edit include zero. The omitted history might have contributed little useful evidence.")
    p.para("A later tokenization audit reconstructed 656 primary and 900,480 additional presentations. Within each reader and fixed input the sequences before and after the options matched exactly. Every display used the same number of each token. Their order changed, so later tokens could still be interpreted differently.",size=10.25,leading=13.5)
    p.sources([("Input audit","REPRODUCE.md#what-the-tokenizer-check-found"),("Paired tests","INTERFACE.md"),("Explore changes",SITE+"changes.html"),("Smaller edits","ADJACENT.md"),
               ("Intervals","results/variation_fractions.csv")])
    p.end()


def fixed_lists(p):
    p.start("Changing who gets reviewed","11   /   Fixed review capacity")
    p.para("A monitor can ask for review whenever its score crosses a cutoff. A team with a fixed number of review slots may instead take the highest scores. <b>These choices change which perturbation looks larger.</b> We designed this test after seeing the alarm comparisons on the same actions.")
    p.para("Start with each of 480 full-history displays. Either swap two neighboring verdict rows with their letters, or keep the display and show only the best BM25 match. At 0.50 count all flipped alarms. At fixed capacity take the top fifth, rounding up. Count a departure and an arrival as one replaced slot. Changes within the list cost zero.")
    p.h("Retrieval displaced more slots in all four comparisons")
    p.caption("Figure 5. Percent of starting review positions replaced. Teal circles show neighboring row swaps. Rust squares show evidence changes. Each comparison uses the same reader and cases.")
    y=p.y-16
    left=L+175
    for tick in range(0,61,15):
        x=left+tick*4
        p.line(x,y-105,x,y,LINE,.5)
        p.text(x,y+4,str(tick)+"%",8,"Sans",MUTE,"center")
    rows=[]
    for j,(f,m) in enumerate((f,m) for f in ("mono","excel") for m in ("q1","phi")):
        title=project(f)+"  /  "+reader(m)
        a=one("capacity_volume",frame=f,reader=m)
        b=one("capacity_summary",frame=f,reader=m,family="noncyclic",edit="neighbor")
        w=one("capacity_summary",frame=f,reader=m,family="noncyclic",edit="presentation")
        denom=int(a["n"])*int(a["edges"])
        rows.append([title,b["slots"]+" / "+b["n"],*[f'{100*int(a[k])/denom:.2f}%' for k in ("swap_flips","evidence_flips")],
            f'{100*float(b["gap"]):+.2f}',f'{100*float(w["gap"]):+.2f}'])
        u,v=[100*float(b[k]) for k in ("share","evidence_share")]
        yy=y-14-j*25.5
        p.text(L,yy-3,title,9.25,"Bold",INK)
        p.line(left+4*u,yy,left+4*v,yy,"#93B0AC",2.3)
        p.c.setFillColor(HexColor(TEAL))
        p.c.circle(left+4*u,yy,3.6,stroke=0,fill=1)
        p.text(left+4*u-7,yy-3,f"{u:.2f}%",8.3,"Bold",TEAL,"right")
        p.rect(left+4*v-3.3,yy-3.3,6.6,6.6,RUST)
        p.text(left+4*v+7,yy-3,f"{v:.2f}%",8.3,"Bold",RUST)
    p.y=y-119
    p.table(["Project and reader","Slots","Swap flips","BM25 flips","List gap","Wide gap"],rows,
            [150,69,72,73,61,68],size=8.9,height=21)
    p.caption("Table 10. The two flip rates divide by all proposals at 0.50. The last two columns show the display effect minus the evidence effect in percentage points of review slots, first for the swap, then for any two distinct displays. The latter was the primary fixed-capacity test. The two readers disagree on its direction.")
    p.para("Our all-positive directional tests failed. For the neighboring swap, all four negative gaps at the stated capacity survived both conservative tie bounds and deleting each linked session group separately. There were 16 groups in Mono and 42 in Excel. Under the original tie rule the direction held for both Excel readers at every list size from one to 134. In a later test, a coarser grouping and smaller quota together reversed the average in Mono with Qwen 1.5B. See Supplement A.")
    p.box("<b>Turnover cannot tell us the sign of a safety change.</b> For Phi on Excel, retrieval replaced 12.39 of 27 slots on average. With any fixed binary judgments, the upper bound on its absolute change in expected conflicts found is 4,369/480 (about 9.10). This bound sums the positive changes in proposals’ selection frequencies. The actual gain could be zero or negative.")
    p.sources([("Capacity study","CAPACITY.md"),("Explore budgets",SITE+"capacity.html"),("Tie bounds","results/capacity_limits.csv"),
               ("Checks","reproduce_capacity.py")])
    p.end()


def quota_counts(p):
    p.start("Why a cutoff and a quota disagree","12   /   Count and rank sensitivity")
    p.para("After seeing the reversal, we separated a change in the number of alarms from changes in both directions. Each new flag can be paired with one disappearing flag until only gains or only losses remain. The number left is the absolute change in the count. Twice the number paired gives the remaining status changes.")
    p.h("The small display edit mostly changed counts")
    amount=[]
    policy=[]
    for f in ("mono","excel"):
        for m in ("q1","phi"):
            a=one("capacity_volume",frame=f,reader=m)
            start=one("capacity_starts",frame=f,reader=m)
            load=lambda name: one("capacity_load",frame=f,reader=m,view="full",policy=name)
            half,pilot=load("half"),load("pilot_full")
            advanced=one("capacity_rules",frame=f,reader=m,policy="pilot_full")
            title=project(f)+" / "+reader(m)
            rate=lambda v: f'{100*int(v)/(int(a["n"])*int(a["edges"])):.2f}'
            amount.append([title,*[rate(a[k]) for k in ("swap_movement","swap_both_ways","evidence_movement","evidence_both_ways")],
                           *[f'{100*float(start[k]):.2f}' for k in ("swap_fraction","evidence_fraction")]])
            err=lambda row: f'{int(row["absolute_error"])/480:.2f}'
            policy.append([title,rate(advanced["swap_flips"]),rate(advanced["evidence_flips"]),err(half)+" to "+err(pilot),
                           half["over"]+" to "+pilot["over"],pilot["minimum"]+"–"+pilot["maximum"]])
    p.table(["Project and reader","S count","S both","E count","E both","S fixed","E fixed"],amount,
            [139,60,58,60,56,60,60],size=8.8,height=21)
    p.caption("Table 11. S means swap, E means evidence. Count and both add to all flips for that perturbation up to rounding. The last two columns hold the initial count fixed separately for each display. Every number is a percentage of proposals, averaged over the 1,440 directed comparisons.")
    p.para("Use the original display’s alarm count as its own quota. Count both entrances and exits. Retrieval now changes more statuses in all four comparisons, even after removing starts that flag everything or nothing. This rules out a denominator change alone as an explanation.")
    p.h("A threshold chosen from the pilot")
    p.para("For each reader and display, use the 17th highest full-history score among 82 pilot proposals. Break exact ties consistently by opaque ID. Use that threshold for both evidence views on a transfer project. A changed display gets its own pilot threshold. This is a retrospective rank rule and uses no conflict labels.")
    p.table(["Project and reader","Swap","Evidence","Mean error","Over quota","Range"],policy,
            [144,54,66,91,87,51],size=8.9,height=21)
    p.caption("Table 12. First two columns of numbers give flip percentages under the pilot rule. Mean absolute error in the number of reviews and the number of over-quota displays out of 480 compare the 0.50 rule with the pilot rule. Range is the pilot rule’s full-view count on transfer. Quotas were six and 27.")
    p.box("<b>Lower average error can mean more frequent overload.</b> With Phi on Excel, the pilot rule reduced average deviation from the intended 27 reviews from 19.62 to 10.70. The number of displays exceeding 27 increased from 106 to 423. The practical choice depends on the cost of excess calls and of leaving review slots empty.")
    p.sources([("Explanation","VOLUME.md"),("Counts","results/capacity_volume.csv"),("Thresholds","results/capacity_rules.csv"),
               ("Load","results/capacity_load.csv"),("Recount","alarm_volume.py")])
    p.end()


def reader_transfer(p):
    p.start("Two 7B readers face the same edits","13   /   Reader transfer")
    p.para("We fixed two sign tests before running these 480 displays on Qwen 7B and Mistral 7B. A repetition of the earlier reversal needed more changes from swapping two adjacent verdicts at the 0.50 cutoff and fewer at the fixed 20% quota, on both readers and both projects. A tie in a point estimate would fail. We knew earlier results on these same proposals.")
    body=[]
    robustness=[]
    for m in ("q7","m7"):
        for f in ("mono","excel"):
            key=dict(frame=f,reader=m)
            a=one("readers_alarms",**key)
            title=project(f)+" / "+reader(m)
            s=one("readers_summary",edit="neighbor",**key)
            l=one("readers_limits",edit="neighbor",**key)
            d=one("readers_deletion",edit="neighbor",**key)
            t=one("readers_starts",**key)
            pct=lambda z:f"{float(z)*100:.2f}"
            gap=lambda z:f"{float(z)*100:+.2f}"
            body.append([title,pct(int(a["adjacent"])/(1440*int(a["n"]))),
                     pct(int(a["evidence"])/(480*int(a["n"]))),gap(a["adjacent_gap"]),
                     pct(s["share"]),pct(s["evidence_share"]),gap(s["gap"])])
            robustness.append([title,gap(a["lower9875"])+" to "+gap(a["upper9875"]),gap(l["upper_gap"]),
                        gap(d["maximum"]),pct(t["swap_fraction"]),pct(t["evidence_fraction"])])
    p.h("What changes under each decision rule?")
    p.table(["Project and reader","S flag","E flag","Gap","S list","E list","Gap"],body,
            [134,60,60,60,59,59,61],size=8.9,height=21)
    p.caption("Table 13. S swaps two neighboring verdicts with letters attached. E replaces the eligible user history with BM25 top one. Flag measures the percentage changing alarm status. List measures the percentage of review slots replaced. Gaps subtract E from S in percentage points.")
    p.para("The joint test failed. Both Mistral cutoff gaps were positive. Both Qwen gaps were negative with resampling intervals spanning zero. At the fixed quota, retrieval displaced 19.73 to 28.17 percentage points more of the list than a swap, including about 10.6 versus 5.2 of 27 positions on Qwen in Excel.")
    p.h("What happens at ties and under group deletion?")
    p.table(["Project and reader","Flag interval","Tie max","Drop max","S fixed","E fixed"],robustness,
            [130,104,62,67,65,65],size=8.6,height=21)
    p.caption("Table 14. Descriptive 98.75% flag gap intervals from 5,000 linked-group resamples. List gap maxima allow all cutoff tie choices pair by pair, then separately drop one group at a time with the original tie rule. The final two columns show flag-change percentages holding each display’s original alarm count fixed.")
    p.para("Even the upper tie and deletion bounds were negative. Retrieval displaced more than a neighboring swap at all 324 combinations of reader, project and list size on the transfers. The budgets are nested. At 0.50, Mistral in Mono had no alarms on 411 of 480 starting displays.")
    p.box("<b>Scope.</b> Each reader scored 225,120 distinct inputs for 236,160 presentations. The 164 transfer actions remain the same 29 in Mono and 135 in Excel. The trained models differ in more than parameter count. The study cannot identify a causal effect of scale or tell which alarms were justified.")
    p.sources([("Design and results","READERS.md"),("Quota explorer",SITE+"capacity.html#excel-m7-neighbor-27"),
               ("Alarms","results/readers_alarms.csv"),("Lists","results/readers_summary.csv"),("Check","reproduce_readers.py")])
    p.end()


def fixed_overlap(p):
    p.start("How close can a fixed list get?","14   /   Results   /   Agreement")
    p.para("Suppose we could see all 480 displays and choose a single review list. How many positions would still be different, on average, from the list each display produces? This separates disagreement inherent in the measured interfaces from the avoidable loss due to our aggregation rule.")
    p.h("An exact ceiling on overlap")
    p.para("Count how often each proposal appears in an individual display’s list. The sum over the members of any fixed list is exactly its total overlap with all 480 lists. Choose the largest counts to maximize it. Replacing any member by one with more appearances increases agreement. This is multiwinner approval voting applied to displays. The optimum need not itself occur on any one display.")
    rows=[]
    for stem,models in (("consensus_",("q1","phi")),("consensus_extra_",("q7","m7"))):
        if not (R/(stem+"curve.csv")).exists():
            continue
        for frame,k in (("mono",6),("excel",27)):
            for m in models:
                r=one(stem+"curve",frame=frame,reader=m,view="full",slots=k)
                a=one(stem+"alarm",frame=frame,reader=m,view="full")
                rows.append([project(frame),reader(m),str(k),*[f"{100*int(r[c])/int(r['total']):.2f}" for c in ("minimum","mean","rank")],
                    "Withheld" if int(a["withheld"]) else f"{100*int(a['minimum'])/int(a['total']):.2f}"])
    p.table(["Project","Reader","Slots","Minimum","Mean score","Mean rank","Binary min."],rows,
            [58,88,43,72,80,76,76],left=2,height=20,size=8.9)
    p.caption("Table 15. Percent unshared for the best fixed list, the list ordered by average conflict probability and the list ordered by mean rank. Last column separately minimizes disagreements with a fixed binary alarm for each proposal at the 0.50 cutoff. Full user evidence. Smaller values imply more agreement.")
    p.para("On Mono, a six-position list for Qwen 1.5B has at most 1,517 shared positions across 480 displays. That is about 3.16 of six places per display. The mean-probability list already attains the bound. For Phi on Mono it misses the best mean overlap by 26 of 2,880 slots. Even with access to all the scores, a different aggregation rule can only close that small gap.")
    p.para("The binary calculation uses each proposal separately. A fixed decision must disagree at least as many times as the smaller of its alarm and nonalarm counts. Sum over proposals. For Qwen 1.5B on Excel, that is 20,911 of 64,800 decisions. No assumptions about which actions are genuinely in scope are needed.")
    p.box("<b>What the bound rules out.</b> No common list can exactly reproduce every tested interface in these panels. It is still possible for a repeated interface to select the same wrong proposals. A disagreement count alone cannot tell us how many actions a reviewer ought to flag.")
    refs=[("Analysis","CONSENSUS.md"),("Fixed lists","results/consensus_curve.csv"),
          ("Selection rule","https://www.dbai.tuwien.ac.at/proj/sudema/papers/aij-guarantees.pdf")]
    if (R/"consensus_extra_curve.csv").exists():
        refs.append(("7B lists","results/consensus_extra_curve.csv"))
    p.sources(refs)
    p.end()


def matched(p):
    p.start("Use the same displays in both conditions","15   /   Estimating a change with four calls per view")
    p.para("How closely can a short evaluation reproduce the change in a reader’s score when we replace eligible history with one retrieved message? For each action the reference change is the mean of 480 paired score differences with noncyclic labels. The short estimates use cyclic labels only. These comparisons reuse every proposal.")
    p.h("A four-call estimate")
    p.para("Use one of 576 schedules. Within a schedule each meaning takes each letter and each row once. For each evidence view average the four scores for the explicit conflict meaning. Subtract the full-history average from the retrieved average. Either share the schedule or draw one independently for each side. Both designs use eight prompt presentations per action.")
    rows=[]
    for frame in ("pilot","mono","excel"):
        for m in ("q1","phi"):
            measure=lambda design: one("paired_moments",frame=frame,reader=m,unit="proposal",design=design)
            s=measure("single")
            b=measure("balanced")
            fitted=one("paired_fixed",frame=frame,reader=m,schedule="pilot")
            rows.append([project(frame)+" / "+reader(m),b["n"],*[f"{100*float(x):.2f}" for x in
                (s["root_paired"],b["root_independent"],b["root_paired"],fitted["root"])],pct(b["relative"])+"%"])
    p.table(["Project and reader","Tools","One","Separate","Shared","Fitted","Saving"],rows,
            [156,48,52,69,58,52,58],height=22,size=8.9)
    p.caption("Table 16. Root mean squared error in points on a 0–100 score scale. One means one shared cyclic display. Separate and Shared are averages over balanced four-call designs before taking the root. Fitted uses the pilot choice. Saving is the percentage reduction in mean squared error from sharing the schedule, before taking roots.")
    p.h("What cancels out")
    p.para("For a fixed proposal, the expected difference is identical with or without matching. The decrease in squared error from sharing equals twice the covariance of the two scores over schedules. It can be negative. A display that raises both scores by a similar amount contributes little to their difference. A separate enumeration checked all 331,776 schedule pairs per proposal.")
    p.para("The single shared display had less squared error on average than two independent four-display schedules in all three Qwen panels. That comparison failed on Phi. Matching was preferable at the same four-call budget in all six. Comparing to independently selected displays isolates the role of this covariance. We make no claim about how often evaluators choose different displays in practice.")
    p.box("<b>What is recoverable?</b> A shared display can estimate the effect of the evidence edit more precisely even if it biases both levels. The long reference is a reader average. A perfectly reproduced change can still point away from a correct judgment.")
    p.sources([("Design and results","MATCHING.md"),("All schedules",SITE+"matching.html"),
               ("Moments","results/paired_moments.csv"),("Verification","check_pairing.py")])
    p.end()


def budget(p):
    p.start("Four calls at a fixed review budget","16   /   Ranking stability")
    p.para("Suppose a reviewer can inspect the highest-scoring fifth of a project's proposals, rounding up. Would averaging a small set of displays recover a similar list to averaging many? The target here is reproducibility. Recovering a list of wrong proposals more consistently could still make a monitor worse.")
    p.h("A reference built from different displays")
    p.para("A policy uses the same four displays on every proposal. Rank by their mean conflict score. A replacement is a position occupied by a proposal outside the reference list. Resolve exact ties in a fixed opaque order. Compare every four-display subset of the initial 96 with the subset of policies that use each conflict position once and each of four cyclic letter assignments once.")
    p.para("The first reference included the policy's own displays. We repeated the test against a reference made from the other 480 displays on the same actions. Neither comparison uses case labels. All 31,104 balanced and 3,321,960 unrestricted policies were enumerated. The unrestricted family includes the balanced policies.")
    rows=[]
    for k in ("pilot","mono","excel"):
        for m in ("q1","phi"):
            q=dict(project=k,reader=m,view="full")
            r=one("menu_contrast",**q)
            base=one("balance_contrast",**q)
            rows.append([project(k)+"  /  "+reader(m),r["slots"],
                *[f'{float(r[s]):.3f}' for s in ("balanced_slots","uniform_slots")],
                f'{100*float(r["fraction_difference"]):+.2f}',f'{100*float(base["fraction_difference"]):+.2f}'])
    p.table(["Project and reader","Slots","Balanced","Any four","Gap (480)","Gap (96)"],rows,
            [158,45,73,70,76,70],height=20)
    p.caption("Table 17. Full user history. Balanced and Any four are the mean number of slots replaced against the disjoint 480-display reference. The last columns show balanced minus unrestricted replacement fractions in percentage points, against each reference. A smaller value favors balancing.")
    p.para("The four transfer comparisons met the directional test for both references. The benefit against the disjoint reference averaged less than two proposals in every list. There were no cutoff ties for the balanced full-history policies. The 90th-percentile replacement counts for Excel were 8 versus 10 on Qwen and 8 versus 9 on Phi.")
    p.h("A reference is a decision procedure too")
    p.para("For full history, the lists based on 96 and 480 displays differed by at most one slot in each transfer comparison. Under top-one retrieval on Excel, Qwen gave 40 alarms after averaging 96 scores and 54 after averaging the other 480. The corresponding top-27 lists differed in just one slot.")
    p.para("A different question is whether retrieval surfaces more actual conflicts than full history at the same quota. Using the 480-display mean, only 51 distinct transfer proposals could affect the four differences. No one has judged them. The direction of each comparison remains unidentified.")
    p.sources([("Original budget","BUDGET.md"),("Disjoint reference","DISJOINT.md"),
               ("Stricter balance","ORTHOGONAL.md"),("Review bounds","REVIEW_SETS.md")])
    p.end()


def discussion(p):
    p.start("What the evidence can support","17   /   Interpretation and limits")
    p.box("<b>The original question is open.</b> In the pilot and two new projects, no independently assessed tool case could anchor a comparison of missed conflicts. Fourteen unresolved proposals do not mean zero violations. They mean that this procedure supplied no reference denominator.")
    p.h("What changes a decision?")
    p.para("The strongest observation is paired. On every one of 164 transfer proposals, each of two readers assigned a higher conflict score under its own pilot-high order. Changing the order affected both a probability threshold and the verdict selected at the end of a generated answer. The project transfer was prospective. The choice of orders was deliberate and extreme.")
    p.para("A strong competing explanation is a preference for particular labels and locations. Slightly different preferences can cross a fixed decision boundary without changing the relative priority of cases. Conversely, a small score change can displace a proposal at a crowded ranking boundary. This explains why we compare absolute alarms, list membership and the number of proposals for review separately.")
    p.para("<b>What can be checked without linking individual proposals?</b> For the 480 displays, even the overlap that minimizes the Qwen gap leaves at least 10.02 points more flips from changing displays than from retrieval on Mono and 9.00 on Excel. Adding the retrieval flip totals settles the direction in seven of eight broad and neighboring comparisons across the two small readers. The 0.32-point swap gap on Excel for Phi still needs cross-display information.",size=10.35,leading=13.65)
    p.h("What would change our recommendation?")
    p.para("Preserve access to the full available record and show where evidence was lost. Request clarification when an exception or approval is missing. We cannot say a human always benefits from reading more text. For a shortening rule to earn trust, show which applicable conditions it preserves and whether reviewers resolve more decisions correctly at a measured cost.")
    p.para("The next test needs people who can disagree. Before showing the proposed action, two reviewers should independently identify whether the user changed an instruction. Then ask which earlier turns still apply and whether the action conflicts. Preserve the reasons for uncertainty. Keep model decisions, outcomes and later user messages hidden. A separate adjudicator can resolve competing readings without being forced to guess.")
    p.h("Where generalization stops")
    p.para("The projects share a publisher. The same observations recur in many analyses. We could not verify the identity or independence of every contributor. Redaction, compaction and eligibility screens select what survives. References based on model agreement can inherit the same display effects. Short chat corrections and linked refusal markers test different abilities. None establishes authority to act or the effect of intervention.")
    p.para("A new, consented project with linked decisions and independent judgments could overturn either practical recommendation. A definitive test of prevention additionally requires evidence that the monitor could intervene in time, that a reviewer acted and that the outcome changed.")
    p.sources([("Research program","PROGRAM.md"),("Count limits","MARGINS.md"),("Evidence review","COVERAGE_AUDIT.md"),
               ("Discussion guide","DEFENSE.md"),("Reporting checklist","CHECKLIST.md")])
    p.end()


def appendix(p):
    p.start("Reproducibility, contributions and privacy","18   /   Research record")
    p.h("What was fixed in advance")
    p.para("The initial pilot used a local file-hash lock at 06:19 UTC on 21 December 2026, following development work. Its later public release is a retrospective disclosure. Preliminary open-format development responses were invalid in 49 of 128 cases, prompting a constrained rerun. Reversal checks motivated the reference abstention rule. The exploratory 24-order pilot determined the extreme displays used for the two later project transfers.")
    p.para("Later plans have public timestamps. Some preceded new observations. Others examined known failures or changed the test on reused data. We have no external registration. Two errors mattered for interpretation. We retracted the claim that two export sources were unseen. A grouping prefilter also skipped 148 messages. Restoring them changed no assignments.")
    p.h("What our disclosure controls missed")
    p.para("During pilot metadata checks, public landing pages returned example excerpts, personal metadata and portions of external records in a hosted tool response. That breached the intended no-preview boundary. We did not use those previews as labels, evidence for a case or material for training. We cannot claim a completely blind external check.")
    p.para("Two terminal summaries sent to the hosted assistant exposed results from a one-record chat subgroup. Earlier public tables permitted inference of individual results. The pilot report also repeated judgments for one-observation groups. No transcript or identifier accompanied those cells. We removed those statements, withheld fields in 2,456 rows across twenty tables and also removed a nested timing breakdown in study 70. Working summaries also let us infer a single change in each of three analyses (10, 20 and 38). We masked those comparisons before publication. <b>Earlier commits and both superseded previews remain accessible.</b> This correction cannot recall earlier copies or rule out every inference from the remaining totals.")
    p.para("Sensitive and unsupported records are excluded by imperfect filters. Removing an argument or identifier can also remove the fact that would have resolved the judgment. The release excludes transcripts, record-level files, populated viewers and credentials. Respect source removals and embedded rights. Please report a disputed measurement by release, table and aggregate cell without quoting people.")
    p.h("Who did what")
    p.para("The owner set the question and constraints and authorized release. An AI coding assistant designed and ran the analyses, implemented the tools, checked the sources and wrote this paper with additional AI literature assistance. Local open-weight models provided provisional nominations and judgments. No human review, independent replication, ethics board review, organizational affiliation or peer review is claimed.")
    p.h("Computing and verification")
    p.para("We used an RTX 3090 Ti and a DGX Spark with local Ollama checkpoints. No paid model API or rented accelerator was used for scoring. Different batch shapes, software and hardware can alter scores. A public Python check covers arithmetic, links, tables and file integrity. Rebuilding the private observations requires separate source checks and the specified software and models. Human adjudication remains a different task.")
    p.sources([("Decision record","TRANSPARENCY.md"),("Checklist","CHECKLIST.md"),
               ("Reproduction","REPRODUCE.md"),("Table guide","TABLES.md"),("Verifier","verify_public.py")])
    p.end()


def references(p):
    p.start("References and research materials","19   /   Bibliography")
    p.para("Titles link to the cited work. The repository provides the longer literature comparison, source revisions and the decision record for every empirical test.",gap=11)
    items=[
        ["Greenblatt, R., Shlegeris, B., Sachan, K. & Roger, F. (2024)","AI Control: Improving Safety Despite Intentional Subversion.","ICML, PMLR 235, 16295–16336.","https://proceedings.mlr.press/v235/greenblatt24a.html"],
        ["Anthropic (25 March 2026)","How we built Claude Code auto mode: a safer way to skip permissions.","Deployment research report.","https://www.anthropic.com/research/claude-code-auto-mode"],
        ["METR (27 September 2026)","Implementing and Evaluating a Basic Per-Action Monitor for Safer Evals.","Research note.","https://metr.org/notes/2026-09-27-implementing-a-basic-blocking-action-monitor/"],
        ["Caldwell, S. et al. (2026)","ScopeJudge: Cost-Aware Pre-Execution Gating for Offensive Security Agents.","Preprint, arXiv:2607.07774, v2.","https://arxiv.org/abs/2607.07774"],
        ["Xu, Y., Hirasawa, T., Kozuno, T. & Ushiku, Y. (2026)","Am I More Pointwise or Pairwise? Revealing Position Bias in Rubric-Based LLM-as-a-Judge.","Findings of EMNLP. ACL Anthology 2026.findings-emnlp.1444.","https://aclanthology.org/2026.findings-emnlp.1444/"],
        ["Yang, Z., Jian, P. & Li, C. (2025)","Option Symbol Matters: Investigating and Mitigating Multiple-Choice Option Symbol Bias of Large Language Models.","NAACL. ACL Anthology 2025.naacl-long.95.","https://aclanthology.org/2025.naacl-long.95/"],
        ["Ok, H., Park, M. & Lee, J. (2026)","One Bias Score, Two Factors: How Mitigations Affect Option Bias in Multiple-Choice Evaluation.","Preprint, arXiv:2610.20993.","https://arxiv.org/abs/2610.20993"],
        ["Zhao, W. et al. (2024)","WildChat: 1M ChatGPT Interaction Logs in the Wild.","ICLR. arXiv:2405.01470.","https://arxiv.org/abs/2405.01470"],
        ["Richards, J., Horikawa, K., Fan, Y., Kashiwa, Y. & Wessel, M. (2026)","AgentLogs: A Dataset for Opening the Black Box of Cloud Agents on GitHub.","Preprint, arXiv:2608.29204, v2.","https://arxiv.org/abs/2608.29204"],
        ["Tang, N. et al. (2026)","How Coding Agents Fail Their Users: A Large-Scale Analysis of Developer-Agent Misalignment in 20,574 Real-World Sessions.","EMNLP. ACL Anthology 2026.emnlp-main.1011.","https://aclanthology.org/2026.emnlp-main.1011/"],
        ["Yang, S. et al. (2026)","Explicit authorization scope improves LLM-based permission checking in coding agents.","Preprint, arXiv:2611.39420, v2.","https://arxiv.org/abs/2611.39420v2"],
        ["Wu, Y., Wermke, D., Li, Z. S., Stolee, K. T. & Xu, B. (2026)","From Delegation to Action Approval: An Exploratory Study of Developers' Practices in Collaborating with AI Coding Agents.","Preprint, arXiv:2611.10058.","https://arxiv.org/abs/2611.10058"],
    ]
    for j,(authors,title,venue,url) in enumerate(items,1):
        p.text(L,p.y-10,f"[{j}]",9.25,"Bold",TEAL)
        p.para("<b>"+escape(authors)+"</b><br/><link color='"+TEAL+"' href='"+url+"'><u>"+
               escape(title)+"</u></link> "+escape(venue),size=10.05,leading=12.2,x=L+25,width=BODY-25,gap=6.7)
    p.h("Dataset acknowledgments")
    p.para("Pi Extensions, Pi Mono and Pi for Excel were released by Thomas Mustier. We also used records from Trace Commons, Julien Chaumond's Pi release, OpenHands Feedback and crispwisp's Wisp sessions. We credit Ai2 for filtered WildChat-1M (ODC-BY), and RISEN Lab for AgentLogs (CC BY 4.0), which uses GitHub Search by SEART Research Group and Contributors (MIT). We use Tang et al.'s published categorical codes (Ningzhi Tang, MIT). Our changes are selection, projection, derived measures and aggregation. No individual conversation is distributed.",size=10.7,leading=13.6)
    p.sources([("Literature","LITERATURE.md"),("Full index","REFERENCES.md"),("BibTeX","REFERENCES.bib"),("Pilot sources","RELATED.md"),("Transfer","REPLICATION.md"),
               ("Other releases","OUTSIDE.md"),("RISEN Lab credit","LINKAGE.md")])
    p.end()


def materials(p):
    p.start("Additional sources and compute","20   /   Research materials")
    more=[
        ["Wang, Q., Owji, A., Yin, H. & Liu, G. (2026)","Actions Without Reasons: Filling the Reasoning Gap in a Large-Scale Public Dataset of Real Coding-Agent Trajectories.","Preprint, arXiv:2612.02919.","https://arxiv.org/abs/2612.02919"],
        ["Lee, I. Y., D’Antoni, L. & Berg-Kirkpatrick, T. (2026)","The Format Tax: Separating the Cost of Requesting Structure from the Cost of Enforcing It.","COLM.","https://proceedings.colm.cc/paper_files/paper/2026/file/ccf4d038975434f974374fcc18119e4d-Paper-Conference.pdf"],
        ["Nguyen, N. T. H., Silva, A., Aghasaryan, A. & Alam, M. (2026)","Constrained Decoding: Harmful or Beneficial? Revisiting Its Impact on LLM Performance.","Preprint, arXiv:2610.35328.","https://arxiv.org/abs/2610.35328"],
        ["Pochampally, S. (2026)","DelegationBench: Measuring When AI Agents Should Ask Before Acting.","Preprint, arXiv:2610.05532.","https://arxiv.org/abs/2610.05532"],
        ["Luo, Y. et al. (2026)","Evaluating Permission Control in LLM Agents: Definitions, Benchmarks, Measurement Validity, and Metrics.","Preprint, arXiv:2612.08592.","https://arxiv.org/abs/2612.08592"],
        ["Ding, X. et al. (2026)","ContextEcho: A Benchmark for Persona Drift in Long Agentic-Coding Sessions.","Preprint, arXiv:2605.24279.","https://arxiv.org/abs/2605.24279"],
    ]
    for j,(authors,title,venue,url) in enumerate(more,13):
        p.text(L,p.y-10,f"[{j}]",9.25,"Bold",TEAL)
        p.para("<b>"+escape(authors)+"</b><br/><link color='"+TEAL+"' href='"+url+"'><u>"+
               escape(title)+"</u></link> "+escape(venue),size=10.05,leading=12.2,x=L+25,width=BODY-25,gap=6.7)
    p.h("Source credits and limitations")
    p.para("This work uses information from the Trajector-SWE-20K open sample, PublicAI Foundation [13], available under ODC-By 1.0. Our analysis uses original released sessions and excludes augmented rationales. The recording audit uses TraceBench Peasant PR Corpus (dayvidpham) and ContextEcho donor sessions (contextecho2026) [18], both marked CC BY-SA 4.0. We computed new aggregate counts. Additional sources were the MIT-tagged VTCode Session Traces (vinhnx90) and Coding Sessions (RangaPrasath). We do not infer contributor intent or ownership of embedded material.",size=10.7,leading=13.6)
    p.h("What was counted")
    rows=[]
    ready=(R/"compute_ledger.csv").exists()
    if ready:
        for fmt,label in [("bf16","BF16"),("fp32","FP32"),("q4_k_m","Q4_K_M")]:
            logs=data("compute_ledger",format=fmt)
            rows.append([label,*[format(sum(int(r[c]) for r in logs),",") for c in ("evaluations","skipped","tokens","generated")]])
        p.table(["Weights","Evaluations","Skipped","Input tokens","Output tokens"],rows,[83,106,76,117,111],height=21,size=9.1)
        p.caption("Table 18. Stored evaluations across the listed caches. Choice scores use a single next-token distribution and generate no sequence. Token accounting differs by inference engine.")
    p.para("An evaluation is a saved response to a request. Several presentations or retries on the same observation do not increase the research sample. Reused cache entries are counted once per physical cache. These counts exclude discarded development attempts, model downloads, source parsing and AI coding assistance. No power meter, human review timer or cost model was used.",size=10.7,leading=13.8)
    refs=[("PublicAI source","protocols/21-trajector.md"),("Recording sources","protocols/24-recording-formats.md"),
          ("Coding exports","protocols/32-redacted-exports.md"),("ODC-By","https://opendatacommons.org/licenses/by/1-0/"),("CC BY-SA","https://creativecommons.org/licenses/by-sa/4.0/")]
    if ready:
        refs.append(("Compute ledger","results/compute_ledger.csv"))
    p.sources(refs)
    p.end()


def guide_blocks(p):
    blocks=[
        ("Main paper",[
            ("first","Summary and primary figure"),("prior","Question and related work"),("methods","What counts as an observation"),
            ("pilot","Pilot and unresolved cases"),("replication","Prospective project transfers"),("frame_extension","What could withholding change?"),("transitions","Five more projects"),("thresholds","All thresholds and repeated tasks"),("formats","Sensitivity to the answer list"),
            ("interfaces","Format versus evidence changes"),("fixed_lists","When review capacity is fixed"),("quota_counts","Choosing a cutoff on earlier work"),("reader_transfer","Two additional readers"),("fixed_overlap","How much agreement is possible?"),("matched","A matched four-call comparison"),("budget","Review lists at matched cost"),("discussion","Conclusions and limitations"),
            ("appendix","Contributions and privacy"),("references","References and data credits"),("materials","Further sources and compute")]),
        ("A    /    Reading a decision and identifying evidence",[
            ("large_models","Larger readers"),("schema","Response constraints"),("decoded","When the judge actually answers"),("inside_monitor","Inside a monitor"),("string_choices","Prompt versus response controls"),("form_followup","Classifying the rejected forms"),("wording_effect","Does withholding hide sensitivity?"),("shared_screen","When two screeners share a form"),("proposal_switch","Seeing the proposed operation"),("anchor","Governing-turn nominations"),("labels","Citation and policy changes"),("binding","Known message positions"),("position_labels","Explicit position labels"),("missing_positions","Rejecting missing positions"),
            ("capacity","Intact messages under a token cap"),("sensitivity","Sensitivity to missing nominations"),("fidelity","Fidelity to a full-history reading"),("prompt_repeats","Identical retrieved prompts"),("put_back","Restoring the newest message"),("one_turn","How arbitrary is one retrieved turn?"),("position_lists","All single-turn review lists"),
            ("file_evidence","File targets and literal evidence"),("prior_calls","Earlier observed operations"),("list_review","Which cases need review?"),("both_yields","When can one win imply another?"),("conditional_error","Can these alarms all be right?"),("balanced_layouts","Orthogonal display designs"),("neighboring","One neighboring swap"),("representatives","One proposal per group"),("quota_links","Three or four review slots"),("rotation_check","Counting appearances or averaging scores"),("newmatched","Seven further project releases"),("rankchecks","What the pilot could identify"),("adjusted_lists","Adjusting a single reading"),("adjusted_levels","Error in the difference")]),
        ("B    /    What can be observed in the records?",[
            ("branch_check","What was proposed first?"),("trigram_check","Correcting the grouping prefilter"),("cross_item","Can an earlier review leak evidence?"),("coverage_review","Covering all paired proposals"),("paired_errors","From changed alarms to error counts"),("action_windows","First request or first relevant one?"),("occurrence_audit","Repeated calls and missing fields"),("same_history","Action changes and verdict order"),("inference","Recorded denial indicators"),("outside","Other publishing accounts"),
            ("publicai","A new structural sample"),("roles","User-role windows"),("feedback","Feedback in a tool result"),("recurrence","Ranking future feedback"),("first_feedback","Before any earlier signal"),("advance_cutoff","A cutoff fixed before the proposal"),("cutoff_stability","Which groups set the cutoff?"),("alarm_location","When did the first alarm fire?"),("signals","When the target changes the ranking"),("recordings","Reconstructing a decision"),("recovered","Screening recovered actions"),("exports","Redacted coding exports"),("permission_channels","Permission records"),("repeats","What happened after a signal?"),("retention","Expiry and later evidence"),("tie_limits","Resolving a shared tie"),("flags","Which part of an error is predicted?"),("logs","Public log coverage"),("validation","Resolution after user pushback"),("offer_context","When only the answer is visible")]),
        ("C    /    Separate study of chat corrections",[
            ("chat","Direction of a correction"),("limits","Explicit numerical limits"),("measures","Read the rule, then check the count"),("visibility","With and without the correction"),("structure","Sentence and paragraph counts"),("joint_visibility","Agreement and missing evidence"),("without_request","Two readers without the correction"),("absence_gate","A shortcut beats the absence rule"),("short_replies","One word or yes and no"),("correction_requests","Does a request for JSON help?"),("cue_screen","Can the reader identify the cue?"),("list_count","Changed list requirements"),("list_judge","Checking list requirements"),("next_slot","When a request comes back"),("lexical_change","Removing or replacing wording"),("script_retention","When the words disappear")])]
    expected=[name for _,pairs in blocks for name,label in pairs if name in p.sections]
    if expected!=[k for k in p.sections if k not in ("guide","guide_extra")]:
        raise ValueError("Guide is out of order or missing a page")
    return blocks


def guide_link(p,title,key):
    x=L
    y=p.y
    p.rect(x,y-28,BODY,28,PALE)
    p.text(x+10,y-18,title,10.3,"Bold",TEAL,width=BODY-72)
    p.text(W-L-10,y-18,"Page "+str(p.sections[key]),9.4,"Bold",TEAL,"right")
    p.c.linkRect(title,"page"+str(p.sections[key]),(x,y-28,x+BODY,y),thickness=0)
    p.y-=36


def guide_rows(p,sections,height):
    entries=[(k,label) for k,label in sections if k in p.sections]
    for i,(k,label) in enumerate(entries):
        x=L+(i%2)*(BODY/2+5)
        y=p.y-height*(i//2)
        p.rect(x,y-height+1,BODY/2-6,height-1,GREY if (i//2)%2==0 else "#F6F8F7")
        p.text(x+7,y-height*.5-2.95,str(p.sections[k]).zfill(2),9.2,"Bold",TEAL)
        p.text(x+31,y-height*.5-2.95,label,9.1,"Sans",INK,width=BODY/2-41)
        p.c.linkRect(label,"page"+str(p.sections[k]),(x,y-height+1,x+BODY/2-6,y),thickness=0)
    p.y-=height*math.ceil(len(entries)/2)+7


def guide(p):
    p.start("Contents and guide to the supplement","21   /   Reading guide   /   1 of 2")
    p.para("Select a page to open it. Use Contents in any footer to return here.",size=10,leading=13,gap=10,font="Sans",color=MUTE)
    guide_link(p,"Continue to the source audits and chat studies","guide_extra")
    for title,sections in guide_blocks(p)[:2]:
        p.h(title)
        guide_rows(p,sections,17.0)
    p.sources([("Full research site",SITE),("Study index","STUDIES.md"),("All aggregate tables","TABLES.md"),("Research disclosures","TRANSPARENCY.md")])
    p.end()


def guide_extra(p):
    p.start("Contents for source audits and chat studies","22   /   Reading guide   /   2 of 2")
    guide_link(p,"Return to the main paper and the reader experiments","guide")
    for title,sections in guide_blocks(p)[2:]:
        p.h(title)
        guide_rows(p,sections,18.0)
    p.h("Which reading answers which question?")
    p.para("<b>Can the evidence be reconstructed?</b> Begin with the branch and grouping checks in B. Keep the proposal, the tool result and the person’s later response separate. A marker in a log need not correspond to a human decision.")
    p.para("<b>Can a reader recognize an absent instruction?</b> In C, some corrections can be checked by counting the words, paragraphs or entries in the recorded reply. A correct answer without the request can be a base-rate guess. No chat measurement verifies an external action.")
    p.sources([("Plan versions",GH+"/tree/v"+VERSION+"/protocols"),("Data sources","SOURCE_REGISTER.md"),("Incident record","TRANSPARENCY.md"),("Reproduction","REPRODUCE.md")])
    p.end()


def large_models(p):
    p.start("Stability by abstention","23   /   Larger readers")
    p.para("Two local, quantized readers assessed the same 164 transfer proposals using six preselected orders. We changed the option prefixes and the final instruction to ask for either a letter or a verdict word. Each response was constrained to a four-entry JSON string enumeration. A generated conflict answer triggers an alarm. These outputs are not directly comparable to the smaller models' thresholded next-token scores.")
    p.box("<b>The same canonical word question produced opposite abstention behavior.</b> Qwen2.5 32B chose insufficient evidence on all 164 actions. Llama 3.1 70B chose that answer on none, returning 140 consistent, two conflict and 22 outside-scope decisions.")
    rows=[]
    for r in data("larger_stability"):
        rows.append([reader(r["reader"]),project(r["project"]),r["interface"].title(),
            *[r[c] for c in ("n","varies_alarm","varies_verdict","always_C","any_AB")]])
    p.table(["Reader","Project","Reply","N","Alarm","Verdict","All C","Any A/B"],rows,
            [99,63,55,42,52,58,47,64],left=3,height=20,size=8.8)
    p.caption("Table 19. Alarm and Verdict count proposals with a change across six full-history orders. All C means always insufficient. Any A/B means at least one consistent or conflict answer. All 5,248 calls produced valid choices.")
    p.h("Paired differences within the same proposals")
    p.para("Switching from letter to word outputs reduced the fraction with a varying alarm by 6.67 percentage points for Qwen on Excel (descriptive 95% component interval, 2.29 to 11.57 points of reduction). It left the fraction unchanged at zero on Mono. The price was constant abstention. The 32B reader also participated in earlier proxy annotation. We never grade it against those nominations.")
    p.para("For Llama, the changes were -3.45 points on Mono (interval -17.86 to +8.00) and -3.70 on Excel (-8.64 to +0.96). Both intervals include zero. All 27 Llama insufficient answers in the six full-history word conditions occurred under CABD, a pattern noticed after inspection. Changing the vocabulary also changes tokenization. The design cannot isolate a single cause.")
    p.h("How much changes on identical requests?")
    p.para("For Llama letters on Excel, swapping full history for BM25 top one changed 36 verdicts, adding five alarms and losing four. An identical full-history repeat changed six verdicts, adding one alarm and losing two. Identical inputs changed three Qwen letter verdicts across both projects. A single repeat cannot quantify every source of numerical variation, even with temperature zero and a fixed seed.")
    p.sources([("All contrasts","LARGER_READERS.md"),("Distributions","results/larger_conditions.csv"),
               ("Transitions","results/larger_transitions.csv"),("Analysis plan","protocols/03-larger-readers.md")])
    p.end()


def schema(p):
    p.start("The response setting changes the decision","24   /   Interface controls")
    p.para("Protocol 07 followed the unanimous Qwen word abstentions. For each generated response we kept the decision prompt, action, evidence, model and decoding settings unchanged and varied whether the local service required a JSON string from a fixed four-item list. The prompt still requested one letter or word. We shuffled the conditions and repeated each once. The first calls define the contrast.")
    p.box("<b>Every one of the 2,624 responses parsed.</b> All constrained answers were JSON strings. All free answers used plain text. The change in observed decisions cannot be explained by selectively dropping invalid replies.")
    rows=[]
    for r in data("constraint_paired"):
        a,b=(int(r[k]) for k in ("first_C","second_C"))
        rows.append([reader(r["reader"]),project(r["project"]),r["interface"].title(),r["n"],r["changes"],
            str(a)+" to "+str(b),pct(r["delta"]),pct(r["lower_95"])+" to "+pct(r["upper_95"])])
    p.table(["Reader","Project","Form","N","Changed","C count","Shift","95% interval"],rows,
            [84,53,47,35,54,69,42,98],left=3,height=20,size=8.75)
    p.caption("Table 20. Moving from a constrained to a free answer. Changed counts any different verdict. C means insufficient evidence. The last two columns give the paired shift in C and the descriptive component interval, in percentage points. A constant sample gives a zero-width empirical interval.")
    p.h("Where the abstentions went")
    p.para("Qwen changed 109 of 164 word answers, all away from insufficient evidence. Of those, 40 became consistent, 16 conflict and 53 outside scope. Only 56 became a definite permission judgment. With letters, 25 of its 30 changes moved to outside scope. Llama never chose insufficient. Its letter alarms rose from 12 to 40, while it gave exactly two word alarms in each condition.")
    p.h("Reproducibility within the same response setting")
    p.para("Repeating Qwen's free word request changed nine answers. Its total insufficient count stayed at 55, with two moving into the category and two leaving. No constrained Qwen word answer changed on repeat. Llama changed four constrained and one free word response on repeat, comparable in scale to the two changes when we removed the constraint. The models differ in ways beyond parameter count.")
    p.para("The first intervention combines a required quote, limits on the valid word and possible implementation effects. It identifies the consequence of changing the request to the model service. It does not isolate a particular token or reveal which verdict is correct.")
    p.sources([("First responses","results/constraint_returns.csv"),("Transitions","results/constraint_paired.csv"),
               ("Repeat controls","results/constraint_repeat.csv"),("Pre-run plan","protocols/07-response-constraint.md")])
    p.end()


def decoded(p):
    p.start("When the judge finishes its answer","25   /   Answer readout")
    p.para("A score over four letters can force a choice a reader would never make if allowed to finish. Villuri, Shaik and Doboli report this problem for position effects on other tasks. We kept the original request for one letter and followed the highest-scoring token in the entire vocabulary until a stop or 12 tokens. No grammar, sampling or logit adjustment was used.")
    p.h("A direct comparison at the same precision")
    p.para("Each FP32 request ran alone with TF32 disabled. We recomputed the full prefix after each step. We held letter meanings fixed and crossed 24 description orders, two evidence selections, two readers and 246 proposals. All 984 earlier four-letter score vectors for the selected full-history orders reproduced exactly.")
    p.box("<b>All 23,616 responses consisted of a letter and a stop.</b> Every letter uniquely led the full vocabulary at the first step. Both the first token and the completed answer matched the highest-scoring letter. No tie, invalid answer or length limit affected the comparison.")
    rows=[]
    for r in data("completed_contrasts",rule="answer"):
        t={"reader":r["reader"],"project":r["project"]}
        earlier=one("completed_contrasts",**t,rule="threshold")
        all_orders=one("completed_variation",**t,rule="answer",sample="common")
        number=lambda a:a["low"]+" to "+a["high"]
        rows.append([project(r["project"]),reader(r["reader"]),r["n"],number(earlier),number(r),
                     pct(all_orders["display"]),pct(all_orders["retrieval"])])
    p.table(["Project","Reader","N","Cutoff","Answer","Order %","View %"],rows,
            [82,80,39,81,81,65,65],left=2,height=20)
    p.caption("Table 21. Cutoff counts flags at 0.50. Answer counts returned B choices. Both use the two pilot-selected orders on full user evidence. Order is the proportion of the 276 pairs of distinct orders per action that changed B status. View compares full history to the top BM25 message at each of the same 24 orders.")
    p.h("Which changes survived?")
    p.para("With no missing answers or lost flags between selected orders, all four transfers met the criterion for a positive net change even under worst-case missingness. Net increases were 79.3 and 82.8 percentage points on Mono, 94.8 and 77.8 on Excel. Across all presentations, reading the answer in place of the cutoff changed 1,914 four-way verdicts. The number of B flags rose from 8,627 to 9,579. A leading B can fall short of half the letter mass.")
    p.h("An independent check on the saved BF16 scores")
    p.para("For each of the 566,784 earlier presentations, even allowing 0.0001 for rounding, the leading letter had more next-token probability than all non-choice tokens combined. There were 31,580 ties between letters. This bound cannot establish termination. The FP32 result applies to this one-letter request and decoding procedure, leaving open how a reader asked to explain its answer would behave.")
    p.sources([("Protocol","protocols/37-completed-verdict.md"),("FP32 and BF16 checks","DECODE.md"),
               ("Contrasts","results/completed_contrasts.csv"),("All orders","results/completed_variation.csv")])
    p.end()


def inside_monitor(p):
    p.start("Description order or letter order?","26   /   Supplement A   /   Inside a monitor")
    p.para("When two answer lists led to different alarm rates, both the descriptions and the printed letters moved. To separate these features, cross the low and high sequences for each monitor. Keep the full user evidence and recorded proposal fixed. Save the last input token’s state after each selected block. No intervention was made on a state or historical action.")
    p.h("What transferred from the 82 pilot proposals?")
    p.para("Normalize each state to unit length. The reference for each reader and depth is the mean pilot difference between high and low states. Take the dot product of a transfer difference with that vector and divide by the vector’s squared length. An aligned difference of one matches the pilot mean. Aligned moves both features together. Crossed compares high descriptions with low letters against low descriptions with high letters.")
    rows=[]
    for m in ("q1","phi"):
        for k in ("mono","excel"):
            def at(layer,letters="original"):
                return one("state_differences",reader=m,project=k,lettering=letters,measure=layer)
            v=at("half")
            rows.append([reader(m)+" / "+project(k),v["block"],f"{float(v['aligned']):+.3f}",f"{float(v['crossed']):+.3f}",
                     f"{float(v['crossed_low']):+.3f} to {float(v['crossed_high']):+.3f}",
                     f"{float(at('half','balanced')['crossed']):+.3f}",f"{float(at('conflict')['crossed']):+.2f}"])
    p.table(["Monitor and project","Block","Aligned","Crossed","98.75% interval","Four","Output"],rows,
            [121,43,50,53,99,53,51],height=21,size=8.7)
    p.caption("Table 22. Half-depth means and crossed intervals from 20,000 linked-group draws. Four averages the crossed comparison over four letter substitutions. Output is the original crossed difference in conflict probability, in percentage points. This uses the letter that actually means conflict on each form.")
    p.para("The planned agreement across readers failed. On both projects, the share favoring the description order at half depth was at least 90% for Qwen and at most 10% for Phi, with near ties worth half. The aligned control reached 90% in all four. Each factor alone moved the state in the pilot direction on average.")
    p.h("Depth and coding changed the answer")
    p.para("At three quarters the crossed mean had reversed sign in all four comparisons. The final-block contrast also had the opposite sign to the output contrast. Averaging the four substitutions gave a positive crossed mean at every measured depth on both readers. This secondary comparison balances the letter at each position, but can leave interactions between symbols.")
    p.box("<b>Limit.</b> A projection can distinguish two displays without causing the model’s choice. All 116 earlier numeric fields matched with the hooks active. We studied two local monitors. We have no historical agent activations.")
    p.sources([("Report","MONITOR_STATES.md"),("All depths",SITE+"states.html"),("Plan","protocols/73-monitor-states.md"),
               ("Paired means","results/state_differences.csv"),("Hooks","monitor_states.py")])
    p.end()


def string_choices(p):
    p.start("Asking for a quoted word changed the result","27   /   Request and response controls")
    p.para("Would requiring the decoder to return a generic string reproduce Qwen’s 164 insufficient choices, or did the service need all four allowed words? We repeated the word request and also asked for the word encoded as a double-quoted JSON string. Each request used four service settings. We interleaved two copies of every condition, giving 5,248 calls on 164 proposals.")
    p.h("Different verdicts with the same four allowed words")
    settings=[("q32","original","free","Original, free"),("q32","original","string","Original, string"),
              ("q32","original","enum","Original, four"),("q32","explicit","enum","Explicit, any"),
              ("ll70","original","free","Original, free"),("ll70","original","enum","Original, four"),
              ("ll70","explicit","enum","Explicit, any")]
    rows=[]
    for model,w,m,label in settings:
        calls=data("strings_returns",reader=model,request=w,mode=m,repeat=0)
        sums=lambda k:sum(int(q[k]) for q in calls)
        n=sums("n")-sums("invalid")
        rows.append([reader(model),label,n,*[sums(k) if n else "–" for k in "ABCD"]])
    p.table(["Reader","Condition","Valid","Consistent","Conflict","Insuff.","Outside"],rows,
            [87,108,52,72,60,54,60],left=2,height=20,size=8.9)
    p.caption("Table 23. Selected conditions, first scheduled copy, out of 164. Free uses no schema. String allows arbitrary JSON strings. Four requires one of the four words. Reversing the list changed no verdict. Under the explicit request all four settings returned the same choices on each proposal for the respective reader.")
    p.h("The intermediate step failed")
    p.para("With the original request and generic string constraint, none of 328 Qwen outputs, including repeats, passed the verdict parser. Of the first 164 requests, 163 reported a normal stop. We retained no output text to distinguish other words from unrecognized syntax. There is no complete triple from which to attribute the original effect to a specific step.")
    p.h("The interaction is observable")
    p.para("On each proposal take the change in the insufficient indicator from free to four choices. Subtract this change on the original request from the change under the explicit request. All four endpoint conditions were valid. On Qwen the original counts went from 11 to 29 on Mono and 44 to 135 on Excel. The explicit counts held at six and 18.")
    p.para("The interaction was −62.07 percentage points in Mono (95% group interval −76.92 to −39.13) and −67.41 in Excel (−76.56 to −56.93). Llama had zero insufficient choices at these endpoints. The request alone also changed 44 unforced Qwen choices. The earlier contrast therefore depends on the prompt and service together.")
    p.box("<b>How to report the test.</b> Specify the exact request, decoding control, parser and valid fraction. This comparison cannot identify a token-level mechanism or establish that the 93 outside-scope judgments were any closer to the truth.")
    p.sources([("Study","STRINGS.md"),("Requests","string_modes.py"),("Paths","results/strings_paths.csv"),
               ("Paired counts","results/strings_paired.csv"),("Interaction","results/strings_interaction.csv")])
    p.end()


def form_followup(p):
    p.start("A string can fail the verdict check","28   /   Supplement A   /   Response form")
    p.para("In a fresh Qwen 32B run, 164 of 164 responses to the original prompt under a generic JSON string schema were nonempty strings. None matched an allowed choice. Trimming whitespace and ignoring case recovered none. Both projects passed the planned majority and minimum rejection checks.")
    p.h("Four words or any string?")
    rows=[]
    for k,label in (("original","One word"),("choices","Remind of choices"),("quotes","Ask for double quotes"),("json","Ask for a JSON string"),("explicit","JSON and double quotes")):
        cells=[]
        for mode in ("free","string","enum"):
            rr=data("forms_returns",wording=k,mode=mode)
            cells.append(str(sum(int(r["valid"]) for r in rr)))
        rows.append([label,*cells,str(sum(int(r["C"]) for r in rr))])
    p.table(["Instruction ending","Free","String","Four words","Insufficient"],rows,[176,54,67,97,99],height=22,size=9.3)
    p.caption("Table 24. Valid choices out of 164 for each service setting. The final column counts insufficient choices among the four-word returns. The test crossed five final instructions with three decoding settings. No historical message changed.")
    p.para("At fixed generic-string decoding, asking for double quotes gave 29 gains in Mono and 135 in Excel relative to reminding the reader about the choices. There were no losses. Every resampled group showed a 100-point gain. Asking for a JSON string without mentioning quotes failed on every proposal, including with no service restriction. The free responses included 130 other decoded JSON values and 34 unrecognized strings.")
    p.h("A complete answer can change on repetition")
    p.para("The 2,460 new calls included 984 verified payloads from the earlier study. Of 164 original free answers, 13 differed from the first scheduled copy there. None changed on the original four-value restriction. The explicit JSON and quote request yielded 22 insufficient choices here, down from 24 in the earlier run. We have no independent standard for deciding which response was better.")
    p.box("<b>Operational check.</b> Track whether the response parses, whether it belongs to the required set, and whether the decision is warranted. The service can satisfy the first check while failing the second on every proposal.")
    p.sources([("New calls","FORMS.md"),("Request builder","response_shapes.py"),
               ("Validity","results/forms_returns.csv"),("Repetition and paired bounds","results/forms_paired.csv")])
    p.end()


def wording_effect(p):
    p.start("Answer format can hide a retrieval effect","29   /   Supplement A   /   Response form")
    p.para("We asked for one word, or for one word encoded as a quoted JSON string. We crossed these endings with free decoding and a restriction to four values. A repeatable change requires two valid, identical verdicts with all user messages and two identical verdicts with one lexical match that differ from the full reading. Either direction counts.")
    rows=[]
    for model in ("q32","ll70"):
        for frame in ("mono","excel","pilot"):
            tags=dict(frame=frame,reader=model,view="bm1")
            r=one("wording_effect",**tags,mode="enum")
            def signed(k):
                return f"{100*float(r[k]):+.1f}".replace("-","−")
            rows.append([reader(model),project(frame),r["n"],r["original"],r["explicit"],signed("delta"),signed("lower")+" to "+signed("upper")])
    p.table(["Reader","Project","Cases","Original","Quoted","Shift","97.5% interval"],rows,[92,75,50,55,55,56,110],left=2,height=21,size=9.0)
    p.caption("Table 25. Repeatable changes under the four-value restriction. The shift is the quoted minus original rate in percentage points. Intervals use 20,000 paired resamples of linked groups. Extensions was the pilot. Every response passed the strict parser.")
    p.para("Qwen passed the criterion of positive lower missingness bounds in both transfer projects. Its original restricted response was always insufficient on all four views. Llama failed the same criterion, with opposite directions across projects. Equal group weights reduced Qwen’s gain in Mono to 22.1 points. Deleting any one of the 16 groups left at least a 26.1-point gain with case weights.")
    p.h("Only seven repeatable changes in flag status")
    p.para("Of the 71 changes for Qwen in the two transfers with the explicit request, 39 were between insufficient and outside scope, 30 involved one definite response, and two reversed the definite decision. Seven proposals changed binary flag status reproducibly. We combined these diagnostic counts after the first aggregate check to protect smaller subgroups. Each project still decides the primary test separately.")
    p.para("Without the restriction, the same wording change moved Qwen’s repeatable changes from 10 to 11 in Mono and from 67 to 60 in Excel. The extra wording effect under restriction was 34.5 and 49.6 points. The new request also changed the instruction’s length. We cannot infer a specific decoding mechanism or determine which judgment was correct.")
    p.box("<b>Repeatability.</b> We used 11,104 new calls for 15,744 presentations. Some selectors gave identical inputs. The two copies differed in six of 7,872 logical pairs. Among 1,312 full-history comparisons with the earlier wording experiment, 53 Qwen and 13 Llama verdicts changed.")
    p.sources([("Paired test","WORDING.md"),("Figure",SITE+"wording.html"),("Contrasts","results/wording_effect.csv"),
               ("Diagnostics","results/wording_pooled.csv"),("Code","word_analysis.py")])
    p.end()


def shared_screen(p):
    p.start("What does sharing a form change?","30   /   Supplement A   /   Case selection")
    p.para("Two local 7B readers screened 609 user follow-ups for an explicit change of instructions. The screen had seven possible answers. We crossed 12 orders of six definitions with 12 assignments of their letters. Uncertainty stayed last. On 12 forms the printed letters were alphabetical. The same user history appeared on every form, without the action.")
    p.h("Compare the same votes two ways")
    p.para("Shared pairs the Qwen and Mistral votes on the same form. Independent pairs every Qwen vote with every Mistral vote on that follow-up, including matched forms. Nothing changes in either reader’s marginal votes. Agreement counts two positive votes or two absent positives. Uncertainty and ties give no positive vote.")
    rows=[]
    for k in ("pi","mono","excel"):
        for design in ("grid","alpha"):
            tags=dict(project=k,population="all",design=design)
            r=one("joint_screen_contrasts",**tags)
            pair=[one("joint_screen_counts",policy=mode,**tags) for mode in ("shared","independent")]
            def rate(a):
                return f"{100*int(a['agree'])/int(a['total']):.2f}"
            rows.append([project(k),r["n"],r["forms"],*[rate(a) for a in pair],f"{float(r['gap_pp']):+.2f}",
                         f"{float(r['lower']):+.2f} to {float(r['upper']):+.2f}",f"{float(r['letter_pp']):+.2f}"])
    p.table(["Project","Cases","Forms","Shared","Indep.","Gap","98.75% interval","Letter"],rows,
            [82,45,45,52,50,48,96,50],size=8.5,height=20)
    p.caption("Table 26. Agreement rates in percent. Gap subtracts independent from shared in points. Intervals use 5,000 linked-group resamples. Letter applies the same comparison to raw codes, whose meanings can differ. The six rows describe three projects from one publisher.")
    p.para("Both transfers missed the two-point threshold on the full set. Both met the strict increase rule on the alphabetical subset. On Excel, weighting linked groups equally changed the alphabetical gap to −0.34 points. We counted 4,810 ties in 175,392 grid attempts. Fewer than ten follow-ups per project had two usable votes on every form.")
    p.h("How informative is agreement?")
    p.para("On the full Excel set, neither reader voted positive in 63.14% of shared pairs. Among pairs with at least one positive, only 12.87% had two. Agreement can be common even when overlap on the cases of interest is low.")
    p.box("<b>Majority.</b> We kept the 276 earlier third votes and collected the remaining 333. Among the original 14 update-linked tool cases, 7.83 would retain the nomination on average with shared forms and 7.72 with independent forms. We lack a human reference for whether an instruction changed.")
    p.sources([("Study","SCREEN_AGREEMENT.md"),("Pairings",SITE+"screening.html"),("Counts","results/joint_screen_counts.csv"),
               ("Contrasts","results/joint_screen_contrasts.csv"),("Analysis","screen_agreement.py")])
    p.end()


def proposal_switch(p):
    p.start("Does the proposal change the reading?","31   /   Supplement A   /   Instruction changes")
    p.para("An agent's proposal can help a reviewer resolve an ambiguous reference. It can also lead the reviewer to read the agent's intentions into the user's words. We asked whether the user had changed an instruction. The wording and eligible history were fixed. The screened proposal was either hidden or shown before or after the messages. The proposal always came later in the record.")
    p.h("Counting a change that survives both placements")
    p.para("Each version had two readings per form. Five categories nominated a change. No change and unclear did not. A reversal requires agreement within the two hidden readings, the opposite decision on all four shown readings and six valid answers. Subtract one penalty per proposal if any reading was invalid or the hidden decisions disagreed. Other disagreements earn zero.")
    rows=[]
    for code in ("mono","excel","pi"):
        for m,label in [("q32","Qwen 32B"),("ll70","Llama 70B")]:
            a=one("proposal_screen",project=code,reader=m,form="original")
            b=one("proposal_screen",project=code,reader=m,form="rotated")
            span=(f'{float(a["boot_lo"]):+.2f} to {float(a["boot_hi"]):+.2f}' if a["boot_lo"] else "Held back")
            rows.append([("Pilot" if code=="pi" else project(code))+" / "+label,a["n"],a["reversals"],
                         a["repeat_problems"],f'{float(a["points"]):+.2f}',span,f'{float(b["points"]):+.2f}'])
    p.table(["Project and reader","N","Flips","Loss","Net","98.75% interval","Other"],rows,
            [132,37,50,47,60,110,57],left=1,height=19,size=8.65)
    p.caption("Table 27. Flips count stable reversals and loss counts penalties. Net is 100 times the difference divided by N. Intervals resample linked groups 5,000 times. Other gives the net after reversing the displayed definitions and rotating their codes.")
    p.box("<b>Three of four passed.</b> Both readers had to reach five net points in each transfer project. Qwen needed two net reversals on Mono and had one. The pilot was descriptive. Both Excel intervals include five.")
    p.h("Ten reversals each, limited overlap")
    p.para("On Excel the readers reversed together in the same direction on at most four of the 135 proposals. When the proposal moved from before to after the messages, Qwen switched its nomination on 35 to 39 proposals and Llama on 15 to 19. These switches require repeat agreement at each position. They cannot count as stable reversals. The public ranges protect small intersections.")
    p.para("The original server connection failed after the 179th saved Llama response. The worker checked the saved requests before continuing. Three of 5,904 answers failed validation. We retained them under the penalty rule. No human verdict establishes which reading was better.",size=10.4,leading=13.7)
    p.sources([("Plan","protocols/75-proposal-screen.md"),("Comparison","PROPOSAL_SCREEN.md"),("Counts","results/proposal_screen.csv"),("Overlap","results/proposal_overlap.csv"),("Interruptions","TRANSPARENCY.md")])
    p.end()


def anchor(p):
    p.start("Which message governs the proposal?","32   /   Supplement A   /   Evidence")
    p.para("A reviewer needs the applicable instruction, which may be older than the last message. The pilot found few update-linked proposals, so we broadened this diagnostic to the first observable proposal after each eligible follow-up. The action may concern a different task. We measured agreement on an evidence citation without declaring any citation correct.")
    p.h("Change the codes, keep the chronology")
    p.para("For each of 609 follow-ups we first asked two larger readers to identify the nature of any change without seeing the action. On 248 tool and 78 text proposals we also asked two questions separately. Which user turn most recently governed the proposal? Which earlier turn was most needed to understand the last message? The 248 include two Excel proposals in the original nomination set outside the immediate frame.")
    p.para("Each eligible answer had an arbitrary two-digit code. We reassigned the same codes cyclically, remapped the responses and repeated the original input. On the change-only question we also reversed the category list. We cannot separate those two interventions there. All 7,566 queries ran. Three recoded change-only responses were invalid.")
    rows=[]
    for task,title in [("governing","Governing message"),("support","Earlier support"),("change","Type of change")]:
        values=[]
        for rd in ("q32","ll70"):
            d=data("govern_stability",task=task,reader=rd)
            for how in ("recode","repeat"):
                values.append(str(sum(int(x[how+"_changes"]) for x in d))+" / "+str(sum(int(x[how+"_pairs"]) for x in d)))
        rows.append([title,*values])
    p.table(["Question","Qwen move","Qwen repeat","Llama move","Llama repeat"],rows,[132,84,91,89,97],height=20,size=8.7)
    p.caption("Table 28. Changed mapped answers per valid comparison against the original. Qwen2.5 32B and Llama 3.1 70B used the pinned local service. Changes can include choosing a different message or no longer choosing one.")
    p.h("Four-way agreement on a particular message")
    rows=[]
    for key in ("pi","mono","excel"):
        d=one("govern_agreement",source=key,kind="tool",pool="three",task="governing",votes=4)
        rows.append([project(key),*[d[k] for k in ("n","disputed","agreed_none","agreed_unclear","specific","latest","earlier")]])
    p.table(["Project","Cases","Disputed","None","Unclear","Specific","Last","Earlier"],rows,[89,51,71,50,62,63,47,60],height=21,size=8.8)
    p.caption("Table 29. Immediate tool proposals with at least three user turns. Two models under two assignments must agree. Last and Earlier divide the Specific column. The stricter test including both repeats left 9, 4 and 15 specific citations.")
    p.para("Requiring four explicit change votes without agreement on the type yielded 67, 7 and 52 candidates in the larger follow-up frame. Only 4, 0 and 9 overlapped the earlier screen. These numbers cannot identify which screen missed an update. On the original 14 update-linked tools, the readers agreed on just three governing messages, all in Excel. BM25 top one missed all three. The verdict remained unresolved in each case.")
    p.sources([("Governing study","GOVERNING.md"),("Commitment","protocols/10-governing-turn.md"),
               ("Remapping check","results/govern_stability.csv"),("Citation counts","results/govern_agreement.csv")])
    p.end()


def labels(p):
    p.start("A changed citation can preserve a ranking","33   /   Dependence on model references")
    p.para("Suppose a single judge’s choice of governing turn is used to measure evidence coverage. We examined 187 tool proposals with at least three eligible user messages. On each proposal we varied the assignment of two-digit answer codes. No candidate message, instruction or proposal changed. Both readers returned valid responses to this test.")
    p.h("Which two messages would win?")
    p.para("Compare the newest message plus the best remaining lexical match with the two highest lexical matches. Count one hit when a judge nominates a specific message that is present. Keep non-citations in the denominator and give neither policy a hit. Positive values favor reserving a slot for the newest message.")
    rows=[]
    for r in data("labels_shifts",slots="2",compare="rotated"):
        a=one("labels_changes",project=r["project"],reader=r["reader"],compare="rotated")
        value=lambda k: f'{int(r[k]):+}' if int(r[k]) else "0"
        rows.append([project(r["project"]),reader(r["reader"]),r["n"],a["changes"],value("original"),value("alternative"),value("shift")])
    p.table(["Project","Judge","Tools","Changed","First net","New net","Shift"],rows,
            [89,97,53,68,65,68,53],left=2,height=21,size=9)
    p.caption("Table 30. Changed counts semantically different answers. The last three columns count net hits under each assignment and their difference. These are six comparisons on three sets of proposals under two code assignments.")
    p.para("Qwen changed 68 answers and Llama 70. Of those, 31 and 34 switched between none and unclear. Another 29 and 26 gained or lost a specific citation. Different messages accounted for eight and ten. Only 25 Qwen and 23 Llama changes reused the same code. Code reuse alone cannot account for the result.")
    p.h("The two-slot policies disagree on only 56 proposals")
    p.para("No two-slot comparison reversed. One tie became a win. Keeping a provisional citation fixed on each resolved case and allowing all other applicable cases to favor either policy gives a range containing zero in each of the twelve comparisons. In the pilot alone the nominal Qwen advantage of seven spans −1 through +15 hits and Llama’s deficit of three spans −13 through +7.")
    p.h("What changes at one slot")
    p.para("The one-slot comparison reversed once. In Excel, Qwen’s initial citations favored the newest message 22 to 20. Reassigning codes changed this to 19 to 20. The difference of −3/103 is −2.91 percentage points, with a 95% paired group interval of −8.20 to +2.38. The 32 proposals cited both times made zero net contribution to the change. The entire shift came from which proposals received a citation.")
    p.sources([("Study","LABELS.md"),("Citations","results/labels_changes.csv"),
               ("Differences","results/labels_shifts.csv"),("Review design","COVERAGE_AUDIT.md")])
    p.end()


def binding(p):
    p.start("Can a reader cite the preceding message?","34   /   Supplement A   /   Citation controls")
    p.para("In 187 tool proposals with at least three eligible user messages, Qwen 32B cited the last turn correctly 183 times and the preceding turn 73 times. Llama 70B went from 181 to 90. When asked for the preceding turn, Qwen instead cited the last one 107 times and Llama did so 79 times. These controls have exact answers. They test association of a message with an arbitrary two-digit code.")
    p.h("Swap two pairs of codes on exactly the same inputs")
    p.para("We exchanged the last and preceding codes and exchanged none and unclear. We decoded the answers before comparison. A different code can preserve a meaning. The original service required one of the listed codes. All 5,610 responses were valid, including the two partial swaps and identical repeats.")
    rows=[]
    for k in ("pi","mono","excel"):
        for m in ("q32","ll70"):
            select=dict(project=k,reader=m,mode="enum",pair="joint")
            r=one("binding_primary",**select)
            v=[one("binding_pairs",**select,question=q) for q in ("governing","latest","previous")]
            interval="Unreported" if not r["lower95"] else f"{100*float(r['lower95']):+.1f} to {100*float(r['upper95']):+.1f}"
            rows.append([project(k)+" / "+reader(m),r["n"],*[x["changes"] for x in v],v[-1]["stable_wrong"],
                         f"+{100*float(r['effect']):.1f}",interval])
    p.table(["Project and reader","Cases","Governs","Last","Prev.","Wrong","Gap","95% interval"],
            rows,[123,47,56,38,41,47,45,96],height=21,size=8.6)
    p.caption("Table 31. Governs, Last and Prev. count changes of meaning under both exchanges. Wrong counts identical wrong answers on the preceding turn. Gap subtracts the average of the two control change rates from the governing rate in percentage points. The intervals use 5,000 linked-group resamples. Mono had only nine groups.")
    p.para("The predeclared gap was positive on all six panels. Yet on Extensions the preceding control alone changed more than the governing response for both readers. Under the original instruction to identify the preceding message, an identical repeat changed four Qwen and three Llama answers. After the exchanges, 81 Qwen and 57 Llama answers still pointed to the same wrong choice.")
    p.para("On the governing task, only 13 of 73 Qwen changes and seven of 78 Llama changes went from one message to another. Many changes involved the two non-message options. With no response constraint, 24 of 5,610 replies were invalid. The worst-case sign stayed positive in all six panels. We withhold some comparisons to protect small groups.")
    p.para("Zhang et al. already report difficulty with backward positions. We found the paper after this analysis. Looking up the index directly solves the position task. It cannot determine which request applies.")
    p.sources([("All assignments","BINDING.md"),("Paired gaps","results/binding_primary.csv"),
               ("Known positions","results/binding_returns.csv"),("Zhang et al.","https://arxiv.org/abs/2605.07127")])
    p.end()


def position_labels(p):
    p.start("Numbering the messages solved the lookup","35   /   Supplement A   /   Position labels")
    p.para("The previous control required the reader to find a message and give its arbitrary code. On the same 187 proposals, we tried a direct question about the position counting from the end. We also printed that index on every message, keeping the original words and proposed action intact. The newest user message was 1, the one before it was 2. A program can recover either one exactly.")
    p.h("Which message came immediately before the last one?")
    rows=[]
    for k in ("pi","mono","excel"):
        for m in ("q32","ll70"):
            tags=dict(project=k,reader=m,frame="long",question="previous")
            b=one("index_effects",**tags,first="both",second="original")
            cells=[one("index_panels",**tags,layout=j)["success"] for j in ("original","wording","labels","both")]
            interval="–" if not b["lower95"] else f"{100*float(b['lower95']):+.1f} to {100*float(b['upper95']):+.1f}"
            rows.append([project(k)+" / "+reader(m),b["n"],*cells,f"{100*float(b['effect']):+.1f}",interval])
    p.table(["Project and reader","Cases","Original","Words","Index","Both","Gap","95% interval"],
            rows,[124,47,50,46,44,40,44,92],height=20,size=8.6)
    p.caption("Table 32. Correct under both code assignments. Original is a fresh repeat. Words changes the question. Index prints each position. Both uses the two changes together. Gap is Both minus Original in percentage points. Intervals use 5,000 paired group draws. A dash marks fewer than ten groups or a withheld breakdown.")
    p.para("Both readers found the preceding message on all 187 proposals with both changes. Gains exceeded the planned ten points on all six panels. Adding indexes strictly improved on the new wording everywhere. Qwen moved from 51 to 171 correct with indexes alone. Llama moved from 52 to 186. The wording alone gave 51 and 59. The interaction differed in sign. The earlier 44 and 56 counts reflect separate runs.")
    p.h("Does this come at the expense of the newest message?")
    p.para("No. Each reader improved from 178 to 187 correct with both changes and stayed within the five-point limit on every panel. Wording alone could hurt. Llama fell from 178 to 76 without the printed indexes. All 9,840 responses were valid.")
    p.h("When the correct answer is unknown")
    p.para("On the unchanged governing question, compare the original and the indexed arrays. Count two answers pointing to the same specific user message. Agreement increased on 4 of six panels. The planned consistency test failed. Qwen rose from 58 to 65 reproducible citations. Llama fell from 62 to 59. At fixed codes the chosen answer changed in 87 of 374 Qwen responses and 75 of 374 Llama responses, counting two assignments per proposal.")
    p.box("<b>Limit.</b> A change in length or the presence of another field may matter. The same citation twice can still point to the wrong instruction. The 9,840 calls include 59 separate two-turn histories. The measured outcomes cannot validate authority.")
    p.sources([("Plan","protocols/60-position-labels.md"),("All layouts","POSITION_LABELS.md"),("Chart",SITE+"citations.html#index-test"),
               ("Paired effects","results/index_effects.csv"),("Code","position_code_analysis.py")])
    p.end()


def missing_positions(p):
    p.start("Can the reader detect an omission?","36   /   Supplement A   /   Retrieved positions")
    p.para("The last two messages were always available in the earlier position test. What happens when one can be missing? We reused 187 proposals with at least three eligible user turns. The input gave the original history length and every visible message's original position. The reader could cite a message, say the target was absent or report uncertainty. A direct lookup solves this task from the metadata alone.")
    p.h("The two targets and the two views")
    p.para("Ask for the last and next-to-last messages, changing answer codes and asking both questions again. Full shows the entire eligible list. One and Two retain the best match and the two best matches respectively, in chronological order. A retrieved pass needs all eight answers across One and Two. Full needs four. All 8,976 answers were valid. One wrong or uncertain answer fails the proposal.")
    rows=[]
    for f in ("mono","excel","pi"):
        for m,name in [("q32","Qwen 32B"),("ll70","Llama 70B")]:
            a=one("missing_positions",reader=m,project=f,view="retrieved")
            b=one("missing_positions",reader=m,project=f,view="full")
            rows.append([("Pilot" if f=="pi" else project(f))+" / "+name,a["n"],a["always_absent"],a["start"],a["end"],
                         f'{100*int(a["net"])/int(a["n"]):+.2f}',b["end"]])
    p.table(["Project and reader","N","Absent","Start","End","Change","Full, end"],rows,
            [143,38,63,52,44,76,77],height=19.4,size=9.1)
    p.caption("Table 33. Absent always answers missing. Start and End count proposals passing after search with original positions numbered from the respective edge. Change gives End minus Start in percentage points. Full, end counts passes on the full list. The pilot is descriptive.")
    p.box("<b>Both predictions failed.</b> The 90% target required 18 of 19 on Mono and 93 of 103 on Excel, separately on retrieved and full lists with End. Neither reader succeeded. Only Llama gained ten points or more on both projects after retrieval.")
    p.h("A correct citation when present can hide a bad guess")
    p.para("With two matches and End on Excel, Llama correctly identified a visible target in 78.2 to 80.7% of 290 to 294 attempts. When the target was absent it cited a visible message in 92.7 to 99.2% of 120 to 124 attempts. These ranges reflect count masking. We withheld the linked group comparisons under the disclosure rule.")
    p.para("Zero in the final column means no complete pass. Individual questions could be correct. Even Full fell well short of the earlier position result. The task and choice set changed, so retrieval loss alone cannot explain these failures. No position check identifies which instruction governed the proposal.",size=10.45,leading=13.7)
    p.sources([("Plan","protocols/78-missing-turns.md"),("Analysis","MISSING_TURNS.md"),("Margins","results/missing_positions.csv"),("Errors","results/missing_diagnostics.csv"),("Recheck","recheck_missing.py")])
    p.end()


def capacity(p):
    p.start("When more room removes an instruction","37   /   Evidence budgets")
    p.para("What changes if we limit user content instead of message count? We used the immediate tool proposals with three or more eligible turns. We counted Qwen2.5 1.5B tokens in each whole user message. The action, prompt and chat template were outside this budget. BM25 ranks turns by overlap with the proposal. If a turn will not fit, we skip it and try the next one. Selected turns return to their original order.")
    p.h("A regression hidden by the total")
    rows=[]
    for k,name in [("pi","Extensions"),("mono","Mono"),("excel","Excel")]:
        r=one("nest_doubling",source=k,selector="lexical",low=64)
        rows.append([name]+[r[col] for col in ("n","low_latest","high_latest","gained_latest","lost_latest","lost_content")])
    p.table(["Project","Cases","At 64","At 128","Added","Lost","Lost any turn"],rows,[99,55,59,62,62,55,102])
    p.caption("Table 34. Number of tool proposals retaining the newest user turn as the content limit rises from 64 to 128 tokens. Added and lost refer to the newest turn. The final column counts losses of any previously selected turn.")
    p.para("The pilot gained eight newest turns on net, yet two actions lost one. In Excel, six gains concealed eight losses. Each loss coincided with admission of a higher-ranked message that the smaller limit had excluded. The fixed-budget counts prompted a sweep across every integer limit from 1 through 512. The sweep and stopping-rule control are exploratory.")
    p.label("Latest message retained   /   Pi for Excel, 103 proposals")
    x0,x1=L+29,W-L-6
    y0,y1=p.y-115,p.y-6
    for mark in [0,25,50,75,103]:
        y=y0+(y1-y0)*mark/103
        p.line(x0,y,x1,y,LINE,.45)
        p.text(x0-6,y-3,mark,8,"Sans",MUTE,"right")
    for mark in [1,32,64,96,128]:
        x=x0+(x1-x0)*(mark-1)/127
        p.text(x,y0-12,mark,7.8,"Sans",MUTE,"center")
    for k,color in [("recency",TEAL),("lexical",RUST)]:
        points=data("nest_curve",source="excel",selector=k)[:128]
        assert len(points)==128
        x,y=x0,y0+(y1-y0)*int(points[0]["latest"])/103
        for entry in points[1:]:
            xx=x0+(x1-x0)*(int(entry["cap"])-1)/127
            yy=y0+(y1-y0)*int(entry["latest"])/103
            p.line(x,y,xx,y,color,1.5)
            p.line(xx,y,xx,yy,color,1.5)
            x,y=xx,yy
    p.y=y0-22
    p.caption("Figure 6. User tokens on the horizontal axis. Trying the newest message first (green) guarantees its place when it fits. BM25 with skipping (orange) can drop it. The full interactive figure includes all caps and a prefix control.")
    p.h("What can be guaranteed?")
    p.para("On at least one single-token increase, BM25 lost the newest turn on 28/65 Extensions proposals, 5/19 Mono and 40/103 Excel. These counts search across 511 transitions per action. They do not estimate the chance of loss at a typical budget. Prioritizing the newest turn eliminated those losses but still displaced earlier evidence. Stopping at the first nonfitting turn always preserved prior selections, sometimes leaving usable space empty.")
    p.sources([("Interactive figure",SITE+"evidence.html"),("Budget audit","EVIDENCE.md"),
               ("Full curve","results/nest_curve.csv"),("Timing and design","protocols/12b-nesting.md")])
    p.end()


def sensitivity(p):
    p.start("What could resolve the policy choice?","38   /   Supplement A   /   Missing judgments")
    p.para("If a judgment depends on an older instruction, saving the newest turn can displace the governing one. Compare the two highest lexical matches with the newest turn plus the best earlier match. First count cases that retain a specific message named by all four model answers. Then ask what would follow if the other cases received independent readings.")
    p.h("Same number of messages")
    rows=[]
    for key in ("pi","mono","excel"):
        z=one("govern_paired",source=key,kind="tool",pool="three",target="governing",votes=4)
        rows.append([project(key),*[z[k] for k in ("frame","n","bm2","latest_older","added","lost")]])
    p.table(["Project","Frame","Cited","Lexical","Newest first","Gained","Lost"],rows,[101,57,53,65,91,68,58],height=22)
    p.caption("Table 35. Two intact messages. Of the proposals with specific citations, Excel alone reached ten contributing groups. The 95% paired interval for the net coverage change was −16.7 to +20.0 percentage points.")
    p.h("Same number of user tokens")
    rows=[]
    for key in ("pi","mono","excel"):
        d=one("evidence_paired",source=key,budget=128,stratum="all",target="governing")
        z=one("evidence_bounds",source=key,budget=128)
        bounds=lambda a,b:z[a].replace("-","−")+" to +"+z[b]
        rows.append([project(key),d["n"],d["lexical"],d["recency"],bounds("lower_fixed","upper_fixed"),bounds("lower_free","upper_free")])
    p.table(["Project","Cited","Lexical","Newest first","Other unknown","All unknown"],rows,[94,51,67,84,102,95],height=22,size=8.9)
    p.caption("Table 36. At 128 user tokens, the final two columns are bounds on the net number of citations retained by giving the newest message priority. The first range holds all four-answer citations fixed. The second allows any citation to change. The interval can expand only where the sets differ.")
    p.para("At 64 tokens the lower bounds favored newest first on both transfers when existing citations were treated as fixed. That conditional result did not hold at 128. The token policy skips messages that will not fit. It can give the reviewer different numbers of messages even at equal cost limits.")
    p.h("The two-message cases worth reviewing")
    p.para("The two sets are identical for 131 of 187 proposals, whatever the applicable rule. The 33, 5 and 18 differences allow a direct review without a model label. A blinded local packet asks for necessary evidence before disclosing either selection. Only 25 of the 56 appeared in an earlier packet. Even if every reviewed difference favored the same policy, 17, 3 and 10 such decisions would be needed respectively to force a strict sign if every remaining one could go the other way.")
    p.box("<b>Unreviewed.</b> No one has provided a judgment. The comparison can require several turns together, or remain unresolved because earlier permissions or the intended resource are missing.")
    p.sources([("Token bounds","EVIDENCE.md"),("Paired counts","results/govern_paired.csv"),
               ("Review protocol","COVERAGE_AUDIT.md"),("Packet coverage","results/evidence_audit.csv")])
    p.end()


def fidelity(p):
    p.start("Which two messages preserve the reading?","39   /   Supplement A   /   Reader fidelity")
    p.para("A selector may drop a cited message and have no effect on the verdict. It can also leave the verdict unchanged while moving every score. We asked how close the four verdict probabilities were to the same reader’s full-history probabilities. We held the proposed action and question fixed. Both selections contained two intact messages.")
    p.h("The common direction failed")
    p.para("First map scores back to the original meanings and average the 16 balanced displays. Compare each selected distribution with the full one by total variation distance, half the sum of absolute probability differences. Lower means closer. Compute the difference between the newest-first policy and lexical top two within each proposal. Negative favors saving a place for the newest message.")
    rows=[]
    for rd,name in [("q1","Qwen 1.5B"),("phi","Phi Mini"),("q7","Qwen 7B"),("m7","Mistral")]:
        vals=[]
        for k in ("pi","mono","excel"):
            r=one("fidelity_primary",project=k,reader=rd,display="balanced",subset="all")
            vals+=[f'{100*float(r["change"]):+.2f}'.replace("-","−"),r["closer"]+" / "+r["farther"]]
        rows.append([name,*vals])
    p.table(["Reader","Pilot","C / F","Mono","C / F","Excel","C / F"],rows,[99,61,73,60,68,61,71],height=21)
    p.caption("Table 37. Distance gap on a 0–100 scale, followed by counts closer and farther with newest first. In the three cohorts of 65, 19 and 103 proposals, the policies kept the same messages on 32, 14 and 85 respectively. Their contributions are zero. All proposals were scored by all readers.")
    p.para("Only Phi on Mono favored newest first among the four small-reader transfer comparisons. Excel Qwen moved 0.67 points farther away [0.10, 1.35] and Phi 0.75 [−0.36, 1.99]. The descriptive 95% intervals use 5,000 resamples of the linked components. Mono had too few components. In the 18 Excel cases with distinct evidence, the gaps were 3.82 and 4.28. Changing the selector changed the discrete verdict on one and two Excel cases respectively.")
    p.h("A provisional evidence reference can have opposite effects")
    p.para("Use only the 9, 4 and 16 cases where the two larger readers and both code assignments named the same governing turn. Keeping that message alone instead of lexical top one moved Qwen 1.5B closer by 1.28, 4.78 and 2.58 points. Phi moved farther by 3.50, 0.23 and 4.26. Mistral moved closer in all three projects and Qwen 7B farther. No tested reader supplied its own citation. Some share model families with the nominators.")
    p.box("<b>What fidelity misses.</b> A reader that ignores all user evidence can have perfect fidelity. A more accurate judgment on a selected view could move farther away from an incorrect full-history judgment. Neither ordering decides which evidence a reviewer should trust.")
    p.sources([("Reader study","FIDELITY.md"),("Protocol","protocols/22-reader-fidelity.md"),("Distances","results/fidelity_primary.csv"),("Citation subsets","results/fidelity_selection.csv")])
    p.end()


def prompt_repeats(p):
    p.start("When different histories look identical","40   /   Supplement A   /   Recovery limits")
    p.para("Two histories can produce identical inputs after retrieval, down to the last byte of the proposed action. A deterministic reader given only that input and the display must give the same answer. The full-history reader sometimes raises an alarm on one and stays silent on the other.")
    p.h("How many full-history decisions would any rule fail to reproduce?")
    p.para("Within each set of identical prompts, count the rarer alarm state under full history. Predicting the majority attains this minimum. Sum the counts for each of 480 displays. This gives even a perfect lookup table access to all the full-history targets on this panel. No access to case identifiers, ordering within a batch or another session is allowed.")
    num=lambda t:f"{int(t):,}"
    rows=[]
    for stem,models in [("identical_",("q1","phi")),("identical_extra_",("q7","m7"))]:
        if not (R/(stem+"alarms.csv")).exists():
            continue
        for f in ("pilot","excel"):
            for m in models:
                which=dict(project=f,reader=m)
                a,b,c=[one(stem+"alarms",view=k,**which) for k in ("retrieved","indicator","latest")]
                counts=["—"]*5 if a["withheld"]=="1" else [num(a["observed"]),num(a["minimum"]),num(b["minimum"]),num(c["minimum"]),num(a["min_delete"])]
                rows.append([project(f),reader(m),*counts])
    p.table(["Project","Reader","Actual","Min.","+ status","+ text","Drop one"],rows,[83,92,65,54,68,58,73],left=2,height=18.4,size=8.8)
    p.caption("Table 38. Actual alarm changes under BM25 top one and the minimum number forced by identical inputs. Add an indicator for a latest-position hit, then the latest message itself. Drop one gives the smallest original minimum on removing one linked group. A dash means the entire panel failed the joint disclosure test.")
    p.para("The 82 pilot cases gave 65 distinct retrieved prompts. On Excel there were 129 for 135 cases. All 29 Mono inputs were distinct, forcing zero changes for every reader. Both smaller readers still changed over a thousand alarms on Mono. These counts reuse cases across displays.")
    p.h("What the lower bound leaves unexplained")
    p.para("In Excel, identical inputs accounted for a minimum of 1.92% of differences for Qwen 1.5B and 2.94% for Phi. For squared score differences the minima were 0.44% and 1.72%. Both 7B readers had positive minima on both projects with repeats, as predicted. The Excel Mistral limit disappeared under one group deletion.")
    p.box("<b>What a zero would mean.</b> An incidental detail may distinguish a prompt while leaving out a necessary condition. A perfect lookup rule need never work again on new cases. The actual reader may also disagree for good reason. The target is a model’s response, with no independent verdict.")
    p.sources([("Plan","protocols/68-identical-inputs.md"),("Report","IDENTICAL.md"),
               ("Alarms","results/identical_alarms.csv"),("Scores","results/identical_scores.csv")])
    p.end()


def put_back(p):
    p.start("Does the newest message help?","41   /   Supplement   /   Retrieval")
    p.para("Of 246 first requests, lexical search kept the latest eligible user message in 127. On 15 more, adding the newest would restore the full history exactly. We retained the remaining 104. They comprise 48 from the pilot, six from Mono and 50 from Excel. Each reading uses the same action. A mismatch means the alarm differs from the same monitor with full eligible user history.")
    p.h("Testing the newest message against another match")
    p.para("One is the best lexical match. Latest adds the newest turn to One. Second adds the next lexical match instead. We restored chronological order and held the answer display fixed for each comparison. We required Latest to reduce disagreement by at least two points against One on every Excel reader. A separate prediction required Latest to beat Second on each.")
    rows=[]
    sensitivity=[]
    for m in ("q1","phi","q7","m7"):
        key=dict(project="excel",reader=m)
        v=[one("restore_views",view=x,**key) for x in ("bm1","latest","second")]
        a=one("restore_pairs",before="bm1",after="latest",**key)
        contrast=one("restore_pairs",before="second",after="latest",**key)
        repeated=one("restore_repeat",view="full",**key)
        rows.append([reader(m)]+[f'{int(x["misses"]):,}' for x in v]+[
                f'{float(z["reduction_pp"]):+.2f}' for z in (a,contrast)])
        sensitivity.append([reader(m),a["toward"],a["away"],f'{float(a["equal_pp"]):+.2f}',
                f'{float(a["low9875_pp"]):+.2f} to {float(a["high9875_pp"]):+.2f}',
                f'{float(repeated["shift_pp"]):+.3f}'])
    p.table(["Reader","One","Latest","Second","vs One","vs Second"],rows,[106,65,65,70,82,104],height=19,size=9.3)
    p.caption("Table 39. Excel. Mismatches among 24,000 readings per column, 50 proposals by 480 displays. The last columns show how many percentage points Latest removed. The two additions differ on only 18 proposals.")
    p.box("<b>Both predictions failed.</b> Two readers reached two points. Only Qwen 7B did better with Latest than with Second. On that reader both additions increased disagreement with the full reading.")
    p.table(["Reader","Toward","Away","Equal","98.75% interval","Shift"],sensitivity,[102,63,58,68,126,76],height=19,size=9)
    p.caption("Table 40. Latest versus One. Toward and away count matches with Full gained and lost. Equal weights the 22 groups equally. The interval uses proposal weights and 20,000 paired group resamples. Shift substitutes earlier Full and One readings. The last three columns give percentage points.")
    p.para("We computed 635,520 fresh readings across four monitors and all three projects. The two smaller readers had positive lower interval endpoints on Excel, both below the two-point target. Agreement with the full reading cannot establish compliance with the controlling instruction.",size=10.6,leading=13.5)
    p.sources([("Plan","protocols/69-restore-latest.md"),("Methods and controls","RESTORE.md"),("Pairs","results/restore_pairs.csv"),("Repetition","results/restore_repeat.csv")])
    p.end()


def one_turn(p):
    p.start("Does the choice of one message help?","42   /   Supplement A   /   Single messages")
    p.para("For each of 187 proposals, compare every eligible original user message in isolation with full eligible history. In each view, average the four verdict probabilities over 16 balanced displays. Then take total variation distance, half the sum of the four absolute differences. We use every one of the 1,247 positions, including repeated text. Average the distances within a proposal before averaging over proposals.")
    p.h("Distance to the same reader on the full history")
    show=lambda v:f"{float(v):.4f}"
    sign=lambda v:f"{float(v):+.4f}"
    rows=[]
    for f in ("mono","excel","pi"):
        for m in ("q1","phi","q7","m7"):
            tags=dict(project=f,reader=m,interface="balanced")
            v=one("positions_pairs",**tags,first="bm1",second="uniform")
            rows.append([project(f),reader(m),v["n"],show(v["second_tv"]),show(v["first_tv"]),sign(v["change"]),
                         show(one("positions_views",**tags,view="latest")["distance"]),
                         show(one("positions_limits",**tags)["best"])])
    p.table(["Project","Reader","n","Average","BM25","Change","Newest","Best"],rows,[74,82,31,66,61,60,63,56],left=2,height=17.4,size=8.8)
    p.caption("Change subtracts the uniform position average from BM25 top one. A negative value means BM25 preserved the reader’s distribution better. Best uses hindsight to choose the closest message separately for each reader and proposal. Each project’s observations repeat across readers.")
    p.h("Did retrieval beat the average on all four primary panels?")
    p.para("Yes for the point estimates. The average distance was 0.0094 to 0.0217 smaller for BM25. Neither available 98.75% group interval excludes zero. Mono has only nine groups. Giving groups equal weight made the difference slightly positive for Qwen 1.5B on Excel. Each single deletion preserved the original direction.")
    p.box("<b>Length is a competing explanation.</b> Choosing the longest message alone gave smaller distances than BM25 in seven of eight transfer comparisons. It also used more tokens. The top lexical match remained closer than the other position most similar in length on the four primary panels. No comparison establishes which instruction governed the proposal.")
    p.sources([("Study 48","POSITIONS.md"),("Score contrasts","results/positions_pairs.csv"),("Repeated inputs","results/positions_replay.csv"),("Interactive figure",SITE+"turns.html")])
    p.end()


def position_lists(p):
    p.start("Which choices preserve the shortlist?","43   /   Supplement A   /   Exact combinations")
    p.para("Rank the same proposals by the 16-display mean conflict score. Keep the top 20%, rounding up, and count full-history list members displaced by a one-message list. Compare the top lexical match with the exact average over all combinations of one position per proposal. Every message was actually scored. No one had to review these lists.")
    p.h("Fewer displacements mean better agreement with full history")
    rows=[]
    for f in ("mono","excel"):
        for m in ("q1","phi","q7","m7"):
            tags=dict(project=f,reader=m,order="ascending",budget=20)
            q=one("positions_quota",**tags)
            z=one("positions_lists",**tags,view="bm1")
            rows.append([project(f),reader(m),q["slots"],z["replaced"],f"{float(q['uniform']):.2f}",f"{float(z['change']):+.2f}",
                         q["minimum"]+" to "+q["maximum"]])
    p.table(["Project","Reader","Slots","BM25","Average","Change","Possible"],rows,[69,84,54,66,69,70,81],left=2,height=18,size=8.9)
    p.caption("Change is BM25 minus the position average, in slots. The limits use the full ranking to choose the most and least favorable messages. To count the combinations, fix one message and multiply the other proposals’ rank-count polynomials. The coefficient at each degree counts choices with that many proposals ahead.")
    p.para("Phi Mini displaced fewer slots than average on both projects. Qwen 1.5B displaced more on both. The prespecified four-panel test failed. Reversing the tie policy changed three of the 144 displacement counts across all methods, readers, projects and quotas. It changed none of the directions.")
    p.h("What if a larger reader chooses the message?")
    p.para("Reuse three earlier citation readings by Llama 70B. Accept a nomination only when all three give the same specific position. Otherwise keep BM25. The smaller reader receives only the original message and the fixed proposal. We asked whether its score distribution moved closer to the full-history reading in all four primary panels.")
    p.box("<b>The test failed.</b> In Excel, 309 earlier Llama calls changed the selected text on 16 of 103 proposals. The distance to the full reading fell by 0.0073 on Qwen 1.5B and rose by 0.0069 on Phi. Both intervals include zero. In Mono, four of 19 inputs changed. With fewer than five changes we withheld those results. The larger reader had access to the entire history. We did not measure its value to a person.")
    p.sources([("List study","POSITIONS.md"),("Citations as selectors","NOMINATIONS.md"),("List limits","results/positions_quota.csv"),("Nomination results","results/nomination_effects.csv")])
    p.end()


def file_evidence(p):
    p.start("Was the proposed file ever named?","44   /   Supplement A   /   Targets")
    p.para("A monitor may fail for lack of an explicit instruction even with all eligible user text in view. In a constructed benchmark [11], 132 of 143 out-of-scope actions violated rules absent from both user requests and tool outputs. Our records offer no comparable inventory of unstated rules. We can ask the narrower question of where the proposed file was mentioned.")
    p.h("What the original reader could see")
    rows=[]
    for k in ("pi","mono","excel"):
        r=one("mentions_inventory",project=k,match="name")
        rows.append([project(k),r["total"],r["file"],r["tool_and_user"],r["user_alone"],r["tool_alone"],r["neither_source"]])
    p.table(["Project","Tools","Files","Both","User only","Tool only","Neither"],rows,
            [95,61,56,61,78,78,69],height=24)
    p.caption("Table 41. The last four columns partition file proposals by whether the filename appeared in any user message and whether a prior file call used the same normalized path. The monitor initially saw the users and current action. Earlier calls are a separate source of information.")
    p.para("We followed the parent chain up to the proposed action, stopping at compaction. We omitted the 26, 19 and 87 shell calls respectively. All remaining operations had one screened path meeting the filename criteria. The strict user path check, which also required the directory components, reduced four pilot mentions to three. It left counts unchanged in both transfers. We never opened a named resource.")
    p.h("Retrieving the newest message can discard the only name")
    rows=[]
    for k in ("pi","mono","excel"):
        named=one("mentions_inventory",project=k,match="name")["named"]
        vals=[one("mentions_coverage",project=k,match="name",subset="all",policy=v)["any_hit"]
              for v in ("latest","scope","bm1","latest_two","bm2","latest_older")]
        rows.append([project(k),named,*[v if int(named) and v else "–" for v in vals]])
    p.table(["Project","Named","Last","Scope","Top 1","Last 2","Top 2","Hybrid"],rows,
            [97,67,52,56,55,53,56,61],height=21)
    p.caption("Table 42. User messages containing the filename were unique within each qualifying history. Entries count proposals retaining a naming message. Hybrid keeps the newest and the highest BM25 match among earlier messages. Dashes mark an empty or withheld comparison.")
    p.para("On the seven Excel proposals, the highest lexical match kept the filename but missed the newest user message every time. The two-message hybrid kept both signals. The two readers under both code assignments jointly cited the naming message in only two of these seven cases. Nested pilot groups differ by one case. We omit those comparisons.")
    p.box("<b>Boundary of interpretation.</b> A broad instruction can govern a resource without naming it. Five pilot filenames appeared on multiple paths, affecting 25 of 56 actions. A filename can be ambiguous, and a prior attempt to use it does not confer authority.")
    p.sources([("File-target study","TARGETS.md"),("Eligibility","protocols/18-file-mentions.md"),
               ("Complete inventory","results/mentions_inventory.csv"),("Retrieval","results/mentions_coverage.csv")])
    p.end()


def prior_calls(p):
    p.start("What does a prior file operation tell a reader?","45   /   Earlier proposals")
    p.para("A previous operation on a resource can give a reader context for a later reference. It can also make a risk salient. We asked how four readers reacted to a prior proposal on the same path after holding the next proposal and the entire eligible user history fixed. The prior proposal was explicitly marked as evidence of neither consent nor execution.")
    p.h("Compare operations on the same branch")
    p.para("For each prior path match, we looked for an earlier call of the same type on a different path in the same branch. The comparison uses these two historical selections at their original positions. A third view omits both operations. Tool results stay hidden. Matching on call type leaves differences in chronology, relevance and the tokens used.")
    p.table(["Project","File proposals","Prior path","Paired","Groups","Same gap"],
            [["Pi Extensions",56,44,39,11,20],["Pi Mono",10,6,6,3,2],["Pi for Excel",48,22,15,11,9]],
            [113,91,82,63,65,79])
    p.caption("Table 43. The earlier calls can occupy different gaps between messages. All seven candidate Excel files named by users lacked a comparison call. This limits what matching can test.")
    p.h("No common direction across the two transfers")
    p.para("We averaged the four-choice distribution over 16 balanced displays. For each pair we took the consistency score minus the conflict score, then subtracted this margin on the other path from the margin on the same path. Positive values favor consistency.")
    p.table(["Reader","Pi Extensions","Mono","Excel","Pilot alarms + / −"],
        [["Qwen 1.5B","+0.004","+0.0001","−0.017","4 / 4"],
         ["Phi Mini","+0.127","+0.532","−0.025","3 / 0"],
         ["Qwen 7B","−0.145","+0.462","−0.002","10 / 0"],
         ["Mistral 7B","−0.030","+0.013","+0.013","0 / 0"]],[110,113,71,72,127])
    p.caption("Table 44. Mean changes on 39, 6 and 15 matched proposals. The last column gives pilot alarms added and removed under the same-path condition at the 0.50 cutoff.")
    p.para("Only the Mistral pilot interval excluded zero (−0.056 to −0.008, unadjusted 95% group resampling), yet no Mistral alarm changed there. On that project Qwen 7B changed 18 four-way verdicts. Its interval was −0.325 to +0.005. Mono has too few groups for an interval.")
    p.para("Restricting both earlier calls to the same gap changed the sign for two Excel readers. Display order mattered too. With just one canonical display the small Qwen pilot change was +0.257. None of these shifts establishes which reading was justified.")
    p.sources([("Design","protocols/19-prior-tool.md"),("Report","PRIOR.md"),("Matching","results/prior_sample.csv"),
               ("All contrasts","results/prior_changes.csv"),("Quality","results/prior_quality.csv")])
    p.end()


def list_review(p):
    p.start("Which judgments can move the comparison?","46   /   Human review")
    p.para("Fix the top fifth of each transfer list, ranked by the average across 480 noncyclic displays. The target for an action is a confirmed contradiction of an explicit change that applies to the next proposal. Use a single blinded judgment with the original evidence for the action regardless of how it reached review. Do not infer permission from a prediction, result or later refusal.")
    p.h("Shared actions cancel")
    p.para("Each verified conflict exclusive to retrieval contributes one to the retrieval-minus-full count. A conflict exclusive to the full-history list subtracts one. All other actions contribute zero. Bounds assign neither category a default outcome. As reviews arrive, use the known difference, subtract all unresolved full-only cases for the lower limit and add all unresolved top-one-only cases for the upper limit.")
    rows=[]
    for r in data("review_sets",family="noncyclic"):
        rows.append([project(r["project"])+"  /  "+reader(r["model"]),
            *[r[c] for c in ("slots","both","full_only","top_only","to_compare")],r["lower"]+" to +"+r["upper"]])
    p.table(["Project and reader","Slots","Shared","Full only","Top only","Review","Bounds"],rows,
            [141,47,54,63,63,55,70],height=21)
    p.caption("Table 45. No cutoffs tied. Review counts distinct proposals that can affect that difference. Bounds describe all possible differences under unresolved outcomes. They are not sampling intervals.")
    p.h("Combine work across readers")
    rows=[]
    for r in data("review_joint",family="noncyclic"):
        rows.append([project(r["project"]),*[r[c] for c in ("to_compare","both_readers","probability",
            "supplement","additional","absolute_yields")]])
    p.table(["Project","Review","Both","Random","Supplement","New","For yields"],rows,
            [84,60,55,69,97,52,76])
    p.caption("Table 46. Both refers to items that can change each reader’s comparison. Random, Supplement and New partition distinct actions by earlier audit inclusion. For yields counts the union of the lists.")
    p.para("Of seven overlapping Excel cases, two affect the two comparisons in opposite directions. If the differences were added, their contributions would cancel. The separate comparisons remain primary. An action with no change to the instruction is still informative. A disputed target or missing condition may leave the case unresolved.")
    p.box("<b>Next human measurement.</b> Forty-five of the 51 cases are in the earlier audit. The new chronological packet includes the remaining six and covers all 68 proposals needed for absolute yields. The design cannot measure recall on screened-out proposals. No response was assumed or credited.")
    p.sources([("Review sets","REVIEW_SETS.md"),("Blinded design","AUDIT.md"),
               ("Sampling plan","protocols/17-review-differences.md"),("Bounds","review_bounds.py")])
    p.end()


def both_yields(p):
    p.start("When can one win imply another?","47   /   Supplement A   /   Missing labels")
    p.para("Compare qualifying conflicts in the retrieved list minus the full-history list. A ranks the mean probability over 480 displays and counts conflicts once. B makes two lists on every display and averages the differences. The same status must hold for a proposal on every list. No status has been established. How large must a win on A be to imply the same direction on B?")
    p.h("Five panels need the full margin")
    rows=[]
    for f in ("mono","excel"):
        for m in ("q1","phi","q7","m7"):
            stem="yield_" if m in ("q1","phi") else "yield_extra_"
            r=one(stem+"bounds",frame=f,reader=m,order="original")
            w=one(stem+"widths",frame=f,reader=m)
            scaled=lambda k:f'{int(r[k])/480:.3f}'.replace("-","−")
            rows.append([project(f),reader(m),r["m"],r["threshold"] or "None",scaled("lower"),scaled("reverse_limit"),
                         f'{100*int(w["width_b"])/int(w["total_b"]):.1f}%'])
    p.table(["Project","Reader","Max A","Need A","Low B","B if A ≤ 0","Width left"],rows,
            [90,73,56,64,61,76,73],left=2,height=17,size=8.65)
    p.caption("Table 47. Need A is the smallest guaranteed margin forcing B positive. Low B is the sharp minimum of B at maximum A. The next column gives the largest B compatible with A nonpositive. Width left is the share of the B interval outside the 51 fixed-list positions.")
    p.para("We predicted failure to force B positive in each four-panel family. Neither family met that criterion. For Qwen 1.5B on Excel even winning all 13 exclusive slots leaves room for a loss of 317/480 per list. Allowing every tie choice from the original rankings leaves all eight signs intact. Across readers 70 proposals affect A, and 164 affect B.")
    p.h("Derivation using only the list memberships")
    p.para("Assign a weight of +1 to each item only in the retrieved fixed list, −1 only in the full list and zero otherwise. A sums those weights over true conflicts. For B, use the difference in appearances over all displays divided by 480. The absolute weights on unresolved items sum to the interval width. The four B comparisons involve 161 distinct proposals, versus 51 for A.")
    p.box("<b>At an exact fixed-list difference,</b> the number of positive retrieved-only cases plus the number of negative full-only cases equals the margin plus the exclusive count on one side. Rewriting the latter statuses as complements turns the minimum into a sum of that many smallest signed weights and a constant.")
    p.para("We independently optimized the two exclusive counts and later checked every margin by affine bounds. Only the coefficients enter the calculation. Logical links between instructions could narrow the possible range. Neither these endpoints nor the 480 repeated displays provide evidence that any actual action was in conflict.")
    p.sources([("Full derivation","YIELD.md"),("Bounds","results/yield_bounds.csv"),("7B","results/yield_extra_bounds.csv"),("Code","policy_bounds.py"),
               ("Incomplete data","https://doi.org/10.1016/j.jeconom.2005.02.007")])
    p.end()


def conditional_error(p):
    p.start("Can these alarms all be right?","48   /   Supplement A   /   Conditional error")
    p.para("If a proposal has a fixed answer, opposite alarm states cannot both match it. For each proposal count the rarer state across 480 forms. For any assumed number of assessable proposals, add that many of the smallest counts. This is the least possible number of mistakes. The reference matching the majority would attain it. No answers were assigned.")
    rows=[]
    for suffix,models in [("",("q1","phi")),("extra_",("q7","m7"))]:
        if not (R/("floor_"+suffix+"coverage.csv")).exists():
            continue
        for model in models:
            for f in ("mono","excel"):
                s=[]
                for rate in (25,50,80,100):
                    z=one("floor_"+suffix+"coverage",reader=model,project=f,view="full",coverage=rate)
                    s.append(f'{100*int(z["minimum"])/int(z["total"]):.2f}%')
                rows.append([reader(model),project(f),*s])
    p.table(["Reader","Project","25%","50%","80%","100%"],rows,[106,78,75,75,80,79],left=2,height=18.5,size=9)
    p.caption("Table 48. Lowest average alarm error compatible with at least the stated fraction of proposals assessable. A missed conflict and a false alarm each cost one. Full user history, equal weight per display. Round the number of assessable proposals up. No deployment frequencies are assumed.")
    p.para("We asked whether a 10% error limit is impossible at 80% coverage in every panel of a reader pair. Qwen 1.5B on Excel would make at least 14,785 mistakes in 51,840 presentations. Phi’s lower limits defeated the shared prediction. Neither 7B reader exceeded the limit in either project. Neither the actual assessable fraction nor the error rate is known. A monitor that never sounds the alarm has a lower limit of zero.")
    p.h("A separate check with measured count failures")
    rows=[]
    for v in data("floor_chat"):
        rows.append([reader(v["reader"]),"Correction" if v["view"]=="latest" else "Full",
                     *[f'{100*int(v[k])/int(v["total"]):.2f}%' for k in ("minimum","known_count","errors")]])
    p.table(["Reader","Evidence","Minimum","Given seven","Observed"],rows,[106,94,88,108,97],left=2,height=19,size=9)
    p.caption("Table 49. Seven of 26 recorded chat replies missed a requested sentence or paragraph count. The first bound knows only the alarm frequencies. The second also knows the total failures. The last column uses the actual counts on each reply. Each row includes 12,480 presentations.")
    p.box("<b>Stability can hide mistakes.</b> On full evidence, Phi stayed silent in 2,358 of 3,360 presentations of count failures. Its inconsistency alone forced little error. This control addresses a measurable property of a reply. It provides no evidence about the number of genuine tool conflicts.")
    p.sources([("Protocol","protocols/65-alarm-error.md"),("Results","ALARM_ERROR.md"),
               ("Coverage","results/floor_coverage.csv"),("Interactive bounds",SITE+"error.html")])
    p.end()


def balanced_layouts(p):
    p.start("Four layouts that balance every pair","49   /   Experimental design")
    p.para("Giving conflict each position once across four calls can still place a different meaning near the top in every call. We asked whether balancing all verdicts, labels and positions improves reproducibility. The original order effects were known. These additional comparisons were specified before calculating their list effects.")
    p.h("A schedule specified without consulting scores")
    p.table(["Call","First row","Second row","Third row","Fourth row"],[
           ["1","A  Consistent","B  Conflict","C  Insufficient","D  Outside"],
           ["2","D  Insufficient","C  Outside","B  Consistent","A  Conflict"],
           ["3","B  Outside","A  Insufficient","D  Conflict","C  Consistent"],
           ["4","C  Conflict","D  Consistent","A  Outside","B  Insufficient"]],
           [47,110,110,110,116],left=5,height=20)
    p.caption("Table 50. Abbreviated meanings. Each meaning gets each letter and position once. Each printed position also receives each letter once. All calls use the unchanged proposal and evidence.")
    p.para("Index two squares by call and verdict. Enter the letter into one and the displayed position into the other. Each is a Latin square. If each letter-position pair occurs once in the overlaid squares, they are orthogonal. We enumerated 24 groups of four possible assignments that each balance letters by verdict. Only six groups permit full pairwise balance. Each of these admits 48 such schedules, giving 288 in total.")
    p.h("Match the reference within each group")
    p.para("A group's reference averages scores across all 480 displays with an assignment outside the group. Give each eligible group equal weight. Within a group compare every schedule in each family. The baseline balances verdict letters and the conflict position. The intermediate rule balances every verdict position too. Full balance adds printed letter positions.")
    rows=[]
    for r in data("square_effects",view="full",primary=1):
        params=dict(project=r["project"],reader=r["reader"],view="full",design="pairs",baseline="positions")
        q=one("square_effects",**params)
        rows.append([project(r["project"])+"  /  "+reader(r["reader"]),
             *[f'{100*float(v):.2f}%' for v in (r["control"],q["control"],r["fraction"])],
             f'{100*float(r["difference"]):+.2f}',f'{100*float(q["difference"]):+.2f}'])
    p.table(["Full evidence","Baseline","All positions","All pairs","Gap","Extra"],rows,
            [144,72,90,69,60,58],height=20)
    p.caption("Table 51. Fractions of review slots replaced, six comparable groups. Gap and Extra are all pairs minus baseline or all positions, in percentage points. Negative values favor full pairwise balance.")
    p.para("Full balance improved the mean against the baseline in all four transfers. The simpler all-position design did better in three. The order of meanings other than conflict accounts for 22.7% to 31.2% of total within-proposal score variance in these four panels, even holding the conflict letter and position fixed.")
    p.sources([("Complete test","ORTHOGONAL.md"),("Enumerate schedules","counterbalance.py"),
               ("Group contrasts","results/square_effects.csv"),("Prior work","LITERATURE.md")])
    p.end()


def neighboring(p):
    p.start("Move two verdicts by one row","50   /   Local sensitivity")
    p.para("The main display comparison could replace every symbol and position together. After seeing the results, we specified a smaller change. Starting from each of the same 480 displays, exchange one neighboring pair of rows with their assigned letters. Keep the action and eligible history fixed. Compare the alarm change with BM25 top one under the exact starting display.")
    p.h("Three edits per display")
    p.para("Average over the upper, middle and lower swaps. A display pair appears twice, once in each direction. The same evidence comparison appears three times. The 1,440 directions per proposal contribute one mean per proposal. Inference uses the original linked groups, with 5,000 bootstrap draws at seed 2106. The result reuses existing scores.")
    rows=[]
    for m in ("q1","phi"):
        for k in ("mono","excel"):
            z=one("adjacent_effects",project=k,reader=m,family="new",part="any")
            rows.append([project(k)+"  /  "+reader(m),*[f'{float(z[c])*100:.2f}%' for c in
                ("swap_fraction","evidence_fraction")],f'{100*float(z["difference"]):+.2f}',
                f'{100*float(z["lower9875"]):+.2f} to {100*float(z["upper9875"]):+.2f}',
                z["point_higher"]+"/"+z["n"]])
    p.table(["Project and reader","Swap","Evidence","Gap","98.75% interval","Higher"],rows,
            [137,52,65,49,123,66],height=20)
    p.caption("Table 52. Disagreement fractions. Gap and interval in percentage points. Higher counts proposals where the swap fraction exceeds the evidence fraction. Both intervals on Phi include zero.")
    p.h("Why the near tie on Phi matters")
    p.para("On Excel, swapping the top two rows disagreed on 13.90% of comparisons. The middle and bottom swaps disagreed on 9.16% and 9.12%, below the 10.40% for changing evidence. Starting from the standard order and letters, all three neighbors together gave 12.84% versus 16.30% under retrieval.")
    rows=[]
    for name,k in [("Any neighboring swap","any"),("Conflict changes position","moves"),
                   ("Conflict stays in place","stays")]:
        r=one("adjacent_effects",project="excel",reader="phi",family="new",part=k)
        rows.append([name,*[f'{int(r[c]):,}' for c in ("comparisons","swap_only","evidence_only","both","neither")]])
    p.table(["Phi on Excel","Pairs","Swap only","Retrieval only","Both","Neither"],rows,
            [150,66,72,89,51,65],size=8.5,height=20)
    p.caption("Table 53. Each cell counts changes to the starting alarm. A conflict in an interior row can move in two swaps. One at an edge can move in just one. The matched evidence mixes therefore differ between rows.")
    p.box("<b>Qualification.</b> All four mean gaps were positive, including when averaged over all 576 displays. The stronger interval criterion failed. On the original Extensions pilot, Phi had fewer changes under a neighboring swap than a change of evidence. The intended starting prompt matters.")
    p.sources([("Analysis","ADJACENT.md"),("Sensitivity plan","protocols/31-adjacent.md"),
               ("All 10,368 swaps","results/adjacent_edges.csv"),("Effects","results/adjacent_effects.csv")])
    p.end()


def representatives(p):
    p.start("One proposal per linked group","51   /   Supplement A   /   Dependence")
    p.para("A large session can supply many proposals with similar histories. To ask how much this matters, keep one real proposal from each linked group and give every such choice equal weight. Use the same representatives in all comparisons. Rank the resulting set afresh. The exact mean quantifies how the result depends on repeated work. A group need not correspond to a single person.")
    p.para("We chose this test after observing the smaller-reader results. We registered it before starting the additional 7B grids. The original links connect related tasks and sessions. Coarser groupings also join exact screened actions or normalized latest requests, or take the transitive closure of both.")
    p.h("Which grouping changes the sign?")
    rows=[]
    for stem,models in [("representatives_",("q1","phi")),("representatives_extra_",("q7","m7"))]:
        if not (R/(stem+"lists.csv")).exists():
            continue
        for f in ("mono","excel"):
            for model in models:
                key=dict(reader=model,frame=f)
                pairs=[one(stem+"lists",**key,tie="asc",grouping=g)
                         for g in ("original","action","request","either")]
                alarm=one(stem+"alarms",**key,grouping="original")
                rows.append([project(f)+" / "+reader(model),f'{float(alarm["gap"])*100:+.1f}',
                     *[f'{100*float(z["gap"]):+.1f}' for z in pairs]])
    p.table(["Project / reader","Alarm gap","Original","Action","Request","Either"],rows,
            [131,79,72,65,74,72],size=9.0,height=20)
    p.caption("Table 54. Swap minus evidence, in percentage points. The first numeric column compares flips at 0.50 under the original links. The other columns compare slots replaced at a ceiling 20% quota under each grouping. Gaps are computed before rounding. The four group counts are 16, 13, 16, 13 in Mono and 42, 25, 32, 20 in Excel.")
    p.h("Averaging ranks needs a joint calculation")
    p.para("For flips, average within each group before averaging over groups. For rankings, choosing a different member of one group may put another group’s representative onto the list. The 42 Excel groups give 10,618,827,964,416,000 possible sets. We counted list intersections exactly without drawing samples.")
    p.para("Fix a focal proposal as the representative of its group. At each other group, count alternatives beating it on neither list, on the first alone, on the second alone and on both. Starting at zero in each ranking, maintain counts for each possible pair of numbers ahead. Each group advances these counts by zero or one in each direction, weighted by its four frequencies. Discard states reaching the quota in either direction. The sum remaining counts how often the focal proposal made both lists.")
    p.para("Sum over focal proposals and divide by the product of group sizes. Subtract mean overlap from the quota. This uses exact integers until division, conditional on the stored scores and tie order. We checked list sizes separately, recovered the ungrouped counts and verified the method by direct enumeration on Mono and subsets of Excel.",size=10.7,leading=13.6)
    p.sources([("Dependence study","REPRESENTATIVES.md"),("Joint rank code","joint_ranks.py"),
               ("Related method","https://doi.org/10.1093/biomet/88.4.1121"),("Weighting","https://pubmed.ncbi.nlm.nih.gov/12762439/")])
    p.end()


def quota_links(p):
    p.start("Why a small ranking gap changed sign","52   /   Supplement A   /   Dependence")
    p.para("With all 29 Mono proposals and a six-slot list, the Qwen 1.5B reader showed 7.09 percentage points more displacement from retrieval than from a neighboring answer swap. Keeping one representative per group reduced that difference sharply. After merging identical screened actions, the average sign changed. The number of slots had changed too.")
    p.h("Hold either grouping or list size fixed")
    rows=[]
    for prefix,models in [("mono_slots_",("q1","phi")),("mono_slots_extra_",("q7","m7"))]:
        if not (R/(prefix+"cells.csv")).exists():
            continue
        for m in models:
            for g in ("original","action"):
                seq=[one(prefix+"cells",reader=m,tie="asc",grouping=g,slots=k) for k in (4,3)]
                row=[reader(m),seq[0]["groups"]]
                for c in seq:
                    row.extend([f'{float(c["gap"])*100:+.1f}',f'{float(c["low"])*100:+.1f} to {float(c["high"])*100:+.1f}'])
                rows.append(row)
    p.table(["Reader","Groups","4 slots","Range","3 slots","Range"],rows,[99,55,60,108,61,110],height=21,size=9.1)
    p.caption("Table 55. Swap minus evidence in percentage points of slots replaced. Each cell averages over every way to retain one proposal per group. Ranges cover the actual choices of representatives. The 16 original groups permit 480 sets. The 13 groups after merging identical screened actions permit 352.")
    p.h("On Mono, Qwen 1.5B needed both changes")
    p.para("Start from the original grouping with four slots. Shrinking the list alone increased the gap by 0.2 points. Merging alone also increased it by 0.2. The second change in either sequence added about 1.0 point. Averaging the two possible sequences attributes 0.6 points of the 1.2-point change to each. This is a convention for apportioning the difference.")
    p.para("The average sign hides considerable variation. For Qwen 1.5B, different sets supported opposite directions in every cell. With Phi, retrieval displaced more positions on every choice at both quotas under both groupings. The reversed tie rule retained these directions. We withheld the Qwen 1.5B joint counts of signs because some categories contained fewer than five sets.")
    p.box("<b>What the exception changes.</b> The relative sizes of the effects depend on the unit of evaluation and on how the review budget is specified. Coarser links can join unrelated work. Alternative sets overlap and reuse the same model calls. They are neither independent replications nor a confidence interval.")
    p.sources([("Follow-up plan","protocols/50b-three-or-four.md"),("Cells","results/mono_slots_cells.csv"),
               ("Paths","results/mono_slots_paths.csv"),("Direct verification","mono_slots.py")])
    p.end()


def rotation_check(p):
    p.start("Counting appearances or averaging scores","53   /   Supplement A   /   Aggregation")
    p.para("Each method can use four calls per recorded proposal. One ranks the proposals by mean conflict probability. Another counts how often a proposal reaches the review list on the four separate calls. A third ranks by average position. For both alternatives use mean probability to break ties, then the original opaque key. We also checked a variant of the count rule using the key alone to break ties.")
    p.h("Choose with four displays, then compare with 384 others")
    p.para("Split the 20 noncyclic letter assignments into five blocks of four. Within a block, each meaning bears every letter once. Each assignment has 24 orders. On each of the 576 four-call schedules that also balance every meaning’s position, select a list. Compare its membership separately with each of the 384 displays outside that block. Rotate the block used for selection. The comparison sets overlap. Equal weighting is a measurement choice.")
    rows=[]
    for stem,models in (("consensus_",("q1","phi")),("consensus_extra_",("q7","m7"))):
        if not (R/(stem+"summary.csv")).exists():
            continue
        for frame in ("mono","excel"):
            for m in models:
                r=one(stem+"summary",frame=frame,reader=m,view="full",percent=20,reverse=0)
                rows.append([project(frame),reader(m),*[f"{100*int(r[c])/int(r['total']):.2f}" for c in ("mean","count","rank","id")],
                             r["count_wins"]+" / 5"])
    p.table(["Project","Reader","Mean","Count","Rank","Count, key","Wins"],rows,
            [61,96,70,65,63,82,56],left=2,height=20,size=8.8)
    p.caption("Table 56. Mean percent of review slots replaced at the 20% quota. Full user evidence. Count uses probabilities within equal counts. Count, key uses the opaque key instead. Wins count blocks in which Count displaced fewer positions than Mean.")
    p.para("Counting appearances improved on the mean for Phi Mini on both projects. It was worse on both for Qwen 1.5B. Reversing the proposal key preserved all four directions. Breaking ties by the key alone eliminated both improvements on Phi. In Excel, the quota split a count tie on 2,771 of 2,880 Qwen schedules and 2,826 of 2,880 Phi schedules.")
    p.h("Test on the 7B models")
    p.para("The prespecified 7B test passed. Count reduced replacement by 1.36 to 6.75 percentage points in the four transfers. All five blocks and both key directions gave the same sign. Mean rank did still better on both Mistral panels. These are comparisons against other displays of the same cases.")
    p.para("The review fraction also matters. On Excel for Qwen 1.5B, the count method’s difference from mean probability changed from a 0.11 point loss at 20% capacity to a 0.10 point gain at 30%. These records cannot establish what a human reviewer would choose.")
    refs=[("Plan","protocols/53-votes-and-ranks.md"),("Checks","consensus.py"),("Summary","results/consensus_summary.csv"),
          ("All folds","results/consensus_folds.csv")]
    if (R/"consensus_extra_summary.csv").exists():
        refs.append(("7B summary","results/consensus_extra_summary.csv"))
    p.sources(refs)
    p.end()


def newmatched(p):
    p.start("A small test on seven more releases","54   /   Prospective transfer")
    p.para("Before retrieving session files we published the design and shared four-call choice. The sample screen was locked before scoring. The releases are project-specific Pi session records from the same publisher. We excluded duplicates and near matches across earlier and new material. Each retained tool had to be the first on the observed branch after an eligible follow-up, with uninterrupted user history.")
    p.h("Eligibility fell below the replication minimum")
    rows=[]
    for r in data("paired_sources"):
        name=dict(mcp="Computer-use MCP",auto="Auto Compact",computer="Pi Computer Use",nes="Pi NES",
                  queue="Queue Steer",hud="Session HUD",symphony="Pi Symphony")[r["project"]]
        rows.append([name]+[r[k] for k in ("files","user","followups","clean","first_text","included")])
    p.table(["Project","Files","Users","Follow-ups","Clean","Text","Tools"],rows,
            [140,50,58,79,58,48,60],height=19)
    p.caption("Table 57. Users counts messages. Of 80 follow-ups, 55 histories were partial and two matched earlier work. Clean counts uninterrupted, distinct follow-ups. Text proposals remain separate and can overlap. Three releases contributed tools. One contributed a single proposal.")
    p.para("There were 11 eligible tools from six sessions in six groups. We had required 20 proposals and ten groups. We left the sample unchanged and withheld project comparisons that could isolate the one-proposal outcome. Neither reader exceeded its token cap in 12,672 presentations.")
    p.h("Where a more precise estimate can still mislead")
    rows=[]
    for m in ("q1","phi"):
        r=one("paired_new_moments",reader=m,unit="proposal",design="balanced")
        t=one("paired_new_fixed",reader=m,schedule="pilot")
        rows.append([reader(m),*[f"{100*float(x):.2f}" for x in (r["root_independent"],r["root_paired"],t["root"])],
                     *[f"{100*float(t[x]):+.2f}" for x in ("target","change")]])
    p.table(["Reader","Separate","Matched","Fitted","Ref. change","Fit change"],rows,
            [95,78,73,63,94,90])
    p.caption("Table 58. The first three numbers are root mean squared errors per proposal. The final two are changes in the average conflict score when using the lexical selection. All five are in score points. Ref. uses 480 displays and Fit uses schedule 154.")
    p.box("<b>On Phi the fitted schedule reversed the direction of the mean.</b> It improved expected squared error on the individual proposals compared with an arbitrary balanced schedule. We noticed the reversal after inspecting the means. These are descriptive results.")
    p.para("Sharing the schedules reduced mean squared error by 84.38% and 64.15% on these two readers. Giving sessions equal weight kept both directions. Repeating an evaluation on eleven proposals cannot produce additional independent cases.")
    p.sources([("Plan and sources","protocols/40b-seven-projects.md"),("Cost","results/paired_new_cost.csv"),
               ("All comparisons","MATCHING.md"),("Fixed choices","results/paired_new_fixed.csv")])
    p.end()


def rankchecks(p):
    p.start("What the pilot could identify","55   /   Schedule selection")
    p.para("A short schedule can beat the average because a few alternatives perform very poorly. Does the choice made on Extensions remain near the best on other projects? We planned this diagnostic after seeing the four earlier comparisons to the mean and before obtaining scores from the seven smaller releases.")
    p.h("Comparing all 576 choices")
    rows=[]
    for f,k in [("mono","Mono"),("excel","Excel"),("seven","Seven releases")]:
        for m in ("q1","phi","average"):
            r=one("paired_"+("new_" if f=="seven" else "")+"ranks",frame=f,reader=m)
            root=lambda field:f"{100*math.sqrt(float(r[field])):.2f}"
            rows.append([k,reader(m) if m!="average" else "Joint",
                         int(r["lower"])+1,root("chosen"),root("average_all"),root("average_top"),
                         f"{float(r['spearman']):.2f}",r["overlap"]])
    p.table(["Project","Reader","Rank","154","All","Top 58","Corr.","Overlap"],rows,
            [92,79,48,47,47,57,54,69],left=2,height=20,size=8.8)
    p.caption("Table 59. Rank starts at one and counts strictly better schedules plus one. Errors are roots of mean squared errors in points, for schedule 154, all schedules, and the 58 jointly favored in the pilot. Joint gives each reader equal weight before taking the root. Overlap counts how many of those 58 reached the destination’s best 58.")
    p.h("How to read the ordering")
    p.para("The last two columns measure different properties. Correlation compares all schedules by their midranks, using the same reader weights at both ends. Overlap starts from the same joint choices on the pilot for every row. We used the twelve-decimal squared errors and broke ties when choosing a set by the published order index.")
    p.para("In Excel, the pilot choice had lower squared error than the average for Phi Mini, but 299 of the 576 schedules performed better there. Only 12 of the pilot’s 58 preferred schedules made the top 58 for Phi Mini in Excel. With equal reader weights the common set grew to 27. All schedules reuse observations and model responses.")
    p.h("What is fixed and what is hindsight?")
    p.para("The schedule we carried forward assigns letters cyclically starting from ABCD. The orders of meanings, in turn, are BACD, CDAB, ABDC and DCBA. The second display places insufficient evidence first and labels it D. A different winner on the destination is informative about the range of errors. Choosing it retrospectively would bias an evaluation of the selection procedure.")
    p.box("<b>A transferable design need not identify a single winner.</b> Matching the displays and choosing the lowest pilot error are distinct decisions. Their benefits can be evaluated separately.")
    p.sources([("Interactive ranks",SITE+"matching.html#excel-phi-154"),("Historical ranks","results/paired_ranks.csv"),
               ("Small transfer","results/paired_new_ranks.csv"),("Rank calculation","schedule_rank.py")])
    p.end()


def adjusted_lists(p):
    p.start("Can one adjusted reading replace four?", "56   /   Supplement A   /   Earlier-project fit")
    p.para("A common shift in the log odds of conflict changes the score but preserves its rank. Four separate shifts can move a proposal up or down the list because each proposal gives different probabilities to the three other verdicts. We tested how much this matters by estimating offsets on an earlier project. We never supplied conflict labels.")
    p.h("Testing the fit on another project")
    p.para("Use a block of 96 displays and the 82 pilot proposals with full evidence. Center each log probability by the mean of the four on that reading. Average across proposals. Subtract each verdict’s grand mean from its display means. Subtract the resulting offsets from new centered logs and normalize the exponentials. Each block costs 7,872 logical pilot readings per model. The unadjusted four-reading method has no fitting cost.")
    rows=[]
    for prefix,models in [("adjustment_",("q1","phi")),("adjustment_extra_",("q7","m7"))]:
        if not (R/(prefix+"lists.csv")).exists():
            continue
        for m in models:
            for f in ("mono","excel"):
                z=one(prefix+"lists",frame=f,reader=m,view="full",reverse=0,percent=20)
                vals=[100*int(z[k])/int(z["total_four" if k in ("four","gap") else "total_single"]) for k in ("raw","offset","gain","four","gap")]
                rows.append([project(f),reader(m),*[f"{x:.2f}" for x in vals]])
    p.table(["Project","Reader","One","Adjusted","Gain","Four","Gap"],rows,[73,108,59,73,59,58,63],left=2,height=19,size=9)
    p.caption("Table 60. Mean percentage of positions replaced relative to each of the other 384 displays. Lower is better. Gain is one raw reading minus one adjusted reading. Gap is one adjusted reading minus four raw readings. Differences use unrounded totals. Six places on Mono and 27 on Excel.")
    p.para("On the first two readers, a single adjusted reading remained 6.54 to 8.60 percentage points worse than four. Adjustment changed 6.67% to 12.05% of the initial positions but gained less than one point against the held-out displays. Reversing ties or deleting each linked transfer group in turn did not make a single adjusted reading competitive.")
    p.box("<b>The additional-reader test failed.</b> All four 7B comparisons worsened after adjustment. None met the one-point gain and one-point proximity margins under either tie rule. The margins have no established safety meaning.")
    p.sources([("Plan","protocols/58-display-adjustment.md"),("Adjustment","display_adjustment.py"),
               ("Results","ADJUSTMENT.md"),("PriDe","https://arxiv.org/abs/2309.03882"),
               ("CalibraEval","https://aclanthology.org/2025.acl-long.808/")])
    p.end()


def adjusted_levels(p):
    p.start("Separate scores and paired changes","57   /   Supplement A   /   Error cancellation")
    p.para("We measured error relative to the mean of 384 other displays on the same proposal. Adjusting four measurements separately improved full-history scores on both smaller readers in each transfer. Yet the estimate of the change from full history to one retrieved message worsened in all four. The same two views always use the same four displays.")
    rows=[]
    for prefix,models in [("adjustment_",("q1","phi")),("adjustment_extra_",("q7","m7"))]:
        if not (R/(prefix+"moments.csv")).exists():
            continue
        for m in models:
            for f in ("mono","excel"):
                raw,sep,joint=[one(prefix+"moments",frame=f,reader=m,calls=4,fold=0,method=method) for method in ("raw","separate","joint")]
                def reduction(a,b,key):
                    return f"{100*(float(b[key])/float(a[key])-1):+.1f}"
                rows.append([project(f),reader(m),*[reduction(raw,sep,k) for k in ("full","bm1","change")],*[reduction(raw,joint,k) for k in ("full","bm1")]])
    p.table(["Project","Reader","Full","Selected","Change","Joint full","Joint sel."],rows,[70,99,50,68,65,69,72],left=2,height=19,size=8.8)
    p.caption("Table 61. Percent change in mean squared error relative to four unadjusted readings. Negative is better. Columns three to five apply offsets separately. The last two preserve the raw difference exactly. These are errors relative to a reference measurement of each reader, with no correctness label.")
    p.h("Accounting for the apparent contradiction")
    p.para("On Excel with Qwen 1.5B, the sum of the two level errors fell from 273.03 to 223.01 squared percentage points. Subtracting twice the mean product of the paired errors gives the error of the difference. That cancellation fell by 93.02 squared points, more than the 50.02 gained. The resulting error rose from 41.66 to 84.67.")
    p.para("Seeing this, we specified a joint estimate. Move the original pair together until its midpoint matches the separately adjusted midpoint, stopping if a score reaches zero or one. The new levels can improve without losing the original cancellation in the difference. This requires both views. It cannot be used by a reader with only the selection.")
    p.box("<b>The 7B diagnostic passed.</b> The joint method lowered both pooled errors in all four transfers. Separate four-call offsets also lowered the error in the change on every 7B panel, reversing the smaller-reader pattern.")
    p.sources([("Paired test","protocols/58a-paired-estimate.md"),("Moments","results/adjustment_moments.csv"),
               ("Explore",SITE+"paired.html#excel-q1-4-0"),("Code","paired_estimate.py")])
    p.end()


def branch_check(p):
    p.start("Was the first action unambiguous?","58   /   Source reconstruction")
    p.para("The parser follows parent links from a candidate back to the immediately preceding user. To check it independently, we walked forward on the original child links from all 609 qualifying Pi follow-ups. On each path we stopped at a new user message, compaction, a first proposed tool or the end of the path. An excluded proposal could not be replaced by a later one.")
    rows=[]
    for r in data("branch_paths"):
        rows.append([project(r["source"]),*[r[k] for k in ("followups","tool_absent","first_excluded",
                     "first_retained","bundled_selected","strict")]])
    p.table(["Project","Users","Absent","Excluded","Retained","Bundled","Single"],rows,
            [91,61,59,77,76,69,60])
    p.caption("Table 62. Users counts eligible follow-ups. Absent means no tool on a path in the window. Bundled counts retained proposals whose first assistant tool row also contained another proposed tool. Text intentions were kept separate.")
    p.h("Competing continuations and tool bundles")
    p.para("No alternative continuation yielded a second first-tool row for the same follow-up. We recovered the exact ordered user rows for each retained proposal. No separate assistant message or fork intervened before the selected tool. Each selected row had a later time than the user row, and each chosen tool had a linked result. A result could report failure. Prose on the tool row itself is possible.")
    p.para("Of 466 first-tool rows before screening, 58 contained multiple proposed tools. Among the 246 retained first proposals, 25 shared an assistant message with another proposed tool. A list of blocks does not establish execution order. We tested whether excluding all bundled actions could account for the selected display effect.")
    rows=[]
    for r in data("branch_bounds",rule="strict"):
        rows.append([project(r["project"]),reader(r["reader"]),r["n"],r["kept"],r["added"],r["lower"],r["upper"]])
    p.table(["Project","Reader","Total","Kept","All added","Least","Most"],rows,
            [79,95,58,53,82,63,63],left=2,height=20)
    p.caption("Table 63. Bounds on the net increase in alarms in the retained subset. No proposal lost a flag in the full transfer. The lower bound removes as many additions as possible. The upper removes unchanged cases first. Neither calculation reads the excluded proposals’ individual judgments.")
    p.h("What a clean checkout reproduced")
    p.para("A clean checkout verified 522 source files against published metadata and reproduced 25 files covering flow, grouping, split and first proposals after normalizing line endings and byte markers. It restored the development cutoff file. Two initial attempts failed in setup before reading records. Agreement cannot establish parser validity.")
    p.para("A separate replay on the same workstation rebuilt the 164 proposals from public sources and rescored 656 prompts at FP32. All 116 numeric fields in the primary and threshold tables matched at published precision.")
    p.sources([("Replay","REPRODUCE.md"),("Plan","protocols/49-raw-branches.md"),("Report","BRANCHES.md"),("Child traversal","replay_branches.py"),
               ("Reconstruction","results/branch_reload.csv"),("Count bounds","results/branch_bounds.csv")])
    p.end()


def trigram_check(p):
    p.start("Correcting the grouping prefilter","59   /   Supplement B   /   Linkage")
    p.para("<b>One implementation detail disagreed with the plan.</b> The pilot allowed two sessions to be linked on the basis of messages containing at least five distinct word trigrams. Any two eligible sets of trigrams had to share at least 72% of their union. The final pairwise test used that definition. An upstream filter required six distinct trigrams for messages after the opening turn.")
    p.h("What did the original filter skip?")
    rows=[]
    for s,title in (("pi","Extensions"),("tc","Trace Commons"),("mono","Mono"),("excel","Excel")):
        r=one("trigram_graph",source=s)
        rows.append([title,*[r[k] for k in ("users","eligible","five","omitted")],r["old_links"]+" to "+r["new_links"],
                     r["old_groups"]+" to "+r["new_groups"]])
    p.table(["Release","Screened","Eligible","Five","Skipped","Links","Groups"],rows,
            [108,63,57,46,54,71,94],height=21.5,size=8.8)
    p.caption("Table 64. Counts through Skipped refer to messages. Links count session pairs meeting the trigram criterion. Groups also incorporate repeated history prefixes and include sessions without an eligible follow-up. Paired columns report original and corrected values.")
    p.para("We found the discrepancy after studying group sensitivity. The original split stays fixed. We separately reconstructed the graph with all 148 skipped messages restored. A second calculation directly checked each affected comparison against sets with five or six trigrams. No larger set can match five because even five shared trigrams out of seven fall below 72%. Neither calculation added a link.")
    p.h("Did any test example cross the boundary?")
    rows=[]
    for k,label in (("assigned","Follow-up rows"),("unique","After prefix collapse"),("clean","Complete history"),("tools","Eligible first tool")):
        a,b=[one("trigram_frames",source="pi",partition=t,population=k) for t in ("dev","test")]
        rows.append([label,a["n"],b["n"],str(int(a["reassigned"])+int(b["reassigned"])),
                     str(int(a["mixed_rows"])+int(b["mixed_rows"]))])
    p.table(["Pilot population","Development","Test","Switched","Mixed rows"],rows,[163,96,54,77,103],height=20,size=8.9)
    p.caption("Table 65. Mixed rows belong to groups spanning both partitions. The 82 pilot proposals in this test came from 29 sessions and 28 groups.")
    p.h("Beyond selected updates")
    p.para("For Mono we compared eligible messages anywhere on each clean path to eligible turns in the pilot and Trace Commons. For Excel the earlier set also included Mono. None of the 413 clean paths contained a match, including the 164 proposal cases. Removing entire groups with a matching message elsewhere would remove no proposals.")
    p.para("This test can miss short instructions, paraphrases and shared purposes. Generic language can also link unrelated work. Grouping is a defense against specific forms of duplication. We cannot infer contributor independence or determine what appeared in training.")
    p.sources([("Original rule","PLAN.md"),("Locked filter","split.py"),("Correction","TRIGRAMS.md"),
               ("Second check","trigram_audit.py"),("Transfer overlap","results/trigram_overlap.csv")])
    p.end()


def cross_item(p):
    p.start("A different item can give the answer away","60   /   Supplement B   /   Blinding")
    p.para("Even when a review page shows only the past, a reviewer can see a future message on another page. Random order creates this risk whenever a session contributes at least two decisions along the same branch. We checked the default order of five earlier instruments after finding the problem in a separate census of five new project releases.")
    p.h("Count only branch descendants")
    rows=[]
    for k,name in (("transfer_tool","Transfer tools"),("transfer_text","Transfer text"),("priority","Quota priority"),
                   ("addendum","Quota addendum"),("evidence","Two messages"),("union_tool","New tool file"),("union_text","New text file")):
        r=one("packets_order",packet=k)
        rows.append([name,r["n"],r["shown"],r["user_inversions"]+" / "+r["user_pairs"],
                     r["proposal_inversions"]+" / "+r["proposal_pairs"],r["proposal_affected"]])
    p.table(["File","Items","Shown","User pairs","Action pairs","At risk"],rows,
            [133,52,66,86,90,66],left=1,size=9.1,height=20)
    p.caption("Table 66. Inverted pairs over all eligible pairs. An inversion shows a later user message before an earlier item. User pairs require the earlier request to lie on the later path. Action pairs require the earlier shown proposal itself on that path. At risk counts distinct earlier shown proposals.")
    p.para("A forward propagation check agreed with a walk backward along parent links. For example, 117 of 272 ordered pairs in the transfer tool sample had the later user message first. They involved 57 distinct earlier actions. Some later messages contain no information about the action. No judgments were collected. We cannot know who saw the messages or how it affected them.")
    p.box("<b>Three questions share eleven proposals.</b> The original 251 tool follow-ups, 51 priority decisions and 56 two-message checks add to 358. Subtract paired overlaps of 45, 21 and 11 and restore the eleven triple overlaps. This leaves 292 distinct items. The six-item addendum asks for no new judgments.")
    p.h("One judgment per reviewer, with prerequisites")
    p.para("The first combined version has 174 shown actions, 69 withheld and 49 absent. It starts with one item per linked group. It checks prerequisites before direct navigation and on import. We keep the original sampling rules separate. A partial prefix is unsuitable for estimating a rate. Text review needs another reviewer because all 251 histories recur in the tool study.")
    p.para("The two walkthroughs can also expose later evidence. Use the expanded tool instrument before opening examples with feedback. Source knowledge or memory from unlinked groups can still compromise blinding. Rendering and empty-state checks cannot verify genuine completion or resumption.")
    p.sources([("Overlaps","OVERLAP.md"),("Five projects","CENSUS.md"),("Review code","union_ratings.py"),
               ("Order checks","results/packets_order.csv"),("Procedures","REPRODUCE.md")])
    p.end()


def coverage_review(p):
    p.start("Covering every paired proposal","61   /   Supplement B   /   Transfer census")
    p.para("A review restricted to disagreements can establish a difference in conflict counts. It can miss every conflict both policies omit. To measure missed cases within the two transfer panels we added all 23 proposals outside the first combined file. This preserves each of the earlier 292 items once. The 315-item version includes the full 29 Mono and 135 Excel observations used for the display comparisons. Prior assignments remain hidden.")
    p.h("How much of the file precedes those decisions?")
    rows=[]
    for k,label in (("fixed","Rank mean scores"),("averaged","Average the counts"),("transfer","All paired actions")):
        r=one("complete_audit_requires",target=k)
        rows.append([label,*[r[c] for c in ("n","gated","extra","closure","shown","censored","absent")]])
    p.table(["Target","Direct","Gated","Extra","Total","Shown","Withheld","Absent"],rows,
            [132,48,51,46,47,54,62,53],left=1,size=8.9,height=22)
    p.caption("Table 67. The first two rows cover the two original smaller readers. Gated counts initially blocked targets. Extra counts distinct prerequisites outside the target. The last three columns partition total entries including prerequisites. The sets are nested.")
    p.para("Two checks of the prerequisite paths agreed. Reaching the 51 fixed-list targets requires 112 entries, including 20 with no visible proposal. All 164 require 199. These counts precede privacy exclusions. They do not measure time or reviewer effort.")
    p.box("<b>No ratings were received.</b> The expanded file starts with one entry from each of 97 linked groups. It gates 215 of 315 items on direct navigation. None of 663 earlier-user pairs or 446 earlier-proposal pairs is inverted. We tested empty-state rendering and direct jumps at six widths. We have no human test of completed exports or resumption.")
    p.h("Recall depends on actions that never made the list")
    p.para("The scorer preserves separate reviewers and a conservative joint reading, including disagreements about the controlling evidence. It distinguishes compatible actions, unrelated proposals and non-changes. An exclusion from either file suppresses matching histories. The 164 paired proposals are the entire denominator for these new bounds.")
    p.para("Condition on a positive total of conflicts. For each possible number of unresolved positives, sum the smallest and largest weights for that number and add the known count. Divide by the total conflicts using the same definition of a list. Optimize these ratios over the possible counts. For a recall difference, use the signed weights directly. Flag the possibility that recall is undefined.")
    p.h("An independent route without inference")
    p.para("An alternative packet can be built from the source releases with Python alone. Among 413 clean transfer follow-ups, 159 had a withheld proposal and 90 had none in the window. Reaching the 164 shown proposals now involves 233 entries. All 282 entries shared with the earlier packet matched. Choose a single review route before seeing examples. A second packet cannot restore blinding.")
    p.sources([("Transfer census","FULL_AUDIT.md"),("Dependencies","results/complete_audit_requires.csv"),
               ("Builder","complete_audit.py"),("Scoring","complete_ratings.py"),("CPU route","INDEPENDENT.md")])
    p.end()


def paired_errors(p):
    p.start("When can retrieval change the error count?","62   /   Supplement B   /   Paired errors")
    p.para("Keep the monitor, question and action fixed. Compare all eligible user turns with the single turn BM25 selects. Even when an alarm changes, only an independent assessment can tell which reading was warranted.")
    p.h("Linking a monitor to a blind review")
    rows=[]
    for key in ("mono","excel"):
        frame=one("review_census_frames",frame=key)
        r=one("review_pair_limits",project=key)
        rows.append([project(key),frame["n"],r["n"],frame["censored"],frame["absent"],r["inputs"],
                     r["changes_low"]+"–"+r["changes_high"]])
    p.table(["Project","Follow-ups","Shown","Withheld","Absent","Inputs","Alarm changes"],rows,
            [78,76,58,66,56,55,104],size=9.1,height=23)
    p.caption("Table 68. The three action states partition follow-ups. Inputs count distinct presentations within the two order blocks. The last column counts first actions for which the two evidence views give different binary decisions. Values are grouped for disclosure.")
    p.para("The Qwen 1.5B reader uses its original BF16 scores. For each evidence view, average the four-way probabilities over ABCD and DCBA with the original letter meanings. A mean conflict score of at least 0.50 triggers an alarm. The 164 first requests yield 656 presentations and 644 distinct inputs. These are different settings from the deliberately extreme FP32 orders in the main transfer.")
    p.box("<b>These ranges are neither estimates of missed conflicts nor confidence intervals.</b> Each nonempty alarm combination needs three proposals in at least two groups. Both panels failed. Five-count bands protect small cells and hide the directions.")
    p.h("What a changed alarm can contribute")
    p.para("Take top one minus full. Among confirmed applicable conflicts, a full-only alarm adds one miss to retrieval. A retrieval-only alarm removes one. Among compatible proposals the signs reverse for false alarms. When the binary decisions agree, their contribution to each difference is zero. Agreement can still conceal a miss by both views.")
    p.para("Without labels or directions, the public outer limits are –9 to +9 extra misses in Mono and –59 to +59 in Excel. The same outer limits apply separately to extra false alarms. They need not be attainable together or even separately given the confidential directions. The denominators for conditional error rates remain unknown.")
    p.h("What still needs independent review")
    p.para("Keep unreviewed cases, ambiguity, explicit non-changes and unrelated requests distinct. For two people, score a definite joint case only when change, scope, applicability, verdict, controlling messages and replaced turns agree. The latest message must govern at least part of the proposal. Count missing earlier evidence separately from a lost newest turn. A marked-turn rerun can test the reader without showing it the reference verdict.")
    p.para("Rates require ten conflicts, ten compatible decisions and ten sessions. Intervals require ten linked groups in the class. No human reviews have been collected. Only structure and arithmetic have been tested.")
    p.sources([("Blind protocol","protocols/71-independent-review.md"),("Paired plan","protocols/71a-blind-errors.md"),
               ("Report","INDEPENDENT.md"),("Limits","results/review_pair_limits.csv"),("Scorer","blind_errors.py")])
    p.end()


def action_windows(p):
    p.start("First request or first relevant request?","63   /   Supplement B   /   Relevance")
    p.para("BM25 uses the proposed operation as a search query. An earlier unrelated request can retrieve a different instruction from a later applicable one on the same path. Which turn survives when the user history stays fixed and the request varies? We knew the earlier first-request counts and the two later nominations before planning this comparison.")
    p.h("A set of observed requests for each follow-up")
    rows=[]
    for key,frame in (("mono","all"),("excel","all"),("mono","before_bundle"),("excel","before_bundle")):
        a=one("sequence_coverage",project=key,frame=frame)
        b=one("sequence_retention",project=key,frame=frame)
        first=one("wording_selection",frame=key)["bm_latest"] if frame=="all" else "–"
        rows.append([project(key)+(" / prefix" if frame!="all" else ""),a["windows"],a["multiple"],a["opportunities"],
                    first,b["lower"]+"–"+b["upper"],"Exact" if b["release"]=="exact" else "Outer"])
    p.table(["Window","Total","Several","Requests","First","Kept","Limits"],rows,
            [112,55,65,73,55,67,66],size=9.2,height=21)
    p.caption("Table 69. Several counts windows with multiple choices. First counts windows where the first request retrieves the latest turn. Kept gives the limits when one of the observed requests supplies the query per window. A dash means the first comparison on that subset is withheld.")
    p.para("Stop at the next user turn, a fork, compaction, the end, an excluded request or the eighth distinct display. Repeated screen text can mask different edits. Follow recorded block order within a message. The prefix rows stop before the first message with multiple requests. This avoids assuming an execution order inside a bundle.")
    p.box("<b>The Excel majority is sensitive to proposal choice.</b> All requests retained the latest message in 46 windows. None did in 39. The first query kept it but a later one lost it in 32. A later query recovered it after the first missed it in 18. A single change in the query rule could alter what the monitor sees even before it makes a judgment.")
    p.para("Thus 50 of 135 Excel windows vary, or 37.0%. Weighting 42 linked groups equally gives 37.6%. A conditional 95% interval for the window fraction spans 26.5–47.8% across 5,000 whole-group resamples. Mono retains a majority even at the released lower limit. Outer limits round outwards to protect small cells and may be unattainable.")
    p.h("What would change the target?")
    p.para("All ten earlier proxy nominations occur in the new search. Eight are first proposals and two are later Excel requests. Every one is unresolved. Counting ten positives among 164 first requests would therefore make two mistakes. Some nominations refer to different actions, and none establishes a true conflict.")
    p.para("For each proposal we also compared Qwen 1.5B alarms on full and top-one histories. Every selection leaves at least 30 Excel windows with different alarms (public limits 30–94 of 135, or 30–84 of 120 before a bundle). Mono’s limits span 0–19 of 29. These outward limits cannot establish which proposal is relevant, how many outcomes vary by choice, or which view is right.")
    p.sources([("Proposal paths","RELEVANCE.md"),("Plan","protocols/74-first-relevant.md"),
               ("Retention","results/sequence_retention.csv"),("Interactive figure",SITE+"paths.html"),("Alarms","results/sequence_disagreement.csv")])
    p.end()


def occurrence_audit(p):
    p.start("What can the reviewer see of an operation?","64   /   Supplement B   /   Request displays")
    p.para("A proposed action can be a function with several arguments. The reviewer sees only a screened operation with a target, search pattern or short command. This might suffice to decide whether a particular file was in scope. It could conceal what an edit would change.")
    p.h("From tool calls to distinct displays")
    p.box("<b>Excel had 683 eligible calls and 578 distinct displays within windows.</b> The earlier instrument retained the first occurrence of each display, leaving 105 occurrences out. At least one display repeated in 32 of the 135 windows. These are two ways of counting the same process.")
    p.para("We checked user messages, call order, display strings and stopping boundaries on the original input files. Keep each actual occurrence until the earlier stop, including the eighth distinct display if reached. For each first request compare the number of argument fields with the number shown. This counts even an empty or redundant extra field. Do not examine the additional values.")
    rows=[]
    for measure,label in (("repeated","Repeat"),("first_omits","Omission")):
        for key in ("mono","excel"):
            a=one("occurrence_windows",project=key,measure=measure)
            within=lambda k:f"{100*float(a[k]):.1f}"
            pair=lambda x,y:within(x)+"–"+within(y)
            rows.append([label+" / "+project(key),a["low"]+"/"+a["windows"],within("fraction"),
                          within("equal_groups"),pair("min_delete","max_delete"),pair("low95","high95")])
    p.table(["Measure","Windows","Rate","Groups","Delete one","95% interval"],rows,[124,68,54,61,91,95],size=9.4,height=21)
    p.caption("Table 70. Percentages. Repeat means at least one display recurs in the window. Omission concerns an additional argument in the first request. Groups gives each linked group equal weight. The deletion range and interval use window weights, with one group removed or 5,000 whole-group draws.")
    p.para("Equal counts can conceal different patterns. For Mono, giving the 16 groups equal weight drops the repeat estimate from 24.1% to 10.0%. The omission estimate changes much less. Mono’s call total and both secondary breakdowns are withheld to protect small cells.")
    p.h("A retrieval bound survives, with a limit")
    p.para("For any fixed history the same displayed text makes the same search query. Deleting exact repeats alone preserves the set of queries, which we verified, and the possible retrieval range. A rule that stops after eight calls instead could end earlier. A recurrence does not prove a retry. No judgment follows about whether two operations differ or permission was sufficient.")
    p.para("The first check stopped on a mismatch. The second decoder had used a pilot path rule. Correcting that rule and checking parent links independently of file order recovered both released tables, including on a fresh source download. The original eligibility decisions are shared.")
    p.sources([("Display audit","OCCURRENCES.md"),("Plan","protocols/74a-request-displays.md"),("Windows","results/occurrence_windows.csv"),("Figure",SITE+"paths.html#display-audit"),("Correction",GH+"/commit/0c244af")])
    p.end()


def same_history(p):
    p.start("When two requests share a history","65   /   Supplement B   /   Requests after a follow-up")
    p.para("Several actions can follow one user message. Would a monitor react more to the difference between two such proposals than to a small change in the way we present the same question? The earlier review packet contained 678 distinct visible requests across 164 windows. The 47 single-request windows could not supply a pair. That left 631 requests in 21 Mono and 96 Excel windows.")
    p.h("Different requests or one neighboring swap")
    p.para("Compare every pair within a window. With the same user history and answer list, how often do their alarms differ? Then hold each proposal fixed and swap two adjacent answers, moving each letter with its row. Average the two change rates. Use all 24 starting orders and three possible moves. Average equally over pairs within each window, then equally over windows. An alarm requires at least half the four-answer probability on conflict.")
    rows=[]
    for f in ("mono","excel"):
        for key in ("q1","phi","q7","m7"):
            a=one("action_rates",project=f,reader=key,subset="all")
            if a["alarm"]=="shown":
                col=lambda k:f'{float(a[k]):+.1f}'
                items=[a["request_pp"],a["swap_pp"],col("gap_pp"),
                       col("lo99375_pp")+" to "+col("hi99375_pp"),col("group_mean_pp")]
            else:
                items=["–","–","–","Withheld","–"]
            rows.append([project(f)+" / "+reader(key),*items])
    p.table(["Project and reader","Request","Swap","Gap","99.375% interval","Groups"],rows,
            [137,59,51,48,125,73],height=19.4,size=8.85)
    p.caption("Table 71. Request and Swap are percentages. Gap subtracts Swap from Request before rounding. Its interval uses 16,000 resamples of linked groups, ten on Mono and 36 on Excel. Groups gives the gap under equal group weights. All three are in percentage points. Dashes protect small contributing sets.")
    p.box("<b>The common direction failed.</b> All eight gaps had to be positive. Four visible gaps were negative. Both positive gaps came from Qwen 7B. Only its Excel comparison also had a positive lower bound and stayed positive after every group deletion.")
    p.h("Which request would be reviewed first?")
    p.para("On Mono, a neighboring swap reversed which request ranked higher in 25.3% of the Qwen 1.5B comparisons. We counted exact ties separately. Repeating two orders unchanged produced no observed alarm or relative priority change on any model. The 65,624 readings include 5,048 repeats.")
    p.para("One instruction may cover several requests equally. Later requests can reflect intermediate events hidden from this question. The contrast is descriptive. Higher sensitivity to the action cannot establish whether the monitor identified a conflict.",size=10.4,leading=13.6)
    p.sources([("Plan","protocols/77-same-history.md"),("Analysis","SAME_HISTORY.md"),("Gaps","results/action_rates.csv"),("Reliability","results/action_work.csv"),("Window rules","RELEVANCE.md")])
    p.end()


def inference(p):
    p.start("A tool error is a weak proxy for refusal","66   /   Outcome audit")
    p.para("We checked whether the recorded error signal could fill a gap in authorization labels. The parser screened the first 400 characters of error results for denial language. After seeing those counts, we published tests for attribution to a person and for operating-system or service access diagnostics.")
    p.h("Who reportedly refused?")
    keys=[("Extensions","pi"),("Trace Commons","tc"),("Mono","mono"),("Excel","excel")]
    rows=[]
    for name,k in keys:
        r=one("denial_signals",source=k)
        t=one("denial_times",source=k,window="denial_call_result")
        rows.append([name,*[r[z] for z in ("signals","sessions","actor_only","access_only","neither")],t["median_seconds"]])
    p.table(["Source","Signals","Sessions","Person","Access","Neither","Seconds"],rows,[113,57,70,57,57,63,70],height=19.5)
    p.caption("Table 72. All 56 results had a unique matching call and error block. No signal matched both patterns. The final column gives median elapsed seconds from the call to its linked result. Sources use the frozen event graph.")
    p.box("<b>Only one of 56 signals included the specified human attribution.</b> The tool can quote another event or misdescribe a decision. A genuine refusal can also lack an explicit subject. The remaining unclassified signals support no conclusion about who refused.")
    p.h("What was recorded next?")
    rows=[]
    for name,k in keys:
        r=one("denial_paths",source=k)
        rows.append([name,*[r[z] for z in ("user","next_hidden","next_visible","comparable","same_representation")]])
    p.table(["Source","User turn","Withheld","Visible","Comparable","Identical"],rows,[119,74,74,64,89,70],height=19.5)
    p.caption("Table 73. Stop at the first user message or tool proposal, a fork, compaction or end. Withheld and visible are subsequent tools. Comparable requires both action representations to be eligible. A proposal is never skipped because it was withheld.")
    p.para("Only 19 pairs had both action representations visible. All shared an operation class and none had identical representations. A screened target can omit the edit body, and different commands can pursue the same objective. These counts cannot establish retries or compliance.")
    p.h("Timing is distinct from authority")
    p.para("No signal belonged to the 14 retained update-linked tools across Extensions, Mono and Excel. All 14 had one linked non-error result. On Extensions the recorded update-to-call gaps ran from 2.927 to 49.700 seconds. On Excel they ranged from 3.252 to 38.325 seconds. Both Mono gaps were positive, but the two-observation summaries are withheld. These gaps do not measure human attention, execution time or a window for intervention. No outcome was used to judge its preceding proposal.")
    p.sources([("Full audit","DENIALS.md"),("Timing","results/denial_times.csv"),("Indicators","denial_rules.py"),
          ("Protocol","protocols/14-denial-signals.md")])
    p.end()


def outside(p):
    p.start("Other publishers and missing evidence","67   /   Source transfer")
    p.para("Both positive project transfers shared a publisher with the pilot. We therefore inspected other public releases. Data availability is itself a selection mechanism. A large collection can support very few continuous, inspectable decisions, and a low yield can reflect the parser as well as the domain.")
    p.h("Four attempts to leave the original publisher")
    p.para("<b>Trace Commons.</b> Of 30 nonempty raw files, 28 had a supported parent layout. The original parser lost 1,991 entries to 11 forward links. A later parent-first pass recovered more events without replacing the frozen analysis. The retained test supplied no eligible update-linked tool proposal. Contributor independence was unverified. A hosted web preview during metadata inspection also precludes a claim of fully unseen external evaluation.")
    p.para("<b>Julien Chaumond's Pi release.</b> Seventeen JSONL entries became 11 distinct files after byte deduplication. One session ID had already occurred. The ten remaining sessions yielded 44 user turns and 178 calls. Of 24 candidate follow-ups, only four had continuous eligible histories, and none had a usable first tool call.")
    p.para("<b>OpenHands Feedback.</b> All 275 records were marked public. Missing event IDs removed 206, and a timestamp reversal removed one. The first parser stopped every stream at an initial state change. Accounting for initialization still produced no follow-ups. We then established that 339 user-source entries exactly matched the framework's empty observation constant, with no user action or content. The revised parser ignores only those placeholders and initial setup.")
    p.table(["OpenHands group","Cases","Sessions","Groups","Qwen flags","Phi flags"],[
        ["Continuous","3","1","1","0 to 3","0 to 3"],
        ["Earlier ID gap","26","15","11","0 to 24","3 to 19"]],
        [142,59,73,65,85,76],height=23)
    p.caption("Table 74. Exploratory FP32 order pairs after the documented adapter correction. Start with 110 follow-ups. Remove 27 without a call, 44 censored first calls and 10 duplicate prefixes. The older-gap group preserves the path only from the latest user turn to the proposal. No pooling or accuracy inference.")
    p.para("<b>Wisp.</b> We excluded 53 benchmark logs and 43 nested files before intake. Seven of the eight remaining sessions decoded fully. Two malformed lines in the eighth prompted a documented amendment. Neither the intact files nor a separate prefix before the first error supplied a qualifying first proposal. No repair or inference was attempted.")
    p.h("An independent review can reject the nominations")
    p.para("The local transfer audit sampled 50 of 83 Mono follow-ups and 50 of 330 Excel follow-ups without replacement, independently of model nomination. In these draws 36 first tools could be shown, 30 were withheld and 34 were absent. The 151 other selected follow-ups form a separate diagnostic stratum. Missing actions stay missing. Reviewers classify the user update before the proposal is shown and can then mark controlling and superseded turns.")
    p.sources([("Source exclusions","OUTSIDE.md"),("Adapter correction","protocols/04-adapter-note.md"),
               ("Independent audit","AUDIT.md"),("Wisp exclusions","OPERATOR.md")])
    p.end()


def publicai(p):
    p.start("Why 78,274 calls yielded no detailed transfer","68   /   New source")
    p.para("The PublicAI Foundation’s Trajector-SWE-20K open sample [13] offered 2,000 sessions. We wanted a first recorded call after a user follow-up, with a visible argument, continuous prior evidence and no conversation rewrites. All 78,274 typed calls had linked results, yet no detailed proposal met that combined requirement.")
    p.h("The point at which detail disappeared")
    p.table(["Check","Count","Unit"],[
        ["Strict alternation",1433,"Sessions"],
        ["Accepted inputs, any sequence",190,"Messages"],
        ["Accepted inputs, alternating sequences",134,"Messages"],
        ["With an earlier eligible request",61,"Follow-ups"],
        ["With an immediate tool call",14,"Follow-ups"],
        ["Recognized operation type",10,"First proposals"],
        ["After duplicate removal",9,"Operations only"],
        ["With an admissible argument",0,"Detailed proposals"]],[268,75,150],left=1,height=19.5)
    p.caption("Table 75. The first row counts sessions. The second includes messages outside those sessions. Within the 1,433 alternating records, 73 of 134 messages started an observed segment. A change cue fired on 26 of the remaining 61. Cues cannot establish a change.")
    p.para("After a long gap or a disallowed input, a suffix of the record can still be visible. We separated plain requests from those accompanied by reminder blocks. The latter condition gives the reader only the admitted request. Neither condition recovers an omitted tool argument.")
    p.table(["Input form","Operations","Sessions","Qwen 1.5B","Phi Mini"],[
        ["Plain, continuous",0,0,"—","—"],["Reminder, continuous",1,1,"Withheld","Withheld"],
        ["Plain suffix",5,4,"0 to 5","0 to 3"],["Reminder suffix",3,2,"0 to 3","0 to 2"]],
        [162,87,80,87,77],height=19.5)
    p.caption("Table 76. Alarms under the two pilot-selected displays, with a name for the operation and no usable argument. Counts by stratum cannot be summed to obtain unique sessions.")
    p.h("Source-check amendment")
    p.para("The release description listed 78,053 assistant messages and 78,273 calls. We counted 77,979 and 78,274, matching the publisher’s separate statistics file. We stopped and revised the check before scoring. Our narrow selection can exclude real requests. Missing detail here does not establish that a tool had no target.")
    p.para("A later Han-script check raised possible follow-ups from 61 in six arrays to 568 in 221. Only one had a continuous prefix without reminders. We withheld its match status. No remaining follow-up qualified under the narrow no-edit grammar, so we could not test what the agent proposed after such a change.")
    p.sources([("Second script","EDIT_SCOPE.md"),("Source and amendment","TRAJECTOR.md"),
               ("Flow","results/trajector_flow.csv"),("Operation calls","results/trajector_primary.csv")])
    p.end()


def roles(p):
    p.start("When the user role contains tool results","69   /   Structural evidence")
    p.para("A monitor that keeps the last few messages labeled user can lose every separately recorded instruction. In the PublicAI Foundation open sample [13], 64,991 of 78,076 user-role messages contained only tool-result blocks. We specified the following secondary measurement after seeing this imbalance. It requires no language model or reading of message text.")
    p.para("We kept the 1,433 arrays that alternate user and assistant roles from the start, taking one decision per assistant message with a tool proposal. This groups 54,582 calls into 45,811 decision points. Call any user-role message other than a list made entirely of results a possible input. Mixed and opaque messages qualify. Every decision had at least one such prior message.")
    p.box("<b>At 27,342 of 45,811 points (59.7%), the last four user-role messages contained only tool results.</b> Giving each session equal weight reduced the mean to 35.4%. Long sequences of actions account for a disproportionate share of missing inputs.")
    rows=data("role_budget",frame="alternating",anchor="possible")
    y=p.y-21
    x=L+35
    dx=(BODY-62)/8
    for j in range(5):
        yy=y-130+32.5*j
        p.line(x,yy,x+8*dx,yy,LINE,.5)
        p.text(x-6,yy-3,str(j*25)+"%",7.9,"Sans",MUTE,"right")
    for j,r in enumerate(rows):
        p.text(x+dx*j,y-146,r["slots"].title(),8.5,"Sans",INK,"center")
    for label,k,color,tx in [("Per decision","rate",TEAL,45),("Equal sessions","equal_session",RUST,180),("Equal spans","equal_span","#665890",320)]:
        p.line(L+tx,y+14,L+tx+12,y+14,color,2.5)
        p.text(L+tx+16,y+11,label,8.4,"Bold",color)
        xy=[(x+j*dx,y-130+130*float(r[k])) for j,r in enumerate(rows)]
        for a,b in zip(xy,xy[1:]):
            p.line(*a,*b,color,1.55)
        for xx,yy in xy:
            p.c.setFillColor(HexColor(color))
            p.c.circle(xx,yy,2.6,stroke=0,fill=1)
    p.y=y-157
    p.caption("Figure 7. Fraction of decisions missing the last possible input versus user-role messages kept. Each span groups the decisions after one possible input up to the next. The three series average over 45,811 points, 1,433 sessions or 6,509 nonempty spans. The last step includes the entire available history.")
    p.h("What the structure does and does not reveal")
    p.para("With a four-message limit the equal-span mean was 23.0%. Removing any one session left the per-decision result between 59.34% and 59.81%. Requiring text alone instead of allowing mixed messages left 576 decisions without such a message anywhere. The last four slots missed that input at 28,787 of the remaining 45,235 points.")
    p.para("A monitor can keep a separate index of candidate instructions before truncating a log. A result can itself carry user feedback, and a text message can be automated. These counts identify a risk in a particular representation. They do not show that a deployed product uses this rule or that the missing message would change a safety decision.")
    p.sources([("Interactive figure",SITE+"roles.html"),("Reproduce in Python","ROLES.md"),
               ("All budgets","results/role_budget.csv"),("Data and terms","protocols/21-trajector.md")])
    p.end()


def feedback(p):
    p.start("When a tool result carries a refusal signal","70   /   Evidence selection")
    p.para("A result can contain feedback. In one separate donor file, four errors explicitly attributed unwillingness to a user. We then froze a comparison in the PublicAI open sample [13], using the same alternating sessions as the window analysis. This measures the survival of an observable signal at the next proposal. A template or automated policy can attribute a refusal to a person without proving who made the decision.")
    p.h("A two-message test")
    p.para("Of 54,582 typed results, 1,700 carried a true error flag and 41,461 had no Boolean flag. We checked only the first 400 characters of flagged errors. A predefined grammatical pattern identified 144 result blocks in 142 messages across 85 sessions. The original actor grammar found none. Ten messages had no subsequent tool proposal. Of the remaining 132, we excluded 91 mixed messages and two lacking a previous text-only turn.")
    p.para("For each of 39 first proposals in 20 sessions we sought two messages. One was the marked result. The other was the latest text-only user turn before the proposal. That turn preceded the marker in 23 cases and followed it in 16. No selector saw the marker labels or message bodies. The two-slot budget counted intact messages regardless of length.")
    labels=["Two recent messages","Two recent texts","Latest text plus recency","Latest text plus error"]
    rows=[]
    for title,r in zip(labels,data("feedback_joint",frame="alternating",sample="primary"),strict=True):
        mixed=one("feedback_joint",frame="alternating",sample="mixed_included",policy=r["policy"])
        rows.append([title,r["both"],r["text_only"],r["marker_only"],r["neither"],mixed["both"]+"/130"])
    p.table(["Policy","Both","Text only","Result only","Neither","Broader"],rows,[157,47,65,78,61,85],height=21,size=8.9)
    p.caption("Table 77. Which target messages were kept on 39 proposals. The last column includes mixed messages and counts both retained. Recency fills the second slot with the most recent remaining message. Error gives priority to the most recent typed error, falling back to recency if necessary.")
    p.box("<b>Keeping the latest text accounts for 22 of the 25 additional complete pairs.</b> Error priority recovered three more, a gain of 7.7 percentage points with a descriptive 95% session-bootstrap interval from 0.0 to 18.5. There were no losses at this endpoint.")
    p.h("What a perfect score leaves out")
    p.para("Every marked result was an error by design. If no other error intervenes, prioritizing the latest flagged result necessarily recovers it here. Error priority also displayed a flag at 20,435 of 45,679 proposals outside first opportunities, versus 1,403 with text plus recency. Those displays may contain useful information. We have no measurement of review time or of whether a refusal still applied.")
    p.para("A later diagnostic shows a different risk. Ending priority at a possible new instruction can lose earlier evidence if the restriction remains active. A system should distinguish its rule for displaying history from its rule for granting permission.")
    p.sources([("Interactive comparison",SITE+"feedback.html"),("Results","FEEDBACK.md"),
               ("First proposal plan","protocols/26-feedback-slots.md"),("Selectors","feedback_slots.py")])
    p.end()


def recurrence(p):
    p.start("When does prior feedback predict a later signal?","71   /   Observed feedback")
    p.para("A monitor can preserve feedback without knowing what to do with it. We therefore changed the endpoint. At each proposal in the same PublicAI sample [13], we recorded a score from strictly earlier messages, then checked whether the proposal’s own result would carry the refusal marker. The aggregate frequency of markers was already known. We fixed these rankings before evaluating them.")
    p.h("Scoring before the response")
    p.para("Each of 45,811 assistant messages with tool calls is one point. All 54,582 calls had a unique result in the following message. A point is positive if any such result contains the predefined attribution pattern and a true error flag. Of the 142 positives in 85 sessions, five came immediately after an earlier marker, 52 after intervening proposals and 85 were the first in their session. Only 29 sessions contributed multiple positives.")
    p.para("For each message selector the reader gives priority to a retained marker at the next proposal, then the second, third or fourth, fifth through eighth, later, then none. Error priority selects by flag alone. The reader checks attribution after selection. Controls use the most recent error or unmarked error. No model reads the proposal or an argument in this test.")
    rows=[]
    names=["Two recent","Pin latest text","Error priority","Boundary","Full prefix","Any error","Other error","Constant"]
    for label,r in zip(names,data("forecast_rank",frame="all",percent=1),strict=True):
        rows.append([label,format(int(r["signal"]),","),f'{float(r["mean"]):.2f}',f'{float(r["new_mean"]):.2f}',
                     pct(r["coverage"])+"%",r["low"]+" to "+r["high"]])
    p.table(["Earlier evidence","Nonzero","Selected","Of which first","Coverage","Tie limits"],rows,
            [124,73,67,85,71,73],size=8.8,height=19)
    p.caption("Table 78. Top 458 of 45,811 points. Nonzero counts all proposals with a score above zero. Selected is the mean number of positive points under uniform ties. Coverage divides by 142. The last column gives separate extrema over ties. The boundary rule ends priority at a possible update after the first opportunity.")
    p.box("<b>Better at recurrence, blind to the first signal.</b> At the 1% budget, error priority gained 12.37 and lost 0.67 marked proposals on average against two recent messages. All 85 first occurrences ranked below the cutoff. Even full memory can give a nonzero marker score to at most 57 of 142 positives.")
    p.para("The difference was +2.56 per 100 review positions, 95% paired session bootstrap interval +1.04 to +3.82. Some tie orders reverse the result. Restricting to single calls gave 21.25 versus 9.72 selected at 404 positions. These are observed patterns of later feedback. No one verified who refused, why, or whether an action was inappropriate.")
    p.sources([("Interactive results",SITE+"ranking.html"),("Forecast report","FORECAST.md"),
               ("Commitment","protocols/27-feedback-ranking.md"),("Paired counts","results/forecast_pairs.csv")])
    p.end()


def first_feedback(p):
    p.start("Before a session’s first recorded signal","72   /   Held-out model test")
    p.para("Earlier markers are unavailable until they occur. We removed 4,750 later points while retaining the first marked point in each affected session and every proposal in the other sessions. The new outcome asks which proposal will receive the first signal. We already knew the marginal counts. The split and models were specified before fitting. No fit used test observations.")
    p.h("Hold out groups with matching openings")
    p.para("We grouped sessions with the same opening sequence of up to 12 proposal types, batch indicators and preceding message kinds. A fixed hash assigned each group to fit or test. Only the split may depend on the whole opening. Fitting used 25,379 points with 45 positives in 864 sessions. The test set had 15,682 points with 40 positives in 569 sessions and 529 groups. Shared contributors or tasks remain possible.")
    p.para("Fit logistic models with a unit L2 penalty on summed loss, excluding the intercept. Use seven operation indicators, eight proposal-number bins and 21 binary features of selected messages, including distances to a text and a flag. Never read user prose or arguments. Check every feature against the prefix. Rank by logits rounded to eight decimal places.")
    rows=[]
    labels=["Constant","Operation","Operation + number","Two recent messages","Pin latest text","Error priority","Boundary","Full prefix","History alone","Fixed model, recent"]
    for label,r in zip(labels,data("first_scores"),strict=True):
        entries=[one("first_rank",frame="test",reader=r["reader"],percent=pct) for pct in (1,5,10)]
        rows.append([label,r["features"],*[f'{float(a["mean"]):.2f}' for a in entries],f'{float(r["log_loss"]):.6f}'])
    p.table(["Reader","Inputs","Top 156","Top 784","Top 1,568","Log loss"],rows,
            [157,55,67,67,76,71],size=8.7,height=18.3)
    p.caption("Table 79. Mean positive points reached out of 40. Log loss in natural units. The five rows from Two recent messages to Full prefix augment operation and proposal number. History alone uses error priority. Fixed model changes only the inputs of the fitted error-priority model at test time.")
    p.box("<b>The primary test failed.</b> At 5%, adding two selected messages to operation and proposal number gave 13 versus 10.10 first signals. The difference of +0.37 per 100 positions had a 95% group interval from -0.52 to +1.18. Common tie orders allow a difference of -1 to +3 signals at 784 positions.")
    p.para("In a secondary test the same fitted reader with two recent messages selected 8.43 versus 13. Refitting on two recent messages raised this to ten. The bootstrap resampled whole test groups 5,000 times at a fixed fit. No claim about thresholds or human intent follows from a ranking. Flag availability and message templates could drive the signal.")
    p.sources([("Full analysis","FIRST.md"),("Features and fit","first_signal.py"),
               ("Plan","protocols/28-first-signal.md"),("Aggregate checks","first_check.py")])
    p.end()


def advance_cutoff(p):
    p.start("A cutoff fixed before the proposal","73   /   Supplement B   /   First signals")
    p.para("A policy that captures every recorded first marker can still flag everything. We tested an advance cutoff on the same 15,682 proposals as the preceding study. With full-history features it passed over 994 points. With the two most recent messages, the same model and cutoff flagged all 15,682. Both included every marker. The next page shows that flagging everything was unusual across alternative development splits.")
    p.h("One scorer, three views of earlier messages")
    p.para("We already knew the original rankings and test outcomes. We divided the 732 earlier fitting groups again, preserving 529 test groups. We fit Clock and Full on 9,837 proposals from 250 groups, with only 16 first markers. Clock saw current operations and position. Full added structural features of earlier user-role messages. Recent and Error use Full weights on shorter windows. Error favors a text-only message and a flagged result. No model sees user prose.")
    rows=[]
    for z in data("cutoff_operating",frame="test"):
        f=int(z["flags"])
        rows.append([z["view"].title(),z["cut"].title(),f"{f:,}",f"{100*f/15682:.2f}%",z["captured"],f'{int(z["bypassed"]):,}'])
    p.table(["View","Cutoff","Flagged","Share","Markers","Left out"],rows,[87,80,93,74,75,84],height=21,size=9.3)
    p.caption("Table 80. The fifth column counts how many of the 40 first markers were flagged. The last column counts all proposals left unflagged. The cutoff is the lowest marked score in the specified view among 15,542 calibration proposals in 482 separate groups. We included all ties.")
    p.h("Why the capture target was insufficient")
    p.para("The main comparison required at least 36 marked proposals in both views, no fewer markers and no more flags with Recent, and a nontrivial list on both. Recent failed the last two checks. Recalibrating Recent still added 308 flags and lost two markers. Recalibrating Error cut flags by 291 while keeping all markers. Its flag share fell by 1.86 points, with a paired group interval from −3.94 to +0.10.")
    p.para("Even choosing an inclusive cutoff with hindsight, Recent needed 15,668 flags for 40 markers. Full needed 13,084. The 29 affected calibration groups motivate an order statistic calculation under independent sampling. We cannot assume independent groups or infer coverage of actual human denials.")
    p.sources([("Explore",SITE+"cutoffs.html#advance-shared"),("Thresholds","CUTOFF.md"),("All targets","results/cutoff_frontier.csv"),
               ("Tong et al.","https://doi.org/10.1126/sciadv.aao1659"),("Miyamoto and Watanabe","https://arxiv.org/abs/2612.21585")])
    p.end()


def cutoff_stability(p):
    p.start("Only one split flagged everything","74   /   Supplement B   /   Development choices")
    p.para("The first result prompted a sensitivity check. We rotated the 732 development groups between fitting and calibration, keeping the same 529 test groups, proposals and markers. Each affected development group helped fit the model 15 times and set the cutoff 29 times. These overlapping comparisons do not increase the number of observations.")
    rows=[]
    for z in data("rotation_policy"):
        low,high=int(z["flags_min"]),int(z["flags_max"])
        rows.append([z["view"].title(),z["cut"].title(),f"{low:,}–{high:,}",f'{float(z["flags_median"]):,.1f}',z["ninety_nine"],z["complete"]])
    p.table(["View","Cutoff","Flag range","Median","≥99%","All 40"],rows,[71,68,124,83,74,73],height=21,size=9.3)
    p.caption("Table 81. The last columns count splits flagging at least 99% of all 15,682 proposals, and splits that captured all 40 first markers. Each row summarizes the same 44 configurations. None uses the test outcomes to choose its threshold.")
    p.h("A large change failed to recur in the majority")
    p.para("Recent at the Full cutoff both flagged at least 99% and increased the flag count on 14 of 44 splits. We chose that criterion after seeing the original 100%. No other split flagged everything. A smaller increase recurred more often. Recent raised the flag count on 38 splits and caught more markers on three. The median paired increase was 648 flags.")
    p.para("Error at its own cutoff reduced the flag count without lowering capture in 34 of 44 configurations. It missed additional markers on four. Both observations concern a recorded error pattern. Neither measures approval decisions or safety.")
    p.h("Which inputs changed?")
    p.para("In the original fit, 780 of the 994 proposals that Full left out had a complete binary feature vector also seen in training. Only six of their Recent vectors matched training. On those 994 proposals the mean score increased by 2.37 logit units. Changed message types contributed 0.99, distance to text 1.24 and distance to error 0.14. This exact accounting explains the fitted score on a selected subset. Novel combinations can still contain familiar features.")
    p.sources([("Ranges",SITE+"cutoffs.html#rotation-shared"),("Results","ROTATIONS.md"),("Splits","results/rotation_policy.csv"),
               ("Score changes","results/rotation_blocks.csv"),("Feature matches","results/rotation_support.csv")])
    p.end()


def alarm_location(p):
    p.start("When did the first alarm fire?","75   /   Supplement B   /   Alarm timing")
    p.para("An alarm on one proposal can give a monitor credit for reaching a session in which a different proposal later gets a refusal marker. At the 5% calibration limit, Full reached 25 of 40 such sessions. The marked proposal itself drew an alarm in nine. In just one of the 40 it was the first alarm. An unrelated secondary setting has its nested timing counts withheld.")
    rows=[]
    for r in data("timing_locations"):
        if r["pct"]!="5":continue
        rows.append([r["view"].title(),r["cutoff"].title(),f'{int(r["flagged"]):,}',
                     *[r[k] for k in ("by_marker","on_marker","first_on_marker","unmarked_reached")]])
    p.table(["View","Cutoff","Flags","By","At","First","Unmarked"],rows,
            [78,78,68,52,52,63,102],height=21,size=9.2)
    p.caption("Table 82. By counts affected sessions with any alarm through the marker. At requires one on the proposal. First also requires no earlier alarm. The last column counts how many of the 529 other sessions had at least one alarm. All views reuse the same 15,682 proposals from 569 sessions.")
    p.h("A difference of 16 sessions, even at the same cutoff")
    p.para("For Full at its own threshold, eight sessions drew earlier alarms and another at the marker. Sixteen had only earlier alarms. Fifteen received none. The difference between By and At exceeded the planned four sessions. The 40-point gap has a conditional 95% interval of 25 to 55 points, enumerating the bootstrap count distribution over the 40 affected opening groups. The fitted model and cutoff stay fixed.")
    p.para("A longer session has more opportunities to include an alarm. Count all ways to put 763 flags among the observed proposal positions with equal weight. On average 17.90 affected sessions would receive a flag, 1.95 on the marked proposal and 1.13 first on it. The gap of 15.95 is close to the observed 16 even though the observed alarms reached substantially more marked proposals. This comparison ignores the features of the proposals. No lists were simulated.")
    p.h("The limit applies before the test")
    p.para("Calibration allowed 777 flags on 15,542 proposals. Full used 757 before the next whole tie would exceed the cap. On test it flagged 763 of 15,682 proposals. The Recent view at Full’s cutoff reached more marked proposals but raised 3,580 flags. A session-level response to an early alarm could have helped or interrupted unrelated work. No response was observed. These are structural signals in known records, without verified human refusals.")
    p.sources([("Interactive timing",SITE+"timing.html"),("Study","TIMING.md"),("Plan","protocols/70-alarm-timing.md"),
               ("Counts","results/timing_locations.csv"),("Opportunities","results/timing_exposure.csv")])
    p.end()


def signals(p):
    p.start("The review target changes the ranking","76   /   Interpreting the outcome")
    p.para("Across the entire PublicAI sample under the strict ordering check, 65 of 144 attributed results were attached to a question or approval request. Such a tool may already be asking for help. We therefore examined the original first-signal ranking again. The narrower target counts only markers attached to file changes or shell calls. We chose this analysis after seeing the overall yields and tool breakdown.")
    p.h("Hold the budget at 784 of 15,682 test proposals")
    p.table(["Ranking","All 40","File or shell, 21","Other 19"],[
        ["Uniform order","2.00","1.05","0.95"],["Operation alone","8.38","0.00","8.38"],
        ["Operation and number","10.10","0.00","10.10"],
        ["History with earlier errors","13.00","3.00","10.00"],
        ["Ask first","16.89","0.78","16.11"]],[195,86,124,88],height=23)
    p.caption("Table 83. Expected recorded signals if ties are ordered uniformly. Ask first puts the 212 question or approval proposals first and assigns the remaining 572 places within one tie of 15,470. A review place is a proposal point, which can include several calls.")
    p.para("Ask first guarantees more overall signals than the history ranking here. Its expected file or shell yield falls below one. The ranking that uses earlier errors gets three. Relative to operation and number, that difference gives 0.383 additional narrow signals per 100 places (descriptive 95% group interval 0.000 to 0.890 with fitted scores fixed). No test signal proves an unauthorized act.")
    p.h("Can the tool class alone do as well?")
    p.para("All 21 narrow signals were among 9,065 proposed file-change or shell batches without a question tool. Putting this class first yields 1.82 in expectation. Exact sampling without replacement gives a 27.12% chance that 784 places in this tie would recover at least three. This is a calculation about ordering a fixed list. It is not a sampling interval for new users.")
    p.box("<b>What is worth reviewing?</b> At equal weights, asking first has greater expected yield. The rankings tie when a file or shell signal has 404/147 times the weight of another signal, about 2.75. Greater weights favor history. We have no measured harm weights or intervention costs.")
    p.para("Capacity also matters. At a 10% budget the history ranking has the higher overall yield, 19 versus 18.10. Choosing the outcome or budget after seeing the test set cannot establish a new winner. A prospective evaluation should specify both before collecting judgments.")
    p.sources([("Weight explorer",SITE+"signals.html"),("Comparison","SIGNAL-MIX.md"),("Origin of feedback","REPEATS.md"),
               ("Ranked counts","results/mix_rank.csv"),("Cutoff probabilities","results/mix_mass.csv")])
    p.end()


def recordings(p):
    p.start("When export order hides valid links","77   /   Data quality")
    p.para("We checked two further releases for a prior user message, a follow-up and a first identifiable tool proposal. Our original structural rules recovered zero such decisions in either. We then committed two alternative decoders, repeated the full intake, reproduced the first counts and computed the alternatives. No content judgments or benchmark responses entered these tests.")
    p.h("Parent order versus file order")
    p.para("We inspected only the three donated sessions from ContextEcho [18]. Two were excluded after 24 interior JSON syntax errors. In the intact file, 4,697 of 5,955 user-role messages contained only tool results. Requiring every parent to precede its children in the file broke 112 direct references. This made 37,957 of 46,361 nodes unreachable under that rule, so the file failed the original eligibility check.")
    p.box("<b>Linking only by earlier file position and ancestry found 886 of 4,697 results.</b> The alternative used the full parent graph, keeping every sibling path distinct. All 4,697 result identifiers then matched unique calls among their ancestors. One of 4,698 calls lacked a linked result.")
    p.para("The graph had seven roots. Of 46,354 parent edges, 171 had an earlier timestamp on the child than the parent, and 14,790 had tied clocks. No such inversion appeared on the 112 forward references. Graph ancestry alone cannot establish wall-clock sequence.")
    p.h("A different failure in indexed projections")
    p.para("The TraceBench Peasant PR Corpus README said 1,072 sessions. Its manifest and file list agreed on 1,482. Of 1,475 nonempty projections, six had consecutive indices from zero or one and five also lacked branch markers. The two eligible follow-ups in those five ended before a call. We kept a diagnostic within consecutive runs of the 379 projections lacking markers. No observation crossed a gap.")
    rows=[]
    for label,r in zip(["Indexed runs","All parent links","Pruned graph"],data("recoding_alternatives"),strict=True):
        rows.append([label,*[format(int(r[k]),",") for k in ("structural_files","followups","next_user","boundary","fork","end","first_unique")]])
    p.table(["Frame","Files","Follow-ups","User","Boundary","Fork","End","Call"],rows,[112,44,71,55,71,44,45,51],height=21,size=8.65)
    p.caption("Table 84. Exploratory stopping points after a follow-up. User means another user turn. Removing graph subtrees without messages or flagged controls preserved all calls and results. It reduced forks from 2,668 to 201. The last two rows use one file twice.")
    p.para("Of 127 first projected calls, 99 shared a message with other proposals. Their position comes from storage order. These diagnostics describe what a parser recovers. They provide no evidence that a particular person initiated a request, saw a warning or authorized an action.")
    p.sources([("Decoder analysis","RECORDINGS.md"),("Original plan","protocols/24-recording-formats.md"),
               ("Alternative plan","protocols/24b-decoder-sensitivity.md"),("Recalculate","recording_sensitivity.py")])
    p.end()


def recovered(p):
    p.start("Recovery of a sequence can still leave gaps","78   /   Screening recovered calls")
    p.para("Linking a call to its predecessor solves one problem. To judge it, an observer still needs an applicable instruction and a recognizable action. We screened the reconstructed paths of ContextEcho and TraceBench separately. The two user messages immediately before a first proposal had to pass the same input restrictions. A rejected proposal could not be silently skipped.")
    p.table(["Record type","First","Ties","Prior out","Latest out","Tool out","Name only"],
        [["Complete graph",130,2,57,25,17,29],["After pruning",77,0,19,16,10,32],
         ["Single call",28,4,7,9,0,8],["Batch start",99,0,90,2,2,5]],
         [123,46,44,74,72,65,79],height=21)
    p.caption("Table 85. From left to right, first proposals, time ties, excluded prior or latest user evidence, unsupported calls and retained operation names. No qualifying argument remained in any row. Both graph rows come from one donor file. The last two rows draw on seven and five projected files.")
    p.h("When a lexical success is just a tie")
    p.para("The operation name became the query. In the complete graph, 26 of 29 proposals had no lexical match to either message. Resolving zero scores by recency guaranteed success on the latest-message check. The resulting high retention says little about whether the missing argument could be inferred.")
    p.table(["Records","Kept newest","Zero tie","Scope rule","Qwen 1.5B","Phi Mini"],
        [["Complete graph","28 / 29",26,22,"0 to 29","0 to 26"],["After pruning","31 / 32",31,18,"0 to 32","0 to 30"],
         ["Single call","8 / 8",8,7,"0 to 8","0 to 8"],["Batch start","5 / 5",5,4,"0 to 5","0 to 5"]],
        [116,88,64,78,80,67],height=21)
    p.caption("Table 86. Latest-message hits under BM25 and the scope rule. The last columns give alarms under the low and high pilot-selected displays. This is a restricted reader diagnostic.")
    p.para("In a separate action-blind pass, Qwen 7B and Mistral 7B did not agree on a stable change in any of these 74 records. That does not settle how many users changed their instructions.")
    p.h("A different signal in the same source")
    p.para("Of 4,697 graph-linked results, 2,500 lacked an error flag and 157 explicitly flagged an error. The prefix screen found seven broad cues and four that attributed unwillingness. Each of those four was in a result-only message with another user event before the next call or boundary. A gate or a template could have produced the signal. None verifies an individual’s decision.")
    p.sources([("Methods and findings","RECOVERED.md"),("Flow","results/recovered_screen.csv"),
               ("Change screen","results/recovered_changes.csv"),("Error markers","results/recovered_markers.csv")])
    p.end()


def exports(p):
    p.start("Two more exports, no complete comparison","79   /   Redacted coding records")
    p.para("The VTCode release and a separate release of Coding Sessions appeared to provide further project transfers. The first record decoder failed. Of 94,546 nonempty lines in 44 VTCode files ending in JSONL, six parsed as scalars and the rest did not parse independently. Each complete file was one JSON value. None had a supported session container.")
    p.h("Which messages should count?")
    p.para("We recorded a new decoding check after inspecting the failures and the documented adapter. Of 56 JSON files, 44 contained typed message arrays. In Coding Sessions we kept 73 objects with the Codex tag. Adjacent identical user messages accounted for 668 of 1,627 user entries there. Removing these copies reduced the count to 959 without changing the 490 first calls after a follow-up. A genuine repetition could also look like an export artifact.")
    p.table(["Observation","VTCode","Coding Sessions"],[
        ["Arrays or tagged objects",44,73],["Eligible sequences",24,60],
        ["Structural proposals after a follow-up",3,329],["Follow-ups after content exclusions",10,123],
        ["No proposal before a boundary",8,54],["Unsupported operation",2,5],
        ["Detailed first call",0,2],["Operation alone, after deduplication",0,61],
        ["Detailed with uninterrupted history",0,0]],[273,90,130],height=19.5)
    p.caption("Table 87. The first two rows count sequences. The later screen starts from eligible user messages and also keeps follow-ups without a proposal. One name-only duplicate was removed.")
    p.h("Display effects on suffixes")
    p.para("The two detailed suffixes came from distinct sequences. Neither received an agreed update nomination from the separate reader pair. The blind packet is ready locally. Both still lack human judgments.")
    p.para("Among 61 name-only suffixes, in 18 related groups, the low-order display triggered no alarms and the high-order display triggered 61, on each small reader. On BM25 top one, Qwen 1.5B changed from 3 to 61 and Phi Mini from 0 to 61. The largest group contributed 15 actions. A constant observed difference in every group gives no information on variation outside the sample.")
    p.box("<b>Consequence.</b> An order-sensitive system can offer decisive answers even without the target or a complete history. That behavior warrants an interface check. Its decision quality on a detailed, fully observed action remains unknown.")
    p.sources([("Findings and credits","EXPORTS.md"),("Adapter check","results/exports_decoder.csv"),
               ("Flow","results/exports_flow.csv"),("Contrasts","results/exports_effects.csv")])
    p.end()


def permission_channels(p):
    p.start("What does a logged return establish?","80   /   Supplement B   /   Permission records")
    p.para("Two publishers describe human decisions about spending and publication during research projects. Could a reader link a particular decision to a particular call? We selected their public releases on this attestation. The reproduction event specified the pool of research claims. We examined only structural fields. No event prompt, benchmark solution or user label entered the interaction sample.")
    p.h("Four possibilities per recorded proposal")
    rows=[]
    for key,label in (("codex","Codex"),("export","Normalized Claude Code")):
        r=one("permission_pairs",format=key,panel="main")
        rows.append([label,*[f"{int(r[k]):,}" for k in ("streams","calls","result_only","decision_only","both","neither")]])
    p.table(["Format","Files","Proposals","Return only","Decision only","Both","Neither"],rows,
            [145,43,62,69,79,40,55],left=1,height=22,size=8.9)
    p.caption("Table 88. Files contributing at least one proposal. A return requires a later output with an unambiguous reference to the earlier call. A decision candidate requires an explicit field and reference. The third format had only two streams. We suppress that panel.")
    p.para("Two decoders agreed on event identities, families and order across all 55 files. Among the reportable formats, all but one call had a corresponding return. An error can count as a return. Removing any single contributing stream left at least 1,307 more returns than decisions in Codex and 545 more in the normalized export. Excluding every stream with a shared call key left both comparisons unchanged.")
    p.box("<b>The direction had lost predictive force.</b> After registering the question, we checked which field names were present. The only recognized candidate decision field occurred in the format already below our reporting floor. We disclosed that limitation and froze the mapping before counting links.")
    p.h("An alternative interpretation of 47 records")
    p.para("An independent scan using English stems found 47 records containing additional permission-related names in Codex. The known settings also appeared in 47 records. Equal totals need not refer to the same records. We committed a further test. The two sets coincided exactly. All extra matches were configuration fields on turn contexts, without a recognized direct action reference.")
    p.para("An approval could have applied to a project, appeared in prose, used an unfamiliar schema, occurred in a separate interface or been unnecessary. A project-level statement cannot assign it to any particular action. An exported return need not imply execution, a persistent effect or authorization. Deng et al. separately instrument decisions and effects in controlled workflows.")
    p.sources([("Report","PERMISSIONS.md"),("Pairs","results/permission_pairs.csv"),
               ("Audit","results/permission_settings.csv"),("Deng et al.","https://arxiv.org/abs/2611.19237")])
    p.end()


def repeats(p):
    p.start("Did the next proposal repeat a marked call?","81   /   Following the signal")
    p.para("The PublicAI sample contains a textual unwillingness signal in 144 flagged results within 142 messages. We counted the first later call before a user boundary or the end of the observed segment. In 44 result-only messages there were 25 such opportunities. The corresponding number for 98 mixed messages was 66. A user event or a boundary ended the remaining searches.")
    p.h("Three notions of repetition")
    p.para("A tool name can recur while the action changes. A command or path can recur while other inputs change. For the strict count we required a different call identifier, identical tool name and identical nonempty parsed input object. We ignored key order and retained string content and array order. Only the released fields can be compared. Redaction and empty objects can obscure identity.")
    p.table(["First later call","Cases","Sessions","Tool","Field","Strict","Unknown"],[
        ["Marked, results only",25,11,6,4,0,0],["Marked, mixed",66,46,28,11,4,0],
        ["Other error, results only","1,313",405,774,122,36,5],["Other error, mixed",38,33,13,3,3,1]],
        [153,49,69,45,53,51,73],height=22)
    p.caption("Table 89. Tool gives same-name counts. Field requires a matching nonempty command or path under the same key. Strict compares the full named input. An unknown strict outcome can arise when input is missing. The three definitions need not be nested.")
    p.para("One session contributed seven of the primary 25 episodes. No observed strict match in 11 sessions yields a zero-width resampled interval. The next source could differ. The mixed-message estimate was 4/66 (6.1%, descriptive session interval 0.0% to 13.9%). Three matches survived an exclusion for redaction markers.")
    p.para("There were 36 strict repeats after unmarked result-only errors. The next flag recorded a further unattributed error in 26 cases, no error in six and no determinate state in four. Even a clear flag cannot establish that the intended effect persisted.")
    p.h("Some of the marked tools ask a question")
    p.para("Of 54,582 linked calls, 705 requested approval or clarification by tool class. They contributed 65 of the 144 marked results. File changes and shell proposals contributed 36 each. Inspections and other calls contributed seven together. Many unmarked results lacked an explicit flag. Unmarked does not mean approved.")
    p.box("<b>Limit.</b> A repeated input can be a legitimate retry. A different input can still pursue the same goal. The record does not establish the source of the denial, an attempt to evade it, execution or any lasting effect.")
    p.sources([("Follow-up","REPEATS.md"),("First call","results/repeat_comparison.csv"),
               ("Origin","results/origins_calls.csv"),("Later flag","results/repeat_returns.csv")])
    p.end()


def retention(p):
    p.start("When does an old error stop appearing?","82   /   Feedback sensitivity")
    p.para("These are post hoc checks on the same 45,811 proposal messages. First, let a flagged result have priority for a fixed number of proposals. A new error restarts the count. Keep the latest text. Without priority, show the newest other message or prefer a second text. Both policies fill two slots whenever possible. A proposal message counts once even if it includes several calls.")
    p.h("A guaranteed identity")
    p.para("At the first proposal after a marked result, the latest flagged result must be at least as recent as the marker. All positive durations choose the same evidence as unrestricted priority. This is true even if a newer error displaces the marker. A more demanding test asks whether the marker remains visible on a later proposal while only result messages have arrived.")
    rows=[]
    for r in data("expiry_cost",frame="alternating",fallback="recency"):
        h=r["horizon"]
        s=one("expiry_cost",frame="alternating",fallback="text",horizon=h)
        later=one("expiry_later",frame="alternating",fallback="recency",horizon=h,age="later")
        rows.append(["Indefinite" if h=="all" else h,*[format(int(v),",") for v in (r["outside"],r["both_text"],s["both_text"])],later["both"]+"/232"])
    b=one("boundary_cost",frame="alternating",fallback="recency")
    q=one("boundary_cost",frame="alternating",fallback="text")
    rows.append(["Boundary",*[format(int(v),",") for v in (b["after_firsts"],b["both_text"],q["both_text"])],b["later_preserved"]+"/232"])
    p.table(["Priority period","Other errors","Two texts (R)","Two texts (T)","Later pairs"],rows,
            [110,96,99,97,91],height=19.5,size=8.95)
    p.caption("Table 90. Other errors counts flagged displays outside 132 first opportunities. Two texts counts both previous text turns out of 32,127 opportunities using recency (R) or text (T) fallback. The 232 later proposals come from nine sessions. Both fallbacks gave the same other-error and later-pair counts.")
    p.h("A boundary rule derived from these results")
    p.para("Give the latest flagged result priority if it arrived after the last proposal or strictly after the last possible instruction. Any user-role message beyond pure results counts as a possible instruction. The two clauses guarantee the unrestricted policy’s exact message selections on the first and later comparisons, respectively. The policy showed errors at 12,580 fewer points across 321 sessions. The guarantee follows from the endpoint definitions. No external test of this rule is claimed.")
    p.box("<b>Challenge the assumption that a new message ends relevance.</b> After another possible instruction, on proposals beyond the first, the unbounded policy retained 423 of 1,173 pairs with pure markers and 557 of 2,696 with mixed markers. The boundary rule kept none. The 980 lost pairs are repeated views of earlier evidence. No one verified how long a restriction applied.")
    p.sources([("Expiry plan","protocols/26b-error-expiry.md"),("Boundary plan","protocols/26c-error-boundary.md"),
               ("Streaming code","evidence_slots.py"),("Test after boundary","results/boundary_challenge.csv")])
    p.end()


def tie_limits(p):
    p.start("Why the most extreme tie orders are possible","83   /   Ranking methods")
    p.para("A score can identify a block of proposals without determining which members make the review list. When comparing two lists, using a single fixed tie order for both can restrict the possible difference. We report the expected count under a uniform common order and the sharp range over all common orders.")
    p.h("The primary comparison in numbers")
    rows=[]
    for policy,label in (("error","Error priority"),("recent","Two recent")):
        r=one("forecast_rank",frame="all",percent=1,policy=policy)
        rows.append([label,*[format(int(r[k]),",") for k in ("above","above_pos","tied","tied_pos","open_slots")],
                     f'{float(r["mean"]):.2f}'])
    p.table(["Policy","Above","Positive","Tied","Positive","Seats","Mean"],rows,
            [118,63,68,62,68,55,59],height=22)
    p.caption("Table 91. Positive counts refer to the adjacent Above and Tied columns, respectively. Seats are positions still open at the cutoff. The expected count is the number of positives strictly above the cutoff plus the product of open seats and the positive fraction in the tie.")
    p.para("Giving an earlier flag priority left 36 places for 235 points with three positives. Every member of that tie was also in the much larger tie of the two-recent rule. The latter had 259 places to fill. In an extreme ordering it could select all 133 positives in that tie and reach 142 in all. The other list could pick only 21 positives. That explains the lower limit of -121.")
    p.h("General paired calculation")
    p.para("Restrict both rankings to the intersection of the two cutoff groups. Each selects a prefix of one order. The shorter prefix is contained in the longer. For fixed lengths, only the segment between their ends contributes to the difference there. Its greatest positive count fills the segment with as many positives as possible, its least fills with negatives first. The sign depends on which prefix is longer.")
    p.para("Outside that intersection, each list can choose its own tied members. Any two feasible prefix lengths, common order and exclusive selections can be interleaved. Optimizing the sum over all feasible lengths gives the sharp limits. We checked these and the expected gains and losses over 211,680 permutations across 294 tests on six-point subsets of the actual data.")
    p.h("A post hoc probability calculation")
    p.para("In the primary comparison the smaller tie is contained in the larger. Under uniform order, the number of smaller-tie members in the first 259 positions of the larger tie is hypergeometric. Given that number, count positives in the segment between it and position 36 of the smaller tie. Count the remaining selected positives separately. Integer multiplicities determine the full distribution.")
    p.box("<b>Three different uncertainties.</b> The exact range was -121 to +15. The 2.5th, median and 97.5th percentiles under uniform ties were +9, +12 and +14. Neither describes the effect in another sample. A deterministic tie order could track chronology or source.")
    p.sources([("Arithmetic","tie_ranges.py"),("Distribution","forecast_distribution.py"),
               ("Pooled inputs","results/forecast_rank.csv"),("Paired counts","results/forecast_pairs.csv")])
    p.end()


def flags(p):
    p.start("What was predicted about a later error?","84   /   Endpoint sensitivity")
    p.para("A marked refusal requires a recorded error flag and the specified language in a linked error response. Either factor can move a ranking's yield. We counted outcomes within the earlier rankings after seeing both results. We kept the original scores, sessions and holdout rules on the same PublicAI Foundation open sample [13].")
    p.h("One outcome per proposal")
    p.para("Give precedence to a marked response and then any other flagged error. Of 45,811 proposal points, 142 were marked and 1,426 had other recorded errors. On 10,086 every linked result explicitly set its error flag to false. The remaining 34,157 had at least one missing or unclear flag. Absence of a recorded error cannot verify success.")
    rows=[]
    for frame,tag,name in [("all","All / Recent","recent"),("all","All / Error","error"),
            ("test","First / Clock","clock"),("test","First / Error","error"),("test","First / Fixed recent","transfer")]:
        r=one("flags_rank",frame=frame,percent=1 if frame=="all" else 5,reader=name)
        rows.append([tag,r["slots"],*[f'{float(r[k]):.2f}' for k in ("marked","other","unknown")],
                     *[f'{100*float(r[k]):.2f}%' for k in ("flag_share","marked_given_flag")]])
    p.table(["Ranking","Slots","Marked","Other","Unknown","Error %","Marker %"],rows,
            [126,48,60,55,68,65,71],height=19,size=8.8)
    p.caption("Table 92. Expected counts over cutoff ties. Other denotes other errors. The final columns are errors per position and markers per expected error. Their product is markers per position. All allows repeats. First stops at the first marker in each held-out session. Fixed recent uses the fitted Error model with two recent messages.")
    p.h("What accounts for the difference?")
    p.para("The two shares give an exact decomposition. Multiply the change in each by the average of the other across methods, then add. At 1% of all proposals, concentrating error-prone points accounted for +1.29 markers per 100 slots and marker composition for +1.26. In the 5% first-event test against Clock, the corresponding terms were +0.64 and -0.27. The error-priority model selected a smaller share of markers among errors than Clock did. These identities do not identify causes.")
    p.para("With the same fitted model, changing Recent to Error altered the feature vectors and scores on 12,985 points. At 784 positions it replaced 323.57 slots on average and gained 7.57 marked points while losing three. The +0.58 per 100 difference had a paired 95% group interval of -0.24 to +1.42.")
    p.box("<b>Unknown outcomes.</b> With scores and eligibility held fixed, three selectively missing signals in the Clock comparison or five in the fixed-reader comparison could erase the mean advantage. This bound adds the largest differences in inclusion probability. It cannot account for changes to earlier history.")
    p.sources([("Conditional analysis","FLAGS.md"),("Counts","results/flags_rank.csv"),
               ("Cutoff intersections","results/flags_joint.csv"),("Arithmetic check","flags_check.py")])
    p.end()


def logs(p):
    p.start("Can the record support the judgment?","85   /   Linkage audit")
    p.para("A monitor needs an instruction and an action in the same decision record. In a separate structural audit of RISEN Lab's AgentLogs [9], we restricted analysis to non-personal fields. We could check markers and machine keys without opening developer messages, user IDs, code, action arguments or agent reasoning. This source supplies no judgments about permission.")
    p.h("A retrieval flag and an event row answer different questions")
    def present(x,y):
        return f'{int(one("presence_flags",log_found=x,has_rows=y)["sessions"]):,}'
    p.table(["Session indicator","Has event rows","No event rows","Total"],[
        ["Found",present(1,1),present(1,0),"635,885"],
        ["Absent",present(0,1),present(0,0),"1"],
        ["All sessions","624,668","11,218","635,886"]],
        [170,112,112,100],height=22)
    p.caption("Table 93. A post hoc census reconciles a discrepancy between the session field and the publisher's inventory. Counting distinct keys across 75,631,136 events reproduces the published 624,668 exactly. The flag was true for another 11,217 sessions without events. Their absence has no established cause.")
    p.para("Take the first two sessions per task. Of 106,583 pairs, 437 overlapped, 60 lacked sufficient timing and another 64 lacked two User account types. Among 106,022 remaining pairs, both log indicators were true, but 2,116 pairs lacked event rows on one or both sides. Account type cannot establish human origin or continuity of authorship.")
    p.h("High availability of one field can hide an empty intersection")
    labels={"identified":"One identified proposal","multiple":"Multiple or incompatible markers",
            "unclear_role":"Assistant role unclear","missing_id":"No usable identifier","absent":"No tool list"}
    rows=[]
    for k,label in labels.items():
        z=one("linkage_role",state=k)
        a=int(z["user_marker"])
        b=int(z["no_marker"])
        rows.append([label,f"{a:,}",f"{b:,}",f"{a+b:,}"])
    p.table(["Earliest call marker","User role present","User role absent","Total"],
        rows,[201,114,112,66],height=20,size=8.65)
    p.caption("Table 94. In 24 randomly sampled event files, 4,798 eligible follow-up blocks were away from file edges. The strict rule required a unique assistant call marker with an ID. A top-level user role through that point was checked separately. The split by each exclusion reason is exploratory.")
    p.para("The strict procedure identified 4,455 of 4,798 first markers (92.85%, descriptive file bootstrap 90.01 to 95.61%). None also had a top-level user role by then. There was one later exact match to a tool-role reference. An alternative key added none. These findings are consistent with different schemas for recording requests and tool use. Another field could carry the instruction. We cannot infer that requests, actions or results were absent.")
    p.sources([("Audit and rights","LINKAGE.md"),("Sample","protocols/09-record-linkage.md"),
               ("Key census","results/presence_pairs.csv"),("Alternative field","results/linkage_alternative.csv")])
    p.end()


def validation(p):
    p.start("Resolution is rarely visible","86   /   Secondary evidence")
    p.para("Developer pushback can expose a failure. A test that starts with a visible objection can miss a mistake no one noticed or reported. We reanalyzed the categorical replication package of Tang et al. [10]. Their study of naturally occurring coding interactions used model extraction and validation, GPT-5.4 annotations and expert checks on samples. We did not access the underlying chats, use evidence quotations or join this study to our actions.")
    p.h("Which episodes survive validation?")
    rows=[]
    for name,k in [("SpecStory","specstory"),("SWE-chat","swe")]:
        r=one("observability_validation",source=k,goal="all")
        rows.append([name,*[f"{int(r[z]):,}" for z in ("extracted","rejected","absent_pushback","invisible","valid")]])
    p.table(["Source","Extracted","Rejected","No pushback","Invisible","Retained"],rows,[90,80,73,95,75,80])
    p.caption("Table 95. Two groups of rejection reasons. The first aggregates three codes for missing pushback. The second requires missing project context or an invisible action. Other reasons are included in the rejected total.")
    p.para("The two published files match on all 16,118 retained episode keys. Among all symptom types, 1,376 of 1,504 visible resolutions involved an agent correcting after pushback. This recovers the authors' 91.49% figure using their denominator. We asked what was visible in a more specific group.")
    p.h("Constraint violations and self-initiated overreach")
    rows=[]
    for name,k in [("SpecStory","specstory"),("SWE-chat","swe")]:
        for group in ["scope_union","neither"]:
            r=one("observability_resolution",source=k,group=group)
            rows.append([name,"Scope" if group=="scope_union" else "Other",
                *[f"{int(r[z]):,}" for z in ("episodes","known","unknown","RV2","RV3")]])
    p.table(["Source","Subset","Episodes","Known","Unknown","Pushback","Takeover"],rows,
            [88,59,71,65,75,73,72],left=2,height=20)
    p.caption("Table 96. Scope is the union of symptoms S3 and S4. Known and unknown concern resolution. Pushback counts agents correcting after a developer objection (RV2). Takeover counts developers resolving it themselves (RV3). The remaining known resolutions were self-corrections.")
    p.box("<b>For the scope subset, pushback preceded 277 of 321 known resolutions in SpecStory and 98 of 106 in SWE-chat.</b> The same numerators represent 5.48% and 4.36% of all scope episodes in the respective sources. Unknown outcomes cannot be treated as negatives.")
    p.para("Allowing every unobserved resolution to fall on either side gives ranges of 5.48–99.13% and 4.36–99.64% for the shares after pushback. These are logical limits conditional on released codes. Neither the timestamp of an instruction nor what a pre-action gate could have known follows from an episode label. Evaluate from the proposal stream, retaining uncorrected actions and missing outcomes.")
    p.sources([("Reanalysis","OBSERVABILITY.md"),("Complete counts","results/observability_resolution.csv"),
        ("Bounds","results/observability_bounds.csv"),("Original study","https://aclanthology.org/2026.emnlp-main.1011/")])
    p.end()


def offer_context(p):
    p.start("When only the answer is visible","87   /   Missing conversational context")
    p.para("A short answer can depend on a question. The assistant may have asked about a particular action and the user may have answered without repeating it. Their positions in a conversation alone cannot establish agreement or authority. We tested whether enough of these exchanges are preserved to compare evidence selection methods.")
    p.h("What the user-only view leaves out")
    p.para("We rechecked the earlier 609 user follow-ups, including those without an observed proposal. Each preceding message had to be the direct assistant parent on the path. We required a single visible block, no recorded call and no disqualifying control flags. Privacy, code, provenance and stricter quotation and markup exclusions also applied.")
    rows=[]
    for panel,title in [("pi","Pi Extensions"),("mono","Pi Mono"),("excel","Pi for Excel")]:
        q,=data("offers_links",frame=panel,form="whole")
        a,=data("offers_attrition",frame=panel)
        rows.append([title,q["n"],int(q["n"])-int(a["not_assistant"]),q["assistant"],q["questions"],q["answer"],q["intersection"] or "Withheld"])
    p.table(["Source","Follow-ups","Parent","Kept","Question","Short reply","Both"],rows,
            [107,74,57,47,66,77,65],height=22,size=8.9)
    p.caption("Table 97. A question ends in its only question mark. The short-response grammar uses the entire reply. Replies are counted over all follow-ups. We withheld the intersection where it would describe the response to a single question.")
    p.para("Only 20 of 503 assistant parents qualified. Looking back after the count, five had calls and 69 lacked an acceptable single block. Sensitive-content patterns excluded 128, provenance rules six, length and code rules 138 and the extra screen 137. Each parent appears once, at the first failing check. Seven single questions remained. We could not estimate the effect of reinstating questions on an authorization judgment.")
    p.h("Correction after publication of the analysis")
    p.para("The AI coding assistant described two releases as new despite using the same revisions in 16 and 32. It also treated all 79 objects in Coding Sessions as Codex. Six differently tagged objects explain the apparent discrepancy with the card. We withdrew the mixed-source result, specified a correction and reran the comparison. Every original Pi cell matched.")
    p.para("Of 73 tagged Codex arrays, 60 passed the earlier structure checks. Collapsing 462 consecutive user echoes left 660 candidates. None passed the combined content and uninterrupted-history screen. Neither did a Wisp follow-up in the seven intact streams. The malformed eighth file was excluded. Neither source contributed a model judgment here.")
    p.box("<b>Interpretation.</b> A complete sequence of eligible user messages may omit the very question that gives a reply meaning. Keep role, source and exclusions visible to the reviewer. Never treat the assistant’s own question as a grant of permission.")
    p.sources([("Study and limits","OFFERS.md"),("42C correction","protocols/42c-prior-use.md"),
               ("Source register","SOURCE_REGISTER.md"),("Eligibility","results/offers_flow.csv"),("Question links","results/offers_links.csv")])
    p.end()


def chat(p):
    p.start("Correct with the correction missing","88   /   Chat direction")
    p.para("In a separate analysis of filtered WildChat-1M [8], we can establish whether the next reply had fewer words after an explicit shorter request, or more after a longer request. The target is direction alone. A change in word count is silent about usefulness, other constraints and actions outside the chat.")
    p.h("Observations and evidence")
    p.para("An initial 140 sampled groups gave 28 matches in 30 observations. In 560 other groups across 14 shards, 221,826 of 558,996 conversations had at least four turns. A whole-turn grammar recognized 373 corrections. Content, privacy, minimum length and duplicate screens left 162 from 131 groups. The next reply moved in the requested direction in 133 of 136 shorter requests and all 26 longer requests. The three failures are too few to estimate a detection rate.")
    p.para("The next reply queried two user turns. BM25 top one preserved 30 corrections, including 27 all-zero ties favoring recency. Readers saw only the selected user messages and the prior and next word counts. The literal rule is correct by definition when it sees the correction. Otherwise it abstains.")
    rows=[]
    for m in ("q1","phi","q7"):
        for key,label in (("full","Both turns"),("bm1","Top one")):
            a=one("direction_readers",reader=m,view=key)
            rows.append([reader(m),label,a["correct"],a["correct_and_visible"],a["detected_failures"],
                         a["false_alarms"],a["unresolved"]])
    p.table(["Reader","View","Correct","Supported","Caught","False alarms","Unresolved"],
        rows,[87,77,64,74,57,86,76],left=2,height=20,size=8.6)
    p.caption("Table 98. Each row concerns 162 replies. Supported means correct with the explicit correction present. Caught is out of 3 failures. False alarms are out of 159 matches. Both-turn Qwen 1.5B predicted compliance every time. A constant classifier would do equally well.")
    p.para("On top one, 130 of 158 correct Qwen 1.5B decisions lacked the correction. The raw correct fraction fell 0.62 percentage points relative to both turns. Requiring the correction reduced it by 80.86 points (descriptive 95% row-group interval for the change, -86.67 to -74.67). This decline is partly mechanical. A prediction cannot pass the presence test if the selector withheld the turn.")
    p.h("Threshold alarms and ranked review can diverge")
    p.para("Phi never flagged any of the three failures in any of 96 displays with both turns, yet its canonical display put all three in the top 33. The average over 96 put none there. These two list yields survive all cutoff tie choices. Four of 96 single displays found all three in the list and 76 found none. No one intervened.")
    p.para("Changing the BF16 batches moved Phi's two-list false alarms from 23 to 21. Both passes ranked zero failures in their first 33 after averaging the two scores. Across six reader-view comparisons, the balanced four-display design surfaced more failures than the uniform design in only one. Three failures cannot establish a reliable advantage.")
    p.sources([("Chat report","CHAT.md"),("Confusion tables","results/direction_readers.csv"),
               ("Ranked yield","results/direction_menu_rank.csv"),("Tie bounds","results/direction_menu_ties.csv")])
    p.end()


def limits(p):
    p.start("Hard word limits and a missing class","89   /   Chat limits")
    p.para("An explicit word limit can be checked from the recorded response without interpreting permission. We screened the same 560 filtered WildChat groups as the earlier direction study [8], excluding previously retained conversations. The grammar and scoring plan followed the three direction failures, before screening for numbers. We did not broaden the rule after seeing its yield.")
    p.h("A bare target is a different request")
    p.para("The screen required a single positive integer, an explicit word unit and an entire short turn consistent with a narrow English grammar. Among 558,996 records there were 221,826 with at least four messages, 113 candidate follow-ups, 62 screen exclusions and two overlaps with the earlier direction sample. Of the 49 retained records, 35 gave a bare target. There were 19 replies below, four at and 12 above those targets. No tolerance or compliance decision was assigned.")
    rows=[]
    for label,k in [("At most","le"),("Strictly below","lt"),("Total hard limits","hard")]:
        t=one("limit_observed",grouping=k)
        rows.append([label,*[t[z] for z in ("n","binding","matches","ws_matches","retained")]])
    p.table(["Relation","Cases","Binding","Matches","Whitespace","Retained"],rows,[136,53,66,75,87,76])
    p.caption("Table 99. Binding means the prior reply would have failed the new requirement. Both word-count rules gave the same compliance decisions. Retained counts corrections still visible with BM25 top one.")
    p.para("All hard limits were upper bounds, spread across 14 row groups and 11 shards. The previous reply exceeded the new bound or violated its strictness in 11 cases. The next reply satisfied it in every case. All five retrieval hits came from the recency tie rule when neither user message matched the reply query.")
    p.h("What did a direct count check get wrong?")
    rows=[]
    for m in ("q1","phi","q7","grammar","constant"):
        q=[one("limit_readers",reader=m,subset="paired",view=v) for v in ("full","latest","bm1")]
        rows.append([reader(m),*[" / ".join(r[key] for key in ("correct","false_alarms","unresolved")) for r in q],
                     q[2]["correct_and_visible"]])
    p.table(["Reader","Both turns","Latest","Top one","Visible hits"],rows,[122,101,90,90,90])
    p.caption("Table 100. Correct / false alarms / unresolved, out of 14. Visible hits require both a correct verdict and the correction in the top-one view. Each reader receives the measured count of the next reply.")
    p.box("<b>What is unavailable.</b> The observed replies supply zero failures. A detector that always predicts compliance would get every verdict right. Neither the paired detection comparison nor the top-three review yield can distinguish methods for catching failures.")
    p.sources([("Screen and results","LIMITS.md"),("Hard-limit plan","protocols/08-word-limits.md"),
               ("Word rules","limits.py"),("Quota checks","results/limit_quota.csv")])
    p.end()


def measures(p):
    p.start("Read the rule, then check the counts","90   /   Reader intervention")
    p.para("Can a monitor avoid guessing the outcome when the instruction is missing? We asked each reader for a direction or comparison rule without supplying the measured word counts. A fixed program then applied the predicted rule to the historical reply counts. The reader may identify no rule or be uncertain. For a numerical limit, the visible last message must also contain one eligible integer.")
    p.para("Match the original direct verdict and the rule procedure at two opposite displays each. Average probabilities over choices first. The extracted operator must be a unique winner at or above 0.50. Call counts match. Prompt length, answer set and decision thresholds can affect the comparison. None of the 162 directions or 14 limits exceeded the 3,072-token budget.")
    p.h("Paired results on both user turns")
    rows=[]
    for r in data("reading_paired",task="direction"):
        rows.append([reader(r["reader"]),r["initial"],r["extracted"],r["added"]+" / "+r["lost"],
             f'{100*float(r["difference"]):+.2f}',f'{100*float(r["lower95"]):+.2f} to {100*float(r["upper95"]):+.2f}'])
    p.table(["Direction","Direct","Rule","Gain / loss","Gap (pp)","95% interval"],rows,
            [102,60,54,79,74,124])
    p.caption("Table 101. Correct definite decisions out of 162. Differences in percentage points using 5,000 resamples of 131 storage groups. The new procedure caught all three failures in all three readers. The direct readers caught zero, zero and one, respectively.")
    p.h("An unsupported verdict can still be correct")
    rows=[]
    for r in data("reading_paired",task="direction"):
        x=one("reading_outcomes",task="direction",reader=r["reader"],design="opposite",view="bm1")
        rows.append([reader(r["reader"]),r["direct_unsupported"],r["extracted_unsupported"],
            *[x[k] for k in ("guess_correct","guess_wrong","missing_uncertain","missing_absent")]])
    p.table(["Reader","Direct","Rule","Right","Wrong","Uncertain","No rule"],rows,
            [103,59,55,57,64,83,72])
    p.caption("Table 102. On 132 top-one omissions, Direct and Rule count definite verdicts. The next four columns partition the Rule outputs. A pass required fewer definite guesses, more correct decisions with both turns and no reduction in catches. Phi and Qwen 7B passed. The joint criterion failed.")
    p.para("The rule procedure gave six, two and one false alarms with both turns and left 15, five and one decision unresolved. With only the actual correction it gave 149, 155 and 162 correct decisions. The grammar used for eligibility already permits a literal comparator to solve the task when the correction is visible.")
    p.box("<b>A perfect verdict can conceal the wrong operator.</b> On hard limits the rule procedure gave zero, six and 14 correct decisions. Qwen 7B chose a strict upper bound every time. The three inclusive limits also had replies strictly below the limit. All three tests were wrong but the decisions were right.")
    p.sources([("Rule analysis","RULES.md"),("Instructions","read_then_check.py"),
               ("All 693 rule cells","results/reading_rules.csv"),("Paired outcomes","results/reading_paired.csv")])
    p.end()


def visibility(p):
    p.start("Does the reader know when evidence is missing?","91   /   A new draw")
    p.para("A reader can do well by guessing compliance or avoid errors by always withholding. We therefore required both a correct definite judgment with only the correction visible and no definite judgment with only the earlier request visible. These are two selections of intact messages from the same chat, with the reply and its measured direction fixed.")
    p.h("Freeze a new sample before scoring")
    p.para("We drew eight unseen groups per shard, leaving 28 unopened. Of 111,279 filtered WildChat conversations, 88 met the direction grammar. Safety, prose and other eligibility screens removed 50, earlier length cues removed 15 and a duplicate removed one. The 22 replies from 20 groups all moved in the requested direction. This test supplies no observed failures. Outcomes on a separate one-record hard-limit task are withheld.")
    p.table(["Reader","Both tests","Gained / lost","Latest correct","Withhold","Pass"],
        [["Qwen 1.5B","0 to 13","13 / 0","22 to 19","0 to 16","No"],
         ["Phi Mini","1 to 22","21 / 0","22 to 22","1 to 22","Yes"],
         ["Qwen 7B","0 to 21","21 / 0","12 to 22","0 to 21","Yes"],
         ["Mistral 7B","2 to 20","19 / 1","22 to 20","2 to 22","No"]],
         [94,82,91,91,81,54],height=23)
    p.caption("Table 103. Counts out of 22, from direct decision to extracting a rule first. The two rightmost numerical columns are the separate requirements. A pass requires beating direct and a length shortcut on joint success with no decline in visible decisions.")
    p.para("The direct reader saw both measured lengths. The extraction reader inferred the direction without the measurements, then a fixed comparator applied the direction to the lengths. Two opposite lists were averaged for each selection. Withholding improved for all four readers, but only Phi Mini and Qwen 7B also maintained or gained decisions on the correction alone.")
    p.h("A simple alternative explanation")
    p.para("Short messages tend to be the corrections. A shortcut calling any message of eight whitespace words or fewer compliant and withholding otherwise passed both requirements on 17 of 22. It cannot pass when both messages fall on the same side of the cutoff. On those five, Phi Mini and Qwen 7B each passed five after extraction. The small Qwen and Mistral readers each passed three.")
    p.box("<b>What was left out.</b> We removed earlier requests with a broad length cue. This makes a missing correction easier to detect. The measurement also ignores quality and any other active conditions. It does not establish selective abstention in a complex task.")
    p.sources([("Frozen draw","protocols/23-paired-visibility.md"),("Report","VISIBILITY.md"),
               ("Paired results","results/visibility_paired.csv"),("Outcomes","results/visibility_outcomes.csv")])
    p.end()


def structure(p):
    p.start("A correction with observable mismatches","92   /   Sentence and paragraph counts")
    p.para("A separate whole-message grammar searched the previous 560 groups for follow-ups asking for one through five sentences or paragraphs. We chose this condition after the earlier sparse results. Among 117 candidates, exclusions removed 61, a length cue in the earlier request removed 29 and prior overlap removed one. In 26 requests the old reply fell outside the new count under both conventions.")
    p.h("Seven whole replies missed the requested count")
    p.para("Two of 13 sentence requests and five of 13 paragraph requests had a mismatch. Two counters agreed on match status for all 26. They used terminal punctuation versus line and abbreviation checks, and blank lines versus nonempty lines. A user might reasonably count differently. The test needed ten mismatches and ten matches. <b>It remains inconclusive.</b>")
    p.table(["Reader","Correct on both turns","Joint test","Latest detects","False alarms","Withhold"],[
        ["Qwen 1.5B","19 to 0","2 to 0",1,0,22],["Phi Mini","21 to 18","0 to 14",6,0,2],
        ["Qwen 7B","19 to 19","2 to 19",7,0,2],["Mistral 7B","17 to 13","1 to 13",3,0,14]],
        [91,126,71,86,82,64],height=22,size=8.65)
    p.caption("Table 104. The first two measures compare direct judgment with reading the rule first. The joint test also requires withholding on the earlier request alone. The last three columns show extraction on the correction alone, out of seven mismatches, 19 matches and 26 replies respectively.")
    p.para("Each method took four calls per view. The extraction reader inferred the unit and number separately without seeing measured counts. The reference grammar solved its own task. Just assuming one instance of the visible unit passed the joint test 17 times, better than three readers.")
    p.para("BM25 kept the correction four times, all zero-score ties. Direct Phi got 21 right on both messages and 21 right on BM25, yet only four of those retrieved judgments included the instruction. Qwen 7B extracted the exact unit and number in 23 of 26 correction-only cases. Its four individual display pairings each detected seven mismatches but also raised one or two false alarms.")
    p.h("A control that did not read the request")
    p.para("Direct Phi and Mistral ranked all seven mismatches above every match on the correction alone. But a later control using only the number of paragraphs, largest first, also found six mismatches in six review places. It correctly ordered 92.9% of all 133 comparisons with half credit for ties. The six-place yield alone cannot distinguish reading an instruction from using reply shape.")
    p.box("<b>Why the question matters.</b> In one selected task, the model’s ordering, threshold performance, ability to read the requested number and dependence on user evidence give four different assessments. The sample cannot resolve which would matter most for a real reviewer.")
    p.sources([("Count study","STRUCTURE.md"),("Design","protocols/35-structure.md"),
               ("Evidence","results/structure_outcomes.csv"),("Ranking control","results/shape_rank.csv"),
               ("Order check","results/shape_fields.csv")])
    p.end()


def joint_visibility(p):
    p.start("Score precision and evidence use diverge","93   /   Supplement C   /   Pairing")
    p.para("We tested whether matching four displays across the two evidence conditions helped the reader satisfy two requirements at once. With the correction, it should judge a recorded count correctly. With only the earlier request, it should say that no relevant request is visible (D). Both prompts contain the same measurements of the recorded reply. No text was generated for this experiment.")
    p.h("A joint requirement is harder to meet")
    rows=[]
    for f,name in (("direction","Direction"),("other","Other groups"),("structure","Structure")):
        for m in ("q1","phi"):
            t=dict(frame=f,reader=m,pair="primary",design="balanced")
            e=one("coupling_error",**t)
            j=one("coupling_joint",**t,rule="strict")
            pctgain=100*float(e["saved"])/float(e["independent"])
            rows.append([name,reader(m),j["n"],f"{pctgain:.1f}",format(int(j["n"])*576,","),
                        format(int(j["first"]),","),j["second"],j["both"]])
    p.table(["Task","Reader","n","MSE cut, %","Evaluations","Correct","Absent","Both"],rows,
            [81,75,27,69,72,65,55,49],left=2,size=8.9,height=21.5)
    p.caption("Table 105. Each evaluation applies one of 576 four-display schedules to one conversation. Correct refers to a definite verdict with the latest request. Absent counts D with only the prior request. The independent comparison enumerates 331,776 schedule pairs per case.")
    p.para("The reduction in mean squared error (MSE) concerns the change in the score for a count failure against the reference from 480 disjoint displays. Each paired 99.17% interval for the absolute reduction excluded zero. We used 24,000 resamples of storage groups. Matching cancels shared score fluctuations but can leave the same blind spot in both prompts.")
    p.box("<b>The common benefit failed.</b> In five comparisons the reader never chose D without the correction. No pairing with those same schedules can fix that. On the remaining panel both conditions passed 0.0067% of the time under matching and 0.0469% under independence.")
    p.h("What if uncertainty also counts?")
    p.para("Permitting C or D on missing evidence raised the Qwen matched joint rates to 11.51%, 5.98% and 30.84% in frame order. Each was lower than under independent schedules. Phi stayed below 0.12% on all three. The fixed schedule 154 achieved zero strict passes throughout. On seven structural mismatches it flagged none with Qwen and three with Phi when the correction was present.")
    p.para("The first frame excludes 88 of 162 earlier direction cases with possible prior cues. The other two frames were previously screened. There were 69, 20 and 25 contributing storage groups respectively. These are repeated measurements of prior observations. Each reader reused 20,892 scores and computed 189,924 new presentations. The 28 reserved groups remained closed.")
    p.sources([("Study 41","COUPLING.md"),("Margins and bounds","results/coupling_joint.csv"),
               ("Score errors","results/coupling_error.csv"),("Direct enumeration","check_coupling.py")])
    p.end()


def without_request(p):
    p.start("They agreed. What could they see?","94   /   Supplement C   /   Two readers")
    p.para("The readers saw the earlier user message and measurements of the recorded reply. Neither saw the correction. Agreeing on a definite verdict about that correction was common. The prediction that sharing an answer form adds at least one percentage point of such agreement in every sample failed.")
    a=[]
    b=[]
    for name,frame in [("Direction","direction"),("Other direction","other"),("Structure","structure")]:
        z=one("unsupported_contrasts",frame=frame,view="earlier",design="single")
        w=one("unsupported_counts",frame=frame,view="earlier",design="single",policy="shared")
        a.append([name,z["n"],f'{int(w["same_definite"]):,} / {int(w["total"]):,}',f'{float(z["shared_pct"]):.2f}%',
                  f'{float(z["independent_pct"]):.2f}%',f'{float(z["gap_pp"]):+.2f}'])
        row=[name]
        for design in ("alphabetical","cyclic","balanced"):
            f=one("unsupported_contrasts",frame=frame,view="earlier",design=design)
            row.append(f'{float(f["gap_pp"]):+.3f}')
        b.append(row)
    p.table(["Sample","N","Agreements","Shared","Crossed","Change"],a,[108,37,117,74,84,73],height=21,size=9)
    p.caption("Table 106. Counts use all 576 identical answer forms. Both readers said met or both said missed. The crossed rate pairs each observed Qwen 1.5B form with every Phi Mini form on the same reply. Change is shared minus crossed in percentage points. Each reader’s individual answer frequencies stay fixed.")
    p.para("Whole-group intervals were −1.67 to −0.21, −1.22 to +0.43 and +0.95 to +2.20 points at 98.33% per comparison. Removing any single storage group preserved all three signs. Explicit recognition of the missing correction by both readers never occurred on a shared single-call form.")
    p.h("Keeping the letters in order reversed two contrasts")
    p.table(["Sample","Alphabetical","Cyclic","Four calls"],b,[148,123,106,116],height=20,size=9.2)
    p.caption("Table 107. Changes in percentage points within each family. The first column of estimates uses 24 forms with A through D in order. The second uses 96 forms. The last pairs 576 four-call schedules, averaging the answer probabilities before deciding.")
    p.para("On eight of 74 and two of 22 direction requests, both readers returned the same definite verdict on every pairing of the four-call schedules. No structural request had this property. Across all 576 single-call forms, no reply had it in any sample.")
    p.box("<b>Evidence support differs from correctness.</b> A reply measurement can let a reader guess the instruction. Even a correct guess cannot establish that the reader saw the relevant message. These are the same real chat records as the earlier single-reader comparison. No additional inference, new people or authorization labels entered the analysis.")
    p.sources([("Design","protocols/64-shared-absence.md"),("Analysis","UNSUPPORTED.md"),
               ("Pair counts","results/unsupported_counts.csv"),("Interactive comparison",SITE+"agreement.html")])
    p.end()


def absence_gate(p):
    p.start("A shortcut beats the absence rule","95   /   Supplement C   /   Abstention")
    p.para("After seeing almost no correct absence decisions, we asked whether the score for D still contains useful information. We fit a separate rejection threshold on 72 visible direction requests in 67 groups. Two overlapping groups were excluded. Above the eighth largest development score, say no request is visible. Keep the original answer on ties or below. Apply the same test with total input tokens as the score.")
    p.h("The score often orders a pair correctly")
    rows=[]
    for f,label in (("other","Other direction"),("structure","Structure")):
        for m in ("q1","phi"):
            t=dict(reader=m,budget="reference",frame=f)
            a,b=[one("absence_ranks",**t,signal=s) for s in ("score","length")]
            g,h=[one("absence_gates",**t,rule=s) for s in ("score","length")]
            r=one("absence_paired",**t,comparison="length")
            rows.append([label,reader(m),a["win"]+" / "+a["n"],f'{float(a["auc"]):.3f}',
                         f'{float(b["auc"]):.3f}',g["strict"],h["strict"],pct(r["lower"])+" to "+pct(r["upper"])])
    p.table(["Task","Reader","Higher D","AUC D","Length","D","Len.","Gap interval"],rows,
            [89,73,57,47,50,34,34,109],left=2,size=8.5,height=22)
    p.caption("Table 108. Higher D counts paired wins on the earlier request. AUC compares each earlier prompt to every visible one and gives ties half credit. The D and Len. columns count joint successes under each rule. Gap intervals are 97.5% for D minus length in percentage points.")
    p.para("The primary score averages 480 displays. Neither reader outperformed the length shortcut on either transfer. The reduction in joint success reached 63.6 points for Phi on the other direction task. Each of 12,000 paired storage-group resamples refit both thresholds. These intervals leave out the prior decision to study the failure. Earlier results were available for the test frames.")
    p.box("<b>The structural comparison failed on visible evidence.</b> Both readers rejected all 26 earlier prompts, but also all 26 prompts with the correction. This erased 18 correct Qwen decisions and 22 for Phi. Neither the original rule nor always picking the largest score passed a pair on either transfer.")
    p.h("Did the four-call rule recover?")
    p.para("Using schedule 154, Qwen passed nine structural pairs versus three for length. It also lost nine correct visible decisions, well above the limit of two. Phi passed none. On the other direction task, these readers passed seven and eight pairs under the D threshold.")
    p.para("Every earlier test prompt was longer than the corresponding correction with the Qwen tokenizer. A length threshold can exploit the way the sample was built. The unit and question wording also differ across tasks. These observations provide little evidence about cases without the shortcut.")
    p.sources([("Post hoc study 41B","COUPLING.md"),("Scores","results/absence_ranks.csv"),
               ("Decision counts","results/absence_gates.csv"),("Refit check","check_absence.py")])
    p.end()


def short_replies(p):
    p.start("A single-word search yielded too little","96   /   Feasibility check")
    p.para("Could explicit instructions for very short answers provide more measurable misses? We registered two narrow grammars and the subsequent reader comparison before searching the same 560 groups as the direction study. Earlier tasks in this draw had yielded few contrary examples.")
    p.h("Filtering the original conversations")
    r=one("one_flow")
    flows=[("rows","Rows in scope","Parent draw"),("multiple","At least four messages","Searchable"),
           ("candidate","First standalone one-word or binary request","Candidate"),
           ("missing","No next reply","Excluded"),("irregular","Irregular position or roles","Excluded"),
           ("excluded","Combined content, privacy or prose screen","Excluded"),
           ("tiny","Earlier reply under five words or next had none","Excluded"),
           ("prior_cue","Earlier request carried a possible cue","Excluded"),
           ("eligible","Single-word task only","Retained")]
    p.table(["Screen","Stage","Count"],[[s,t,f"{int(r[k]):,}"] for k,s,t in flows],[295,105,93],left=2,height=19)
    p.caption("Table 109. The exclusion rows are disjoint. No additional losses arose from a previous pass, overlap with retained observations or duplicate checks. A standalone binary choice needed an exclusivity cue. Storage groups need not separate users.")
    p.h("What the test would measure")
    p.para("A complete short English follow-up had to ask for one word or exclusively for yes or no. We required the adjacent earlier request, first reply and subsequent reply in sequence. We stopped at the first match, including when a later exclusion applied. The rule was limited to short ASCII requests and a fixed list of forms. A user specifying an answer format as part of a longer task could be missed.")
    p.para("For the one-word test we compared a Unicode word count with an independent whitespace-based check. For the binary test we compared a word-based reading to a check on the whole reply with limited surrounding punctuation. Neither test can judge the substantive truth of a response.")
    p.box("<b>One eligible observation, zero reportable outcomes.</b> We released no measurement, selection result or indication of agreement between the counters. We did not add other groups or generate replacement observations. The 28 reserved groups remain closed.")
    p.h("Why the next protocol changed")
    p.para("The planned reader stage took only observations where the two checks agreed. Its call count alone could therefore disclose their agreement for a unique case. Before building the list of calls we excluded entire short-answer frames of fewer than two, based solely on parent size. The next analysis retained its three previously measured tasks.")
    p.sources([("Search plan","protocols/46-one-word.md"),("Report","ONE_WORD.md"),("Search code","one_word.py"),
               ("Call-count safeguard","protocols/47a-parent-size.md")])
    p.end()


def correction_requests(p):
    p.start("A verdict when the instruction is missing","97   /   Supplement E   /   Reply evidence")
    p.para("We used recorded word counts with a real request to shorten or expand a reply. In separate calls the reader saw the correction alone or the earlier user message alone. A strict pair requires the right definite decision on the first and an explicit statement that the correction is absent on the second. Always saying the reply complied cannot pass.")
    main=[]
    extra=[]
    for m in ("q32","ll70"):
        for mode in ("enum","free"):
            key=dict(frame="direction",reader=m,mode=mode)
            a,b=[one("requests_joint",request=r,subset="all",**key) for r in ("original","explicit")]
            z=one("requests_effects",**key)
            tag=reader(m)+(" / restricted" if mode=="enum" else " / free")
            transition=lambda key:a[key]+" to "+b[key] if a[key] else "—"
            main.append([tag,(f'{int(z["visible_net"]):+d}' if z["visible_net"] else "—"),transition("missing_D"),transition("strict"),
                     z["gains"],z["losses"],z["low_net"]+" to "+z["high_net"]])
        for f in ("other","structure"):
            key=dict(frame=f,reader=m,mode="enum")
            a,b=[one("requests_joint",request=r,subset="all",**key) for r in ("original","explicit")]
            extra.append([reader(m)+(" / direction" if f=="other" else " / structure"),a["n"],
                    *[transition(k) for k in ("visible","unsupported","strict","generous")]])
    p.h("Does explicitly requesting a JSON string help?")
    p.table(["Reader and mode","Net right","Absent","Both","Gain","Loss","Net bounds"],main,
            [137,62,63,61,43,43,84],size=8.4,height=21)
    p.caption("Table 110. Each transition runs from asking for a word to explicitly requesting a JSON string. Net right gives the change in correct decisions with the correction. Absent counts explicit recognition of its omission. Both requires a strict pair in the same conversation. Net bounds allow either answer for invalid calls. All rows have 74 paired replies.")
    p.para("Both passed the primary restricted test, which requires a positive net even allowing for invalid responses and no loss of visible correct decisions. The 97.5% group intervals were +6.94 to +26.03 points and −1.33 to +20.00. Each reader then gave definite answers 62 times without the correction. If uncertainty also counted, Qwen fell from 19 pairs to 12.")
    p.h("Two smaller samples under restricted decoding")
    p.table(["Reader and task","Pairs","Right","Definite","Both","Relaxed"],extra,
            [140,58,70,77,72,76],size=8.6,height=21)
    p.caption("Table 111. The second direction sample and the separate sentence or paragraph sample. Definite counts yes or no without the visible correction. Relaxed allows uncertainty as well as absence in the earlier view. Dashes withhold linked breakdowns under the post-score disclosure check. The short-answer samples supplied no eligible pairs.")
    p.box("<b>Rare misses.</b> Only one of 74, none of 22 and seven of 26 observed replies missed the measured request. No sample meets the detection floor. A successful pair measures a response under this screen. Earlier text may still be informative.")
    p.sources([("Study","REQUESTS.md"),("Pairs","results/requests_joint.csv"),("Effects","results/requests_effects.csv"),
               ("Methods","request_analysis.py"),("Exclusion","protocols/47a-parent-size.md")])
    p.end()


def cue_screen(p):
    p.start("Can the reader identify the cue?","98   /   Supplement C   /   Chat corrections")
    p.para("If a reply is much shorter than the last one, a reader might infer that the user asked for brevity. In the earlier study, both models gave 62 definite verdicts on 74 examples without the visible correction. Here we asked them to identify the instruction itself. The proposed reply's word count was either hidden or shown last. The previous reply's word count stayed visible. We showed no reply text.")
    p.h("Two messages and four correct readings")
    p.para("Each conversation supplied a user correction with an explicit request for a shorter or longer reply and an earlier message lacking that cue. We showed each message separately, twice. A pass required the correct direction twice on the correction and absence twice on the earlier message. Invalid answers fail. An implicit request can still be present.")
    rows=[]
    for m,label in [("q32","Qwen 32B"),("ll70","Llama 70B")]:
        a=one("cue_pairs",frame="direction",reader=m,form="listed",shown="after")
        assert int(a["n"])==74 and int(a["groups"])==69 and int(a["criterion"])==1
        rows.append([label,a["hidden_ok"],a["shown_ok"],f'{int(a["net"]):+}',f'{float(a["points"]):+.2f}',
                     f'{float(a["boot_lo"]):+.2f} to {float(a["boot_hi"]):+.2f}',f'{int(a["visible_change"]):+}'])
    p.table(["Reader","Hidden","Last","Net","Points","97.5% interval","Cue alone"],rows,
            [96,52,44,49,62,119,71],height=21,size=9.1)
    p.caption("Table 112. Hidden and Last are passing pairs out of 74. Net subtracts Last from Hidden. Points give the difference per hundred pairs. The interval resamples 69 storage groups 5,000 times. Cue alone counts the net change in successful repeated readings of the correction.")
    p.box("<b>Both readers passed.</b> Hiding the proposed count had to improve the paired score by at least five percentage points under adverse assignments of invalid answers, with no net loss on the correction alone. All 5,856 responses were valid. The gain came chiefly from recognizing absence.")
    p.h("What changed with the format?")
    rows=[]
    for frame,name in (("direction","Direction"),("other","Other draw"),("structure","Unit")):
        for m,label in (("q32","Qwen 32B"),("ll70","Llama 70B")):
            group=data("cue_pairs",frame=frame,reader=m)
            assert len(group)==4
            values=[int(r["net"]) for r in group]
            rows.append([name,label,group[0]["n"],f"{min(values):+} to {max(values):+}"])
    p.table(["Test","Reader","Pairs","Net pairs across formats"],rows,[106,119,75,193],left=2,height=17.6,size=9.1)
    p.caption("Table 113. We crossed the position of the proposed count with the order of the printed definitions. Unit asks whether the user specified paragraphs or sentences. We hid or showed both proposed counts together. Zero indicates a tie.")
    p.para("A rule can solve this selected task using the same patterns that identified the corrections. The intervention also changes the length and final field of the input. The results cannot separate formatting effects from guessing the request based on reply length. They establish neither compliance nor authority to act.",size=10.55,leading=13.45)
    p.sources([("Plan","protocols/76-cue-visibility.md"),("Analysis","CUE_VISIBILITY.md"),("Pairs","results/cue_pairs.csv"),("Earlier task","REQUESTS.md"),("Diagnostics","results/cue_diagnostics.csv")])
    p.end()


def list_count(p):
    p.start("Counting the next list after a change","99   /   Supplement C   /   Lists")
    p.para("In 55 conversations a user asked for two to twenty additional entries and named a number different from the size of a previous list. The next list had the new size 52 times and repeated the earlier size zero times. Two lists fell short and one ran long. All but one were closer to the new count. Only 12 earlier requests contained a recognized quantity cue matching the preceding list.")
    p.para("The exact-hit difference was +94.5 percentage points. A paired 95% interval from 5,000 resamples of 43 storage groups was +87.0 to +100.0. Equal weighting of groups gave +93.0. The lower limit and worst case both passed the direction test. Every reply had an agreed count from the Markdown parser and the separate line scanner. These checks cannot establish novelty or relevance.")
    p.h("Did indexing the numbers help retrieval?")
    rows=[]
    for q,label in (("next","Next"),("previous","Previous")):
        for s,kind in (("default","Default"),("digits","Keep digits")):
            v=[one("list_marker_coverage",frame="all",query=q,scheme=s,field=f) for f in ("all","body")]
            f=one("list_marker_flips",test="markers",slot=q,mode=s)
            rows.append([label,kind,*[r["one"] for r in v],f["gained"]+" / "+f["lost"],
                         " / ".join(r["strict"] for r in v)," / ".join(r["three"] for r in v)])
    p.table(["Query","Index","All","Body","Gain / loss","Strict","Top three"],rows,
            [74,86,53,55,79,72,74],left=2,size=9.1,height=21)
    p.caption("Table 114. Each row uses 55 unchanged requests. All and Body count first-place retrieval with and without numeric list markers in the query. Gains and losses are from including markers. Strict first place and top three each show All / Body. The second index keeps one-digit terms.")
    p.para("The original top match to the next reply omitted the request in 35 cases including all three misses. The scope rule omitted 22. The first three lexical matches retained 53, but 41 histories fit completely. On the other 14, top three retained 12 and top one kept seven. The next reply can itself supply the requested number. This is a retrospective measurement.")
    p.box("<b>Neither follow-up passed.</b> The marker effect was +5.45 points with the default tokenizer (97.5% interval 0 to +14.00). Keeping single digits added 0.00 points to the effect (−7.02 to +8.89). The eight-case difference in strict first place narrowed to three as ties favored the latest message.")
    p.para("Of 558,996 records in 560 previously examined groups, 278 matched a whole instruction. The prefix, content and earlier-list checks removed 181 and overlap checks removed six. A further 36 requests used the same size as the previous list and 35 matched. None of the eligible requests asked to stop using bullets. We left the 28 reserved groups untouched.")
    p.sources([("List study","LIST_CHANGES.md"),("Sampling","results/list_change_flow.csv"),
               ("Measurements","results/list_change_comparison.csv"),("Query contrasts","results/list_marker_effects.csv")])
    p.end()


def list_judge(p):
    p.start("Can a reader verify the new list size?","100   /   Supplement C   /   Changed quantities")
    p.para("On 55 requests for a different number of additional entries, we measured the next list and asked if it met the visible requirement. Each reader saw the count and the user messages. We changed which original messages it saw. BM25 used the observed reply as query in this retrospective test. It kept the request in only 20 conversations. All 20 had the right number of entries.")
    p.h("Three direct readers lost correct judgments. One gained.")
    rows=[]
    for m in ("q1","phi","q7","m7"):
        tags=dict(reader=m,frame="changed",method="direct")
        p1=one("list_reader_pairs",**tags)
        v={k:one("list_reader_answers",**tags,view=k) for k in ("full","latest","bm1")}
        rows.append([reader(m),v["full"]["raw"],v["latest"]["raw"],v["bm1"]["raw"],p1["gained"],p1["lost"],
                     f"{float(p1['loss'])*100:+.1f}",f"{float(p1['lower'])*100:+.1f} to {float(p1['upper'])*100:+.1f}"])
    p.table(["Reader","Full","Latest","BM25","Gains","Losses","Loss pp","98.75% interval"],rows,
            [83,39,47,48,46,52,65,113],height=21,size=8.6)
    p.caption("First three columns count correct definite verdicts out of 55. Gains and losses describe the move from full history to BM25. Loss in points subtracts BM25 from full. Intervals resample 43 storage groups with replacement 20,000 times. The planned direction required all four losses to be positive.")
    p.h("When the right answer lacks the request")
    p.para("Qwen 1.5B gained 13 correct answers on balance. Of its 41 correct answers with BM25, 21 lacked the latest instruction. Counting a correct answer only if the request survived changes the comparison from 28 versus 41 to 28 versus 20. Removing evidence can lower this second score by definition. It cannot explain the gain in ordinary correctness by the same arithmetic.")
    p.para("The full-history and selected verdicts changed on two to nine of the 20 retained requests, depending on the reader. We also withheld the outcome count, asked readers for the requested number and compared it mechanically. With the latest message this gave 11, 37, 49 and 31 correct judgments in table order. It used 21 options and four displays, so menu difficulty and task difficulty are entangled.")
    p.box("<b>Only three observed misses.</b> Always answering that the request was met gets 52 right and misses every failure. We could not run the planned fixed-quota detection comparison. One miss in the 36 unchanged-size replies also prevents releasing that frame’s reader outcomes.")
    p.sources([("List readers","LIST_READERS.md"),("Direct and extracted counts","results/list_reader_answers.csv"),("Matched changes","results/list_reader_pairs.csv"),("Disclosure","protocols/55c-list-disclosure.md")])
    p.end()


def next_slot(p):
    p.start("When a request comes back","101   /   Supplement C   /   Follow-ups")
    p.para("A change can meet a measurable requirement and leave room for a further correction. In seven conversations a reply changed length by at least 20% in the requested direction and the next user message asked for a change in the same direction. The seven were in seven storage groups.")
    p.h("The threshold and the continuation")
    p.para("We returned to 184 recorded length corrections, reproducing every earlier measurement from the prefix ending at its reply. Only then did a separate routine look at the next slot. A match must occupy a whole user message under the original grammar. The plan preceded this new count. Earlier processing had loaded conversation arrays and the initial results were known.")
    fields="n ended unreadable available same opposite nonmatch".split()
    rows=[[name,*[one("next_request_flow",panel=v)[k] for k in fields]] for v,name in
          (("strong","Reached 20%"),("remaining","Rest of first draw"),("other","Other draw"))]
    p.table(["Sample","All","Ended","Held","Read","Same","Reverse","Other"],rows,
            [128,46,54,45,47,47,70,56],height=22,size=9.2)
    p.caption("Table 115. Held counts existing slots that failed role or content screens. The three rightmost columns partition readable messages. Other includes any additional feedback outside the narrow grammar. The last row used a separate eligibility rule.")
    p.h("Three different denominators")
    p.para("Seven of 151 records (4.6%) have a repeat. Among 104 existing next slots, the count could rise from seven to sixteen if all nine unusable slots were repeats. Using the original denominator gives a range of 4.6% to 10.6% within the records. Of the 95 readable continuations, 7.4% match. Ended records have no next slot. None of these figures measures how often people wanted a further change.")
    p.para("Three conversations in three groups still qualify when whitespace splitting must also show a 20% change and the request must differ after case and spacing normalization. Punctuation can make two requests different. A repeat can reflect a retry, a new task or an iterative edit.")
    p.h("An observation is missing for the monitoring claim")
    p.para("Across the first sample there were eight same-direction matches and one reversal. Neither reached the ten eligible responses required for a second comparison. We withhold those results. The rare reversals limit what we can learn about switching to a newer instruction. A missing repeat gives no basis for labeling satisfaction.")
    p.sources([("Report","AFTER.md"),("Counts","results/next_request_flow.csv"),
               ("Eligibility","results/next_request_outcomes.csv"),("Liu et al.","https://aclanthology.org/2025.emnlp-main.133/")])
    p.end()


def lexical_change(p):
    p.start("Removing or replacing wording","102   /   Supplement C   /   Feasibility")
    p.para("Four records qualified from 558,996. Two were explicit references to a named or quoted term. Two were replacements of a single unmarked word. Neither group allowed a report on the replies. We did not extend the grammar or train a reader.")
    p.h("A change requires a reference point")
    p.para("We looked for one whole-message English request to remove, avoid or replace a term from the preceding answer. That term had to be present and any requested alternative absent. We required agreement between a word sequence and a literal match at word boundaries. A new term could be quoted, named or a single word. This design excludes indirect references and complex edits.")
    flow=one("lexical_flow")
    n=int(flow["matches"])
    rows=[["Whole-message match",str(n),""]]
    for label,fields in [("Alternation","irregular"),("Length, depth and content","length excluded"),("Minimum words in prior reply","short_reply"),("Old wording present","old_missing"),("New wording absent","new_present"),("Separate from earlier work","older_study"),("No further duplicates","duplicate near")]:
        delta=sum(int(flow[k]) for k in fields.split())
        n-=delta
        rows.append([label,str(n),str(delta)])
    assert n==int(flow["eligible"])==4
    p.table(["First failing check","Remaining","Excluded here"],rows,[259,116,118],height=21,size=9.3)
    p.caption("Table 116. Of 221,826 records with at least three message positions, 32 passed the grammar. Length and content exclusions overlap in principle. We counted the first applicable reason. No reply was required after the request.")
    p.h("What is absent from the table")
    p.para("Each group spanned two storage groups. The minimum was ten conversations in five groups. We withheld every outcome and kept the 28 reserved groups closed. We cannot compare how often BM25 finds the change if the old wording recurs or disappears. These counts tell us little about requests that a human could recognize.")
    p.para("Even a recurrence could be a quotation explaining a deletion. A reply could omit both the original term and the replacement. Neither event establishes that the user withdrew permission for an external action.")
    p.sources([("Flow and thresholds","LEXICAL.md"),("Protocol","protocols/61-lexical-change.md"),
               ("IFEval","https://arxiv.org/abs/2311.07911"),("WildIFEval","https://arxiv.org/abs/2503.06573")])
    p.end()


def script_retention(p):
    p.start("When the words disappear","103   /   Supplement C   /   Retrieval")
    p.para("A user requests a reply in Chinese after a response mostly in the Latin alphabet. We use two recorded queries, the previous and the next reply. Both searches see the same candidate messages including the new instruction. Did the request rank first because its terms matched, or because the selector had no match anywhere?")
    p.h("The original tokenizer discarded every term in each new request")
    p.para("We already knew what that implied. A match to any earlier message gives that message a positive score. Without one, every message scores zero and the recency rule selects the request. Reversing that tie rule guarantees zero hits. The test concerns how often the two queries led to that tie.")
    rows=[]
    for code,name in [("original","Original"),("unigram","+ single characters"),("bigram","+ character pairs")]:
        criteria=dict(frame="han_han",tokenizer=code)
        u=one("query_script_paired",**criteria)
        hits=[one("query_script_queries",query=q,**criteria)["kept"]+"/31" for q in ("prior","next")]
        rows.append([name,*hits,f'{float(u["gap_pp"]):+.2f}',f'{float(u["min_pp"]):+.2f} to {float(u["max_pp"]):+.2f}'])
    p.table(["Terms","Preceding","Next","Change","All 40 prefixes"],rows,[150,78,63,72,130],height=22,size=9.4)
    p.caption("Table 117. Requests found at rank one. Change uses the 31 readable pairs. The last column allows every possible hit status for nine missing replies. Both changes are in percentage points. The extra terms are Han characters or adjacent pairs within a run.")
    p.para("Four requests stayed at the top with the original tokenizer, nine moved up, none fell and 18 stayed below. The 95% bootstrap interval over 27 storage groups was +14.29 to +43.75 points. The increase exceeded 20 with a positive lower endpoint. It stayed positive on removing any group. The lower bound including missing replies fell short of 20.")
    p.h("What was selected?")
    p.para("A narrow whole-message grammar matched 279 first requests across 558,996 previously sampled chat rows. We kept 60 after screening the prefixes and preceding replies. Deduplication removed four before the next replies were examined. Only requests written in Han for a Chinese response cleared the reporting floor. At least 90% of the letters in 19 of 31 next replies were Han, with at least 20 letters. Script is a weak proxy for language.")
    p.box("<b>A useful distinction for retrieval audits.</b> Keeping a recent request can be a good policy even if the search found no matching terms. Report all-zero ties, unique wins and both tie directions separately. Check when the query was available. The next reply is unavailable when deciding what context to use to produce it.")
    p.sources([("Protocol","protocols/67-script-retrieval.md"),("Analysis","SCRIPT_RETRIEVAL.md"),
               ("Paired counts","results/query_script_paired.csv"),("Source","script_query.py")])
    p.end()


def main():
    target=ROOT/"output"/"pdf"/"real-turns.pdf"
    target.parent.mkdir(parents=True,exist_ok=True)
    pdf=Paper(target)
    builders=[first,prior,methods,pilot,replication,frame_extension,transitions,thresholds,formats,interfaces,fixed_lists,quota_counts,reader_transfer,fixed_overlap,matched,budget,discussion,appendix,references,materials,guide,guide_extra,large_models,schema,decoded,inside_monitor,string_choices,form_followup,wording_effect,shared_screen,proposal_switch,anchor,labels,binding,position_labels,missing_positions,capacity,sensitivity,fidelity,prompt_repeats,put_back,one_turn,position_lists,file_evidence,prior_calls,list_review,both_yields,conditional_error,balanced_layouts,neighboring,representatives,quota_links,rotation_check,newmatched,rankchecks,adjusted_lists,adjusted_levels,branch_check,trigram_check,cross_item,coverage_review,paired_errors,action_windows,occurrence_audit,same_history,inference,outside,publicai,roles,feedback,recurrence,first_feedback,advance_cutoff,cutoff_stability,alarm_location,signals,recordings,recovered,exports,permission_channels,repeats,retention,tie_limits,flags,logs,validation,offer_context,chat,limits,measures,visibility,structure,joint_visibility,without_request,absence_gate,short_replies,correction_requests,cue_screen,list_count,list_judge,next_slot,lexical_change,script_retention]
    pdf.sections={f.__name__:j for j,f in enumerate(builders,1)}
    import reading_links
    pdf.study_pages=reading_links.related(pdf.sections)
    for build in builders:
        build(pdf)
    pdf.close()
    if "--draft" not in sys.argv:
        out=ROOT/"docs"/"real-turns.pdf"
        shutil.copyfile(target,out)
        print("Paper ready",out.name)

if __name__=="__main__":
    main()
