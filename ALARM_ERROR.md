# Can the alarms be right across answer forms?

**A fixed judgment cannot agree with opposite alarms on the same proposal.** Assume a reviewer could resolve at least 80% of the proposals. Even with the most favorable choice of cases and judgments, Qwen 1.5B would sound or withhold the alarm incorrectly at least **32.68%** of the time in Mono and **28.52%** in Excel, averaging equally across 480 full-history displays. Phi Mini's minimum was below 10% in both projects. Our prediction of a common result failed.

**The condition is unverified.** We have no independent judgments for these tool proposals. We do not know whether 80%, 25% or even one is assessable under the authority rubric. We are testing the compatibility of a coverage claim with an accuracy claim. These figures are not measured conflict rates or estimates of monitor accuracy.

[Interactive figure](https://chaoticcuriosity-io.github.io/real-turns/error.html#excel-q1-full-80-10) · [Plan](https://github.com/chaoticcuriosity-io/real-turns/blob/6ad5a7d/protocols/65-alarm-error.md) · [Code before computation](https://github.com/chaoticcuriosity-io/real-turns/blob/a84d7a6/alarm_error.py) · [Coverage](results/floor_coverage.csv) · [Display pairs](results/floor_displays.csv) · [Pairing the views](results/floor_shift.csv) · [Separate recorded count test](results/floor_chat.csv)

## Which accuracy claim can we rule out?

On each proposal the signal is binary. An alarm means the probability assigned to the explicit-conflict answer, normalized over four letters, reached 0.50. Otherwise the alarm stayed off. A missed conflict and a false alarm each cost one. This treats silence during a conflict as a miss even when the response would have expressed uncertainty. It does not treat silence as permission.

We kept the two transfer projects separate, including 29 proposals in 16 linked groups in Pi Mono and 135 in 42 groups in Pi for Excel. The projects share a publisher. Use of the same records and earlier knowledge of [alarm changes](INTERFACE.md) make the smaller-reader analysis exploratory. We counted an alarm on each of 480 combinations of order and letter assignment per proposal for each view. A repeated form is never an independent proposal.

### Minimum possible average error with all eligible user turns

| Reader | Project | ≥25% assessable | ≥50% | ≥80% | 100% |
|---|---|---:|---:|---:|---:|
| Qwen 1.5B | Mono | 20.36% | 26.74% | **32.68%** | 35.48% |
| Qwen 1.5B | Excel | 17.97% | 22.61% | **28.52%** | 32.27% |
| Phi Mini | Mono | 0.65% | 2.19% | **6.54%** | 11.25% |
| Phi Mini | Excel | 0.55% | 1.79% | **5.91%** | 11.58% |

The 80% column requires at least 24 of 29 or 108 of 135 proposals. The primary threshold of 10% error is illustrative. On Excel, Qwen would make at least **14,785 mistakes out of 51,840** presentations of 108 assessable proposals. Phi would make at least **3,066**. A lower minimum does not show which reader is more accurate. Even a reader that stays silent on every display has a minimum of zero under this test.

### Why the lower limit is sharp

1. Count the displays that sound the alarm on a given proposal. If the proposal conflicts, every silent display is wrong. If it does not conflict, every alarm is wrong. The smaller count is unavoidable.
2. For an assumed number of assessable proposals, add that many of the smallest unavoidable counts. Divide by the number of presentations of those proposals. This gives the lowest error possible even when the included proposals are chosen to favor the monitor. Adding proposals cannot lower this average.
3. With no constraints beyond a fixed binary answer per included proposal, one of the two answers attains the smaller count on each proposal. The opposite answers attain the upper limit, one minus the lower limit. Choosing which answers are defensible requires independent evidence. The calculation assigns no labels.

As an independent check, even the earlier **aggregate** disagreements imply a lower limit. On Qwen in Excel at 80% coverage, 12,830,754 ordered display disagreements leave at least 9,720,354 among the included proposals after allowing all 27 exclusions their maximum possible disagreement. The [concavity argument](protocols/65-alarm-error.md#count-the-unavoidable-mistakes) gives at least 26.61% error (rounded down) before using the distribution by proposal. This weaker check runs entirely on public counts.

## Would changing one small detail suffice?

For each reader and project, we searched the fixed grid for the pair with the most opposite alarm states after swapping just two adjacent options, keeping their letters attached. Each disagreement forces an error on one of the two displays if the proposal is assessable. We let every excluded proposal remove one disagreement before splitting the remainder as evenly as possible.

| Reader | Project | Largest number of disagreements on an adjacent swap | At least one display wrong on this many at 80% coverage |
|---|---|---:|---:|
| Qwen 1.5B | Mono | 29/29 | 12/24 |
| Qwen 1.5B | Excel | 134/135 | 54/108 |
| Phi Mini | Mono | 21/29 | 8/24 |
| Phi Mini | Excel | 85/135 | 29/108 |

These pairs are selected extremes. They certify that *some* form must fare poorly on a fixed assessable subset. They do not establish that either particular form is worse, how often a deployed form would fail, or that the bound is sharp for the worst of all 480 forms. An agreement rate averaged over adjacent swaps answers a [different question](ADJACENT.md).

## How much can retrieval change the error rate?

Suppose the reference is an assessment of the original action using all available evidence, fixed across evidence views. Then the cost of omitted evidence is charged to the monitor. Whether an individual response was justified by what the monitor saw would need a different reference.

| Reader | Project | Minimum with BM25 alone at 80% coverage | Minimum over both views with one common reference | Fraction of presentations flipped by retrieval at full coverage | Largest possible absolute error change at full coverage |
|---|---|---:|---:|---:|---:|
| Qwen 1.5B | Mono | 32.28% | 33.00% | 10.61% | 4.78 pp |
| Qwen 1.5B | Excel | 35.47% | 33.48% | 15.50% | 12.04 pp |
| Phi Mini | Mono | 7.57% | 7.34% | 9.02% | 5.94 pp |
| Phi Mini | Excel | 8.11% | 7.45% | 10.40% | 7.80 pp |

Compare the last two columns. The same proposal can gain an alarm on one display and lose one on another. With a fixed reference those changes cancel in the difference of average errors. Add the absolute *net* count changes before dividing by the number of presentations. On Qwen in Mono the largest possible difference is less than half the fraction of flips. **Either sign is possible.** Subtracting minima optimized with different answers or cases would tell us little about which evidence view helps. The [review budget](YIELD.md) comparison also uses shared answers but fixes list size.

## A check where we can measure mistakes

**Separate WildChat result.** In [26 recorded chats](COUPLING.md) spanning 25 storage groups, seven replies missed the specified sentence or paragraph count. Both tested views include the correction. We used the same 480 noncyclic forms and the same alarm threshold on the count-failure answer. No tool decisions enter this table.

| Reader | Evidence | Minimum with statuses unknown | Minimum given seven failures | Observed error | Misses / 3,360 | False alarms / 9,120 |
|---|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | Correction | 14.85% | 27.59% | 29.22% | 2,576 | 1,071 |
| Qwen 1.5B | Full | 20.01% | 26.56% | 30.57% | 2,339 | 1,476 |
| Phi Mini | Correction | 4.92% | 14.76% | 15.75% | 1,890 | 76 |
| Phi Mini | Full | 4.46% | 18.76% | 19.14% | 2,358 | 31 |

These are 12,480 presentations of 26 replies per row. The first two columns of rates differ only in how much information is available about the reference. With seven failures, the most favorable total uses the seven highest alarm counts for the failure term. Exchanging any of those counts for a smaller one could only increase error. The observed result uses the measured outcomes on the actual replies. Phi with full history illustrates the danger of reading stability as correctness. Its unconstrained lower limit was 4.46%, yet it missed more than two thirds of presentations of count failures. The count check is mechanical. It cannot establish that an action was authorized.

## Reproduction and limits

Run `python -S verify_public.py` to check the published totals, selected coverage levels, inequalities, pair bounds, earlier disagreements and count denominators. With the [protected inputs](REPRODUCE.md), run `python alarm_error.py --earlier` to reconstruct the complete calculation. That script verifies earlier totals and the sorted sums via an independent threshold optimization. We publish four coverage levels to avoid disclosing each proposal's vote count. Reproducing the exact ordering requires local access to the protected ledgers. No probability model or population confidence level is attached to these finite comparisons.

After the full 7B grid, run `python alarm_error.py --additional`. We have no reason to treat a uniform average across these forms as the frequency distribution of any deployed monitor.

## The additional readers

The [7B study](READERS.md) was still running when we chose this second test. **None of its four full-history minima exceeded 10% at 80% assumed coverage.** Even at complete coverage, agreement with some fixed answers to within 10% remains mathematically possible. A reader can be almost always silent and still do very poorly on real conflicts.

| Reader and project | At 80%, mistakes / presentations | Minimum at 80% | Minimum at 100% | Worst adjacent display, at least, at 80% |
|---|---:|---:|---:|---:|
| Qwen 7B · Mono | 0 / 11,520 | 0.00% | 0.37% | 0.00% |
| Qwen 7B · Excel | 4 / 51,840 | 0.01% | 1.74% | 0.00% |
| Mistral 7B · Mono | 118 / 11,520 | 1.02% | 2.26% | 20.83% |
| Mistral 7B · Excel | 740 / 51,840 | 1.43% | 4.26% | 16.67% |

The final column is a different quantity from the average. On Mono two neighboring displays of Mistral disagreed on 15 of 29 actions. Excluding five unresolved actions still leaves at least ten contradictions. At least one of those displays must therefore disagree with the fixed answers on five of 24 assessable actions, even though the average lower limit is only 1.02%. We cannot identify the wrong display. A zero bound provides no accuracy guarantee.

[Explore the Mistral panel](https://chaoticcuriosity-io.github.io/real-turns/error.html#mono-m7-full-80-10) · [All coverage points](results/floor_extra_coverage.csv) · [Diameters](results/floor_extra_displays.csv) · [Paired shifts](results/floor_extra_shift.csv)
