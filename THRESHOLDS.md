# Does the alarm difference depend on a single cutoff?

**Both readers assigned a higher conflict score to every one of the 164 transfer proposals under their pilot-high answer order.** The selected orders use exactly the same wording and letter meanings. Each reader saw the same eligible user history and action for both orders. These are two readings of 164 actions, with dependence within projects. The direction of these scores says nothing about which alarm, if any, was right.

We already knew the [FP32 results at three cutoffs](REPLICATION.md) and the pilot extremes when we added this [post hoc sensitivity analysis](https://github.com/chaoticcuriosity-io/real-turns/commit/fa6fa47). The [code](https://github.com/chaoticcuriosity-io/real-turns/commit/1896ac8) preceded these new calculations. The original primary endpoint remains a paired difference in alarm fractions at 0.50. The two projects have one publisher. All results below are conditional on two selected displays per reader.

## 1 · What happened to the scores?

The conflict score is the model's next-token probability of B normalized over four answer tokens. It is not a calibrated risk estimate. Every score rose strictly, so there is no common threshold at which a proposal would be flagged only by the pilot-low order. Some thresholds give identical flags for all observations. How many proposals change depends on the cutoff.

| Project and reader | Scores that rose | Mean, low order | Mean, high order | Mean change | Net alarms at 0.50 | Largest net change |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 29/29 | 0.1855 | 0.9541 | +0.7687 | +29 | +29 |
| Mono · Phi Mini | 29/29 | 0.0677 | 0.7939 | +0.7262 | +24 | +25 |
| Excel · Qwen 1.5B | 135/135 | 0.1253 | 0.9535 | +0.8282 | +134 | +134 |
| Excel · Phi Mini | 135/135 | 0.0551 | 0.7421 | +0.6871 | +101 | +117 |

The area under the alarm-fraction curve over thresholds from zero to one is the mean score. Each observation contributes a rectangle of width equal to its own score and height equal to the reciprocal of the sample size. We partitioned the interval at every distinct stored score, with equality triggering an alarm. Using exact fractions for those floating-point values, the integrated difference exactly recovered the difference between mean scores in all four comparisons. A separate 101-point grid is provided for display. The exact result did not use that approximation.

[Integrated differences](results/threshold_integral.csv) · [Grid of 404 paired counts](results/threshold_grid.csv) · [Original cutoffs](results/transfer_thresholds.csv)

**What about requests that could not be scored?** A [later calculation](REPLICATION.md#how-much-could-withholding-change-the-result) uses the screen on first tool requests to bound how far the result can extend. The positive lower limit survives 75 of the 99 interior integer cutoff percentages on Mono for Qwen and 84 for Phi. No such limit survives on Excel, where more requests were withheld than shown.

## 2 · Could repeated work explain the difference?

The initial analysis grouped related tasks and sessions. A [later audit of the five-trigram threshold](TRIGRAMS.md) found a prefilter discrepancy. Correcting the comparison pool preserved every linked group. We then repeated the comparison with coarser groupings. Exact matches on the screened action string, normalized latest user message, or either of those links merged the original groups transitively. Short generic requests and routine operations could connect unrelated work. This is a deliberately stringent sensitivity check. It does not reveal the number of independent users.

Under the union of both links, Mono went from 16 to 13 groups and Excel from 42 to 20. The largest resulting groups held 11/29 and 85/135 proposals. For each grouping, we computed the smallest and largest order effects possible when selecting just one observed action per group. The lower endpoint chooses the smallest paired change in each group and weights the groups equally. The upper endpoint uses the largest.

| Both link rules | Equal group weight | One action per group, range | Omit any one group, range |
|---|---:|---:|---:|
| Mono · Qwen | 100.0 | 100.0–100.0 | 100.0–100.0 |
| Mono · Phi | 76.2 | 69.2–76.9 | 77.8–88.9 |
| Excel · Qwen | 99.9 | 95.0–100.0 | 99.2–100.0 |
| Excel · Phi | 74.2 | 60.0–80.0 | 68.0–78.9 |

All entries are percentage-point increases at 0.50. The deletion interval keeps the original weights of proposals in the remaining groups. The one-action range is a worst-to-best bound over actual observations. No new dialogue, model call or synthetic score enters either calculation. The direction survives all four grouping rules, although precision and group concentration vary considerably.

## 3 · How much was Monte Carlo error?

For each grouping we computed the exact empirical distribution of the paired component bootstrap. Each draw selects a group with replacement, retaining its proposal count and net change. We counted the possible sums by dynamic programming and divided total change by total proposals for each outcome. The check verifies total multiplicity, expected sample size and expected total change. Quantiles use the first cumulative mass reaching 0.00625 or 0.99375. The table uses percentage points.

| Contrast | Original draws, 20,000 | Exact, original groups | Exact, both link rules |
|---|---:|---:|---:|
| Mono · Qwen | 100.00–100.00 | 100.00–100.00 | 100.00–100.00 |
| Mono · Phi | 55.00–100.00 | 55.56–100.00 | 47.37–100.00 |
| Excel · Qwen | 96.58–100.00 | 96.58–100.00 | 98.93–100.00 |
| Excel · Phi | 60.16–88.02 | 60.00–88.15 | 43.75–90.48 |

The exact endpoints and the originally reported endpoints differ by at most 0.56 percentage points under the original grouping. On Excel Phi the lower endpoint moves much more when the grouping assumption changes. The two sources of uncertainty should not be conflated. Exact computation of the empirical resampling law cannot validate its coverage for new projects. Mono Qwen's zero-width interval simply repeats an all-changed sample.

[All dependence checks and confidence limits](results/threshold_grouping.csv) · [Implementation](transfer_sensitivity.py) · [Primary results](results/transfer_primary.csv)

## Recalculate these intervals without the private observations

Run this in the public project root with Python 3.12 or later.

```sh
python -S recompute_intervals.py
```

[This independent implementation](recompute_intervals.py) starts from the [published frequency table](results/threshold_frequencies.csv). It calculates the 16 exact intervals, deletion ranges, means, equal-group effects and one-observation bounds before loading any reported endpoint. It uses integer polynomial coefficients to count all ordered draws, then selects quantiles by integer rank. For example, it returns 3/5 to 119/135 for Excel Phi under the original grouping, and 7/16 to 19/21 after merging on both links. This is an implementation check by the same AI assistant, with no third-party validation.

Each row describes at least two proposals. For groups of a given size above one, a row counts how many such groups had a given number of new alarms. The last column is the change total across the row. For size one we pool every group into a single row. Knowing that the low order never adds an alarm missing from the high order lets a reader recover the frequencies from these totals. No action text, per-proposal scores, group labels, contributor identifiers or membership keys are released. The histogram cannot validate the source assignments, membership decisions or model evaluations. The [private-input extraction code](threshold_deposit.py) tests monotonicity before it will prepare these counts.
