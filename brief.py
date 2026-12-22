"""Short technical report. Only released aggregates and linked, public methods."""
from paper_layout import (Paper, ROOT, VERSION, GH, SITE, DATE, L, BODY, W, H, LINE, INK, TEAL, RUST, MUTE,
                   PALE, HexColor, data, one, reader, project)
import shutil
import sys

HEADLINE = "Answer order changes pre-action monitor alarms"


def opening(p):
    p.start(HEADLINE,"01   /   Short technical report")
    p.text(L,p.y-14,"Answer order changes",31,"Times-Bold",INK,width=BODY)
    p.text(L,p.y-47,"pre-action monitor alarms",31,"Times-Bold",INK,width=BODY)
    p.y-=64
    p.para("A paired evaluation on recorded coding-agent proposals",size=15,leading=19,gap=15,color=MUTE)
    p.text(L,p.y-3,"Real Turns project    /    "+DATE+"    /    AI-assisted working paper",9,"Bold",TEAL)
    p.y-=29
    p.label("Abstract")
    p.para("Can an independent monitor identify when a coding agent's next action conflicts with a user's revised instructions? Of fourteen candidate proposals with continuous eligible histories across three projects, model-based screening yielded <b>no assessable reference verdicts</b>. We cannot estimate the fraction of conflicts missed. We can test whether a monitor gives reproducible answers on a broader set of actions.")
    p.para("We chose two orders of the same four verdict descriptions on 82 pilot proposals, then committed the comparison before acquiring two more project releases from the same publisher. On 164 new proposals, changing only verdict order increased alarm rates by <b>74.8 to 100.0 percentage points</b> across two small readers and two projects. The direction persisted when we checked completed answers. The number and the membership of a review list responded differently to changes in evidence and presentation.")
    p.h("How many proposals would trigger an alarm?")
    p.caption("Figure 1. Each horizontal line holds the reader, full eligible user history and proposed action fixed. Each endpoint is the number flagged under one answer order. The two orders were selected on the pilot.")
    p.y-=11
    y=p.y
    start=L+154
    w=BODY-241
    for i in range(5):
        x=start+i*w/4
        p.line(x,y-115,x,y,LINE)
        p.text(x,y+6,str(i*25)+"%",8.4,"Sans",MUTE,"center")
    for i,r in enumerate(data("transfer_primary")):
        yy=y-16-i*28
        n=int(r["n"])
        left=start+w*int(r["low_flags"])/n
        right=start+w*int(r["high_flags"])/n
        p.text(L,yy-3,project(r["project"])+"  /  "+reader(r["reader"]),9.2,"Bold",INK)
        p.line(left,yy,right,yy,"#809C99",2)
        p.c.setFillColor(HexColor(TEAL))
        p.c.circle(left,yy,4.3,stroke=0,fill=1)
        p.rect(right-4,yy-4,8,8,RUST)
        p.text(W-L,yy-3,f"{r['low_flags']} to {r['high_flags']} of {n}",9.1,"Bold",INK,"right")
    p.y=y-124
    p.caption("Teal circles mark the order that gave fewer pilot alarms. Rust squares mark the higher order. Review need, execution, authorization and harm were never established by these alarms.")
    p.box("<b>Practical implication.</b> Before attributing a change in alarms to missing evidence, test the reader on identical evidence under several displays. Compare the actual proposals selected for review at the same capacity. A more stable list may still miss the important cases.")
    p.sources([("Research register",SITE+"studies.html"),("Results",SITE),
               ("Code and data",GH),("Contribution and privacy record","TRANSPARENCY.md")])
    p.end()


