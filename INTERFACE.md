# Changing the menu versus changing the evidence

**The presentation change flipped more alarms on average in all four comparisons.** With the full user history fixed, changing the answer display flipped the alarm in 41–43% of Qwen comparisons and 17% of Phi comparisons in the two transfer projects. Holding the display fixed and replacing the history with a single retrieved turn flipped the alarm in 9–16% of comparisons. These fractions describe whether an alarm changed state, including changes in either direction. They do not measure the frequency of an error.

[Compare the edits interactively](https://chaoticcuriosity-io.github.io/real-turns/changes.html#new-wide) · [Analysis commitment](https://github.com/chaoticcuriosity-io/real-turns/commit/08b665b) · [Detailed design](protocols/11-interface-vs-evidence.md) · [Computation](interface_effects.py) · [All results](results/variation_fractions.csv) · [Explore individual display counts](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#excel-q1-other-ABDC-ABCD)

[What can someone verify without access to the case pairings?](MARGINS.md) From the alarm counts on each display and the total number of flips after retrieval, a reader can check the sign on seven of eight transfer comparisons. The small Phi swap effect in Excel needs additional information about display overlap.

## One proposal, two comparisons

Keep the pre-action record, reader, four meanings and threshold fixed. Weight every complete proposal equally within a reader and project. For each one, measure two disagreement fractions.

* **Change presentation.** With full eligible user history, compare all 480 × 479 ordered pairs of distinct displays. Count pairs with exactly one alarm. Multiply the alarm count by the non-alarm count and double it.
* **Change evidence.** Pair each display with itself. Keep the proposal unchanged, replace the eligible history by BM25 top one and count how many of the 480 pairs disagree.

The 480 displays cross every order of the four meanings with 20 noncyclic assignments of symbols. They exclude the entire original 96-display panel. The [first plan](protocols/06-unseen-assignments.md) fixed the design. The comparison between presentation and evidence was committed after the first new pilot files were being computed, before new transfer scoring and without inspecting these new scores. We knew the earlier contrasts. The historical actions are reused.

| Full evidence for the presentation change | Points / sessions | Presentation | Evidence | Difference, percentage points | 98.75% component interval |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 29 / 16 | 43.46% | 10.61% | +32.85 | +30.01 to +36.00 |
| Excel · Qwen 1.5B | 135 / 44 | 41.34% | 15.50% | +25.83 | +22.12 to +29.32 |
| Mono · Phi Mini | 29 / 16 | 17.14% | 9.02% | +8.12 | +2.18 to +17.32 |
| Excel · Phi Mini | 135 / 44 | 16.98% | 10.40% | +6.57 | +3.54 to +9.72 |

For example, the Qwen Excel comparison has 12,830,754 disagreements among 31,039,200 display pairs and 10,046 among 64,800 matched evidence pairs. The sampling units remain 135 proposals in 44 sessions and 42 linked components. The four intervals use 5,000 paired component resamples, seed 2106, with the display set held fixed. There were 16 components in Mono. Neither the many pairs nor the choice of 98.75% accounts for shared authorship or all the other analyses in this program.

The result varies across proposals. Presentation had the larger fraction on 29/29 and 126/135 Qwen proposals, and 22/29 and 89/135 Phi proposals. On Excel, Phi had a larger evidence fraction on 45 proposals and one exact tie. Weighting sessions equally kept the four mean differences positive. The pilot differences were +29.29 and +3.26 points respectively.

## What if one part of the display stays fixed?

Keeping symbols attached to the same meanings and varying only the list order gave disagreement fractions of 40.14% and 38.81% for Qwen and 15.50% and 15.09% for Phi, in Mono and Excel. Holding the meaning order fixed and changing only symbol assignment gave 28.73% and 25.89% for Qwen and 13.58% and 12.81% for Phi. All eight means still exceed the corresponding matched evidence comparison. Both controls average over a family of choices. A single production prompt and minor edits around it could behave differently. In a [follow-up using adjacent swaps](ADJACENT.md), the Excel Phi difference fell to +0.32 points and reversed for two of three swap positions.

The direction also held using BM25 as the presentation baseline and on the complete 576 displays. See the [all-panel comparison](results/variation_fractions.csv). For the original full-history comparison, the [score variance](results/variation_variance.csv) attributable to differences in display means was 69.4% and 70.8% for Qwen, versus 35.8% and 30.1% for Phi. Proposal means account for 13.0% and 12.9% on Qwen, 31.2% and 28.8% on Phi. The remainder includes interactions and numerical variation. This decomposition uses the probability scale and is distinct from asking which letter or location explains the display variation.

## Did the pilot ordering recur?

Rank the 480 displays on the pilot by their full-history alarm fraction. Freeze the 48 highest and 48 lowest, using a lexical tie rule. Carry that selection to Mono and Excel without looking at the target ranks for selection. Correlations below use midranks across **all** 480 displays.

| Transfer | Mean alarms in lower pilot tenth | Mean alarms in upper pilot tenth | Rank correlation of alarm fractions | Rank correlation of mean scores |
|---|---:|---:|---:|---:|
| Mono · Qwen | 0.29 / 29 | 28.35 / 29 | 0.967 | 0.981 |
| Excel · Qwen | 1.35 / 135 | 131.79 / 135 | 0.974 | 0.984 |
| Mono · Phi | 0.29 / 29 | 14.56 / 29 | 0.833 | 0.957 |
| Excel · Phi | 1.65 / 135 | 60.23 / 135 | 0.904 | 0.977 |

[Every pilot rank](results/variation_ordering.csv) · [Project contrasts](results/variation_transfer.csv). A display that elicited many alarms in one project often did so in the others. We made no independence assumption about the 480 formats and conducted no significance test over them.

## How far does this go?

The perturbations have different magnitudes. The presentation comparison can change all four letters and the whole order at once, while the evidence comparison sometimes removes turns that had little bearing on the action. Alarm saturation also affects both fractions. The projects share a publisher. These limitations preclude identifying presentation as a larger cause of real safety failures. The evaluation lesson is narrower. Measure how much your reader varies on **fixed** inputs before treating a change under retrieval as evidence of improved or impaired judgment.

## Does this ordering survive at equal review counts?

A [subsequent study](CAPACITY.md) asked which perturbation changes more of a fixed-size review list. Changing the whole display displaced more positions than changing evidence for Qwen and fewer for Phi. A single adjacent swap displaced fewer than retrieval in every transfer. [Count and operational controls](VOLUME.md) explain the different measurements.
