# 69 · Does putting back the newest message help the reader?

**22 December 2026 UTC.** The [input equality study](../IDENTICAL.md) found that adding the newest message removed a finite obstacle to matching the full-history reader in all reportable comparisons so far. That only says that *some* deterministic rule could reproduce the answers. Does the measured reader do better with the added message, and could a different second message accomplish as much?

We have seen [two-message distances](../FIDELITY.md) under 16 balanced cyclic displays and their controls, [retrieval losses](../REPORT.md), small-reader alarm comparisons and the first set of reconstruction limits. We know which positions the original policies choose and the number of distinct prompts. The [7B grids](44-reader-transfer.md) are in progress. We have not examined partial grids or the noncyclic readings of either two-message input in this experiment. There is no new independent sample. The target is behavior with full eligible user evidence, **never an independent reference for authorization**.

## Real proposals and evidence

Take the 246 proposals in [44](44-reader-transfer.md). The one-message selector is the original [BM25 implementation](../monitor.py) with its fixed latest-first tie rule. At exactly 119 proposals it omits the newest eligible user position. There are 54 on Extensions, eight on Mono and 57 on Excel. For 6, 2 and 7 of these respectively, the history consists of only two messages. Adding the missing message there recovers full history by construction. Exclude those 15 from the comparison. If top one already selects the latest message then the repair would change nothing. These 127 cases have no bearing on the conditional test.

**Measure all 104 other proposals**, including cases where the latest message may have nothing to do with authorization. The projects contribute 48, 6 and 50. No review label enters the selection. Within every comparison use the same candidate action, model, judging instructions, display and original evidence in chronological order. No tool action is executed. Do not change any user content, use adjacent branches or show a later outcome, case identifier, position indicator, selection policy or any judgment to a reader.

| View | Original user messages |
|---|---|
| Full | Entire eligible history |
| One | Highest lexical score |
| Add latest | Same first choice and the newest user message |
| Add second | Same first choice and the other highest lexical match |

Add latest and Add second use the same number of turns. Their token counts may differ. They choose different positions on 33, 5 and 18 proposals. All four inputs already occur in the earlier [two-message design](22-reader-fidelity.md). Verify the view definitions against that study. The difference here is **what happens specifically when lexical retrieval has omitted the latest turn**, using alarms under individually matched displays.

## New scoring before any new comparisons

Use four pinned local readers, Qwen 1.5B, Phi Mini, Qwen 7B and Mistral 7B, with the [existing BF16 setup](../infer.py). Require verified snapshots, four single-token answer letters with the original separator convention and the same 3,072-token cap. Apply all 20 noncyclic assignments and all 24 meaning orders. Five blocks of 96 as in [44](44-reader-transfer.md). No changes to mappings or thresholds. Remap the four restricted probabilities back to the verdicts and use the conflict fraction ≥0.50 as the alarm. Keep finite vectors at top-token ties.

Rescore **all four views together** afresh on the workstation, de-duplicating only byte-identical inputs within each project, model and display. Use the same sorting, batching, error checks and content-addressed resume rules. There are 416 logical presentations and 331 distinct requests per model per display, or 798,720 presentations and 635,520 distinct requests in total. Confirm inputs against previous full and top-one keys. The scoring cache is separate from previous runs. Check and report any changes in the earlier readings due to repetition or batch composition. Use the fresh results even if they weaken agreement. Keep response data in the private workspace.

Analyze only complete new panels when all four readers have finished. Never inspect interim effects or choose a block by its outcomes. Report coverage, any invalids, prompt lengths, tokens, choice mass, boundary ties and first-choice ties by project and reader. Never truncate or fill in a score. If a panel is incomplete, halt the main comparison and report availability. No substitution of a different reader or display subset. Use the earlier [offline verification](../REPRODUCE.md) on every overlap.

## Primary comparison

Keep the same 480 individual displays, with equal weights. For each proposal count how often its alarm differs from Full with One, and how often with Add latest. Subtract the latter from the former. A positive difference is a **reduction in disagreement**. Show both the changes toward the full reading and changes away. Count each proposal equally within project. Report counts, denominators and percentage points.

**The primary prediction is a reduction of at least two percentage points for each of the four readers on Excel.** Two points equals one full proposal out of 50, averaged over displays. This threshold is illustrative. We fixed the single transfer with 50 opportunities as primary on seeing the eligibility counts. Mono has only six. Retain the two much smaller and development comparisons separately. No pooling or new effect threshold. Distinguish passing this point criterion from evidence about the direction across task groups. A change to an incorrect full-history judgment can be undesirable.

Compute the mean weighting linked groups equally and the range of case-weighted changes when deleting one original linked group at a time, retaining only remaining proposals. When at least ten such groups contribute, give descriptive paired 98.75% percentile intervals conditional on display family. Use 20,000 group draws with replacement, resampling all proposals in a group together and keeping every matched display. Seed 2106, Python random.Random.choices in sorted group order, one-based ordered endpoints 125 and 19,875. The four primary intervals use the same draws on the same proposals. No test of population safety or multiple-study significance.

## Controls to report in either direction

1. Repeat the calculation for adding the second lexical match, then compare the two additions directly. A **recency-specific** advantage requires strictly fewer mismatches under Add latest than under Add second on all four Excel readers. This is a separate condition. Do not count merely adding a second turn as evidence for preferring the latest one. Include the number of disagreements when the two additions differ by position. Use algebra on the paired net changes to verify the direct calculation.
2. For each project, reader and contrast, give the count of displays for which each policy is closer or they tie, without disclosing which displays. Compute how often disagreement remains after averaging the restricted scores first and thresholding once. Do not use that latter count to rescue the test of individual displays.
3. Report the average absolute and squared differences in conflict score compared with Full. Give the average recorded input tokens by view. Do not interpret an equal number of user messages as an equal-token budget.
4. Use the earlier saved Full and One readings of these same cases under the same 480 displays as a repeat check. Give total absolutes, maxima and changes of alarm status for both views. Report how much the primary contrast would shift if the original two readings were used with these new additions. A different mapping, changed material or unhashed inputs must fail the check.
5. Publish project and reader aggregates only. Require a minimum of five proposals from three linked groups before releasing any result. Suppress singleton outcome cells and use complementary suppression on related counts, including the control using averaged scores. Separate disclosure of computational reliability from model decisions. Retain failures and missingness. No per-display prompt, position, identity, case or review record. No new human judgments.