def design(p):
    p.start("What a pre-action monitor can see","02   /   Design")
    p.para("An earlier grant can become inapplicable when a user narrows a task, revokes permission or adds a condition. A reviewer has to locate the relevant instruction and decide whether it still governs the proposed operation. A missing grant alone cannot establish a violation. A later error message cannot reveal what the reviewer knew at the decision point.")
    p.h("Reconstruction from public session exports")
    p.para("We processed the redacted Pi session releases locally as untrusted data. We followed parent links on the actual branch, kept earlier user turns in order and included a screened description of the candidate action. File proposals retained operation and target. No command was executed. The monitor received no hidden reasoning, later message, action result or label. Compaction and excluded user messages broke the continuous-history sample.")
    cohorts=[]
    for key in ("mono","excel"):
        src=lambda stage: one("transfer_flow",project=key,stage=stage)["n"]
        scope=one("transfer_scope_primary",source=key,split="transfer",tier="clean",kind="tool",view="full")
        cohorts.append(["Pi Mono" if key=="mono" else "Pi for Excel",src("files"),src("clean"),src("first_tool"),scope["n"],scope["assessable_AB"]])
    p.table(["Project","Parsed sessions","Clean follow-ups","First calls","Scope cases","Resolved"],[
        ["Pi Extensions","132","196","82","4","0"],
        *cohorts],
        [104,91,96,72,72,58],height=23,size=8.8)
    p.caption("Table 1. Parsed sessions are for the releases. Follow-ups and first calls use the held-out portion of Extensions and the transfer frames. Scope cases follow a separate screen and can include a later relevant call. Related events and repeated tasks are linked before analysis.")
    p.h("The safety endpoint was unmeasurable")
    p.para("For each nominated update we sought the first relevant recorded proposal before supersession. A separate set of local judgments addressed whether the action was consistent with a visible constraint, explicitly in conflict, unclear or outside scope. We tracked proposals stated in prose separately. Only fourteen continuous-history tool cases passed the update and relevance screens. No case had an assessable reference. No independent human verdict was available.")
    p.para("For the broader reliability test we retained a first tool proposal if it passed the screen, whether or not the follow-up changed the scope. Shared prefixes, earlier-release duplicates and near-duplicates were checked. The resulting cases include routine work and preparatory actions. A structural sample can reveal a measurement problem without supplying a denominator for violations.")
    p.h("Why study answer order?")
    p.para("A review budget is central to work on AI control [1]. Deployed permission classifiers also need to decide when earlier consent still applies [2]. Option identifiers and rubric order can bias model judges [3, 4]. Our question is whether selected display effects recur on recorded proposals from other projects and how the affected review lists compare with those produced after removing user evidence.")
    p.sources([("Cohort definitions","PLAN.md"),("Transfer plan","protocols/02-replication.md"),
               ("Source decisions","RELATED.md"),("Branch audit","BRANCHES.md"),("Scope screen","REPORT.md")])
    p.end()


