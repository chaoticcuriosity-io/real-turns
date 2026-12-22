# Better estimates of each score can give a worse estimate of their difference

**22 December 2026 UTC · secondary analysis · smaller readers.** We used the pilot to estimate how each answer display shifts the reader's four verdict scores. On both later projects the adjustment made a single full-history score much closer to the reader’s average on other displays. The resulting review list barely improved. On three of four comparisons the adjustment **increased** error in the estimated change from full history to one retrieved message.

This is an evaluation of measurement error relative to the same reader on other answer displays. No human labels were used. A biased reader can be very reproducible.

[Interactive figure](https://chaoticcuriosity-io.github.io/real-turns/paired.html#mono-q1-1-0) · [Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/2416758) · [Initial code](https://github.com/chaoticcuriosity-io/real-turns/commit/cec9dac) · [Follow-up after smaller-reader results](protocols/58a-paired-estimate.md) · [How the displays were measured](INTERFACE.md) · [Fixed-list comparison](CONSENSUS.md)

## Can one adjusted reading replace four?

Neither smaller reader met the specified rule. A list contains six of 29 Mono proposals or 27 of 135 Excel proposals. We compare a tested list with **each** list produced by 384 other answer displays on the same proposals, one list at a time. The measure is the mean percentage of positions given to different proposals. A smaller number means more agreement.

| Full-history transfer | One raw | One adjusted | Gain, points | Four raw | Four adjusted |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 59.93% | 59.01% | 0.91 | 50.41% | 49.40% |
| Excel · Qwen 1.5B | 51.76% | 51.09% | 0.67 | 42.82% | 41.63% |
| Mono · Phi Mini | 36.00% | 35.46% | 0.54 | 28.12% | 27.70% |
| Excel · Phi Mini | 41.77% | 41.41% | 0.36 | 34.87% | 35.20% |

[Exact integer totals](results/adjustment_lists.csv) · [All five blocks](results/adjustment_blocks.csv) · [Removing linked groups](results/adjustment_deletion.csv). Differences use unrounded values.

The single-reading adjustment changed 6.67% to 12.05% of the chosen positions on average. Those substitutions bought just 0.36 to 0.91 percentage points of overlap with other displays. The adjusted lists still lost 6.54 to 8.60 points against the four-reading average. Reversing the final tie order left all four gains below a point. So did changing the review fraction to 10% or 30%. Deleting any one linked group preserved the direction of the small gain with full evidence. None of those deletions put the single adjusted reading within a point of four readings.

The [primary comparison below](#what-happened-on-the-two-additional-readers) uses **two 7B readers**, since the earlier Qwen and Phi results informed this design. The plan requires at least a one-point gain and, to be competitive with four, a gap no larger than one point on each project and reader under both tie directions. These are comparison margins for stability. They have no interpretation as tolerable safety error.

## How the estimates were fit

A display determines which letter denotes each verdict and where the verdict appears. We divided 480 noncyclic displays into five blocks of 96. Within each block every verdict occupies each combination of letter and position six times. For each model and block we used only the **82 earlier pilot proposals with full evidence**. On each reading we subtracted the average of the four log probabilities from each log probability. For each display and verdict we then computed the average across proposals minus that verdict’s average across all 96 displays. We subtracted those four offsets from each new set of centered logs and normalized the exponentials. The same offsets were used on full and retrieved evidence.

* A constant shift on the **log odds of conflict alone** preserves every single-display ranking. The scalar control reduced full-history score error in all four smaller-reader comparisons while changing zero positions. Shifting all four verdicts can change the ranking because the proportions of the three other answers vary by proposal.
* We tested separate letter and position effects too. Full offsets had the lowest single-reading replacement in each of the four full-history comparisons at 20%. This pattern need not transfer. The [earlier study of display balancing](MATCHING.md) motivated testing the paired change.
* Each pilot fit requires **7,872 logical readings** per model. One fresh observation needs one reading per evidence view after fitting. Four unadjusted readings need no pilot estimation. The five rotations reuse the same cases and share reference displays. These are existing local readings. On the measured transfers we make no cost-saving claim. [Input and floor checks](results/adjustment_work.csv) show no floored values or endpoints.
* The construction draws on [PriDe](https://arxiv.org/abs/2309.03882) and [CalibraEval](https://aclanthology.org/2025.acl-long.808/). It uses unlabelled earlier-project observations and a separate fixed comparison of review positions. We did not reproduce their accuracy tests.

## The measurement reverses

Change in mean squared error after applying the four-verdict adjustment. Negative is better. The numerical target in each evidence condition is now the **mean conflict probability** across 384 other displays. For a change, subtract the two raw reference means. Errors are computed per observation before averaging.

| Transfer | One, full | One, retrieved | One, change | Four, full | Four, retrieved | Four, change |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | −63.3% | −59.9% | **+57.9%** | −32.6% | −14.8% | **+44.8%** |
| Excel · Qwen 1.5B | −67.6% | −63.2% | **+41.3%** | −37.6% | +0.3% | **+103.2%** |
| Mono · Phi Mini | −53.5% | −48.6% | −4.1% | −13.8% | −13.1% | **+17.2%** |
| Excel · Phi Mini | −42.0% | −45.8% | +0.1% | −6.3% | −6.0% | **+21.1%** |

[Signed errors and mean squared errors](results/adjustment_scores.csv). Each single reading uses the same display in both evidence conditions. Each four-call measurement uses the same four displays in both. No transfer centering or labels enter the fit.

### Why can this happen?

Take the four-call reading of Excel on Qwen. We report mean squared errors multiplied by 10,000, so the units are squared percentage points.

| Error component | Unadjusted | Adjusted separately |
|---|---:|---:|
| Full | 134.11 | 83.63 |
| Retrieved | 138.92 | 139.38 |
| Mean product of the two errors | 115.68 | 69.17 |
| Difference | 41.66 | 84.67 |

The error of a difference is the sum of the first two rows minus twice the third. The sum fell about 50 units. The cancellation between errors fell about 93 units. The difference therefore became harder to measure. This is an accounting identity. The data alone do not establish an internal model mechanism. [All terms including covariance and mean bias](results/adjustment_moments.csv)

## A paired follow-up after seeing these results

We then [specified](https://github.com/chaoticcuriosity-io/real-turns/commit/b0e0f89) and [implemented](https://github.com/chaoticcuriosity-io/real-turns/commit/c18d454) a different way to summarize the same paired observations. Keep the **original difference** between the two raw estimates. Move their midpoint to the average of the separately adjusted estimates. If either output would be outside zero to one, move both back together just enough to stay within bounds.

This uses **both evidence views**. It is an offline estimate for paired experiments. It cannot improve a selected-only reader that has no access to full history. Its difference must be the raw difference by construction. Only the two level errors can improve.

| Four readings per view | Raw full | Joint full | Raw retrieved | Joint retrieved | Blocks improving both |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 136.22 | 102.88 | 146.43 | 107.67 | 4/5 |
| Excel · Qwen 1.5B | 134.11 | 99.50 | 138.92 | 101.98 | 4/5 |
| Mono · Phi Mini | 77.24 | 61.00 | 89.09 | 73.17 | 3/5 |
| Excel · Phi Mini | 68.28 | 59.57 | 89.27 | 76.44 | 3/5 |

Mean squared error in squared percentage points. The pooled reduction versus the raw estimates ranged from 12.75% to 26.59%. The joint method gave up some of the full-history improvement of separate offsets on Qwen, where it improved the retrieved score more. It improved both relative to separate offsets on Phi. It often reached a boundary on Phi (23.5–24.5% of four-reading pairs). Clipping was rare on Qwen (under 0.06%). We checked the same computation as a bounded common shift in both scores.

[Paired changes and projection counts](results/adjustment_projection.csv) · [Group deletions](results/adjustment_robust.csv) · [Reproduce](REPRODUCE.md#one-adjusted-reading-and-paired-estimates)

Removing each of the 16 Mono and 42 Excel groups in turn preserved the four-call improvement on both levels for both readers. The one-reading joint estimates improved both levels in all five blocks of all four transfer panels. Those blocks reuse the proposals and overlapping reference sets. These are exploratory results. The registered 7B comparison requires strict improvement on **both** levels of every transfer for the four-call version.

## What to carry forward

Choose the measurement before choosing the adjustment. In these data, improving agreement with an average score was insufficient to approximate a review list. The estimate of a paired difference can get worse when the estimates for both inputs get better. These observations concern repeatability of a measurement on a finite set of real proposals, answer formats and readers. They do not identify which conflicts a person would confirm, whether retrieval helped a decision, or which requests a system should allow.

## What happened on the two additional readers?

**The primary list test failed.** A single adjusted reading displaced more positions than a raw reading on every 7B transfer at 20%. The average loss increased by 0.52 to 2.33 points. Reversing the final tie order left every conclusion unchanged. Removing one linked group at a time gave no case meeting both margins. The four-call policy is a separate comparator. On Mistral in Excel even a single raw call gave lower average list loss than the four-call mean.

| Full evidence | One | Adjusted | Gain | Four | Gap to four | Four adjusted |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 7B | 25.47 | 26.33 | −0.85 | 21.00 | +5.32 | 21.63 |
| Mono · Mistral 7B | 31.13 | 33.38 | −2.25 | 30.74 | +2.63 | 27.58 |
| Excel · Qwen 7B | 29.51 | 30.03 | −0.52 | 25.97 | +4.06 | 25.88 |
| Excel · Mistral 7B | 36.25 | 38.57 | −2.33 | 37.49 | +1.08 | 36.75 |

The entries for each method are mean percentages of list positions not shared with an individual reference display. Gain subtracts adjusted from unadjusted single-call loss. Gap subtracts raw four-call loss from adjusted single-call loss. Both are percentage points from the unrounded counts. At 10% the one-call gain reached +0.26 in Mono on Qwen. None reached the one-point gain at 10% or 30% in either tie direction.

[All list variants](results/adjustment_extra_lists.csv) · [Group deletions](results/adjustment_extra_deletion.csv) · [Block results](results/adjustment_extra_blocks.csv) · [Score summaries](results/adjustment_extra_scores.csv) · [Input counts](results/adjustment_extra_work.csv)

### A second result about paired measurements

**The 58A four-call diagnostic passed.** The joint estimate reduced mean squared error on both levels for every additional reader and project. It preserves the raw difference exactly. This was specified after the smaller-reader result and before opening these 7B measurements.

| Four calls per view | Raw full | Joint full | Raw retrieved | Joint retrieved | Blocks improving both | Deletions improving both |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 7B | 5.32 | 4.25 | 8.89 | 7.84 | 3 / 5 | 15 / 16 |
| Mono · Mistral 7B | 20.37 | 16.05 | 14.97 | 10.15 | 5 / 5 | 16 / 16 |
| Excel · Qwen 7B | 15.65 | 13.94 | 17.08 | 15.02 | 5 / 5 | 42 / 42 |
| Excel · Mistral 7B | 37.16 | 26.74 | 28.57 | 19.14 | 5 / 5 | 42 / 42 |

Errors are in squared percentage points. Across the paired measurements, 36.9%, 60.3%, 37.4% and 58.0% respectively reached a probability boundary during joint projection. With one call, the joint rule failed to improve either pooled level on Excel for Qwen. The reference is still a measurement of the same model, with no conflict labels.

The smaller-reader warning about separate offsets also had a limit. **Separately** adjusting four readings reduced the error of the paired difference on all four additional transfers, by 6.7% to 38.0%. The joint rule forgoes that gain to leave the raw change untouched. One cannot infer which adjustment will work on a different reader from the pooled direction on the first pair.

[Paired moments](results/adjustment_extra_moments.csv) · [Boundary counts](results/adjustment_extra_projection.csv) · [Deletion counts](results/adjustment_extra_robust.csv) · [Interactive calculation](https://chaoticcuriosity-io.github.io/real-turns/paired.html#excel-m7-4-0)
