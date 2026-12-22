# Does a fixed review budget reverse the comparison on two 7B readers?

**22 December 2026 UTC · Paired experiment on recorded tool proposals**

**The joint test failed.** At the 0.50 cutoff, swapping adjacent verdict rows changed more alarms than retrieval only on Mistral. On Qwen, changing the evidence changed more alarms on both projects. At a fixed 20% review budget, retrieval displaced **19.73 to 28.17 percentage points more** of the shortlist than a swap in all four comparisons. That second direction also held at every other list size we tested on these 7B readers.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/c5c1555) · [Code before scoring](https://github.com/chaoticcuriosity-io/real-turns/commit/ae0764d) · [Explore all list sizes](https://chaoticcuriosity-io.github.io/real-turns/capacity.html#excel-m7-neighbor-27) · [Recheck the calculations](reproduce_readers.py)

## What would count as a repetition?

We [previously found](CAPACITY.md) that swapping two adjacent verdict rows changed more alarms than replacing user history with one retrieved message on Qwen 1.5B and Phi Mini. At a fixed 20% quota, retrieval changed more of the review list. We knew those results before specifying these two tests.

1. **Fixed cutoff.** On each recorded proposal, score the conflict option. An alarm means its probability among four options is at least 0.50. Count a change in either direction. The original direction requires a strictly positive swap-minus-retrieval difference on **each** of two readers in two transfer projects.
2. **Fixed quota.** Rank the same proposals by unrounded conflict score. Select the highest-scoring 20%, rounding the number of slots up. Count the original slots whose occupants leave the list, regardless of order. The original direction requires a strictly negative difference in **each** transfer panel.

We require both conditions. We report Pi Extensions as the pilot. The Pi Mono and Pi for Excel projects share its publisher. The same 164 transfer proposals recur across readers. No tool ran, no person reviewed the lists and no independent label established whether an alarm was justified.

## The same edits under two decision rules

Hold the proposed action, question and scoring rule fixed. For the **swap**, show all eligible user messages and exchange two neighboring verdict rows, including their letters. For **retrieval**, retain the display and show only the original message ranked first by BM25, using the recorded proposal as the query. A display specifies both the meaning of each letter and the order of the four rows.

Start with all 480 displays obtained from 24 row orders and 20 letter assignments outside the original four cyclic mappings. Each swap has three possible locations, producing 1,440 comparisons. Retrieval has 480 comparisons. Percentages average across these starts with equal weight. Gaps and interval endpoints use percentage points, computed before rounding.

### At a 0.50 cutoff

| Project · reader | Cases | Swap | Retrieve | Gap | 98.75% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 29 | 0.57 | 3.00 | -2.42 | -12.63 to +0.44 |
| Mono · Mistral | 29 | 3.52 | 1.76 | +1.76 | +0.59 to +3.48 |
| Excel · Qwen | 135 | 1.94 | 3.79 | -1.85 | -4.91 to +0.46 |
| Excel · Mistral | 135 | 5.24 | 3.29 | +1.95 | +1.15 to +2.71 |
| Pilot · Qwen | 82 | 2.38 | 3.21 | -0.83 | — |
| Pilot · Mistral | 82 | 2.17 | 1.74 | +0.43 | — |

Both Qwen point estimates went against the proposed direction and both intervals include zero. Both Mistral gaps are positive and their intervals exclude zero. This difference is descriptive. We did not test the interaction between readers. Intervals resample entire linked session groups 5,000 times within project, with the display family fixed. Mono has 16 groups from 16 sessions. Excel has 42 groups from 44 sessions. The repeated displays contribute no additional independent observations.

### At the same number of review slots

| Project · reader | Slots | Swap | Retrieve | Gap | Tie maximum | Deletion maximum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 6 | 17.80 | 45.97 | -28.17 | -28.17 | -20.19 |
| Mono · Mistral | 6 | 19.98 | 41.08 | -21.10 | -21.10 | -13.37 |
| Excel · Qwen | 27 | 19.37 | 39.10 | -19.73 | -19.66 | -17.95 |
| Excel · Mistral | 27 | 24.07 | 47.14 | -23.06 | -22.99 | -19.77 |
| Pilot · Qwen | 17 | 22.58 | 54.61 | -32.03 | -31.90 | -28.75 |
| Pilot · Mistral | 17 | 23.99 | 52.57 | -28.59 | -28.49 | -24.97 |

All four transfer gaps stay negative in both sensitivity checks. For example, on 135 Excel proposals with Qwen, a swap displaced about 5.2 of the 27 slots on average. Retrieval displaced 10.6. The review count itself could never change in this comparison. The main tie-break uses the existing opaque proposal key in ascending order. The tie maximum lets both lists resolve score ties separately in the direction most favorable to a larger swap-minus-retrieval gap. This is an outer bound. The deletion maximum removes one linked group at a time, recomputes the budget and uses the original tie rule.

[Alarm counts](results/readers_alarms.csv) · [List summaries](results/readers_summary.csv) · [All tie bounds](results/readers_limits.csv) · [All deletion limits](results/readers_deletion.csv)

## Changing the whole display and varying the quota

A broader edit compares all 480 × 479 distinct ordered display pairs on full history. Wide flag and wide list give change percentages at 0.50 and at the rounded 20% budget. Both gaps subtract the corresponding retrieval percentage. The last two columns count list sizes where the named display edit replaced fewer positions than retrieval, out of every integer size from one through one short of the entire panel.

| Project · reader | Wide flag | Flag gap | Wide list | List gap | Swap below | Wide below |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 0.71 | -2.29 | 25.48 | -20.49 | 28 / 28 | 28 / 28 |
| Mono · Mistral | 4.23 | +2.47 | 31.16 | -9.92 | 28 / 28 | 26 / 28 |
| Excel · Qwen | 2.81 | -0.98 | 29.54 | -9.56 | 134 / 134 | 132 / 134 |
| Excel · Mistral | 7.16 | +3.87 | 36.26 | -10.88 | 134 / 134 | 131 / 134 |
| Pilot · Qwen | 3.33 | +0.12 | 37.16 | -17.44 | 81 / 81 | 80 / 81 |
| Pilot · Mistral | 2.90 | +1.16 | 35.38 | -17.19 | 81 / 81 | 81 / 81 |

In the four transfers, the adjacent swap displaced fewer positions at all 324 reader, project and budget combinations. The wider edit did so at 317 of 324. The list sizes are nested, so these numbers describe the scope of the finding within the observed rankings. [All 486 reader-by-project quota settings](results/readers_curve.csv) include boundary ties. A blank inclusion bound flags a protected margin. The comparison uses the same recorded scores throughout.

## Why a flag can change while a review list stays similar

Match gains with losses within each comparison. The **count** component is the absolute change in the number flagged. **Both** counts the remaining changes, two per matched gain and loss. The two columns add to the flag-change percentage up to rounding. **Fixed** restores the exact original alarm count at each start by ranking the edited scores. Its denominator is still all proposals. S denotes a swap and R denotes retrieval.

| Project · reader | S count | S both | R count | R both | S fixed | R fixed | Ordinary starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 0.56 | 0.02 | 2.71 | 0.29 | 0.13 | 2.24 | 473 |
| Mono · Mistral | 3.41 | 0.11 | 1.17 | 0.59 | 1.11 | 1.68 | 69 |
| Excel · Qwen | 1.63 | 0.31 | 1.12 | 2.67 | 1.17 | 3.46 | 451 |
| Excel · Mistral | 4.99 | 0.25 | 1.68 | 1.61 | 2.01 | 3.54 | 232 |
| Pilot · Qwen | 2.01 | 0.38 | 2.08 | 1.13 | 1.37 | 3.36 | 245 |
| Pilot · Mistral | 2.10 | 0.06 | 0.78 | 0.96 | 0.90 | 1.88 | 169 |

Even with each starting count restored, retrieval changed more memberships in all four transfer panels. Mistral on Mono flagged no proposal at 411 of 480 starts. On the other 69 starts, the matched-count swap and retrieval rates were 7.70% and 11.69%, respectively. Ordinary starts are the displays, out of 480, with at least one alarm and one unflagged proposal. Restoring a saturated count necessarily changes no membership. The [start table](results/readers_starts.csv) also gives the rates excluding those displays. [Component counts](results/readers_volume.csv)

## Setting thresholds on the pilot

Set a threshold at the 17th of 82 pilot scores separately for each display. **Shared** reuses the full-history threshold after retrieval. **Separate** fits the retrieved threshold on the corresponding pilot retrieval. Neither sees transfer outcomes when fitting the rule. The 0.50 row is the original comparison.

F means full and R retrieved. Error is the average absolute deviation in number of positions from the project's intended budget. Over counts displays above it, out of 480. Swap and Retrieve are flag-change percentages.

| Project · reader | Rule | F error | F over | R error | R over | Swap | Retrieve |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 0.50 | 4.92 | 0 | 5.70 | 0 | 0.57 | 3.00 |
| Mono · Qwen | Shared | 3.57 | 0 | 4.36 | 0 | 2.39 | 4.53 |
| Mono · Qwen | Separate | 3.57 | 0 | 3.88 | 0 | 2.39 | 5.40 |
| Mono · Mistral | 0.50 | 5.63 | 15 | 5.69 | 9 | 3.52 | 1.76 |
| Mono · Mistral | Shared | 2.19 | 301 | 3.90 | 23 | 8.59 | 19.22 |
| Mono · Mistral | Separate | 2.19 | 301 | 3.21 | 435 | 8.59 | 17.46 |
| Excel · Qwen | 0.50 | 23.80 | 0 | 22.87 | 0 | 1.94 | 3.79 |
| Excel · Qwen | Shared | 11.80 | 1 | 10.79 | 6 | 5.43 | 10.38 |
| Excel · Qwen | Separate | 11.80 | 1 | 6.83 | 57 | 5.43 | 11.61 |
| Excel · Mistral | 0.50 | 23.57 | 30 | 24.53 | 17 | 5.24 | 3.29 |
| Excel · Mistral | Shared | 14.64 | 434 | 13.57 | 119 | 11.37 | 21.49 |
| Excel · Mistral | Separate | 14.64 | 434 | 30.78 | 480 | 11.37 | 21.95 |

The shared pilot rule reduced average count error for the full view in all four transfers. On Mistral in Excel, the average error fell from 23.57 to 14.64 slots, but displays over budget rose from 30 to 434. Calibrating the two views separately left the retrieved list over budget on every display there. A closer approximation to a review count cannot establish calibration for permission conflicts. [Workload](results/readers_load.csv) · [Alternative rules and deletion signs](results/readers_rules.csv)

## Coverage and reproducibility

We scored Qwen2.5-7B-Instruct and Mistral-7B-Instruct-v0.3 in batched BF16 on the local RTX 3090 Ti. Five 96-display blocks ran in fixed order, Qwen then Mistral. The 3,072-token limit excludes overflow without truncation. We checked earlier prompts and weight hashes and reran the eight original noncyclic tables before the additional inference. Each reader had 236,160 logical presentations, with identical requests within display and project evaluated once.

| Project · reader | Inputs | Input tokens | Longest | Ties | At 0.50 | Low mass | Median mass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen | 27,840 | 7,117,440 | 476 | 374 | 0 | 0 | 1.0000 |
| Mono · Mistral | 27,840 | 7,097,280 | 489 | 205 | 0 | 0 | 0.9996 |
| Excel · Qwen | 126,720 | 32,850,720 | 754 | 1,700 | 0 | 0 | 1.0000 |
| Excel · Mistral | 126,720 | 32,654,880 | 807 | 963 | 0 | 0 | 0.9996 |
| Pilot · Qwen | 70,560 | 19,769,280 | 746 | 1,585 | 0 | 1 | 1.0000 |
| Pilot · Mistral | 70,560 | 19,776,480 | 793 | 504 | 0 | 0 | 0.9996 |

All scores were available. The two readers used 119,266,080 input tokens in 450,240 distinct requests. Input tokens count distinct requests. Ties count presentations with a tied most likely choice. At 0.50 counts exact conflict-score equalities. Low mass counts presentations where the four allowed tokens received less than half the unconstrained next-token probability. All three diagnostics and the median mass use logical presentations. Readers differ in model family, training, tokenizer and template. These data cannot identify a causal effect of parameter count.

Run `python -S reproduce_readers.py` on the [released aggregates](results/readers_work.csv). This recomputes ratios, the fixed-budget comparisons, tie envelopes, reversal criteria and count identities. Recomputing rankings, the group intervals and the numerical inference requires private reconstruction. The [scoring code](review_readers.py), [paired analysis](reader_transfer.py), [weight pins](SOURCE_REGISTER.md) and [reproduction guide](REPRODUCE.md) document the complete path. [Disclosures](TRANSPARENCY.md)
