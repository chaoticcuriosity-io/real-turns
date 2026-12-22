# Which conclusions survive without case pairings?

**On Qwen 1.5B, the alarm counts alone establish that switching to a uniformly drawn different display flips more alarms on average than retrieving one user message.** Even the smallest possible gap consistent with those counts is +10.02 percentage points in Mono and +9.00 in Excel. No one needs to see an individual decision or trust a cross-display join to check that direction. Phi Mini requires more information.

[See how the ranges shrink](https://chaoticcuriosity-io.github.io/real-turns/changes.html#totals) · [Calculation fixed before computing these limits](https://github.com/chaoticcuriosity-io/real-turns/commit/29a82af) · [Code](menu_bounds.py) · [Integer results](results/menu_bounds.csv) · [Original comparison](INTERFACE.md) · [Neighboring swaps](ADJACENT.md)

This is a retrospective audit. We knew the fully paired results. We asked how much of each result a reader could verify from less data. We added no observations. No analysis of the counts alone can establish whether a flag was justified.

## What an auditor is given

Each reader saw the same project proposals under **480 displays**, crossing 20 assignments of letters with 24 orders of the verdicts. An alarm means the normalized probability of the conflict option was at least 0.50. Compare two full-history displays, either any ordered pair of distinct displays or one of three swaps of adjacent options. For retrieval keep the display fixed, replacing eligible user history with BM25 top one. Average over starting displays and proposals, counting flips in either direction.

The quantity below is the percentage that flip after changing the display **minus** the percentage that flip after changing evidence. Positive means more display flips on average. It need not hold on every display or proposal.

1. **Counts only.** Use [total alarms](results/menu_conditions.csv) per display, separately for full and retrieved evidence, and assume the same proposals in every column. Do not use any information about which alarms coincide.
2. **With retrieval changes.** Also give [how many alarms changed after retrieval](results/menu_changes.csv). A single pooled disagreement count for each project and reader suffices. Keep the overlap between two different displays unknown.
3. **Fully paired.** Compare with the [earlier full-display disagreements](results/variation_fractions.csv) and [swap totals](results/adjacent_effects.csv), which used the actual private pairings. The [edge table](results/adjacent_edges.csv) already reports both directions for each swap. This last column is a published aggregate, not a theoretical endpoint.

## Two project transfers

| Project and reader | Edit | Counts only | With retrieval changes | Fully paired |
| --- | --- | ---: | ---: | ---: |
| Mono · Qwen | Any | +10.02 to +41.90 | +29.91 to +36.56 | +32.85 |
| Mono · Phi | Any | −5.76 to +17.05 | +6.80 to +12.25 | +8.12 |
| Excel · Qwen | Any | +9.00 to +33.86 | +23.31 to +29.43 | +25.83 |
| Excel · Phi | Any | −9.28 to +16.25 | +3.75 to +10.67 | +6.57 |
| Mono · Qwen | Swap | −6.65 to +35.19 | +13.24 to +29.84 | +14.90 |
| Mono · Phi | Swap | −11.09 to +19.00 | +1.46 to +14.20 | +2.62 |
| Excel · Qwen | Swap | −7.85 to +26.72 | +6.46 to +22.28 | +8.16 |
| Excel · Phi | Swap | −14.26 to +18.84 | −1.23 to +13.26 | +0.32 |

All entries are percentage points. Both edits use the same 29 Mono and 135 Excel proposals on both readers. **Two of eight** signs follow from the counts alone. **Seven of eight** follow with the retrieval change totals. These comparisons reuse cases. The ranges are logical limits on this sample. They have no confidence level. A small positive lower limit can coexist with a [sampling interval](ADJACENT.md) spanning zero, because that interval asks how sensitive the result is to the set of groups sampled.

### The one sign that still needs the cross-display pairing

In Phi on Excel, retrieval flipped the alarm in **6,741 of 64,800** comparisons. Repeating the same starting comparisons for each of three swaps gives 20,223 of 194,400. The two display totals on each swap permit 17,838 to 45,998 flips in all. The actual paired count was **20,854**. Thus swaps produced 631 more changes across the comparisons, or +0.32 points. The extra information was in which alarms changed. It cannot be read from the two sets of totals alone.

## Pilot, reported separately

| Project and reader | Edit | Counts only | With retrieval changes | Fully paired |
| --- | --- | ---: | ---: | ---: |
| Extensions · Qwen | Any | +11.83 to +37.98 | +26.63 to +31.91 | +29.29 |
| Extensions · Phi | Any | −5.58 to +8.86 | +1.71 to +5.25 | +3.26 |
| Extensions · Qwen | Swap | −6.12 to +28.51 | +8.67 to +22.44 | +10.43 |
| Extensions · Phi | Swap | −8.96 to +9.90 | −1.67 to +6.29 | −0.39 |

The 82 pilot proposals helped motivate this work. They supply no additional transfer project.

## Why both endpoints are attainable

Treat each display as a set of proposals that triggered an alarm. This is a counting argument over possible set overlaps. We never assign an alternative label, score or prediction to a recorded proposal.

**Two sets.** If the sets contain x and y of the same n proposals, their overlap cannot exceed the smaller count. They must overlap by at least x + y − n if that sum is positive. Subtract twice the overlap from x + y to get the size of the symmetric difference. These are the usual [Fréchet bounds for fixed margins](https://doi.org/10.1007/978-0-387-09686-5_3) applied to a binary decision. See also [Dobra and colleagues, section 2.3](https://www.stat.cmu.edu/~arinaldo/papers/IMA_final.pdf#page=8).

```text
|x − y| ≤ changes ≤ min(x + y, 2n − x − y)
```

Here x and y count alarms in two conditions and n counts the proposals common to both. Changes count proposals flagged in just one condition.

**Fewest display changes.** Put the sets in one nested order by size. The smaller set in every comparison is then contained in the larger one. This simultaneously attains the lower endpoint for all comparisons, including the subset of neighboring swaps.

**Most neighboring changes.** Split displays by whether the order of meanings has an even or odd number of inversions. A neighboring swap always switches parity. Within each parity choose sets nested by size, starting at opposite ends of the same ordered universe for the two parities. Each neighboring pair then has the least overlap permitted by its counts. This works simultaneously on all 1,440 directed edges. It would fail on a triangle, which is why summing arbitrary pairwise upper limits need not give a sharp answer for the broad edit.

**Most changes across all displays.** Count by proposal instead of by display. The total number of alarms across all displays is fixed by the column sums. A proposal flagged on k of the m displays contributes the following number of ordered disagreements.

```text
g(k) = 2k(m − k)
T = nq + r,   0 ≤ r < n
largest possible total = (n − r)g(q) + r g(q + 1)
```

Here m is 480, k counts displays flagging one proposal, g counts its ordered disagreements, T is the sum of full-history alarm counts, n is the number of proposals and q and r are the quotient and remainder on dividing T by n.

The function g is concave. Moving a unit from the larger to the smaller of two counts differing by at least two strictly increases their sum of g values. The most even counts are feasible with the specified column sums. On a circle of n positions, each column of size x can occupy x consecutive positions, beginning immediately after the preceding column ends. No column visits a position twice. After T positions each has been visited q or q + 1 times. This proves the upper endpoint without any assumption about independence.

**Subtracting retrieval.** Whatever the full-history sets, each retrieved set can attain its smallest or largest allowed overlap with its own full-history counterpart. If an overlap has already been given, the same full-history set can still accommodate that overlap. There are no further restrictions on retrieved sets in this calculation. Each display has the same number of neighbors, so the retrieval rate uses the original 480 starts for either edit. This proves sharp endpoints under the named restrictions, separately for each row. Two endpoints from different rows need not be possible simultaneously.

## What these checks leave open

We deliberately ignore other information, including identical prompts, linked groups, rank statistics and overlap counts across specific displays. Actual reader behavior could rule out many arrangements of sets. We make no claim that every intermediate value is attainable. If a display excluded proposals or used a different cohort, equal denominators would be insufficient. The [input inventory](REPRODUCE.md#what-the-tokenizer-check-found) is a separate check on the study design.

This method uses aggregates but **does not guarantee privacy**. Many overlapping releases can narrow what is possible about a small group. Follow the [release rules and incident record](TRANSPARENCY.md) before sharing any new breakdown.

## Check the claim using only the information in each column

Place [menu_bounds.py](menu_bounds.py) beside a folder named `results`. For the first command the folder needs only [menu_conditions.csv](results/menu_conditions.csv). Add [menu_changes.csv](results/menu_changes.csv) for the second. Both commands work with standard Python offline.

```text
python -S menu_bounds.py --counts-only
python -S menu_bounds.py --with-overlap
```

In a full checkout run `python -S menu_bounds.py --check` to compare the exact integers with the fully paired rates. In [menu_bounds.csv](results/menu_bounds.csv) the retrieval columns divide by `retrieval_pairs`. All display and gap counts divide by `display_pairs`, which multiplies that denominator by 479 or 3. Multiply by 100 for percentages or percentage points. An independent calculation in [verify_public.py](verify_public.py) counts separated pairs at every integer cutoff of the display totals and enumerates undirected adjacent pairs. It uses no reconstruction of the private events.
