# A smaller edit changes the conclusion for one reader

**Swapping two adjacent verdicts changed more alarms on average than the retrieval step in four of four transfers. Only two of four intervals exclude zero.** For Phi on Excel, the gap was 0.32 percentage points. With its standard starting display or either of the bottom two swaps, the direction reversed. A claim that presentation always matters more would go beyond the data.

[Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/changes.html#new-any) · [Secondary plan](protocols/31-adjacent.md) · [Analysis](adjacent.py) · [All counts by swap](results/adjacent_edges.csv) · [Effects](results/adjacent_effects.csv) · [Original comparison](INTERFACE.md)

[What can someone verify without access to the case pairings?](MARGINS.md) From the alarm counts on each display and the total number of flips after retrieval, a reader can check the sign on seven of eight transfer comparisons. The small Phi swap effect in Excel needs additional information about display overlap.

## One step from each starting display

The earlier analysis allowed every letter and every position to change. Here, start from each of its 480 displays. Exchange two consecutive verdicts and move their assigned letters with them. Keep all four meanings and letter assignments fixed. There are three such neighbors per starting display, giving 1,440 directed comparisons or 720 distinct pairs. All were already scored. Each comparison uses exactly the same proposal before and after the change.

Ask whether the 0.50 alarm changes under the swap on full eligible user history. Separately ask whether keeping the starting display and replacing the full evidence by BM25 top one changes the alarm. We weight each proposal equally, using the same distribution of starting displays in each arm. Each start's evidence comparison repeats three times. Neither that repetition nor including each swap in both directions adds independent observations.

| Project and reader | Proposals | Swap two rows | Change evidence | Gap, percentage points | 98.75% component interval | Proposals with larger swap fraction |
|---|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 29 | 25.51% | 10.61% | +14.90 | +13.23 to +16.46 | 29 |
| Excel · Qwen 1.5B | 135 | 23.67% | 15.50% | +8.16 | +5.52 to +10.84 | 107 |
| Mono · Phi Mini | 29 | 11.64% | 9.02% | +2.62 | −1.27 to +8.00 | 21 |
| Excel · Phi Mini | 135 | 10.73% | 10.40% | +0.32 | −1.81 to +2.31 | 69 |

The first directional criterion passed. The interval criterion failed. The paired intervals use 5,000 resamples of the 16 Mono or 42 Excel linked groups, holding the 480 displays fixed. The two projects and the pilot share a publisher. A point estimate can be precise on these actions and still generalize poorly. This is a follow-up on known results, with no new observations or human judgments.

## Looking inside the near tie

On Phi in Excel there were 194,400 proposal-by-direction comparisons. In 15,143 only the row swap changed the alarm, in 14,512 only the evidence change did, and in 5,711 both changed it. The net excess was 631. Among 135 proposals there were 69 larger swap fractions, two ties and 64 larger evidence fractions. Equal session weighting reduced the net gap to +0.02 points.

| Which swap? | Phi disagreement | Matched evidence | Difference in points |
|---|---:|---:|---:|
| First and second | 13.90% | 10.40% | +3.50 |
| Second and third | 9.16% | 10.40% | −1.25 |
| Third and fourth | 9.12% | 10.40% | −1.28 |
| Conflict moves | 11.39% | 9.30% | +2.09 |
| Conflict stays | 10.06% | 11.50% | −1.44 |

The last two rows reweight the same starting displays. A verdict on the edge can move in one adjacent swap. A verdict in the middle can move in two. Hence the matched evidence denominators have different compositions. Each row is a separate comparison.

## A particular prompt may give the other answer

For an illustration selected after examining the results, open [Qwen on Excel](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#excel-q1-other-ABDC-ABCD) and exchange rows 2 and 3. Holding the history and the meaning of each symbol fixed, six alarms become 134. No existing alarm disappears. By contrast, swapping the first two rows takes the same six to zero. These are individual examples of display changes. The average above includes every start.

The [standard arrangement](https://chaoticcuriosity-io.github.io/real-turns/explorer.html#excel-phi-early-ABCD-ABCD) uses the letters A, B, C and D in that order. Starting there on Excel, Phi disagreed with its neighbors in 12.84% of comparisons and with the retrieved view in 16.30%. For Qwen those numbers were 32.84% and 31.85%. Across the 480 other starting prompts in Excel, 215 favored larger evidence disagreement on Phi and 132 on Qwen. In the pilot, the overall Phi mean also went the other way, 8.47% versus 8.86%.

On the complete 576 displays all four transfer differences remained positive. For the 480, the mean absolute difference in normalized conflict scores under the swap exceeded the corresponding evidence distance by 0.112 and 0.067 for Qwen in Mono and Excel, 0.024 and 0.010 for Phi. This also gives the area between the two disagreement curves **with sign** when the common threshold ranges uniformly from zero to one. It does not require a model probability to be calibrated.

The practical test is specific to a reader and display. Check small changes around the prompt you intend to use. Report counts of newly flagged and newly unflagged proposals even when their total is stable. These checks reveal sensitivity, while the [review comparison](REVIEW_SETS.md) still needs independent judgments.

## Follow-up at a fixed review count

Each of these point directions reversed at a fixed 20% review budget. The [matched list study](CAPACITY.md) gives tie and deletion bounds and the [count decomposition](VOLUME.md) separates the number of alarms from movements in both directions. Those tests followed this result on the same panels.
