# What can a reader recover from identical inputs?

**If different histories supply a byte-for-byte identical retrieved prompt, a deterministic reader has to give them the same answer.** The full-history reader sometimes gives them different answers. We measured how often that alone makes perfect agreement impossible, even if we could fit a separate lookup table to every project, reader and answer display on these exact proposals.

[Study plan](https://github.com/chaoticcuriosity-io/real-turns/blob/6455120/protocols/68-identical-inputs.md) · [Implementation before the calculation](https://github.com/chaoticcuriosity-io/real-turns/commit/c3b10dd) · [Earlier alarm totals](results/identical_alarms.csv) · [Earlier score results](results/identical_scores.csv) · [Prompt repetition found earlier](BUDGET.md) · [Reproduce](REPRODUCE.md#identical-retrieved-prompts)

On Pi for Excel with Qwen 1.5B, **at least 193 of 10,046 differences** between full history and a single retrieved user message were unavoidable under that restriction. For Phi the minimum was 198 of 6,741. These are 1.92% and 2.94% of the disagreements. Exact input repetition blocks perfect reproduction here. It leaves nearly all the discrepancy unexplained.

## Earlier readers

| Project and reader | Cases × displays | Actual differences | Minimum | Displays with a positive minimum | Lowest total after dropping one group |
|---|---:|---:|---:|---:|---:|
| Extensions · Qwen 1.5B | 82 × 480 | 5,607 | 607 | 220 | 349 |
| Extensions · Phi Mini | 82 × 480 | — | — | — | — |
| Mono · Qwen 1.5B | 29 × 480 | 1,477 | 0 | 0 | 0 |
| Mono · Phi Mini | 29 × 480 | 1,255 | 0 | 0 | 0 |
| Excel · Qwen 1.5B | 135 × 480 | 10,046 | 193 | 120 | 27 |
| Excel · Phi Mini | 135 × 480 | 6,741 | 198 | 139 | 84 |

Each difference is a change in a 0.50 alarm under one display, with the same proposal and reader. It need not be a mistake. The 480 displays repeat the same decisions. The final column refits the best possible mapping after removing one original linked group at a time. The minimum stayed positive on both reportable Excel panels and the visible pilot panel. Mono has 29 different retrieved prompts, so the lookup rule can memorize all 29 under each display. Both readers still changed over a thousand alarms on Mono.

The pilot Phi panel failed our joint disclosure test. We withheld its entire decomposition, including its related score comparisons. A dash cannot be read as a zero. The original overall disagreement count remains available separately. We cannot report a complete four-panel conclusion for the earlier readers.

## Additional readers

**All four primary minima were positive.** We specified this test during the [7B scoring](protocols/44-reader-transfer.md), before examining any of the new results. A minimum above zero on Extensions and Excel for each reader was required. Mono has no repeated retrieved prompt and serves as a check.

| Project · reader | Observed differences | Minimum | Forced fraction | Displays affected | Smallest minimum after deleting a group |
|---|---:|---:|---:|---:|---:|
| Extensions · Qwen 7B | 1,264 | 231 | 18.28% | 131 | 55 |
| Extensions · Mistral 7B | 684 | 39 | 5.70% | 16 | 17 |
| Mono · Qwen 7B | 417 | 0 | 0.00% | 0 | 0 |
| Mono · Mistral 7B | 245 | 0 | 0.00% | 0 | 0 |
| Excel · Qwen 7B | 2,455 | 139 | 5.66% | 76 | 12 |
| Excel · Mistral 7B | 2,133 | 75 | 3.52% | 40 | 0 |

The Mistral result on Excel could disappear under one linked-group deletion. All other positive minima stayed positive. For squared score differences, repetition forced at least 10.32% and 1.72% of the total on Extensions for Qwen and Mistral, and 2.02% and 1.08% on Excel. Telling the reader whether retrieval found the newest message reduced the forced alarm counts on Extensions to 179 and 35, leaving both Excel minima unchanged. Allowing access to the newest message itself brought every additional-reader lower limit to zero. A real reader might still fail to use it.

[Additional alarms](results/identical_extra_alarms.csv) · [Additional score decompositions](results/identical_extra_scores.csv)

## What would distinguish the histories?

Start with the exact retrieved prompt, including the proposed action. Then add one bit stating whether the selected user position was the most recent. Finally include the newest original message, without duplicating a position already selected. These additions refine the partition of the cases. They can never increase the minimum. We did not ask the reader any new questions.

* On Extensions, the indicator reduced Qwen's minimum from 607 to 558. The indicator removed 49/607, or 8.07%, of the obstruction. Providing the actual latest text removed the remaining 558.
* On Excel, the indicator alone left both minima unchanged. With the latest text both minima fell to zero.
* With full history every case in a project already had a distinct prompt. All reportable minima were zero.

Zero means a rule exists on these same inputs. The rule can simply memorize the target for each distinct prompt. **The reader need not learn or apply it.** In the related [two-message test](FIDELITY.md), reserving a position for the latest message improved the smaller readers’ agreement with the full-history score distribution in only one of four transfer comparisons. That experiment compared two different two-message policies, with 16 balanced displays.

## Why the limit is exact

Within a set of identical prompts, any one alarm state disagrees with either the count of full alarms or the count of full non-alarms. Choose the majority state and the smaller of these is attainable. Summing those smaller counts gives the minimum. Randomization based only on the shared input cannot improve the expected count. Access to a session identifier, omitted history or different side information changes the problem. We never supplied those identifiers to the readers.

For a scalar target, use the mean full-history conflict score within each group. Squared distance to that mean is unavoidable. The additional squared distance between the mean and the actual retrieved score accounts for the remainder. The exact same restricted score was recorded for each appearance of a repeated prompt under a fixed display. The computation checked the minimum a second way using all pairwise full-score differences inside each group.

| Project and reader | Observed mean squared difference | Minimum | Minimum / observed |
|---|---:|---:|---:|
| Extensions · Qwen 1.5B | 0.029372 | 0.000971 | 3.31% |
| Mono · Qwen 1.5B | 0.018926 | 0 | 0% |
| Mono · Phi Mini | 0.035320 | 0 | 0% |
| Excel · Qwen 1.5B | 0.040330 | 0.000178 | 0.44% |
| Excel · Phi Mini | 0.043467 | 0.000749 | 1.72% |

These are finite comparisons with a model output. A distinct prompt may identify a case by incidental detail even when it omits a controlling condition. Neither a small minimum nor the full-history reference establishes safety, completeness of evidence or the ability to detect an actual conflict. The calculation cannot separate numerical variation in the original targets from differences in how the reader understood the evidence.