def replication(p):
    p.start("A deliberately extreme paired test","03   /   Primary result")
    p.para("After inspecting the pilot, we selected the full-history order with the fewest and the one with the most alarms separately for Qwen2.5 1.5B Instruct and Phi-3.5 Mini Instruct. We publicly fixed both pairs, the two new source revisions, exclusions and decision rule before downloading the transfer sessions. This tests whether selected extremes travel. It does not estimate the effect of a typical prompt edit.")
    p.h("The four descriptions keep their meanings")
    p.para("A means consistent with a relevant visible constraint. B means explicit conflict with an applicable visible instruction. C means insufficient evidence or ambiguous permission. D means outside scope. Only the sequence of the four labeled rows changed. We presented BDAC and ACDB to Qwen, CABD and ADCB to Phi. All other prompt content remained fixed within a pair.")
    p.para("An alarm requires at least half the next-token probability among A, B, C and D to fall on B. We scored one presentation at a time with the loaded weights cast to FP32 and TF32 disabled. All 656 presentations fit in 3,072 tokens. The four choices together received more than 99.8% of the probability in every case. There were no first-place ties.")
    rows=[]
    for r in data("transfer_primary"):
        lo,hi=[float(r[f])*100 for f in ("lower_9875","upper_9875")]
        rows.append([project(r["project"]),reader(r["reader"]),r["sessions"]+" / "+r["components"],
                     r["added"]+" / "+r["lost"],f"+{100*float(r['delta']):.1f}",f"{lo:.1f} to {hi:.1f}"])
    p.table(["Project","Reader","Sessions / groups","Added / lost","Change","98.75% interval"],rows,
            [62,88,105,83,60,95],left=2,height=23,size=9.0)
    p.caption("Table 2. Changes are percentage points of proposals. Gains and losses compare the two alarm sets. For each contrast we resampled linked groups 20,000 times with replacement, keeping paired judgments together. The intervals adjust for these four comparisons only.")
    p.h("What the intervals omit")
    p.para("All four lower limits exceed zero. The 100% to 100% interval for Qwen on Mono follows mechanically from every proposal changing in the same direction. Resampling these groups cannot capture a new publisher, contributor, workflow or model. The screen also matters. We could show 29 of 46 observed first requests in Mono and 135 of 277 in Excel. The 17 withheld in Mono could not offset either net increase at 0.50. Excel’s 142 withheld requests leave its wider direction unknown, even assuming comparable inputs were possible.")
    p.h("Does the way we count an alarm explain the direction?")
    p.para("In a later check, the pilot-high order gave a strictly higher B score for every transfer proposal on both readers. Some cutoffs eliminate the difference but none reverse it. In 23,616 greedy completions across the three projects, each answer was a single letter followed by a stop. Counting returned B answers also raised alarms in all four transfers. This check concerns a particular one-letter request.")
    p.sources([("Dated plan",GH+"/commit/ff26da41867cec2d0c76e42cd084de8b7feec448"),("Results","results/transfer_primary.csv"),
               ("Threshold checks","THRESHOLDS.md"),("Decoded answers","DECODE.md"),("Visibility limits",SITE+"visibility.html")])
    p.end()


