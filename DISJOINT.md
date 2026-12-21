# Do four calls approximate a different set of displays?

**Yes on average, by a small amount.** For both tested readers in each transfer project, balancing four answer displays gave a review list closer to a reference built from the other 480 displays. Relative to four unrestricted displays, the mean reduction in replaced positions ranged from **1.30 to 4.33 percentage points**. This test concerns reproducibility of the list. No one has verified whether it finds more conflicts.

[Plan](protocols/06-unseen-assignments.md) · [Prior reference with overlap](BUDGET.md) · [Reader](complete_menu.py) · [Analysis](menu_analysis.py) · [Explore the 576 displays](https://chaoticcuriosity-io.github.io/real-turns/explorer.html)

## A reference the four calls cannot contain

The original test compared four calls to a 96-display average containing those calls. For the new comparison, the four calls still come from that initial pool. Every reference call comes from a **different mapping of answers to letters**. Each of the 24 orders of the four meanings crosses 24 bijective assignments of the letters. Four assignments were cyclic rotations in the original panel. The other 20 assignments yield 480 new displays. No recorded conversation, action or evidence view changes between the compared assignments.

A four-call set applies the same four displays to every proposal in its list. Average their normalized conflict scores and take the top ceiling 20%, breaking exact ties by ascending opaque ID. A replacement is a proposal in the reference list that is missing from the shorter procedure's list. We enumerated all 31,104 sets with one of each conflict letter and one of each conflict position, and all 3,321,960 unrestricted sets without replacement. The latter include the balanced sets. Subsets are dependent and describe the measured panel exactly. They do not increase the number of observations.

| Full history | Review positions | Balanced mean replaced | Unrestricted mean | Change in percentage points | 90th percentile, balanced / unrestricted |
|---|---:|---:|---:|---:|---:|
| Extensions · Qwen 1.5B | 17 | 3.986 | 4.725 | −4.35 | 6 / 7 |
| Extensions · Phi Mini | 17 | 3.034 | 3.395 | −2.12 | 5 / 6 |
| Mono · Qwen 1.5B | 6 | 1.596 | 1.853 | −4.27 | 3 / 3 |
| Mono · Phi Mini | 6 | 0.939 | 1.016 | −1.30 | 2 / 2 |
| Excel · Qwen 1.5B | 27 | 5.463 | 6.631 | −4.33 | 8 / 10 |
| Excel · Phi Mini | 27 | 5.713 | 6.257 | −2.01 | 9 / 9 |

[Every design, threshold disagreement and score error](results/menu_policies.csv) · [Contrasts](results/menu_contrast.csv). The four transfer rows meet the planned criterion. Both projects share the pilot publisher. The secondary BM25 top-one view also favored balance on average in every panel. No full-history balanced list had a cutoff tie. On Excel, the canonical display alone replaced only three Phi positions, as did the canonical and reverse pair. A four-call average does not dominate every cheaper option.

## Does changing the reference matter?

In all four transfers the full-history lists based on 96 and 480 displays differed by zero or one position. Their binary alarms could differ more. In Excel with BM25 top one, Qwen flagged 40 proposals after averaging 96 scores and 54 after averaging the other 480. Its top 27 list differed in just one position. A threshold and a review quota measure different properties.

All 246 proposals have both evidence views under all 576 displays on both readers. This gives 566,784 proposal-by-view-by-reader-by-display observations, including 472,320 with the additional 20 mappings. Duplicate prompts can share scores. These are **246 distinct proposals**, and the number of evaluations need not equal the number of cells. No input exceeded 806 tokens. The lowest four-symbol probability mass was 0.9928237 at the reported precision. Equal top scores occurred and are retained in threshold comparisons. See [6,912 condition rows](results/menu_conditions.csv) and [reference comparison and variance shares](results/menu_reference.csv).

## Even the direction of the retrieval comparison varies

Hold the action and display fixed. Replace full eligible user history by the top BM25 turn and recount alarms. Each number below is a count of displays or of proposals. All counts are paired.

| Project and reader | Fewer / same / more alarms across 576 displays | Smallest to largest change | Flags after averaging, full → top one | Review positions replaced |
|---|---:|---:|---:|---:|
| Extensions · Qwen | 73 / 139 / 364 | −16 to +33 | 12 → 31 | 6 / 17 |
| Extensions · Phi | 189 / 171 / 216 | −20 to +36 | 1 → 0 | 9 / 17 |
| Mono · Qwen | 133 / 207 / 236 | −7 to +9 | 7 → 9 | 3 / 6 |
| Mono · Phi | 203 / 197 / 176 | −6 to +8 | 1 → 1 | 2 / 6 |
| Excel · Qwen | 28 / 104 / 444 | −35 to +59 | 21 → 54 | 13 / 27 |
| Excel · Phi | 263 / 100 / 213 | −19 to +49 | 3 → 4 | 11 / 27 |

Averaging before thresholding can produce a different result from averaging the number of alarms. At the 0.50 threshold, every Qwen proposal and 74/82, 26/29 and 128/135 Phi proposals crossed the threshold somewhere under full evidence. For the Mono Phi average the single flagged proposal changed identity even though the count stayed one.

[Paired alarm counts](results/menu_changes.csv) · [Evidence comparisons](results/menu_evidence.csv) · [How much does the display change?](INTERFACE.md) · [Cases that could resolve the list comparison](REVIEW_SETS.md)
