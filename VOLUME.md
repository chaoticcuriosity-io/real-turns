# Why the answer changes when review slots are fixed

**22 December 2026 · Explanation tested after the ranking reversal.** The small answer edit mainly changed the *number* of alarms. Retrieval changed more proposals in *both directions* within a comparison. In all four transfer panels, fixing the number of selected proposals to the starting display's own alarm count put the larger change on the evidence side. A cutoff learned from the pilot’s ranks led to the same reversal, even though the number of reviews was free to vary.

[Prior cutoff result](ADJACENT.md) · [20% reversal](CAPACITY.md) · [Plan written after seeing that result](https://github.com/chaoticcuriosity-io/real-turns/commit/212d54a) · [Implementation before new readout](https://github.com/chaoticcuriosity-io/real-turns/commit/d382f39)

## 1. Recalculate the first comparison from public counts

On one transition let *g* be the number of newly flagged proposals and *l* the number no longer flagged. Exactly *g* + *l* changed status. That is the absolute change in the number of flags, |*g* − *l*|, plus twice the smaller of *g* and *l*. We label those terms **count** and **both directions**. Compute them before averaging. Each sum below is a percentage of all proposals across all directed edges in that reader and project. Rounding can affect the last digit.

| Project and reader | Swap, count | Swap, both directions | Swap, total | Evidence, count | Evidence, both directions | Evidence, total |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 23.85 | 1.67 | 25.51 | 5.27 | 5.34 | 10.61 |
| Mono · Phi Mini | 10.48 | 1.16 | 11.64 | 4.22 | 4.80 | 9.02 |
| Excel · Qwen 1.5B | 21.97 | 1.70 | 23.67 | 11.07 | 4.44 | 15.50 |
| Excel · Phi Mini | 9.18 | 1.55 | 10.73 | 4.82 | 5.58 | 10.40 |

On Excel with Phi there were 20,854 status changes under a swap. The absolute count change accounted for 17,838, leaving 3,016 changes in both directions. Of 20,223 status changes under retrieval, 9,369 were count changes and 10,854 remained. This explains the small net gap arithmetically. It does not establish a mechanism inside the model. Changes in both directions are possible even when the overall count barely moves.

Each of the 480 starting displays occurs three times, once per neighboring pair. Thus the evidence comparison is repeated three times. See [the original transition counts](results/adjacent_edges.csv) and [the sums](results/capacity_volume.csv). Anyone can run `python -S alarm_volume.py` to rebuild and compare all six panels.

## 2. Give each starting display its own observed capacity

Keep the full-history flags at 0.50 as the starting list. Under each edit select exactly that many proposals, using the same ascending ID rule on ties. Count both entrances and exits and divide by **all proposals**. The units now match the alarm comparison above, even though the selected count cannot change. A starting list containing nobody or everybody cannot change membership under this rule. We give the sensitivity omitting those starts as well.

| Project and reader | Empty / full out of 480 | Swap | Evidence | Swap without extremes | Evidence without extremes |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 119 / 29 | 8.93% | 9.83% | 12.91% | 14.21% |
| Mono · Phi Mini | 144 / 0 | 4.91% | 8.72% | 7.01% | 12.46% |
| Excel · Qwen 1.5B | 84 / 25 | 8.08% | 12.83% | 10.46% | 16.60% |
| Excel · Phi Mini | 57 / 0 | 5.69% | 9.84% | 6.46% | 11.16% |

All four reversals survived. Ties can still affect these estimates. The [start-specific table](results/capacity_starts.csv) counts tied boundaries. The separate [20% analysis](CAPACITY.md) bounded them. For each directed comparison we checked that the size adjustment could change the flip count by at most the original absolute count change. The reason is that the original and adjusted edited lists are nested in the same ranking.

## 3. Decide before the new panel arrives

For each reader and display, take the 17th highest full-history score on the 82 pilot proposals as a cutoff. Use the corresponding opaque ID for exact ties. On a different project, flag a proposal when fewer than 17 pilot scores rank ahead of it. We verified this two ways, once by the stored boundary and again by counting every pilot comparison.

Use the same pilot rule on the new full and retrieved views. When the display changes, use the pilot cutoff for the new display. This removes any influence of a strictly increasing display-specific transformation applied identically to pilot and transfer scores, because it preserves the old-versus-new order. It cannot remove every other source of variation. It uses no labels. The evaluation is retrospective, since we knew earlier results on these projects. The original class-based calibration still failed.

| Project and reader | Advance rule, swap flips | Advance rule, evidence flips | Mean absolute review-count error, 0.50 → pilot rule | Full-history range under pilot rule | Over budget at 0.50 → pilot rule |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 18.67% | 22.03% | 9.28 → 2.98 | 1–17 | 257 → 297 |
| Mono · Phi Mini | 13.55% | 20.81% | 4.79 → 2.68 | 1–15 | 96 → 360 |
| Excel · Qwen 1.5B | 14.72% | 28.61% | 40.05 → 9.74 | 8–81 | 232 → 208 |
| Excel · Phi Mini | 13.11% | 22.04% | 19.62 → 10.70 | 11–58 | 106 → 423 |

The review-count columns use full user history and the intended limits of six in Mono and 27 in Excel. The absolute error is the mean distance from the intended number of positions over 480 displays. “Over budget” counts the displays with more than that number of alarms. The pilot cutoff reduced average absolute deviation in all four comparisons. Yet **three of four exceeded capacity more often**. On Excel with Phi the rule produced 36.63 flags on average. It exceeded 27 on 423 of 480 displays. The same full-derived cutoff with retrieved evidence produced 43.04 flags on average.

The swap-minus-evidence direction was negative on all four panels and stayed negative after each separate deletion of a linked transfer group. Fitting another boundary using the pilot’s retrieval scores changed the policy as well as the evidence. All four point comparisons stayed negative. Of 480 full-history pilot rankings, 12 Qwen and 17 Phi had an exact tie across positions 17 and 18. [All cutoff policies, including deletions](results/capacity_rules.csv) · [Ties, counts, errors and overages](results/capacity_load.csv)

## What the comparison supports

An offline fixed quota, a score cutoff and a pilot percentile address separate operating questions. Only the fixed quota guarantees list length on the observed panel. The pilot rule is feasible before the target panel is complete, while its real-world workload and timing remain untested. None has been evaluated against independently established conflicts. The experiments retain the same publisher, proposals, lexical selector, BF16 scores and single-token interface. Frequency of list changes cannot tell us which list a reviewer should use.

The [public verifier](reproduce_capacity.py) uses only Python’s standard library. The start-specific and advance policies require the original private score arrays for exact replication, as documented in [the code](capacity_policy.py) and [the reconstruction guide](REPRODUCE.md).
