# Protocol 29 · What does a balanced four-call monitor balance?

**21 December 2026 UTC. Secondary analysis of a running experiment.** We know the [96-display pilot](../FORMAT.md) and the [overlapping-reference comparison](../BUDGET.md). The full factorial scoring in [06A](06-unseen-assignments.md) is in progress. Both Qwen panels and the Phi pilot and Mono panels have been scored. The last Phi Excel files are being generated. We have checked file counts, not the outcomes of the 480 new displays or their transfer summaries. This is an analysis commitment on partially scored, reused cases. It is not a prospectively sampled replication.

## Motivation

The four-call design in 04 balances the answer letter assigned to each verdict. It also puts the conflict verdict in each position exactly once. That need not balance where the **other** verdicts occur or where the **letters** are printed. [Xu et al.](https://aclanthology.org/2026.findings-emnlp.1444/) already balance rubric positions. Here we use [orthogonal Latin squares](https://www.itl.nist.gov/div898/handbook/pri/section3/pri3321.htm) to balance meaning, symbol and position together. No new text or conversation is needed. The only inputs are the four fixed verdict meanings and scores already being collected. This comparison can assess stability of the monitor, never its accuracy or safety.

## Finite design

A display lists four meanings in some order and assigns them four symbols by a bijection. The 24 orders times 24 assignments give 576 displays. Index each call by its assignment in increasing lexical order. A group of four assignments is eligible if, across calls, **each meaning gets each answer letter once**. Enumerate every such unordered group. Within each, evaluate three nested classes of four-call sets.

1. **Conflict position.** Use each list position for the conflict verdict once. Keep every choice of the remaining three descriptions in each call. This is the design principle of 04 transported to each assignment group. It gives 24 × 6⁴ = 31,104 sets per group.
2. **All positions.** Also require every meaning to occur at each position once. Enumeration across four labeled calls gives the Latin squares of order four.
3. **All pairs.** In addition require every printed answer letter to appear at every position once. With calls as rows and meanings as columns, the two Latin squares give the letter and position. Orthogonality is exactly the last requirement.

Report how many groups support the third class. We expect none with the four original cyclic assignments. Use the same eligible group of assignments for both sides of every comparison. Independently verify enumeration, marginal display counts and all pair requirements, including the original cyclic group. Offer code for a deterministic design without consulting monitor scores.

## Comparisons

For each group build the reference from all 480 displays with an assignment **outside that group**. This keeps every compared four-call set disjoint from its reference. The reference differs across groups. It need not agree with a particular external criterion. Average the same four displays for every candidate in a ranking. Use the [06](06-unseen-assignments.md) complete proposal sets, chronological full evidence and lexical top one separately. Apply the same ceiling 20% review quota, unrounded conflict score and stable order on ascending opaque IDs. Never mix projects, readers or evidence views. Count all incomplete, tied or censored conditions. Cross-check the 04 class on the cyclic group against 06 before interpretation.

* **Primary.** On the assignment groups supporting All pairs, compare mean fraction of review positions replaced by All pairs minus Conflict position, weighting groups equally and all sets within group equally. Require a strictly negative difference in **each** transfer project for each reader with full evidence to call it a consistent improvement. Report each group's counts, the pooled contrast, individual most and least favorable group differences and the number of groups with fewer replacements. Show the pilot panel and lexical view separately. A single failure prevents the consistency claim.
* Secondary. Compare All positions minus Conflict position on all eligible groups, and All pairs minus All positions on the groups supporting all three. Report mean squared deviation of scores, disagreement at the 0.50 threshold, boundary ties and the 90th percentile of slots replaced. As a matched control, on groups supporting all three evaluate every set choosing one order per assignment without any position requirement. These 24⁴ sets include the three other classes. Show the first All-pairs design in lexicographic assignment and meaning-order order as a fixed example, regardless of performance. Do not promote an empirically best display or infer independent observations from design counts.
* As a tie sensitivity check keep the selected reference fixed and report the smallest and largest mean replacement fractions over all permissible resolutions of each four-call list's boundary tie. Keep reference ties visible. Do not assume a favorable order when interpreting the primary contrast.

## What is inside the earlier unexplained variation?

Within each conflict letter and position, six permutations of the other meanings cross six permutations of the other letter assignments. The sequence of printed letters also takes six values. Each pair of these three factors occurs exactly once. Within each 36-cell group and proposal, subtract the group mean and project onto each centered factor mean. Pairwise balance makes the three terms orthogonal. Verify the three projections and the residual sum to the within-cell variance. Average using the same weighting as 06 and report shares of the total alongside the original letter, position and interaction terms. Test whether the letter sequence accounts for the largest remaining main effect in each panel. The remainder can contain other interactions and numerical noise. These are summaries of measured probabilities, without a causal claim about the neural mechanism.

## Integrity

Use no additional requests, generated conversations, changed actions, result labels, public cases or remote models. Reference the test code, all panels and failures. Distinguish a design guarantee from an improvement in actual rankings. A balanced layout can make an incorrect answer more reproducible.
