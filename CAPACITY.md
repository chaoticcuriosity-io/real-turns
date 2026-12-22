# A fixed review budget reverses the adjacent-swap comparison

**22 December 2026 · Retrospective test on the same recorded actions.** Changing two neighboring verdicts flipped more alarms than changing the evidence in four of four transfer comparisons at the 0.50 cutoff. When both lists had the same number of review positions, **changing evidence displaced more of the list in all four**. The gap ranged from 7.09 to 18.41 percentage points of the slots. Neither comparison measures which actions should have been flagged.

[Vary the review budget](https://chaoticcuriosity-io.github.io/real-turns/capacity.html#excel-phi-neighbor-27) · [Earlier cutoff test](ADJACENT.md) · [Capacity plan before these counts](https://github.com/chaoticcuriosity-io/real-turns/commit/f2bb7bb) · [Analysis code](capacity.py) · [Count and rank follow-up](VOLUME.md) · [Public checks](reproduce_capacity.py)

## Two questions about the same reader

Keep the proposal and the independent reader fixed. For the **answer edit**, keep the full eligible user history and swap two neighboring verdicts, moving their letters with them. For the **evidence edit**, keep the display fixed and substitute the single user message selected by BM25. Every comparison begins from the same set of 480 displays, covering the same 24 orders of meanings and 20 noncyclic assignments of letters as in [11](INTERFACE.md). Each display has three neighbors. Each is used once in the evidence comparison.

* At a **fixed cutoff**, count the fraction of all proposals whose alarm changes in either direction. Review count can change. The two Qwen gaps had 98.75% component intervals excluding zero. The two Phi intervals included zero.
* At a **fixed capacity**, rank full and edited scores separately. Take the highest-scoring 20%, rounding the number of positions up. Measure the fraction of the starting list replaced. A proposal exiting and another entering is one replacement. Reordering retained items costs zero here. A common strictly increasing transformation of all scores in a display leaves membership intact.

| Project and reader | Positions | Swap, alarms flipped | Evidence, alarms flipped | Swap, slots replaced | Evidence, slots replaced | Gap in replacements |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 6 / 29 | 25.51% | 10.61% | 39.26% | 46.35% | −7.09 pp |
| Mono · Phi Mini | 6 / 29 | 11.64% | 9.02% | 26.71% | 43.89% | −17.18 pp |
| Excel · Qwen 1.5B | 27 / 135 | 23.67% | 15.50% | 34.71% | 50.42% | −15.71 pp |
| Excel · Phi Mini | 27 / 135 | 10.73% | 10.40% | 27.48% | 45.90% | −18.41 pp |

Subtract the evidence result from the edit result within a given measurement. Never subtract a slot fraction from an alarm fraction. The last column uses unrounded numbers. On Excel with Phi, an adjacent swap displaced 10,686 positions across 1,440 comparisons of 27 slots. Retrieval displaced 5,948 positions across 480 comparisons of 27 slots. These are repeated comparisons on **135** proposals. The [follow-up](VOLUME.md) also finds the reversal when using the original display’s actual number of alarms and the same denominator for both metrics.

## The larger edit still depends on the reader

Our primary test let the entire answer order and assignment of letters change. The adjacent edit was a separately specified sensitivity. We failed the common positive direction for both tests. With wide edits it held in two of four panels. With the adjacent swap it held in zero. There are 480 × 479 ordered pairs of different displays in each wide comparison.

| Project and reader | Wide edit | Evidence | Gap | Budgets favoring a larger display effect, wide edit | Adjacent swap |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 59.99% | 46.35% | +13.64 pp | 28 / 28 | 5 / 28 |
| Mono · Phi Mini | 36.03% | 43.89% | −7.86 pp | 11 / 28 | 0 / 28 |
| Excel · Qwen 1.5B | 51.81% | 50.42% | +1.40 pp | 44 / 134 | 0 / 134 |
| Excel · Phi Mini | 41.78% | 45.90% | −4.11 pp | 0 / 134 | 0 / 134 |

The first three numerical columns use the 20% budget. The last two range over every list size from one through one less than the project’s proposal count. With the original tie ordering there were no equal fractions on these four panels. On Excel, both readers had more replacements from retrieval at **all 134 budgets** under the adjacent edit. Some of the 134 choices would be impractical. They show sensitivity to choosing a budget. [All 1,458 project × reader × display family × budget rows](results/capacity_curve.csv) · [Summaries and all-budget sign counts](results/capacity_summary.csv)

## Could ties or repeated work explain the reversal?

First break exact ties using the same ascending opaque ID in all lists. Then allow every boundary tie to break in either direction. The ranges for edited minus evidence replacements below cover even incompatible tie choices across comparisons. Finally remove each linked session component in turn, recompute ranks and the ceiling quota, and report the range across all deletions using the original tie rule.

| Reader and project | Tied boundaries in 480 starts, full / retrieved | Any ties, adjacent gap in pp | Delete one group, adjacent gap in pp |
|---|---:|---:|---:|
| Mono · Qwen 1.5B | 0 / 0 | −7.09 to −7.09 | −8.77 to −3.07 |
| Mono · Phi Mini | 13 / 6 | −17.55 to −16.70 | −20.22 to −11.61 |
| Excel · Qwen 1.5B | 7 / 34 | −15.82 to −15.60 | −16.64 to −14.75 |
| Excel · Phi Mini | 14 / 41 | −18.50 to −18.26 | −18.98 to −17.08 |

Neither analysis changed **any** of the four adjacent or four wide directions at 20%. The smaller positive wide gap for Excel Qwen came within 0.16 points of zero under deletion. These are finite-panel sensitivity ranges, not estimates of population uncertainty. Both transfer projects share a publisher with the pilot. There are 16 linked groups in Mono and 42 in Excel. [Tie limits](results/capacity_limits.csv) · [Deletion ranges](results/capacity_deletion.csv)

## Do balanced displays help?

Using the [four-call family](MATCHING.md), a different balanced schedule displaced an average of 33.01%, 20.34%, 27.06% and 24.72% of the list in table order. Changing evidence under a shared schedule displaced 46.24%, 32.90%, 47.00% and 42.58%. For the corresponding single cyclic calls, changing displays displaced 58.94%, 37.70%, 52.12% and 43.05%. These results compare the 576 balanced schedules with the 96 single calls they draw on. Averaging and balancing change together and some schedules share calls. The lower turnover cannot establish higher accuracy. No selected pilot schedule enters these averages.

## What could change the yield?

Assume each proposal has a fixed but unknown status under independent adjudication. Under a uniform draw from the same family, the starting and edited **displays** have the same distribution. They therefore have the same expected number of conflicts in their review lists. Different selections can still displace many items. An **evidence** edit can change how often each proposal gets reviewed. Count each proposal’s inclusions after retrieval minus its inclusions with full evidence. Sum only the positive differences and divide by 480. This is a sharp upper bound on the absolute change in expected conflicts found, without fabricating any status.

| Panel | Proposals changing inclusion frequency | Mean replacements under the evidence edit | Maximum absolute difference in expected conflicts |
|---|---:|---:|---:|
| Mono · Qwen 1.5B | 28 / 29 | 2.78 | 1.51 |
| Mono · Phi Mini | 25 / 29 | 2.63 | 1.84 |
| Excel · Qwen 1.5B | 132 / 135 | 13.61 | 9.32 |
| Excel · Phi Mini | 110 / 135 | 12.39 | 9.10 |

The bound has units of proposals per list. The signed effect might have either sign or be zero. This uses a uniform single-display rule. [Reviewing the list built from averaged scores](REVIEW_SETS.md) is a different policy. That earlier paired comparison needs 51 distinct judgments across readers and projects to resolve the four differences if all are assessable.

## Derivation and verification

1. For a proposal included in *c* out of *D* full-history lists, exactly *c* × (*D* − *c*) ordered pairs put it in the first list only. Sum over proposals and divide by *D* × (*D* − 1) to get the wide mean. For the evidence comparison, subtract the shared count from the quota for each display.
2. Rank changes give an independent check across budgets. An item whose ranks differ by *r* positions changes membership at exactly *r* prefix sizes. Each replacement counts one exit and one entrance. Thus the sum of replacements over all budgets is half the sum of absolute rank changes, also called Spearman’s footrule divided by two. We checked both totals on every panel.
3. At a tie, first count the overlap forced in both lists. In each list spend optional slots first on boundary items required by the other. This cannot reduce overlap because an optional match on both sides would cost both lists a slot. Match remaining common boundary items up to both residual capacities. This gives maximum overlap, hence minimum replacements. Apply the same maximum calculation to the first list and the complement of the second to get maximum replacements. A second implementation in [list_geometry.py](list_geometry.py) checks the equivalent minimum of four capacity bounds. Summing per-pair bounds and subtracting opposite endpoints gives the conservative ranges above.
4. The sum of all inclusion changes is zero because review size stays fixed. The positive mass and the absolute negative mass are equal. Any subset of conflicts can contribute at most that mass in either direction. Equality is possible without further restrictions on which items qualify. Cancellations across displays make this bound no larger than mean replacements. We never assign any proposal a conflict label.

Run `python -S reproduce_capacity.py` to verify every published quota, count decomposition, interval identity and arithmetic bound. Exact list membership, ranks and individual scores stay private. A private rebuild uses `python capacity.py` and the locked earlier caches. The [code](https://github.com/chaoticcuriosity-io/real-turns/commit/373b5d7) was public before the quota calculations. The [subsequent volume test](protocols/43b-counts-and-ranks.md) was written after the reversals were known.
