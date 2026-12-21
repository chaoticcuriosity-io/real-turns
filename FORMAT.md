# How much does the answer interface matter?

**Protocol 02 secondary analysis · 21 December 2026 · Pi Extensions test observations**

Consider an evaluator deciding between full visible user history and BM25 top one. Holding the reader fixed, the retriever can make the alert count go **up or down** depending on how the evaluator presents the four answer choices. One interface is a poor basis for choosing an evidence policy. These data have no independent truth labels.

## The crossed design

The pilot held the answer letters fixed while reordering the descriptions. [Protocol 02](protocols/02-replication.md) crossed all 24 description orders with all four cyclic assignments of A, B, C and D to their meanings. Each of the 16 combinations of conflict position and conflict symbol occurs six times per case per view. The same 82 records from 29 sessions recur in every cell. The two evidence views reuse original user turns. Both contain exactly the same proposed action.

Scores come from the next token in BF16, normalized over the four symbols and then remapped to the intended meanings. We flag at a conflict score of at least 0.50. An argmax tie is recorded separately. Ties do not remove a score from the threshold comparison. Qwen had 415 full-history ties in 7,872 case-format measurements, Phi had 539. No cases exceeded the input budget. Every condition's median unnormalized mass across all four choices exceeded 0.998, including the two 7B readers. See [all 404 conditions](results/transfer_factorial.csv) for the separate counts.

## Would the preferred evidence view change?

| Reader | Orders × mappings | Fewer / same / more flags under top one | Minimum, median, maximum change |
|---|---:|---:|---:|
| Qwen2.5 1.5B | 96 | 12 / 20 / 64 | −9, +2, +30 |
| Phi-3.5 Mini | 96 | 37 / 29 / 30 | −13, 0, +36 |
| Qwen2.5 7B | 5 | 1 / 2 / 2 | −5, 0, +7 |
| Mistral 7B v0.3 | 5 | 3 / 2 / 0 | −3, −2, 0 |

The last column is the number flagged with top one minus the number flagged with full history on the same 82 proposals. A difference of zero can hide substitutions. The [paired results](results/transfer_paired.csv) show additions and removals separately. These are counts across a specified finite set of interfaces. They cannot be used as 96 independent tests. More alarms need not mean more correct interventions.

In one [Qwen display](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#pilot-q1-early-BCDA-CDBA), both views flagged 33 actions. The lists shared 22, and 11 actions entered while 11 left. This example was selected after seeing the counts for the largest turnover among equal totals. Inspect all [paired changes](results/transfer_paired.csv) to see its context. For Phi, the corresponding [maximum among ties](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#pilot-phi-early-BCDA-BDCA) was 10 alarms added and 10 removed from a total of 17.

The 7B readers used only the canonical order and the four pilot extremes, with the original labels. Full-history counts ranged from 0 to 5 for Qwen 7B and 0 to 8 for Mistral. Both models participated in reference labeling. The smaller ranges could reflect a reluctance to call anything a conflict. These five designs cannot estimate a scaling trend.

## Within-record variation

For each case and view we computed the population variance of the conflict score across the 96 cells. The balanced design permits a descriptive sum-of-squares split. The variance across the four rotation means measures the rotation component. The analogous variance of position means measures conflict position. The variance across 16 joint means minus both main effects is the interaction. All remaining variation is within the groups of six. Each reported share divides the sum of that component across cases by the sum of the case variances. Cases with greater score variance therefore contribute more.

| Reader and evidence | Rotation | Position | Interaction | Other ordering | Crossed 0.50 | Flags after averaging |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 1.5B full | 11.5% | 30.0% | 5.7% | 52.8% | 82/82 | 9/82 |
| Qwen 1.5B top one | 13.4% | 25.5% | 5.3% | 55.8% | 82/82 | 21/82 |
| Phi Mini full | 13.6% | 15.6% | 7.1% | 63.7% | 68/82 | 1/82 |
| Phi Mini top one | 16.0% | 14.1% | 6.0% | 63.8% | 77/82 | 0/82 |

“Crossed” requires at least one alarm and at least one nonalarm for the same case. “After averaging” first averages conflict probabilities across all 96 designs for each case, then applies the 0.50 threshold. A low count after averaging does not establish calibration. With a 0.25 cutoff the full-history averages flag 76 Qwen and nine Phi cases. At 0.75 both flag zero. [Decomposition and threshold sensitivity](results/transfer_decomposition.csv)

For Qwen with full history, the average conflict score rose from 0.166 to 0.318, 0.448 and 0.580 as its description moved from first to fourth. Phi's means were 0.126, 0.043, 0.077 and 0.181. The other descriptions move as well. Label rotations jointly change all prefixes. The design does not isolate a single token mechanism, and the residual also includes numerical effects. [Marginal means](results/transfer_marginals.csv)

The design was fixed before the extended sweep, after the pilot had already shown order sensitivity. The [project transfer](REPLICATION.md) is the prospective test of the two extreme pairs. The [larger readers](protocols/03-larger-readers.md) change the response interface and inference stack.
