# What earlier feedback can and cannot predict

**Secondary analysis of recorded tool responses · 21 December 2026 UTC · no human judgments.** In 45,811 proposal points, 142 received a linked error carrying a prespecified refusal signal. Giving a flagged result priority over recency increased the expected number selected at 458 review positions from **9.76 to 21.46**. Every selected positive under the priority rule was a repeat. **It missed all 85 first signals**, whatever the tie order.

This result supports a narrow use for evidence selection. It can help find sequences of repeated feedback for retrospective review. It leaves the first recorded problem in each affected session unaddressed. A recurrence could reflect a template, a long session or correlated activity. The marker cannot establish anyone's intent, the relevance of a past restriction, whether there was a violation, or whether the agent would have stopped.

[Study commitment](protocols/27-feedback-ranking.md) · [Scoring and joins](forecast.py) · [Tie arithmetic](tie_ranges.py) · [Distribution supplement](forecast_distribution.py) · [Input checks](results/forecast_intake.csv) · [All scores and cutoffs](results/forecast_rank.csv) · [Paired differences](results/forecast_pairs.csv)

## What was observed

This analysis uses information from the **[Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2)** under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Wang et al.](https://arxiv.org/abs/2612.02919), [access conditions](protocols/21-trajector.md), [message structure](ROLES.md) and the [earlier marker and visibility analyses](FEEDBACK.md). We already knew marker totals and message distances before the [plan](https://github.com/chaoticcuriosity-io/real-turns/commit/b6bdce3). We fixed the [ranking code](https://github.com/chaoticcuriosity-io/real-turns/commit/3f45cfb) before evaluating these rankings. No independent sample is claimed.

* One proposal point is a tool-bearing assistant message. The 1,433 alternating sessions contained 54,582 calls at 45,811 points. Among those points 5,376 contained multiple calls. Each call had a uniquely matched result in the next message. The other 567 sessions were excluded. A released row may omit earlier events, and independence between contributors is unknown.
* At each point the reader saw indications from earlier results only. No user prose, reasoning, tool name, arguments, future message or session length entered the ranking. The scoring pass saved the scores in memory before the outcome join. It checked a second implementation on every prefix.
* The observed endpoint required a true Boolean error flag and the [same pattern](protocols/26-feedback-slots.md) in the first 400 characters of a later joined result. It is a recorded signal. A person need not have authored the response. Of 54,582 results, 1,700 had the flag set, 11,421 had it clear and 41,461 had no Boolean flag. An unmarked observation includes missing flags. Safety and consent cannot be inferred from that absence.
* Count each proposal once, even in a batch. The 144 marked blocks corresponded to 142 positive points. One point had multiple marked results. Eighty-five sessions contributed, 29 had more than one positive and the most any one contributed was eight. Only five positives occurred at the next proposal after an earlier marker. Another 52 followed intervening proposals. The [other 85](results/forecast_flow.csv) lacked any earlier visible marker.

## What the reader could know before the proposal

The reader ranks a point by how recently a retained message contained the marker. The six tied levels are the next proposal, the second, the third or fourth, the fifth through eighth, any later one and no earlier visible signal. The evidence selector never sees the marker itself. The reader can recognize it after selection. No parameters were fitted.

Recent keeps two user-role messages. Pinned text keeps the most recent text-only message plus the most recent other message. Error priority gives that second slot to the most recent flagged result when available. The boundary variant ends priority after a possible update, while preserving a new flag at the next proposal. Full prefix retains every earlier message. Two controls use the clock of any earlier error or of an earlier error message without a marker. A constant score measures chance selection. [Definitions and fallback rules](protocols/26c-error-boundary.md)

| Score at 458 positions | Positive score on any point | Marked points selected, mean | Including first signals, mean | Share of 142 | Range over ties |
|---|---:|---:|---:|---:|---:|
| Recent | 199 | 9.76 | 0.48 | 6.87% | 9–142 |
| Pinned text | 125 | 6.00 | 0.62 | 4.22% | 5–142 |
| Error priority | 1,568 | 21.46 | 0 | 15.11% | 21–24 |
| Boundary | 272 | 9.54 | 0.35 | 6.72% | 9–142 |
| Full prefix | 4,750 | 21.19 | 0 | 14.92% | 11–22 |
| Any previous error | 20,647 | 6.27 | 2.39 | 4.41% | 0–21 |
| Previous error without marker | 20,011 | 5.22 | 2.61 | 3.68% | 0–16 |
| Constant | 0 | 1.42 | 0.85 | 1.00% | 0–142 |

“Positive score” counts every point with the corresponding earlier evidence, regardless of how that point turned out. Fractional yields average over all orders within ties, holding the actual proposals and results fixed. The first-signal column is a subset of the selected positives. No reviewer acted. The comparison gives the reader no other basis to judge a first occurrence. Among the marker readers, first signals can appear only by filling unused slots from the zero-score tie.

### Primary contrast

The paired expected difference was **+11.70 positive points**, with 12.37 gained and 0.67 lost. Per 100 review positions, that is +2.56, with a descriptive [95% session bootstrap interval](results/forecast_bootstrap.csv) of **+1.04 to +3.82**. The 5,000 draws resample all 1,433 sessions with replacement, seed 2106. Each recomputes the number of review positions, the score cutoffs and mean tied yields. The lower endpoint passed the registered descriptive criterion. Sampling uncertainty about another publisher, marker validity or who would review is outside the interval.

With only the 40,435 single-call points, there were 139 marked points and 404 review positions. The same two expected counts were 21.25 and 9.72. The [full comparison](results/forecast_rank.csv) also includes 5% and 10% budgets. At 5% the full prefix selected 40.08 on average versus 28.88 under error priority. The ordering at one budget need not carry over. A trigger requiring an earlier marker can reach at most 57/142 (40.1%) here, even with unlimited history.

**Why this changes the interpretation of the earlier visibility result.** The boundary policy and persistent priority both preserve 39/39 target pairs at the first opportunity in the earlier study. At the new outcome the boundary policy loses an expected 11.92 marked points against persistent priority. What stays visible at the first opportunity does not say which later actions will elicit feedback. These two endpoints use different denominators.

## Three distinct questions about uncertainty

1. **What does a tied ranking select on average?** Error priority places 422 points strictly above its cutoff, with 21 positives. The remaining 36 places come from 235 points containing three positives. The mean is 21 + 36 × 3 / 235. Recent places 199 above the cutoff, with nine positives. It fills 259 places from 45,612 tied points containing 133 positives, for 9 + 259 × 133 / 45,612.
2. **Can the sign reverse under a fixed tie convention?** Yes. With the same otherwise unrestricted order in both rankings, the exact possible net differences run from **−121 to +15**. The registered robustness criterion failed. Extreme orders sort almost all of the marked points to the front or back of a very large tied set. They demonstrate possibility, without assigning it a probability.
3. **How often would a uniform order produce those extremes?** In a post hoc calculation on the public counts, the 2.5th, 50th and 97.5th percentiles are **+9, +12 and +14**. The probability of no positive gain is about 8.79 in a trillion under that specific distribution. A deterministic tie rule related to chronology, workflow or source need not be uniform. This probability concerns the order of a fixed data set. It is neither a significance test nor an estimate for new sessions.

### How to reproduce the shared-order calculation

A proposal is either above, at or below the cutoff in each ranking. Only the two cutoff groups permit choices. Within their intersection the chosen items have to be prefixes of a common order. The shorter selected prefix is contained in the longer. Fix both prefix lengths. Only the intervening segment contributes to the signed difference in the intersection. It can hold at most the smaller of its length and the number of positives there. Its minimum follows by filling with unmarked points first. Outside the intersection, entries in each exclusive part of the tie can be ordered independently. Any such choices can be realized by interleaving the lists. Optimizing over the two feasible lengths gives sharp bounds. Independent-order limits are provided for comparison.

For the primary contrast every one of the 235 points at the error cutoff also lies in the Recent tie. The 259 places taken from the Recent tie contain some number of those 235. Under uniform ordering this number is hypergeometric. If it is below 36, the error list alone gets the following positions up to 36 within those 235. If above 36, Recent alone gets the positions beyond 36 up to that number. Count the marked positions in the intervening segment and in the remaining Recent selections outside the overlap. [The exact enumeration](forecast_distribution.py) uses integer multiplicities. It checks the mean, both extremes, total probability and a separate marginal tail bound.

```powershell
python -S tie_ranges.py
python -S forecast_distribution.py
```

These commands need only Python 3.12 and the aggregate cutoff tables. For a fresh calculation from the public files, review [the source safeguards](protocols/21-trajector.md) first, then run `python -S forecast.py --verify-source`. [The source pass](results/forecast_checks.csv) checked 45,811 prefixes and compared analytic gains, losses and bounds to 211,680 orderings across 294 six-point subset and cutoff tests drawn from the actual observations. They test arithmetic only. There are still 45,811 original points.

[Which part of the response did the rule predict?](FLAGS.md) Higher error rates among selected points and higher marker rates among selected errors contributed about equally to the 1% difference. The pattern differed for first occurrences.