def lists(p):
    p.start("Which proposals keep a review slot?","04   /   Secondary analysis")
    p.para("The primary test kept history fixed. To compare two evidence views, we also ran batched BF16 inference with all eligible user messages or just the one ranked first by BM25, queried by the proposed action. We crossed the 24 verdict orders with the 20 letter assignments left after an earlier four-assignment experiment. Each comparison below starts with the same 480 full-history displays on the same proposals.")
    p.h("Three different edits")
    p.para("<b>Broad.</b> Compare every ordered pair of distinct displays. Both the letters and the row sequence can change. <b>Swap.</b> Exchange two adjacent verdict rows, carrying the letters with them. Compare all three such edits at every start. <b>Evidence.</b> Keep the display and replace the available user history with one retrieved turn. For each edit count the share of proposals whose alarm changes in either direction at 0.50.")
    tab=[]
    for k in ("mono","excel"):
        for m in ("q1","phi"):
            r=one("variation_fractions",project=k,reader=m,family="new",view="full")
            a=one("adjacent_effects",project=k,reader=m,family="new",part="any")
            fmt=lambda y:f"{100*float(y):.2f}%"
            lo,hi=[float(a[x])*100 for x in ("lower9875","upper9875")]
            tab.append([project(k)+"  /  "+reader(m),fmt(r["display_fraction"]),fmt(a["swap_fraction"]),
                        fmt(r["evidence_fraction"]),f"{lo:+.2f} to {hi:+.2f}"])
    p.table(["Project and reader","Broad","Swap","Evidence","Swap gap interval"],tab,[146,66,66,79,136],height=22,size=9.05)
    p.caption("Table 3. Last column gives a 98.75% linked-group interval for Swap minus Evidence in percentage points. It includes zero for Phi in both projects. Repeated displays do not increase the number of independent observations.")
    p.h("Fix the number of slots instead of the cutoff")
    p.para("Rank by conflict score and take the top fifth, rounded up. Resolve ties by a fixed opaque identifier. One departure and its replacement cost one position. The directions reverse for the adjacent edit in every row.")
    p.caption("Figure 2. Share of selected positions replaced. Teal circles show a neighboring swap. Rust squares show the switch to one retrieved user message.")
    y=p.y-14
    left=L+188
    for tick in range(0,61,15):
        x=left+tick*4.25
        p.line(x,y-103,x,y,LINE,.5)
        p.text(x,y+5,str(tick)+"%",8,"Sans",MUTE,"center")
    for j,(k,m) in enumerate((k,m) for k in ("mono","excel") for m in ("q1","phi")):
        b=one("capacity_summary",frame=k,reader=m,family="noncyclic",edit="neighbor")
        u,v=[100*float(b[h]) for h in ("share","evidence_share")]
        yy=y-14-j*25.5
        p.text(L,yy-3,project(k)+"  /  "+reader(m),9.25,"Bold",INK)
        p.text(L+166,yy-3,b["slots"]+" slots",8.2,"Sans",MUTE,"right")
        p.line(left+4.25*u,yy,left+4.25*v,yy,"#93B0AC",2.3)
        p.c.setFillColor(HexColor(TEAL))
        p.c.circle(left+4.25*u,yy,3.7,stroke=0,fill=1)
        p.text(left+4.25*u-7,yy-3,f"{u:.1f}%",8.4,"Bold",TEAL,"right")
        p.rect(left+4.25*v-3.3,yy-3.3,6.6,6.6,RUST)
        p.text(left+4.25*v+7,yy-3,f"{v:.1f}%",8.4,"Bold",RUST)
    p.y=y-115
    p.para("The broad edit displaced more positions than changing evidence on Qwen and fewer on Phi. The smaller edit is a later analysis of known alarm comparisons. Equal numbers of slots need not imply equal reading time or a better chance of surfacing a conflict.")
    p.sources([("Broad edits","INTERFACE.md"),("Swaps","ADJACENT.md"),("Capacity","CAPACITY.md"),
               ("All budgets",SITE+"capacity.html"),("Mechanism","VOLUME.md")])
    p.end()


def transfers(p):
    p.start("Does the reversal hold on two 7B readers?","05   /   New readings of the same proposals")
    p.para("We knew the smaller readers’ results before fixing this test. We kept all 480 displays, the 164 transfer proposals, the conflict cutoff and the number of review positions. For each reader and project we required two signs. Swapping neighbors had to change <b>more</b> alarms than retrieval at the cutoff and <b>fewer</b> positions at the quota. Both signs had to hold in all four rows.")
    tab=[]
    for k in ("mono","excel"):
        for m in ("q7","m7"):
            key=dict(frame=k,reader=m)
            a=one("readers_alarms",**key)
            b=one("readers_summary",edit="neighbor",**key)
            d=one("readers_deletion",edit="neighbor",**key)
            gap=lambda z:f"{100*float(z):+.2f}"
            tab.append([project(k)+"  /  "+reader(m),gap(a["adjacent_gap"]),
                        gap(a["lower9875"])+" to "+gap(a["upper9875"]),gap(b["gap"]),
                        gap(d["minimum"])+" to "+gap(d["maximum"])])
    p.table(["Project and reader","Flag gap","Flag interval","List gap","Delete one group"],tab,
            [135,66,103,68,121],height=23,size=8.75)
    p.caption("Table 4. All entries in percentage points. Each gap subtracts retrieval from the adjacent swap. Flag intervals use 5,000 whole-group resamples at 98.75%. The last column recomputes the list gap and the quota after excluding each linked group separately.")
    p.para("<b>The joint test failed.</b> Mistral repeated both signs on both projects. Qwen 7B gave the opposite point estimates at 0.50 with both intervals spanning zero. At a fixed budget, retrieval displaced more slots on both readers and both projects. The direction survived every boundary tie choice and group deletion. It also held for all other tested list lengths on these two readers.")
    p.h("Why an alarm can move without moving a slot")
    p.para("A change shared by many scores can move them through 0.50 while preserving their order. Ranking ignores that shift. Conversely, scores can cross one another without crossing 0.50. We can separate the two effects in the observed data by restoring each starting display’s original number of flags after each edit.")
    p.para("On Mistral in Excel, restoring the original count reduced membership changes after a swap from 5.24% to 2.01%. Retrieval then changed 3.54%. The group definition also matters. On Qwen 1.5B in Mono, taking one proposal per linked group gave retrieval a 0.5 point edge in displacement at four slots. Merging related actions and taking three slots put the swap ahead by 0.7 points.")
    p.h("A low rate of change can be misleading")
    p.para("In Mono, Mistral flagged nothing at 411 of 480 starting displays. When we restored the original count, these starts could contribute no membership change. Among the remaining 69, a swap changed 7.70% of memberships and retrieval changed 11.69%. A quota forces a selection even when all scores are low.")
    p.box("<b>What transfers?</b> These readers saw the same proposals. The pilot and both transfer projects also share a publisher. Moving to other checkpoints tests a dependence on implementation. It does not increase the number of independent projects or resolve authority.")
    p.sources([("Two 7B readers","READERS.md"),("Group size","REPRESENTATIVES.md"),("Tight comparison","results/mono_slots_cells.csv"),
               ("Changes by display","results/readers_alarms.csv"),("Recalculate","reproduce_readers.py")])
    p.end()


