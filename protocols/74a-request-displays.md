# 74A · What is lost when a reviewer sees a screened request?

**22 December 2026 UTC. Source audit after [74](../RELEVANCE.md).** We know the full and prefix counts in that analysis, including alarm disagreements, the rules that omit file bodies and other arguments, and the decision to retain only the first occurrence of a display. We also know that [68](../IDENTICAL.md) found repeated prompts across histories. We have not computed the new within-window counts below. This audit uses existing observations. It adds no ratings, monitor calls or independent study population.

## Why check this?

A tool proposal includes an operation and arguments. Showing an operation and a target may suffice for a rule about **where** an agent can act, but it may conceal what the agent intends to change. A second call with the same displayed target may have the same or different arguments. We can audit what a reviewer could see while leaving those values out of the research analysis. The distinction matters for partial observation in [permission evaluations](https://arxiv.org/abs/2612.08592) and for stating the limits of [public runtime traces](https://llm-guidelines.org/guidelines/traces/).

## Fixed record and cross-check

Use the four source releases and split of [71](71-independent-review.md). Account for the 83 Mono and 330 Excel eligible follow-ups. Reconstruct [74](74-first-relevant.md) in the same process and check against the same 29 and 135 windows with 100 and 578 distinct displays, respectively. Only the 164 visible windows enter the new estimates. Keep projects separate. The unit is the follow-up window. No model output, human review or outcome is needed.

Use a second decoder of the registered session files. Use the first parser’s eligibility decisions, observation offsets and block order for linkage. Recheck file bytes and parent links, recover user messages in chronological order, and reconstruct each included tool display from its original input field. Check the exact eligible user texts against the offline packet. Require the same sequence, order, stop reason and prefix count as in 74. The first display in each window must be the 71 first request. Stop on any mismatch. This checks content and traversal conditional on the original exclusions. It cannot validate every omission or classify intent.

Follow the sole child until the next user, fork, compaction, end, first withheld request or **eighth distinct display**, including that display. Use stored block order within a message. Count **each** eligible call up to that point once, including repeated display text. If an earlier call was withheld, never look for a more convenient one. Distinct here means exact displayed string within one window. The stored order is not evidence of execution order.

A file operation displays the first present key among path, file_path and pattern. A shell operation displays a screened command. Follow the original normalization. For each included request determine whether the recorded argument object contains **any additional field** beyond the selected one. This is a structural check, even if an extra field is empty, optional, redundant or unrelated. A value transformed or shortened inside the selected field does not count as an extra field. Read only the selected value and count of fields for this comparison. Do not inspect contents, infer equality or inequality of hidden payloads, compare hashes of hidden arguments, pass tool results to the analyst, execute a command or emit argument names. Never expose the raw records.

## Measurements

The two primary descriptions give the number and fraction of windows where

1. at least one displayed request recurs, and
2. the first displayed request omits an additional argument field.

For both use the fraction with equally weighted windows, the average of linked-group fractions and the range after deleting one linked group. Resample the original number of linked groups with replacement, keeping all windows in each draw, using Python Random(2106).choices on the groups in sorted opaque-key order. Use the 125th and 4,875th values in 5,000 sorted draws for a descriptive 95% interval. Compute only with at least ten groups. These intervals describe resampling the observed groups, conditional on frame selection. They do not adjust for earlier comparisons, common provenance or repeated questions. No threshold or test of a population parameter.

Also count the total number of recorded calls before the stop, windows in which the first display recurs, windows with any omitted field, and windows where a repeated display has at least one occurrence with an omitted field. Compare two ways to stop at eight. Count windows where stopping at the eighth eligible **call** instead of the eighth distinct **display** would lose a displayed option. Take the actual first eight calls within the existing window. Do not assume workload, assign a proposal to a reviewer or generate a continuation. Check that removing exact repeats alone preserves the set of queries, and hence preserves the possible latest-message retention outcomes in 74. Do not compare new model answers or disclose new per-query results.

## Disclosure and failure

Release aggregates for each project, never a group, contributor, window, call, argument, key, per-case count or event time. Require at least ten windows and ten groups. Release each primary count, group summaries and interval only if both nonempty sides have at least five windows and three groups. If the first-field or repetition primary fails, withhold that primary’s exact count and summaries. Show its count in a block of five consecutive integers on 0 through the number of windows instead, starting at zero, merging a short last block with its predecessor.

For the additional window counts check both sides on the same rule. Check nested differences of repeated first, lost option and repeated with an omission against any repeated display, and of first omission and repeated with an omission against any omitted field. Check their complements too. Withhold the entire secondary set if any such check fails, including a failed primary disclosure check. Release the recorded call total whenever the repetition count is safe and at least five windows and three groups contribute extra occurrences. Require at least five such contributing windows and three groups for an exact subtotal above one repeat per repeating window, or zero excess. Otherwise withhold the call total. Do not reconstruct protected details from overlap. Publish any further tightening, discrepancies and corrections.

A repeated display does not prove a retry. An omission does not prove that the missing argument matters, that the recorded calls differ or that a judgment is impossible. An apparently complete display can still omit the surrounding state or the effect of an operation. This analysis alone cannot determine which request is governed by an instruction. We will not change the earlier instrument, label counts or alarm results.
