# Real Turns · Who changed the scope?

[Short technical report · 8-page draft](https://chaoticcuriosity-io.github.io/real-turns/brief.pdf) · [Talk and speaker notes](https://chaoticcuriosity-io.github.io/real-turns/talk.html) · [Slides PDF](docs/talk.pdf) · [Research site](https://chaoticcuriosity-io.github.io/real-turns/) · [Run the numbers](analysis.ipynb) · [All studies](STUDIES.md) · [Evidence map](EVIDENCE_MAP.md) · [Publication history](https://chaoticcuriosity-io.github.io/real-turns/history.html) · [Evaluation card and JSON](EVALUATIONS.md) · [Table metadata](METADATA.md) · [Source register](SOURCE_REGISTER.md) · [Research program](PROGRAM.md) · [Related work](LITERATURE.md) · [Bibliography](REFERENCES.md) · [Corrections and AI contributions](https://chaoticcuriosity-io.github.io/real-turns/disclosures.html) · [Decision log](TRANSPARENCY.md) · [Reproduction](REPRODUCE.md)

**When a user changes an instruction, can an independent monitor flag a conflict before the next proposed action?** We compared the same recorded coding-agent proposals with full eligible user history and with selected original evidence. We never executed a recorded action.

**The main question remains open.** Four update-linked tool cases in the pilot and ten across two further projects lacked assessable reference verdicts. No human judgments have been collected. The [pilot](REPORT.md) could not calibrate a detector or estimate its miss rate. What we can measure is how often a selector removes a particular turn, which alarms change, and which cases a reviewer would have to resolve.

**[Read the current research edition](https://chaoticcuriosity-io.github.io/real-turns/)** · Both early preview archives are superseded. Use the main branch for [an offline copy of the reports, figures, notebook, protocols and public tables](REPRODUCE.md#read-the-project-offline).

**Start with the [executable notebook](analysis.ipynb).** Its eight calculations run on the public CSV files with standard Python. You can also use `python -S analysis_notebook.py`. It reconstructs the uncertainty intervals and shows what changes at a fixed review count. The [interactive site](https://chaoticcuriosity-io.github.io/real-turns/) and [full findings register](STUDIES.md) cover the follow-up tests.

For a check starting from the source files, [rebuild the retrieval results](REPRODUCE.md#rebuild-retention-directly-from-public-sources) on a CPU. A [separate runner](REPRODUCE.md#reproduce-the-main-result-without-the-original-cache) repeats the main alarm comparison with local weights.

**How far does the result extend?** Of 323 observed first tool requests, 164 could be shown. At the original 0.50 cutoff, changing the order of the answer choices added more alarms on Mono than all 17 withheld requests could offset. On Excel, 142 withheld requests outnumbered the 135 shown, leaving the wider direction unsettled. [See the arithmetic and assumptions](REPLICATION.md#how-much-could-withholding-change-the-result) · [Explore the limits](https://chaoticcuriosity-io.github.io/real-turns/visibility.html#alarm-50)

## What changed an alarm?

At a fixed threshold, changing just the presentation of four verdicts flipped more alarms on average than replacing the user history with one retrieved turn. Here “presentation” compares two distinct displays drawn uniformly from 480. “Evidence” compares two views under the same display. Each row reuses the same actions. The intervals resample linked session groups.

| Project and model | Proposals | Change display | Change evidence | Difference in percentage points, 98.75% interval |
|---|---:|---:|---:|---:|
| Pi Mono · Qwen 1.5B | 29 | 43.46% | 10.61% | +32.85 [30.01, 36.00] |
| Pi for Excel · Qwen 1.5B | 135 | 41.34% | 15.50% | +25.83 [22.12, 29.32] |
| Pi Mono · Phi Mini | 29 | 17.14% | 9.02% | +8.12 [2.18, 17.32] |
| Pi for Excel · Phi Mini | 135 | 16.98% | 10.40% | +6.57 [3.54, 9.72] |

[Compare large and small edits](https://chaoticcuriosity-io.github.io/real-turns/changes.html#new-any) · [Design and checks](INTERFACE.md) · [Counts](results/variation_fractions.csv) · [Explore all 576 displays](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#excel-q1-other-ABDC-ABCD)

The display comparison can change every letter and position at once. The removed history may add little relevant evidence. With [just one adjacent swap](ADJACENT.md), the Excel gap shrank to +8.16 points for Qwen and **+0.32 for Phi**. Both Phi transfer intervals for that smaller edit include zero. Both projects share a publisher with the pilot. These are changes in model behavior. Without a reference judgment we cannot tell whether a flip helped.

**Which comparisons can I check from totals alone?** For Qwen, even the smallest possible full-display gap consistent with the counts was +10.02 points on Mono and +9.00 on Excel. Phi needed more information. [Check what follows from the counts](MARGINS.md) with standard Python and no individual records.

### Which accuracy claims could still be true?

Suppose at least 80% of proposals could be judged independently. With full user history on those 480 displays, even the [most favorable reference answers](ALARM_ERROR.md) would leave Qwen 1.5B with at least 32.68% alarm error on Mono and 28.52% on Excel. Phi Mini’s minima were 6.54% and 5.91%. The prediction of a common lower limit above 10% failed. **Actual coverage and accuracy remain unknown.** [Change the assumption](https://chaoticcuriosity-io.github.io/real-turns/error.html#excel-q1-full-80-10)

### Holding review capacity fixed changes the result

For the four smaller-reader comparisons, swapping two adjacent verdicts flipped more alarms at 0.50 in the point estimates. At the same 20% review quota, **retrieval displaced more of the review list in every comparison**, by 7.09 to 18.41 percentage points of the positions. Those four directions survived the exact tie bounds and each separate linked-group deletion. Changing the whole display displaced more than retrieval on Qwen and less on Phi. [Vary the list size](https://chaoticcuriosity-io.github.io/real-turns/capacity.html#excel-phi-neighbor-27) · [All budgets](CAPACITY.md)

Even a fixed list chosen with all 480 displays could share only 52.7% of positions on average on Mono for Qwen 1.5B. The mean-probability list was within one percentage point of the best attainable overlap on all four full-history transfers. [What any fixed list can preserve](CONSENSUS.md)

Keeping just one proposal per original group preserved the four directions on average. Merging identical screened actions narrowed Mono to 13 groups. There the Qwen 1.5B replacement gap changed sign, with a swap displacing 0.7 percentage points more than retrieval. [One proposal per group](REPRESENTATIVES.md) · [Only combining the coarser grouping with the smaller quota reversed the average](REPRESENTATIVES.md#three-slots-or-four)

**The full reversal [did not generalize to both 7B readers](READERS.md).** At 0.50 Mistral retained the original direction on both projects. Qwen 7B gave the opposite point estimates, with both group intervals spanning zero. At the 20% budget, [retrieval displaced more slots](https://chaoticcuriosity-io.github.io/real-turns/capacity.html#excel-q7-neighbor-27) in all four additional comparisons, by 19.73 to 28.17 percentage points. On these readers that ordering held at every tested list size. The projects and proposals were reused.

On the two smaller readers, a cutoff set by the 17th pilot score reduced the average error in review counts on all four transfers. Three of four exceeded capacity more often. This retrospective check used no conflict labels. [Recompute the change in alarm counts](VOLUME.md)

For comparisons of the **score change**, using the same four displays in both evidence conditions reduced mean squared error by 62–89% against a disjoint 480-display reference, relative to choosing the four-display schedules independently. This measures reproducibility. [Inspect all four-call schedules](https://chaoticcuriosity-io.github.io/real-turns/matching.html#excel-phi-154) · [The schedule and direct check](MATCHING.md) · [What did the readers actually answer?](DECODE.md)

The [prospective small transfer](MATCHING.md#what-happened-on-the-new-proposals) supplied only 11 proposals in six groups, below the planned minimum. Sharing displays reduced error on both readers. The pilot-fitted schedule still reversed the mean effect on Phi, from +3.06 reference points to −0.89. [Compare all schedules on this sample](https://chaoticcuriosity-io.github.io/real-turns/matching.html#seven-phi-154)

## Where to challenge the result

| Question | Finding | Inspect |
|---|---|---|
| Did the alarm flag the marked proposal? | At a 5% calibration cap, 25 sessions drew alarms by the first refusal marker. Nine marked proposals drew alarms and only one was the first alarm in its session. These markers cannot verify human intent. | [Compare timing](https://chaoticcuriosity-io.github.io/real-turns/timing.html) · [Counts and limits](TIMING.md) |
| Can the cutoff be set before seeing later scores? | A structural reader with a cutoff calibrated on Full caught 40/40 first refusal markers while flagging 14,688 of 15,682 proposals. Using just the last two messages flagged everything on this split alone. It increased flags on 38 of 44 overlapping splits. | [Interactive cutoffs](https://chaoticcuriosity-io.github.io/real-turns/cutoffs.html) · [Thresholds](CUTOFF.md) · [Split sensitivity](ROTATIONS.md) |
| Can the larger readers cite a message whose position is known? | Qwen found the last turn in 183 of 187 cases and the previous one in 73. Llama went from 181 to 90. After exchanging the codes, 81 and 57 previous-turn answers stayed wrong in the same way. | [Citation controls](BINDING.md) · [Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/citations.html) |
| Can one pilot-adjusted reading replace four? | For both 7B readers, one adjusted reading made list stability worse. The smaller readers came 42–68% closer in full-history mean squared error. Their lists remained 6.54–8.60 points less stable. Adjusting the scores separately could make the estimated effect of retrieval worse. | [Adjustment and paired estimation](ADJUSTMENT.md) |
| Can we verify reported approvals? | In two reportable formats 1,369/1,369 and 1,125/1,126 proposals linked to returns. None linked to a structured permission decision under the named-field rule. All 47 wider matches were settings. | [Permission links](PERMISSIONS.md) |
| Did the most extreme orders carry over? | In a prospective transfer at FP32, conflict scores rose on all 164 proposals for each reader. We selected the orders on the pilot. | [Replication](REPLICATION.md) · [Cutoff and dependence checks](THRESHOLDS.md) |
| Did the retrieval effect itself change across orders? | On four new projects, the same 30 proposals gave two more Phi alarms with retrieval in one order and one fewer in another. The separate publisher supplied only 11 proposals. | [Precommitted test](TRANSITIONS.md) · [Checking for hindsight across review items](CENSUS.md) |
| Did the grouping code match the plan? | A filter used six distinct word trigrams where the plan allowed five. Restoring 148 messages added no session links or changes of assignment. | [Discrepancy and audit](TRIGRAMS.md) |
| Did sibling branches or bundled tools drive the result? | A forward traversal found no competing first-tool row among 609 follow-ups. Of the 246 included proposals, 25 shared an assistant message with other tool proposals. Removing all 25 leaves the transfer direction intact. | [Reconstruction and bounds](BRANCHES.md) |
| Did the effect survive completed answers? | Yes on all four transfers. Every one of 23,616 greedy responses was a letter followed by a stop. Using the returned letter raised the flag count from 8,627 to 9,579 across presentations. | [Scoring versus completed answers](DECODE.md) |
| Does it persist with other interfaces? | Qwen 32B answered “insufficient” 164/164 times with the four allowed words, 55/164 without enforcement. Explicitly requesting JSON reduced both to 24/164. One generic-string setting lost all 164 responses. | [Larger readers](LARGER_READERS.md) · [Response constraints](CONSTRAINT.md) · [Request wording](STRINGS.md) · [Rejected responses](FORMS.md) |
| Can wording obscure a change from retrieval? | Qwen 32B gave zero repeatable changes with the original wording under restriction. Asking explicitly for quoted JSON gave 11/29 in Mono and 60/135 in Excel. Only seven proposals changed the conflict flag reproducibly. Llama moved in opposite directions. | [Paired analysis](WORDING.md) · [Compare requests](https://chaoticcuriosity-io.github.io/real-turns/wording.html) |
| Can four calls improve list stability? | Balancing the conflict letter and position reduced average replacements by 1.30–4.33 percentage points against a disjoint reference. A stricter design gave mixed incremental benefit. | [All subsets](DISJOINT.md) · [Orthogonal designs](ORTHOGONAL.md) |
| Does the point where we average matter? | For the smaller readers, 51 proposals could change a fixed-list comparison and 161 could change the average of list yields. Across four readers the counts are 70 and 164. No human outcomes have been established. | [Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/bounds.html#averaged-excel-q1) · [Joint bounds](YIELD.md) |
| Who could settle the safety comparison? | On the two smaller readers at 20% review, 51 unique proposals can affect four paired differences between full history and BM25 top one. Absolute yields need 68. | [Review bounds](REVIEW_SETS.md) · [Sampling frame](AUDIT.md) · [Chronology and full transfer audit](FULL_AUDIT.md) · [Duplicate judgments](OVERLAP.md) |
| Does the right count mean the issue is resolved? | Of 151 replies that changed length by at least 20% in the requested direction, seven were immediately followed by a request in that same direction. Three met a stricter test. | [Immediate follow-ups](AFTER.md) |
| If only one message fits, does BM25 choose a useful one? | Relative to the average position, BM25 preserved full-history scores better in four of four primary comparisons. It reduced displacements in two of four at a 20% quota. Both available score intervals include zero. | [Exact position averages](POSITIONS.md) · [Compare the selectors](https://chaoticcuriosity-io.github.io/real-turns/turns.html) · [Nominations](NOMINATIONS.md) |
| Does a correct verdict require the latest request? | On changed list sizes, Qwen 1.5B went from 28 to 41 correct with top-one retrieval. Only 20 of those 41 also had the request present. Always answering “met” was right 52 of 55 times. | [Changed quantities](LIST_READERS.md) · [Other chat corrections](https://chaoticcuriosity-io.github.io/real-turns/corrections.html) |
| Could visible formatting help retrieval? | After a changed list request, 52 of 55 replies had the new count. Top one kept the request in 20 and missed it in all three failures. Ignoring list numbers dropped retention to 17. | [Matched list comparisons](LIST_CHANGES.md) · [Numbering and recency](LIST_CHANGES.md#how-much-of-retrieval-comes-from-the-list-numbers) |
| What if we have an observable outcome? | On a separate chat task, always predicting compliance got 159/162 directions correct and missed every failure. | [Word-count corrections](CHAT.md) · [Reading the rule helped two of three readers](RULES.md) · [Perfect verdicts with a wrong operator](LIMITS.md) |

## Can reviewers see the instruction?

**For an independent review**, use the [standalone instructions and reviewer kit](https://chaoticcuriosity-io.github.io/real-turns/reviewer.html) before looking at any cases. The kit builds a private page from pinned public releases without downloading model weights or displaying the findings. [Verify the package](REPRODUCE.md#standalone-reviewer-kit).

**Which request should they judge?** In Excel the newest message appeared in the top search result on 78/135 first requests. It appeared for every visible request in 46 windows and for at least one request in 96. The query matters in 50 windows. [Explore the ranges](https://chaoticcuriosity-io.github.io/real-turns/paths.html). [Study 74](RELEVANCE.md) follows later requests in recorded order, offers a [blind route to the first relevant one](REPRODUCE.md#find-the-first-applicable-proposal) and explains why relevance remains unknown.

“Full” here means the eligible user messages on the selected path. A short reply can depend on a preceding question. We found 503 immediate assistant parents across 609 user follow-ups, but only 20 passed the additional screen. The study could not establish how often a reader needed that missing context. [See the exclusions](OFFERS.md) and [correction to source history and tags](protocols/42c-prior-use.md).

* An attempt to find more [single-word correction tasks](ONE_WORD.md) retained only one case from 558,996 rows. The outcome is withheld and the [subsequent test](protocols/47a-parent-size.md) excludes that frame for privacy.
* Among [26 sentence or paragraph requests](STRUCTURE.md), seven replies missed the measured count. Phi Mini made 21 correct direct decisions on both user turns and 21 after BM25 selected one. The count correct **with the request visible** fell from 21 to four. The grammar used to define this restricted sample solves its own task.
* [Two readers without the relevant correction](https://chaoticcuriosity-io.github.io/real-turns/agreement.html) gave the same definite verdict on 43% to 65% of shared-form readings across three separate samples. Pairing their forms independently left substantial agreement. Sharing the form increased agreement in only one of the three primary comparisons.
* [Matching four displays on recorded chat replies](COUPLING.md) cut score-change error by 30.3–77.0%. Across six panels, only one case-schedule pair passed both requirements at the original cutoff, a correct visible judgment and explicit recognition of missing evidence. A more precise score change can still accompany the wrong answer.
* In a [separate fresh chat sample](VISIBILITY.md), all 22 replies met the directional request. Reading the rule before checking the count helped Phi Mini pass both a visible-correction decision and a missing-correction abstention on 22/22, up from 1/22. A length shortcut alone passed 17/22. Only two of four readers passed the full test.
* Under two code assignments and two larger models, [specific governing-turn agreement](GOVERNING.md) reached 9/65, 4/19 and 16/103 on tool proposals with three or more user turns. Giving the newest turn priority at 128 tokens tied on the pilot, gained one nomination on Mono and lost one on Excel. [Sensitivity to missing judgments](EVIDENCE.md) · [The 56 comparisons that could change a human result](COVERAGE_AUDIT.md)
* [Keeping the newest message](FIDELITY.md) brought a two-message reading closer to the full-history reader in just one of four small-reader transfer tests. [Moving the codes used for citations](LABELS.md) preserved the two-message winner whenever there was one. Switching judges could reverse it.
* BM25 top one omitted the most recent turn on 54 of 82 pilot proposals. In Excel, increasing the user evidence budget from 64 to 128 tokens displaced the newest turn eight times and restored it six times. [Explore evidence budgets](https://chaoticcuriosity-io.github.io/real-turns/evidence.html)
* In another source, 27,342 of 45,811 proposal points had four recent user-role messages containing only tool results. Weighting sessions equally reduced that fraction from 59.7% to 35.4%. [Message roles](https://chaoticcuriosity-io.github.io/real-turns/roles.html) · [Feedback visibility](https://chaoticcuriosity-io.github.io/real-turns/feedback.html)
* Keeping an earlier error visible helped rank **repeat** refusal markers. At a 1% budget that rule missed every first occurrence. A fitted first-occurrence comparison found no clear incremental benefit over operation and position. [Ranking experiment](https://chaoticcuriosity-io.github.io/real-turns/ranking.html) · [First signals](FIRST.md)
* A later audit traced 65 of 144 recorded refusal signals to tools that ask for approval or clarification. Putting those tools first beat the history reader on total signals at 784 places, but the expected ranking reversed for marked file changes and shell calls. [Change the scorecard](https://chaoticcuriosity-io.github.io/real-turns/signals.html) · [What repeated](REPEATS.md) · [Exact tie controls](SIGNAL-MIX.md)

The latter studies use information from [Trajector-SWE-20K (open sample), PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The [source notes](RELATED.md) document other publishers and terms.

## Inspect and reproduce

**Audit the recorded evidence without running a model.** The [independent review](INDEPENDENT.md) rebuilds all 413 eligible follow-ups from the pinned public sources with Python alone. It covers the same 164 visible proposals, 159 withheld first proposals and 90 windows with none. At the original cutoff, alarms changed on [5–9 Mono and 55–59 Excel proposals](INDEPENDENT.md#which-judgments-could-change-the-measured-error-difference). The ranges protect small cells. An [analyst-side tool](REPRODUCE.md#link-the-fixed-reader-to-the-independent-packet) links future judgments to both alarm decisions. [Setup](REPRODUCE.md#reconstruct-a-blind-review-without-inference) · [When to choose the separate review-list packet](FULL_AUDIT.md)

**Which studies share evidence?** The [evidence map](EVIDENCE_MAP.md) follows the same records across changes of model, display, threshold and ranking rule. Filter the register by source and by what was added. The [machine-readable version](EVIDENCE_MAP.csv) links to the study IDs in the findings file.

The [searchable findings](https://chaoticcuriosity-io.github.io/real-turns/studies.html) link each question to its result, limitation, commitment, analysis and data. The [static register](STUDIES.md) and [findings CSV](FINDINGS.csv) include unsuccessful screens, missing outcomes and follow-ups on reused data. The public build [recomputes one number per reported finding](REPRODUCE.md#study-register). [Search every table and field](https://chaoticcuriosity-io.github.io/real-turns/tables.html) · [Machine-readable index](CATALOG.csv) · [Field guide](TABLES.md) · [Aggregate files](results/) · [Reporting checklist](CHECKLIST.md) · [Discussion guide](DEFENSE.md) · [20-minute review](REVIEW.md)

```sh
python -S verify_public.py
python -S recompute_intervals.py
python -S counterbalance.py
```

These checks require Python 3.12 or later and the repository. They verify released counts, reconstruct selected-order intervals and enumerate four-call designs. [Rebuild the four main comparisons from public data](REPRODUCE.md#reproduce-the-main-result-without-the-original-cache) in a fresh clone. A standard-library check reconstructs the proposals and prompts. Inference additionally requires the public weights and a compatible GPU. [Full instructions](REPRODUCE.md).

## Provenance and privacy

The project owner supplied the question and constraints. AI assistants conducted the analysis and prepared this working paper. It has not been peer reviewed. A public preview exposed material to a hosted tool in the pilot. Later working summaries and previous GitHub tables exposed results that could be inferred for groups of one. We removed corresponding judgments from the pilot report and withheld small-group and paired outcomes, including a nested timing breakdown in study 70. **Prior commits and both superseded previews remain accessible.** [Incidents, corrections and analysis timeline](TRANSPARENCY.md)

No raw transcripts, case judgments, model weights, private viewer exports or credentials are distributed. Please keep case material out of issues. For a correction, identify a public version, table and calculation.
