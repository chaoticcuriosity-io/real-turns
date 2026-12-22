# How close can any single review list get?

**No fixed list could agree with more than 52.7% of the review positions on average for Qwen 1.5B on Mono.** With six places available, that ceiling is about 3.16 shared proposals on average. Even a list chosen with access to every display has this limit. For Phi Mini on Mono the corresponding ceiling is 75.1%. Agreement concerns membership. A change in rank between two members of the same shortlist costs nothing.

[Question and design](https://github.com/chaoticcuriosity-io/real-turns/commit/e7dd866) · [Privacy amendment](https://github.com/chaoticcuriosity-io/real-turns/commit/271f10a) · [Code before analysis](https://github.com/chaoticcuriosity-io/real-turns/commit/b9325cf) · [Why a fixed quota matters](CAPACITY.md)

## When all displays are known

Give each of the 480 noncyclic displays the full eligible history and the same recorded proposals. Rank proposals by conflict score and keep the top 20% rounded up. One display is a combination of a letter assignment and the order of the four verdicts.

Count each proposal’s appearances across the 480 lists. For any single fixed list, the sum of its members’ counts gives its total overlap with the 480. The largest sum comes from the proposals with the most appearances. This is the familiar [multiwinner approval voting rule](https://www.dbai.tuwien.ac.at/proj/sudema/papers/aij-guarantees.pdf) applied to displays. The number of unshared positions left over is a lower bound attained by at least one fixed list. There is no requirement that the fixed list itself occur in the study. Every model input is a recorded proposal with real user evidence.

| Transfer and reader | Slots | Minimum unshared | Minimum share | By mean probability | By mean rank |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 6 | 1,363 / 2,880 | 47.33% | 47.33% | 47.47% |
| Mono · Phi Mini | 6 | 717 / 2,880 | 24.90% | 25.80% | 24.90% |
| Excel · Qwen 1.5B | 27 | 5,015 / 12,960 | 38.70% | 38.83% | 39.73% |
| Excel · Phi Mini | 27 | 4,038 / 12,960 | 31.16% | 31.84% | 32.04% |

Averaging the 480 probabilities comes within one percentage point of the best fixed list in all four full-history transfers. The remaining disagreement is large. At this quota, optimizing the aggregation rule could remove at most 26 / 2,880 positions, about 0.90 percentage points, on these panels. Changing the evidence or the reader would be a different experiment. See [every budget](results/consensus_curve.csv), including the original pilot and the retrieved view. The single-slot and all-but-one-slot optima are suppressed because either can disclose a single proposal’s frequency.

**Applying a fixed cutoff gives a different bound.** For each proposal take the smaller count of alarms and nonalarms. Any decision that stays fixed as the interface changes must disagree at least that many times. Summing over proposals and dividing by all proposal-display pairs gives minimum disagreement of 35.48% and 11.25% on Mono for Qwen and Phi, and 32.27% and 11.58% on Excel. A cutoff of 0.50 on the mean probability gives 35.52%, 11.25%, 32.33% and 11.58% respectively. This is disagreement with a fixed binary policy. The real cases can be irrelevant or unresolvable, so there is no estimate of an authorization error. [Cutoff counts](results/consensus_alarm.csv)

## When only four calls are available

A list that is best on its own four displays may be unstable elsewhere. We selected four displays from a group of 96. We compared each resulting shortlist against **each of the other 384 individual displays**, with disjoint letter assignments. There are five ways to hold out the comparison displays this way. In each we tried all 576 schedules that balance each verdict’s letter and position. The 2,880 schedules reuse the same 29 or 135 proposals. The groups of 384 overlap across the five comparisons. There are no new independent users here.

The first method ranks by average probability. The second counts appearances in the four individual lists and uses average probability to break a tie. The third uses average rank and breaks ties the same way. An opaque key resolves any remaining ties. The table gives mean **unshared** positions as a percentage of review capacity. Smaller values mean more agreement.

| Full history | Mean probability | Count then probability | Mean rank | Count change in points | Blocks improved |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 50.41% | 51.22% | 50.66% | +0.80 | 0 / 5 |
| Mono · Phi Mini | 28.12% | 27.37% | 26.40% | −0.76 | 5 / 5 |
| Excel · Qwen 1.5B | 42.82% | 42.93% | 43.06% | +0.11 | 2 / 5 |
| Excel · Phi Mini | 34.87% | 33.96% | 34.40% | −0.92 | 5 / 5 |

These readers are exploratory. Counting appearances reduced loss in both Phi panels and increased it in both Qwen panels. Reversing the key kept those four directions. Replacing the within-count probability tie rule with the opaque key made the count method worse than mean probability on **all four**. In Excel, 2,771 of 2,880 Qwen schedules and 2,826 of 2,880 Phi schedules split a count tie. The secondary choice determines part of what is measured. At 30%, the Qwen Excel difference changed sign. On retrieved evidence at 20%, the same reader and project also changed sign. [All quotas tested](results/consensus_summary.csv) · [Every held-out block](results/consensus_folds.csv)

This comparison asks about agreement with individual decisions. The [earlier four-call comparison](DISJOINT.md) used a different target, the single list produced by averaging 480 probabilities. An intervention can improve agreement with one target while worsening it for the other.

## The separate test on two 7B readers

The [criterion](protocols/53-votes-and-ranks.md) requires counting appearances to reduce mean unshared positions in all four full-history transfers at the 20% quota. This part was committed before the new displays were scored. The smaller-reader results do not count toward that test.

**The 7B readers passed this test.** With four readings and a 20% budget, counting list appearances before consulting probabilities reduced average replacement by 1.36 to 6.75 percentage points on these four transfers. Every block gave the same direction. It also survived reversing the tie key and using only the key within count ties. Mean rank did better than Count on both Mistral panels. An improvement over the mean does not make Count the best method.

| Project and reader | Best | Mean | Count | Rank | Key | Count − Mean | Five block gaps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 7B | 17.95 | 21.00 | 19.64 | 20.22 | 19.76 | -1.36 | -1.81 / -1.24 / -1.09 / -1.22 / -1.46 |
| Mono · Mistral 7B | 24.48 | 30.74 | 26.41 | 25.68 | 27.09 | -4.33 | -3.69 / -4.10 / -5.49 / -4.43 / -3.96 |
| Excel · Qwen 7B | 21.63 | 25.97 | 24.18 | 24.64 | 25.21 | -1.79 | -1.62 / -1.79 / -1.97 / -1.80 / -1.75 |
| Excel · Mistral 7B | 26.61 | 37.49 | 30.75 | 28.72 | 30.51 | -6.75 | -6.15 / -5.77 / -7.48 / -7.51 / -6.83 |

The first five numerical columns give percentages of positions lost. Best is the minimum possible using knowledge of all 384 comparison lists in each block. Key uses the appearance count with ties resolved only by the existing proposal key. The last two columns give percentage point gaps from the unrounded totals, first combined and then by block in fixed order. Each block contains 576 four-call schedules.

| Project and reader | Better | Equal | Worse | Split ties | Best tie | Worst tie |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 7B | 875 | 1690 | 315 | 1318 | 18.96 | 21.70 |
| Mono · Mistral 7B | 1763 | 803 | 314 | 2180 | 25.39 | 29.11 |
| Excel · Qwen 7B | 2198 | 102 | 580 | 2814 | 22.81 | 27.46 |
| Excel · Mistral 7B | 2820 | 8 | 52 | 2845 | 27.96 | 33.61 |

Better, equal and worse refer to Count relative to Mean on each of the 2,880 schedules. Split ties counts schedules where only some equally frequent proposals reach the list. Best and worst tie percentages show attainable endpoints over resolutions of those ties. On both Qwen panels the least favorable tie resolution would lose to Mean. On both Mistral panels it would still beat Mean. These endpoints use the reference lists and cannot be implemented in advance.

At 10% and 30% Count also beat Mean on average in all four full-history comparisons under the primary tie rule. It did so in all four retrieved-view transfers at 20%. These comparisons reuse the same cases, and the criteria concern agreement with a family of displays. [7B totals](results/consensus_extra_summary.csv) · [All five blocks for every policy](results/consensus_extra_folds.csv) · [Every list size](results/consensus_extra_curve.csv) · [Alarm floors](results/consensus_extra_alarm.csv)

## Checks and interpretation

Each comparison is exhaustive on its stated display set, conditional on measurements, floating-point precision, tie policy and equal display weight. There is no claim about the frequency of these interfaces elsewhere. No popularity rule can recover a missed conflict if all the displays share the same mistake. A deployment needs independently judged cases and the actual distribution of evidence and displays.

The [implementation](consensus.py) computes overlap using membership counts. For at least one entire schedule per block it recomputes all six rules and both key directions from Python sets and sorted tuples, then checks the loss to each of the 384 individual lists. It verifies all full-history paired turnovers against [the earlier measurement](results/capacity_curve.csv). The [public verifier](verify_public.py) checks counts, edge masks, bounds, sums and the exact paired differences without accessing the records. See [reproduction](REPRODUCE.md).