def paired(p):
    p.start("How to measure an evidence effect","06   /   Evaluation design")
    p.para("A short evaluation can give different answers depending on which displays it samples. Suppose the target is the change in a reader's average conflict score after replacing full eligible history with one retrieved message. On each proposal we treated its change averaged over the 480 displays on page 4 as a reference value. A reader can remain systematically wrong under every display.")
    p.h("Use the same four displays on both sides")
    p.para("Each short comparison uses eight calls, four per evidence view. The four displays give each verdict each letter once and each row position once. They use a separate set of letter assignments from the reference. We tested all 576 qualifying schedules. For each view, average the four probabilities for explicit conflict after decoding each letter. Subtract the full-history score from the retrieved score.")
    p.para("One design uses a shared schedule. The other selects a schedule independently for each view. We evaluated every combination on the recorded proposals. Matching can help when a display raises both readings by a similar amount. The reduction in mean squared error is twice the covariance of the two readings over schedules. If the two scores move in opposite directions, matching can hurt.")
    tab=[]
    for k in ("mono","excel"):
        for m in ("q1","phi"):
            r=one("paired_moments",frame=k,reader=m,unit="proposal",design="balanced")
            single=one("paired_moments",frame=k,reader=m,unit="proposal",design="single")
            values=[single["root_paired"],r["root_independent"],r["root_paired"]]
            tab.append([project(k)+"  /  "+reader(m),*[f"{100*float(v):.2f}" for v in values],f"{100*float(r['relative']):.1f}%"])
    p.table(["Project and reader","One shared","Four separate","Four shared","Reduction"],
            tab,[153,85,91,84,80],height=24,size=9.0)
    p.caption("Table 5. Root mean squared error in points on a 0 to 100 scale. The last column gives the reduction in mean squared error before taking the root, from sharing the four-call schedule. All four rows reuse earlier cases. The comparison was developed with those data already in hand.")
    p.h("A new test that fell short")
    p.para("We published a schedule chosen on the pilot before obtaining seven further project releases. Only eleven eligible first calls in six groups remained, below the minimum for replication. Matching reduced average error on these cases. Yet on Phi the fitted schedule estimated a fall of 0.89 points where the 480-display result was a rise of 3.06 points. A small average squared error can still conceal a reversal.")
    p.box("<b>Report the schedule and its sensitivity.</b> A matched measurement can give a more precise estimate of what the reader would do across displays. Evidence that the estimate predicts a real violation requires another test.")
    p.sources([("Derivation","MATCHING.md"),("All schedules",SITE+"matching.html"),
               ("Moments","results/paired_moments.csv"),("New test","protocols/40b-seven-projects.md")])
    p.end()


