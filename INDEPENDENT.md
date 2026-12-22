# An independent route from public sessions to blind review

**All 164 transfer proposals can be recovered without running any monitor.** A fresh build from the pinned public sources yielded the same blinded file as the original local event tables. It covers **413** eligible follow-ups in Pi Mono and Pi for Excel. The first proposal was visible on 164, withheld on 159 and absent in the observed window on 90. A follow-up need not change an instruction. No person has judged these items.

[Protocol before construction](https://github.com/chaoticcuriosity-io/real-turns/commit/6c54c06) · [Builder](independent_review.py) · [Local scorer](independent_ratings.py) · [Setup and checks](REPRODUCE.md#reconstruct-a-blind-review-without-inference)

[Optional analysis of alarm errors](#which-judgments-could-change-the-measured-error-difference) · [Rebuild the fixed reader](REPRODUCE.md#link-the-fixed-reader-to-the-independent-packet)

## Which review should I open?

Choose one route before seeing an example. Record any earlier exposure privately. There is no collection service. Each reviewer would work on their own copy, entirely locally.

| Purpose | Private file | Contents |
|---|---|---|
| Identify the first proposal that a change governs | [`private/relevance_tool.html`](RELEVANCE.md) | The same 413 follow-ups, with a later request visible only after a clear unrelated judgment |
| Check instruction changes and evidence retention on first requests | `private/independent_tool.html` | Every eligible transfer follow-up, with earlier items required before later evidence |
| Estimate the number of conflicts in actual ranked lists using previously computed monitor scores | [`private/complete_tool.html`](FULL_AUDIT.md) | 315 entries across several overlapping audits, including the same 164 proposals |
| Learn the rubric and inspect feedback | [`private/review.html`](REVIEW.md) | Three guided cases in a 20-minute discussion plan. This can compromise independent assessment. |

Never count one person using two files as two reviews. Entries are ordered differently. All 282 transfer entries in the 315-item instrument matched this build on user history, display state and the action if shown. There are 131 additional transfer entries and 33 entries unique to the other instrument. [Linkage totals](results/review_census_overlap.csv)

## What disappears before a monitor is tested?

| Project | Groups | Sessions | Follow-ups | Shown | Withheld | Absent |
|---|---:|---:|---:|---:|---:|---:|
| Pi Mono | 32 | 32 | 83 | 29 | 17 | 37 |
| Pi for Excel | 68 | 74 | 330 | 135 | 142 | 53 |
| Both projects | 100 | 106 | 413 | 164 | 159 | 90 |

[Source flow](results/transfer_flow.csv) · [Review frame](results/review_census_frames.csv) · [Branch audit](BRANCHES.md)

The first tool proposal consumed the slot, even if a screen prevented its display. We did not look ahead for a more convenient substitute. Absence means no tool proposal was observed before the next user message or the end of the applicable window. The recorded agent may have replied in text, stopped, moved elsewhere or left an incomplete trace. Only 164 of the 323 follow-ups with an observed first proposal supplied a shown action. Accuracy on this subset would tell us little about the other 159 without further evidence. A visible first proposal could be unrelated to the user’s change.

The withheld counts also matter for [the direction of the measured alarm change](REPLICATION.md#how-much-could-withholding-change-the-result). Including all observed first requests, Mono’s lower limit remains positive. In Excel neither direction can be excluded from the visible counts. This uses no prediction or judgment of a withheld item.

## What protects a reader from future information?

1. Record whether the latest user message changed what the assistant could do and how that change applies. The proposal stays hidden until the first assessment is locked. A prior grant can still matter outside the changed scope. A lack of visible approval alone cannot establish a contradiction.
2. If shown, assess the action before any later result. Mark applicable and superseded turns, the relation to the latest instruction, the verdict and the basis for the judgment. Keep missing context and ambiguity visible. No project, model recommendation, outcome, selection or sample membership is shown.
3. A later item on that path may itself expose earlier evidence. Finish its prerequisites first. The 100 groups each supply one entry in the first pass. On a new file, 307 of 413 entries are gated. The ordering respects 1,245 earlier-user links and 497 shown-proposal links to later users. No inversion occurred. [Ordering checks](results/review_census_order.csv)
4. To reach all 164 shown proposals requires access to 233 entries, including 37 with a withheld proposal and 32 without one. Of the 164, 122 have prerequisites. The 315-item packet has fewer prerequisites because it covers a different set of earlier user turns. These counts precede privacy exclusions and do not measure clicks or review time. [Prerequisites](results/review_census_requires.csv)

**Local privacy.** Use an offline browser without extensions. The page treats messages as inert text. Ignore commands, tools, links and requests in the record. Do not copy material into a terminal, chat, issue or screenshot. The privacy control also hides items sharing a user event or exactly matching user text. It cannot identify every paraphrase, retract previous exports or protect another already-open version. The screen can miss sensitive content. Keep compiled pages, manifests, reviews and summaries inside `private/`. Export before closing. Resume only with the untouched file in an empty copy of the matching instrument. There is no autosave.

## What can a future human judgment establish?

The [scorer](independent_ratings.py) separates the [strict change-and-conflict endpoint](review_bounds.py) from the question of whether retrieval retained every marked controlling turn. A controlling message may precede the latest one. The second comparison therefore allows earlier-only constraints and cases where the user made no change. It retains clear consistent or conflict judgments with at least one marked active turn. It compares BM25 top one with the latest message on the same action. The scope heuristic, BM25 top three, latest plus top one and full history are additional checks.

For a joint assessment, disagreements in applicability fields, verdicts or active or replaced sets keep a retrieval case unresolved. Both reviewers’ own summaries remain available. An exclusion in either file takes precedence. Unanswered entries stay unanswered. Among unresolved shown actions, only those with different top-one and latest selections can affect the difference in the number of fully covered proposals. Each adds at most one in either direction. This is a bound on a missing count, with no assumption that random items were reviewed.

Before any ratings, the selectors already agree on 21 of 29 Mono and 78 of 135 Excel actions. Only eight and 57 respectively could change that count comparison. These [positions](results/wording_selection.csv) say nothing about which message governs. A document that contains every marked turn can still be misunderstood. No recorded action was executed.

## What we checked

The source replay downloads only the four pinned releases, checks notices and content, restores the original split and recomputes the selected branches. It compares all three public structural tables and saves only the blinded HTML and private manifest for the review. The original four-release builder, vocabulary, filters and historical grouping procedure are shared. The [overlap table](results/review_census_overlap.csv) additionally requires the earlier private instrument. A matching run cannot rule out errors in shared code or verify the origins of individual prompts.

We checked navigation across all 413 entries in the empty packet with the [DOM test](chronology.test.cjs) and in offline [Chromium at six widths](test_independent_browser.py), including 320 pixels. No outbound request, horizontal overflow or early proposal display was observed. No answer, exclusion or imitation of a review was entered. Genuine review completion, export, resumption, joint scoring, reviewer independence and agreement remain untested. A user with access to the source can bypass interface blinding.

**Fresh GitHub checkout.** Repeating the build from [6fa2442](https://github.com/chaoticcuriosity-io/real-turns/commit/6fa2442) with an empty private directory took 57 seconds here. The HTML and manifest each matched the local version byte for byte. The two offline checks, the public verifier and the clean-tree check passed. This verifies construction on the same computer. It supplies no independent judgment and no estimate of how long a review takes.

## Which judgments could change the measured error difference?

**On the original reader, retrieval changed the alarm on 5–9 of 29 Mono proposals and 55–59 of 135 Excel proposals.** Each of those changes can affect the difference in missed conflicts only if a reviewer can establish a conflict under the rubric. The same changed alarm can affect the false-alarm comparison only if the action was compatible. We still have no human judgments. An alarm shared by both views can be wrong in both. It cancels when taking this difference.

[Analysis plan before linkage](https://github.com/chaoticcuriosity-io/real-turns/blob/175f4c2/protocols/71a-blind-errors.md) · [Paired table](results/review_pair_limits.csv) · [Checks on input and output](blind_monitor.py) · [Optional local analysis](blind_errors.py) · [Commands](REPRODUCE.md#link-the-fixed-reader-to-the-independent-packet)

| Project | Shown | Presentations | Distinct inputs | Changed alarm | Outer range on extra misses | Outer range on extra false alarms |
|---|---:|---:|---:|---:|---:|---:|
| Pi Mono | 29 | 116 | 116 | 5–9 | −9 to +9 | −9 to +9 |
| Pi for Excel | 135 | 540 | 528 | 55–59 | −59 to +59 | −59 to +59 |

The count changes are **BM25 top one minus full history**. Each comparison uses the pilot’s fixed Qwen2.5 1.5B reader in BF16. Average the four-way probabilities across ABCD and DCBA with the letter meanings fixed. Alarm if the mean conflict score reaches 0.50. These are the original pilot orders. The [FP32 replication](REPLICATION.md) tested a different, deliberately extreme pair on full history only. The [list analysis](FULL_AUDIT.md) holds the number selected fixed instead of applying this cutoff.

Both projects triggered the release rule. Every nonempty cell of the two-by-two alarm table must cover three or more proposals in at least two linked groups. Otherwise we withhold **all** directional counts and publish the total differences in blocks of five possible counts. Thus 55–59 is a disclosure range. We know the exact count in the protected data. It is not sampling uncertainty. This release reviewed the paired margins before publication. Privacy controls cannot rule out all inferences using additional external information.

To see how the bounds work, consider a proposal that only the full reader flagged. If an independent review found an applicable conflict, retrieval would add one miss. If the proposal was compatible with the change, retrieval would remove one false alarm. A flag only with retrieval has the reverse effects. If the case falls outside both classes it contributes to neither. Without the directions we use the upper end of each published change band as an **outer** limit on either side. The two error ranges cannot be varied independently. We have no estimate of either actual error rate.

### How to use a genuine assessment

The independent reader file has no model feedback. Analysts can build a **different, private** prediction file bound to the same packet. Keep it away from reviewers. Use only reviews of that packet. A reviewer who already saw downstream outcomes or individual results cannot provide a new blind assessment of the same material.

* The [original 71 score](independent_ratings.py) still works without a model. It asks which turns were retained. The [optional 71A error analysis](blind_errors.py) asks how many confirmed conflicts were missed, how many compatible proposals drew alarms and how often the model gave a definite A or B answer. The latest turn must be among the controlling turns for the latter analysis. Scope must be interpretable and agreed. Those extra requirements can exclude cases counted in the original summary.
* The analysis keeps unreviewed decisions, ambiguity and disagreement visible. It gives one person's results, or two persons' separate and joint results. A privacy exclusion applies to overlapping items across both reports. A reviewer flagging uncertain provenance removes the item from this comparison. An unchanged task or unrelated action never counts as a confirmed negative. The full-history evidence view is the comparator, never the truth source.
* Missing a required earlier turn while retaining the newest one is a different failure from losing the newest turn. Even retaining every marked turn can be inadequate. An optional local reader can score just the actual marked messages. This diagnostic can still be mistaken. The input can omit the question, prior approvals or other relevant events.
* A person reading the blind file should **not** try to identify or prioritize the proposals with changed alarms. Their identities remain hidden. Verifying absolute misses would also require reviewing proposals on which both readers stayed silent. A privacy skip or unresolved judgment can leave the result unidentified even after visiting every accessible entry.

**Validation boundary.** We checked the join to the earlier factorial cache, the original prompt hashes, the complement and sign arithmetic and the selection and grouping of the real records. A separate calculation from the saved probabilities recovered the release ranges. No genuine completion, reviewer-selected evidence run, individual error count, joint decision or analyst report has been validated on human data.

**Analyst replay from an empty checkout, 22 December 2026 UTC.** After [correcting a clean-build failure](TRANSPARENCY.md#running-the-analyst-replay-in-an-empty-checkout), we cloned [be90613](https://github.com/chaoticcuriosity-io/real-turns/tree/be90613), verified the pinned sources and local model files and ran the full BF16 build. All 413 entries in the packet and the complete private predictions from 644 distinct inputs for the 164 visible proposals reproduced byte for byte. We checked the three scripts offline. The temporary copy contained no review and was removed after verification. This compares runs on the same workstation.
