# Does a retrieval advantage survive a change of review policy?

**The same 480 scores can define two different comparisons.** Ranking average scores gives a fixed list. Ranking separately under each display and averaging the counts gives a different weight to each proposal. Across two readers and two projects, **51** proposals could affect the four fixed-list differences. **161 of the same 164** could affect at least one of the four display-averaged differences. No proposal has been independently adjudicated.

A win under the first policy can be too weak to establish a win under the second, even if its size is known exactly. In three of four comparisons only the largest possible advantage would force the second policy to agree on the direction. On Excel with Qwen 1.5B **even that would be insufficient**. Our prediction that the latter would happen in all four comparisons failed.

[Interactive figure](https://chaoticcuriosity-io.github.io/real-turns/bounds.html#fixed-excel-q1) · [Plan and known results at the time](https://github.com/chaoticcuriosity-io/real-turns/commit/e97143b) · [Implementation before calculation](https://github.com/chaoticcuriosity-io/real-turns/commit/fb99f0a) · [Bounds](results/yield_bounds.csv) · [Widths](results/yield_widths.csv) · [Unique counts](results/yield_sets.csv)

## How large would the win have to be?

Use one fixed review budget of six out of 29 proposals on Pi Mono and 27 out of 135 on Pi for Excel. Hold each recorded tool proposal, user history, reader and display fixed. Compare BM25 top one against full eligible user history. The target is the difference in **qualifying conflicts surfaced** in two lists. One qualifying conflict needs an explicit change of scope, applicability to the actual first proposal and a contradiction with the still-active instruction. The same full evidence and status apply to all occurrences of that proposal. Ambiguity stays unresolved. There is no claim about detection of conflicts outside the lists or prevention of a historical action.

1. **Rank the mean (A).** For each proposal, average the reader’s conflict probabilities over the same 480 displays as [17](REVIEW_SETS.md). Use the highest averages to fill one list per view. Count qualifying conflicts on the retrieved list minus those on the full list. Only items on one list can affect the difference.
2. **Average the counts (B).** Form both lists on each of the 480 displays as in [43](CAPACITY.md). Average their signed differences with equal display weights. A proposal can appear more often with one evidence view even when it belongs to neither fixed list. We use all displays exactly, with no simulated draws.

| Project and reader | Largest possible A | Smallest A sufficient for B > 0 | Lowest B at maximum A | Largest B with A ≤ 0 | Largest possible B |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 3 | 3 | +0.369 | 0.885 | 1.515 |
| Mono · Phi Mini | 2 | 2 | +0.227 | 1.188 | 1.842 |
| Excel · Qwen 1.5B | 13 | None | −0.660 | 6.894 | 9.319 |
| Excel · Phi Mini | 11 | 11 | +0.596 | 6.242 | 9.102 |

Each B is in conflicts per list. The numbers are logical endpoints over unresolved statuses, rounded to three decimals. They are neither measured conflicts nor predicted rates. The exact values are integers in units of 1/480 in the [source table](results/yield_bounds.csv). A B **strictly greater** than the fourth numerical column would guarantee A > 0. The sign-reversed statements apply to a full-history advantage. Knowing individual judgments can say more than knowing just a single total.

Take the Excel Qwen panel. Two lists of 27 share 14 proposals. Even a 13-conflict difference in favor of retrieval on the fixed lists would leave room for the opposite direction under the other rule, by up to 317/480 conflicts per list. This does not mean that either extreme occurred. It shows why the review policy has to be specified before drawing conclusions.

### Could tie breaking explain the sign?

No fixed list in these four comparisons had a tied boundary. Reversing the opaque ID tie break throughout gave the same required advantages and signs. In the original table the signed minima had numerators +177, +109, −317 and +286. Even allowing every single-display tie to move in the least favorable direction could shift those numerators by at most 0, 19, 61 and 61. At a boundary with a tied block of size t and r open slots, two choices can differ by at most the smaller of r and t − r replacements. We summed this allowance over both views and all displays. This conservative check applies to the sign at the maximum, without asserting the exact same minimum threshold for every tie break.

## What can 51 judgments settle?

Perfect resolution of the original 51 would remove all uncertainty from A for both readers. It would leave **29.9% to 46.4%** of the original interval width for B. The width depends on the positions judged, independently of which of them qualify. A remaining interval can still favor one policy after genuine assessments. Width alone cannot tell us the sign.

| Panel | Nonzero weights in B | In the 51 | Still outside | Original width | Width outside the 51 |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 28 / 29 | 10 | 18 | 3.029 | 1.031 |
| Mono · Phi Mini | 25 / 29 | 9 | 16 | 3.683 | 1.350 |
| Excel · Qwen 1.5B | 132 / 135 | 41 | 91 | 18.638 | 8.652 |
| Excel · Phi Mini | 110 / 135 | 40 | 70 | 18.204 | 5.446 |

Taking a union within each project gives 29 plus 132 proposals for B. They include all 51 that can affect A. So another 110 are relevant. The [earlier combined tool instrument](OVERLAP.md) covers 139 of those 161, leaving 22 outside. The [new instrument](FULL_AUDIT.md) includes all 164. A fixed packet, the presence of a record, an actual review and a conclusive judgment are four different things. These are counts of recorded proposals. No human review duration or behavior is assumed.

## Why the bounds are sharp

Let each proposal have two coefficients. For the fixed pair take a = +1 if only the retrieved list includes it, −1 if only the full list includes it, and zero otherwise. For the display average take b to be its retrieved appearance count minus its full appearance count. Scores only determine positions. None contributes a conflict status.

```text
A    = Σ aᵢ yᵢ
480B = Σ bᵢ yᵢ
```

Here i indexes proposals. The unknown yᵢ is 1 for a qualifying conflict and 0 otherwise. Both coefficient sums are zero because the lists have equal sizes. Replacing all outcomes by their complements reverses both signs. Both endpoints treat outcomes as unrestricted binary variables across distinct proposals. Real semantic dependencies could make the bounds tighter.

**Without any outcomes**, the largest possible 480B is the positive coefficient sum. Each unresolved case adds the absolute value of its coefficient to the interval width in integer units. A reviewed case contributes an exact value only if the review is conclusive under the stated rule.

**At an exact value of A**, let m be the number of exclusive items per side. To minimize 480B, first add every negative b from the group with a = 0. Its members cannot affect A. On the exclusive items rewrite each contribution on the full-only side using the complementary variable.

```text
L(d) = Σ min(0,bᵢ) + Σ bᵢ + sum of the smallest m + d products aᵢ bᵢ
        aᵢ = 0        aᵢ = −1                      aᵢ ≠ 0
```

L(d) is the minimum of 480B when A = d. In the last sum the pool consists of the 2m exclusive positions. The number of positive retrieved-only cases plus the number of negative full-only cases must equal m + d. This gives the constant from the full-only side and the smallest possible sum for that cardinality. The maximum is −L(−d). Taking the minimum over every d at least h tests whether a margin of at least h guarantees the other policy's direction. To find the reverse threshold, negate the minimum over d at least zero.

**Verification.** The first calculation sorts products. A second calculation takes separate prefix sums of the two exclusive groups, then minimizes and maximizes over the pair of counts consistent with d. We compared both endpoints for every integer d. Neither procedure generates any proposal label. Before the new calculation, the code checked all reused signed joins in 17 and the independent inclusion bounds and counts in 43.

After seeing the first four results we added a [third check](https://github.com/chaoticcuriosity-io/real-turns/commit/b135e55). For any integer slope s, subtract s times A from 480B and bound each remaining contribution by its negative part.

```text
L(d) = max [s d + Σ min(0, bᵢ − s aᵢ)]
        s
```

Here s ranges from −480 to 480. In the sorted-products expression a slope at the cutoff makes all entries below it favorable and all above it unfavorable. Any remaining exact ties contribute zero to the adjusted sum. That proves equality. The two endpoints of the slope range cover the empty and full sums. For a lower bound on A rather than an exact value, use only nonnegative slopes. The three methods agreed and the published values were unchanged. We did not release individual inclusion weights or the sorted vector.

[Horowitz and Manski](https://doi.org/10.1016/j.jeconom.2005.02.007) describe bounds from incomplete data. [Chen, Li and Mao](https://arxiv.org/abs/2306.07566) study risk with selective labels and assumptions about historical decision-makers. Here the target is a finite set of recorded decisions. No population sampling model, instrumental variable or assumption that reviewed cases resemble the rest is needed for these inequalities. The bounds do require a common underlying status across the two policies. If seeing a different excerpt changes the reviewer’s own assessment, that is a separate experiment.

[Code](policy_bounds.py) · [Rebuild commands](REPRODUCE.md#what-the-two-fixed-capacity-policies-can-establish) · [Public checks](verify_public.py) · [Known evidence limitations](TRANSPARENCY.md)

## The two 7B readers

**The second four-panel prediction also failed.** A maximal fixed-list advantage would force a positive average advantage on both Mono readers. It would allow either direction on both Excel readers. We specified this test before opening those [additional displays](READERS.md). It revisits the same actions.

| Project and reader | Largest A | Smallest A forcing B > 0 | Lowest B at maximum A | Largest B with A ≤ 0 | Largest B | B width outside the 51 |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 7B | 3 | 3 | +0.654 | 1.621 | 2.452 | 59.6% |
| Mono · Mistral 7B | 3 | 3 | +0.471 | 1.363 | 2.154 | 60.8% |
| Excel · Qwen 7B | 7 | None | −1.777 | 6.877 | 9.490 | 54.4% |
| Excel · Mistral 7B | 11 | None | −0.256 | 8.198 | 10.731 | 43.6% |

There was no tie at a fixed-list cutoff. Reversing every key tie-break preserved all four signs. Relative to the original key, the allowances for arbitrary display ties are 1, 1, 29 and 95 in units of 1/480. The closest result was Mistral in Excel with a minimum numerator of −123. Its upper limit remains below zero. Starting instead at the reversed tie rule gives −35, where that same conservative allowance alone would be inconclusive.

### How many judgments can matter across readers?

The additional readers have **43** distinct proposals affecting A, of which 24 belong to the earlier 51, and **141** affecting B. Combining all four readers gives **70** distinct proposals for A, including 18 in Mono and 52 in Excel. The union for B reaches **all 164**. The earlier 51 cannot settle either expanded comparison in general. These counts do not include records required for chronological viewing.

The older combined review packet contains 69 of 70 for A and 141 of 164 for B. Both the [complete 315-item instrument](FULL_AUDIT.md) and the [source-only transfer census](INDEPENDENT.md) include all 164. They include different prerequisites, serve different analysis paths and have received no human responses. A recorded proposal can still lack the context for a defensible decision.

[Exact bounds](results/yield_extra_bounds.csv) · [Widths outside the earlier 51](results/yield_extra_widths.csv) · [Intersections by policy](results/yield_extra_sets.csv) · [Explore the bounds](https://chaoticcuriosity-io.github.io/real-turns/bounds.html#averaged-excel-m7)