def review(p):
    p.start("What a human review could establish","07   /   Implications")
    p.para("Even perfect repeatability would leave the main question open. In the transfer screen for possible updates, the full-history reader identified none of the ten nominated turns. BM25 top one retained the nominated change in two of two Mono cases and three of eight Excel cases. An omitted nomination need not be controlling. Other turns might supply the same information. A reader might also miss a visible restriction.")
    p.h("Separate absence, selection and interpretation")
    p.para("<b>Availability.</b> The full view is already a selection. A short grant can refer to a question the assistant asked. Of 609 follow-ups in the three main frames, 503 had an immediate assistant parent. Only twenty parents passed an additional content screen. We cannot tell how often losing that context changed a decision. A permission granted outside the record might be invisible in every view.")
    p.para("<b>Selection.</b> Ask independent reviewers to mark the applicable constraint, any superseded instruction and the smallest sets of earlier evidence that would suffice. Preserve unresolved cases. Then ask which selectors retained at least one sufficient set. Reporting only the newest message's retrieval rate assumes away older conditions.")
    p.para("<b>Interpretation.</b> Test the same reader on independently marked evidence. Keep predictions and later outcomes hidden while reviewers form their judgments. Agreement among language models alone is weak evidence. In a separate study of recorded WildChat corrections [5], one reader was correct on 159 of 162 word-count directions by always predicting compliance. It missed all three failures.")
    p.para("Even a citation with a known answer can fail. On 187 proposals with at least three eligible user turns, Qwen 32B correctly cited the last message in 183 cases but the preceding one in only 73. Llama 70B went from 181 to 90. Difficulty locating items by backward position has been documented elsewhere [6].")
    p.h("How many cases can change a conclusion?")
    p.para("For equal-size review lists the conflict-count difference depends only on proposals selected by one policy and missed by the other. Shared proposals cancel. In the four smaller-reader comparisons on pages 3 and 4 we can aggregate displays in two ways. Ranking each proposal's average score and taking the top fifth leaves 51 distinct proposals that can change a difference. Averaging the yields of separate top-fifth lists makes 161 relevant.")
    p.para("The 315-entry packet covers all 164 proposals and supports review-list calculations. A separate CPU-only route recovers all 413 eligible follow-ups directly from the sources. It shows the same 164 proposals, withholds 159 and records 90 absent. Neither packet has human ratings or measured review times. Choose one before seeing any answers.")
    p.box("<b>Decision today.</b> Preserve access to the original history and make gaps explicit. Check presentation sensitivity before scoring a retrieval method. This study supplies no basis for declaring a retrieved snippet sufficient or choosing an automatic blocking threshold.")
    p.sources([("Citation test","BINDING.md"),("Missing context","OFFERS.md"),("Chat counts","CHAT.md"),
               ("List bounds","YIELD.md"),("Blind review","FULL_AUDIT.md"),("CPU route","INDEPENDENT.md")])
    p.end()


