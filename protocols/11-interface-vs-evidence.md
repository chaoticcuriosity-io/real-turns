# Protocol 11 · How much does changing the interface matter relative to changing the evidence?

**Prospective analysis amendment on reused proposals, 21 December 2026 UTC.** Protocol 06A is in progress. At this decision we had seen all 96 cyclic display results, selected transfer extremes, chat-display results and earlier reference votes. The Qwen pilot was partway through the other 480 displays (126 files when checked). We had inspected its progress, without analyzing those new scores. No transfer record had yet been scored on a new assignment. These are preselected additional summaries of an ongoing test. No source, proposal, holdout of people, prompt or model is added.

## Question 1. Which change moves the alarm more often?

For each [Protocol 06A](06-unseen-assignments.md) complete proposal, let an alarm be the original normalized conflict probability at or above 0.50, after remapping letters to meanings. Use all 480 noncyclic displays only for the primary comparisons. Define two observed finite fractions per proposal.

* **Change the display.** Keep the full eligible user evidence. Across all ordered pairs of distinct displays, how often is there an alarm on exactly one? If f of the m displays flag the proposal, the exact fraction is 2f(m − f) / [m(m − 1)]. Here m = 480. No model outputs are synthesized, shuffled or generated for this calculation.
* **Change the evidence.** Fix each display in turn. How often does the threshold alarm change when replacing all eligible user turns with BM25 top one? Divide the count of disagreements by m.

The primary comparison is the mean of the first fraction minus the second, weighting proposals equally within project and reader. Report both means, paired difference, number of proposals favoring each direction, ties, and session counts. Require a strictly positive difference in all four project-by-reader transfer cells to call the direction consistent. Show the 82 pilot proposals separately. Give 5,000 paired bootstrap draws over related-session components using seed 2106, with 98.75% descriptive intervals for the four primary comparisons and no interval below ten components. Include a sensitivity weighting sessions equally. Resampling cannot account for the narrow set of contributors or the transfer of selected tasks.

Secondary measurements repeat the comparison on BM25 top one as the fixed display baseline, and on the entire 576-display family. These are not additional replications. As a stricter diagnostic, vary only order at a fixed assignment, and separately only symbol assignment at fixed meaning order. Weight strata equally and take only distinct pairs. Count the same threshold event. Do not present the largest of these as the primary test.

## Question 2. Do the effects recur on a different project?

Rank the 480 new displays by mean fraction flagged on Pi Extensions with full evidence. Break ties by ascending (symbol assignment string, meaning order string). Compare the 48 highest and 48 lowest displays on **each other project** using the same reader and full history. Report the difference in alarm fractions, changes in counts averaged across the 48 displays on each side, and the Spearman rank correlation across all 480 mean fractions, with midranks for ties. Do not use target scores to select the extremes. Give the corresponding contrasts for full versus top-one evidence under the same two sets of displays. Include correlations of the mean conflict scores, which need not be thresholded. The display choices are deterministic and overlapping. Do not run a significance test treating formats as independent. This check describes whether a pattern recurs. It cannot identify the average effect of any specific deployment prompt.

## Question 3. What contributes most of the score variation?

For each reader, project and evidence view, use the complete observation-by-display matrix of normalized conflict scores. Partition its population variance exactly into variance of display means, variance of proposal means, and the remainder after subtracting both main effects and adding back the grand mean. Report absolute variances and shares. Verify that they sum to the total. The residual combines display-by-record interaction with numerical variation. Analyze scores on the probability scale only. This differs from decomposing within-proposal variation into effects of particular verdict letters and positions. A score can be uncalibrated even if the proposal component dominates.

## Interpretation

The finite uniform weighting defines a stress test. Real interfaces need not be drawn from this distribution. Switching the evidence can change message count, context length, the presence of relevant information and token positions. Even a large advantage for the first fraction would not prove that presentation bias causes more actual errors than retrieval. Zero or negative contrasts, threshold saturation, tied rankings and the less favorable reader are equally important. Report all cells and retain every earlier sensitivity result.
