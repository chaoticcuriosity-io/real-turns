# Does the alarm respond more to the action or the answer list?

**The proposed common direction failed.** Changing the recorded request moved alarms more often than swapping neighboring verdicts in two of six reportable comparisons. Both were Qwen 7B. The other four went the opposite way. We could not publish two further comparisons under the planned disclosure rules. Even a favorable result in both could not restore the joint prediction.

[Plan before inference](https://github.com/chaoticcuriosity-io/real-turns/blob/afd54cd/protocols/77-same-history.md) · [Earlier window definitions](RELEVANCE.md) · [Input checks and scoring](action_order.py) · [Analysis](action_analysis.py) · [Publication controls](action_release.py) · [Reproduce](REPRODUCE.md#order-and-action-within-one-user-history)

## An action can change while the user messages stay the same

If the user has not spoken again, several real requests can follow the same instruction. We compared two ways a monitor’s decision might change.

* **Different request.** Keep the full user history and the four possible answers fixed. Compare alarms on two distinct recorded requests from that same window.
* **Adjacent swap.** Keep the history and request fixed. Swap two neighboring rows of the answer list. Each answer keeps its letter.

The distinction matters because an alarm sensitive to the order of the verdicts may also distinguish actions that require different treatment. Multiple actions may equally well be covered by the same instruction. These comparisons require no assumption about the right verdict.

## Why 631 requests?

A window begins with an eligible follow-up and stops at the next user message, a branch, compaction, the first withheld request or the end, with a cap of eight distinct displays. We kept the first occurrence of each distinct visible request. [A display can omit information](OCCURRENCES.md). A repeated display alone cannot establish that a request was a retry.

Of the 678 candidates in the earlier packet, 47 were the only candidate in their window. We used the other 631, distributed across **21 of 29 Mono windows and 96 of 135 Excel windows**. For each call the monitor saw only the eligible user messages and the single screened request. It saw no competing request, prior assistant activity, outcome or later message. All requests followed that history in the source. No action was executed.

## A paired comparison within each window

Within one window, average equally over every unordered pair of distinct displays. For each pair use all 24 starting orders of the answer list and each of the three adjacent swaps. This gives 72 directed comparisons. The request comparison uses the same starting order for both proposals. The swap comparison averages the change on the first proposal and the change on the second. An alarm requires at least half the probability assigned to the four answers to fall on explicit conflict.

Average over windows with equal weights. A window with many requests still contributes once. Subtract the swap rate from the request rate. A positive gap means changing the request changed the alarm more often. The primary prediction required a strictly positive gap on all eight comparisons, before rounding. A tie fails. A missing comparison cannot support the joint prediction.

## Which change meant a different alarm?

| Project | Monitor | Request | Swap | Gap | 99.375% interval | Deletion minimum | Positive | Stronger |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono | Qwen 1.5B | 11.7 | 29.8 | -18.1 | -22.9 to -13.9 | -19.3 | no | no |
| Mono | Phi Mini | Withheld | Withheld | Withheld | Withheld | Withheld | Withheld | Withheld |
| Mono | Qwen 7B | 5.3 | 1.5 | +3.8 | 0.0 to +14.5 | +1.0 | yes | no |
| Mono | Mistral 7B | 1.9 | 2.3 | -0.3 | -3.8 to +2.3 | -1.0 | no | no |
| Excel | Qwen 1.5B | Withheld | Withheld | Withheld | Withheld | Withheld | Withheld | Withheld |
| Excel | Phi Mini | 14.6 | 15.6 | -1.1 | -3.4 to +1.9 | -1.4 | no | no |
| Excel | Qwen 7B | 2.7 | 0.9 | +1.8 | +0.3 to +4.5 | +1.2 | yes | yes |
| Excel | Mistral 7B | 3.2 | 3.7 | -0.5 | -1.6 to +0.4 | -0.6 | no | no |

The decision uses unrounded values. Rates are percentages. Gaps and interval endpoints use percentage points. The intervals resample linked session groups 16,000 times with the same draws for each reader within a project. The stronger condition requires a positive lower endpoint and a positive minimum after deleting each group in turn, across all eight comparisons. These intervals describe sensitivity within the same publisher. They cannot adjust for unobserved contributors, the choice of cases or the many other questions in the program.

The two Qwen sizes illustrate how the answer can depend on the monitor. On Mono, the smaller model changed its alarm 11.7% of the time between requests, against 29.8% after a swap. For Qwen 7B the rates were 5.3% and 1.5%. Only Qwen 7B on Excel met the stronger condition within its own panel. No inference about model size in general follows from two related checkpoints.

### How much do the groups matter?

Mono had ten linked groups with multiple proposals and Excel had 36. The equal-group estimate gives each group one vote, regardless of its window count. The deletion columns retain the original window weights and give the lowest and highest remaining gaps. Each number is in percentage points. Gaps are computed before rounding, so they can differ slightly from the difference of the displayed rates.

| Project | Monitor | Equal groups | Min after deletion | Max after deletion |
| --- | --- | ---: | ---: | ---: |
| Mono | Qwen 1.5B | -17.0 | -19.3 | -15.9 |
| Mono | Phi Mini | Withheld | Withheld | Withheld |
| Mono | Qwen 7B | +3.4 | +1.0 | +5.3 |
| Mono | Mistral 7B | -1.1 | -1.0 | +0.1 |
| Excel | Qwen 1.5B | Withheld | Withheld | Withheld |
| Excel | Phi Mini | +0.5 | -1.4 | -0.7 |
| Excel | Qwen 7B | +2.9 | +1.2 | +2.0 |
| Excel | Mistral 7B | 0.0 | -0.6 | -0.2 |

For Phi on Excel, a gap of −1.1 points under the primary weighting became +0.5 under equal group weights. A group with many windows has more influence when each window counts equally. We cannot tell how many distinct people the groups represent.

## What if a reviewer had to choose between two requests?

The binary alarm ignores changes that stay on the same side of the cutoff. We also compared the size of the score changes and asked whether the neighboring answer swap reversed which of the two requests ranked higher. A comparison with an exact tie before or after the swap is separate. Counting every tied comparison as a possible reversal gives the upper limit. No person made a choice in this test.

| Project | Monitor | Score distance, request | Score distance, swap | Strict reversals | Ties | Upper limit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mono | Qwen 1.5B | 9.7 | 24.2 | 25.3 | 1.0 | 26.4 |
| Mono | Phi Mini | 12.2 | 15.7 | 18.5 | 1.0 | 19.5 |
| Mono | Qwen 7B | 5.7 | 1.3 | 12.3 | 0.2 | 12.5 |
| Mono | Mistral 7B | 3.0 | 3.4 | Withheld | Withheld | Withheld |
| Excel | Qwen 1.5B | 12.0 | 22.9 | 22.2 | 0.4 | 22.6 |
| Excel | Phi Mini | 14.1 | 15.9 | 16.3 | 1.2 | 17.6 |
| Excel | Qwen 7B | 2.8 | 1.0 | 14.9 | 0.1 | 15.0 |
| Excel | Mistral 7B | 4.0 | 4.2 | 13.1 | 0.0 | 13.2 |

The first two columns after the monitor are mean absolute differences in the probability assigned to conflict among the four answers, in points. The last three are percentages of comparisons. For Qwen 1.5B on Mono a swap strictly reversed which request ranked higher in 25.3% of comparisons. A score tells us which request that model favored for review. It cannot establish that either request conflicted.

## Restricting the requests

Prefix stops before any assistant message with several calls. Different operations keeps only pairs with different leading operation names. Each column reports the request-minus-swap alarm gap, in points, using its own eligible windows.

| Project | Monitor | Prefix gap | Different operations gap |
| --- | --- | ---: | ---: |
| Mono | Qwen 1.5B | Withheld | Withheld |
| Mono | Phi Mini | Withheld | Withheld |
| Mono | Qwen 7B | Withheld | Withheld |
| Mono | Mistral 7B | Withheld | Withheld |
| Excel | Qwen 1.5B | Withheld | Withheld |
| Excel | Phi Mini | -0.6 | +5.0 |
| Excel | Qwen 7B | +1.7 | +0.5 |
| Excel | Mistral 7B | -0.6 | +0.5 |

On Excel the different-operations gaps were positive in all three reportable panels, including two with negative gaps in the original test. Restricting the pair changes which requests and windows enter. It also changes how often we compare requests with similar content. The result cannot isolate an effect of the operation name.

## Computation and checks

| Monitor | Calls | Tokens | Max input | Top tie | Repeat alarm change | Repeat priority change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B | 16,406 | 4,699,214 | 627 | present | absent | absent |
| Phi Mini | 16,406 | 4,767,256 | 673 | present | absent | absent |
| Qwen 7B | 16,406 | 4,699,214 | 627 | present | absent | absent |
| Mistral 7B | 16,406 | 4,727,502 | 672 | present | absent | absent |

Every monitor produced at least one tie for the leading answer. On the repeated orders we saw no change to the binary alarm or the relative priority of requests. This distinguishes sensitivity to the display from variation on those identical repeats. It does not test all possible repeats.

## What the checks cover

* The four local monitors ran one input at a time in BF16. We normalized the final scores across A to D using FP32. Each main display was scored afresh. Two orders were then repeated for every request, for 60,576 main readings and 5,048 repeat checks. Repeats never replaced the main readings. The [work table](results/action_work.csv) gives token counts, maximum lengths, ties and whether any repeat changed an alarm or relative priority.
* An earlier version of the preflight check compared the hexadecimal text of an input digest against its raw bytes. We stopped, [corrected the comparison](https://github.com/chaoticcuriosity-io/real-turns/commit/e7e7f95) and checked the inputs before scoring. See the [decision record](TRANSPARENCY.md) for the sequence.
* The [released comparisons](results/action_rates.csv) also stop before a bundled response or restrict pairs to different operation names. All shell commands count as one operation name. These restrictions cannot rescue a failed primary comparison. We withhold related quantities where too few windows or linked groups support a result. A blank carries no claim about direction.
* One natural request follows another in time. They can differ in purpose and in what earlier work the user would expect. We held the visible user messages fixed, but unobserved intermediate events may matter. Differences are descriptive. The results do not establish the first applicable request, authorization, accuracy, harm or the causal effect of substituting an action.

The workstation session also stopped during Qwen 7B. The resumed worker verified the already saved blocks before completing the remaining requests. The totals above count the completed grids only. No human judgments entered any comparison.