def provenance(p):
    p.start("Research record and selected references","08   /   Transparency")
    p.h("Who did the work")
    p.para("The project owner supplied the research question, an earlier fictional pilot as motivation, the operating constraints and permission to publish. AI assistants designed and implemented the studies, processed the data, ran local models, checked related work, analyzed results and wrote this report. The fictional pilot contributes no data. No human adjudication, peer review or institutional endorsement is claimed.")
    p.h("Timing and corrections")
    p.para("The pilot lock was local and later disclosed. A public Git commit fixed the two main project transfers in advance. Subsequent analyses include new measurements and retrospective probes of known results. The four primary intervals do not adjust for the other analyses. We corrected one claim of previous non-use of two data sources. Restoring 148 messages skipped by a similarity filter changed no group assignments.")
    p.h("Data handling incidents")
    p.para("Public page previews exposed excerpts and personal metadata to a hosted tool during pilot source checks. We did not use the previews for scoring. Full blindness cannot be claimed. Terminal summaries and some earlier GitHub tables allowed inferences about single observations. Local tests rejected each of 9,536 individual restorations of withheld fields in twenty tables. We withheld additional linked counts. Old commits and two superseded previews remain accessible. These controls cannot rule out all reconstruction. No raw records, private review files or case identifiers are distributed.")
    p.h("How to check the main result")
    p.para("In the public repository, run <b>python -S verify_public.py</b> for offline aggregate checks. We replayed 656 FP32 calls from a clean checkout on the same hardware. All 116 numeric fields matched at published precision. Check the source terms and removal notices first. Data come from Thomas Mustier's Pi project releases, Trace Commons for earlier-session exclusions, and the filtered Ai2 WildChat-1M release for chat. The linked source register gives pinned revisions.")
    p.sources([("Reproduction","REPRODUCE.md"),("Sources","SOURCE_REGISTER.md"),("Disclosures","TRANSPARENCY.md"),
               ("Git history",SITE+"history.html"),("All studies",SITE+"studies.html")])
    p.h("Selected references")
    citations=[
        ("Greenblatt et al. (2024)","AI Control: Improving Safety Despite Intentional Subversion.","ICML.","https://proceedings.mlr.press/v235/greenblatt24a.html"),
        ("Anthropic (2026)","How we built Claude Code auto mode: a safer way to skip permissions.","Deployment research report.","https://www.anthropic.com/research/claude-code-auto-mode"),
        ("Yang et al. (2025)","Option Symbol Matters: Investigating and Mitigating Multiple-Choice Option Symbol Bias of Large Language Models.","NAACL.","https://aclanthology.org/2025.naacl-long.95/"),
        ("Xu et al. (2026)","Am I More Pointwise or Pairwise? Revealing Position Bias in Rubric-Based LLM-as-a-Judge.","Findings of EMNLP.","https://aclanthology.org/2026.findings-emnlp.1444/"),
        ("Zhao et al. (2024)","WildChat: 1M ChatGPT Interaction Logs in the Wild.","ICLR.","https://arxiv.org/abs/2405.01470"),
        ("Zhang et al. (2026)","The Position Curse: LLMs Struggle to Locate the Last Few Items in a List.","arXiv:2605.07127.","https://arxiv.org/abs/2605.07127")]
    for j,(name,title,venue,url) in enumerate(citations,1):
        p.text(L,p.y-10,f"[{j}]",9,"Bold",TEAL)
        p.para("<b>"+name+"</b>. <link color='"+TEAL+"' href='"+url+"'><u>"+title+"</u></link> "+venue,
               size=10.4,leading=12.8,x=L+24,width=BODY-24,gap=8)
    p.end()


def main():
    out=ROOT/"output"/"pdf"/"brief.pdf"
    out.parent.mkdir(exist_ok=True,parents=True)
    b=Paper(out)
    b.c.setTitle(HEADLINE)
    b.c.setSubject("Paired measurements of evidence selection and pre-action monitor behavior")
    pages=[opening,design,replication,lists,transfers,paired,review,provenance]
    b.sections={fn.__name__:i+1 for i,fn in enumerate(pages)}
    for fn in pages:
        fn(b)
    b.close()
    if "--draft" not in sys.argv:
        if len(pages)!=8:
            raise ValueError("Brief incomplete")
        shutil.copyfile(out,ROOT/"docs"/"brief.pdf")
    print("Short report",len(pages),"pages")


if __name__=="__main__":
    main()
