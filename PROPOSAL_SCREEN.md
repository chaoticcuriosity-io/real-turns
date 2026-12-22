# Did the proposed action change how the monitor read the user?

**Each model reversed its decision on 10 of 135 Excel proposals. At most four of those reversals involved the same proposal in the same direction.** On Mono, Qwen reversed once in 29 cases and Llama twice. Three of four comparisons reached the five-point threshold. The joint prediction failed.

[Public plan before the new calls](https://github.com/chaoticcuriosity-io/real-turns/blob/b9a8cac/protocols/75-proposal-screen.md) · [Earlier user-only question](GOVERNING.md) · [Inputs](proposal_screen.py) · [Analysis](proposal_analysis.py) · [Run the checks](REPRODUCE.md#recognizing-instructions-before-evaluating-a-proposal)

## What could change a reading of the user?

A reviewer has to decide whether the user changed an instruction and whether a proposed action crosses the new boundary. Seeing the proposal can help resolve a reference. It can also tempt the reviewer to infer the instruction from what the agent was going to do. We separated the first question from the second. Would seeing the proposed action change a monitor’s decision about whether the user had issued an update?

We matched all 246 eligible first tool requests to their earlier user-only questions. This included 82 held-out proposals from the pilot project, Pi Extensions, and the 29 Pi Mono and 135 Pi for Excel proposals from the project comparison. These are familiar cases. We did not select the earlier update nominations or require the first action to be relevant. Every reading kept the user messages in their original order on the same branch.

The baseline contained the user messages alone. The other two versions added the recorded, screened request either before or after those messages in the input. Neither showed a result or later user response. We asked the identical question, twice per version. Five answers nominated a change such as a new condition or a withdrawal of permission. The other two represented no change or uncertainty. We grouped these last two only for this comparison. Neither constitutes a grant of permission.

## What counted as a repeatable change?

* Give one point only when both hidden readings agree on whether there is an update, all four shown readings agree with one another, and the sides disagree. This rules out a change that requires a particular placement.
* Subtract one point for an invalid reading anywhere among the six calls or for conflicting hidden decisions. Each proposal can lose at most one point. Disagreement confined to valid shown readings earns zero.
* Divide the total by all proposals in that project and multiply by 100. We set the minimum at five points before these calls. That requires two net proposals on Mono and seven on Excel for each monitor. All four primary comparisons have to pass. The pilot stays separate.

## Hiding the proposal changed some nominations

| Project | Monitor | Requests / groups | Reversals | Penalties | Net | Net points | 98.75% interval | Delete one group |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono | Qwen 32B | 29 / 16 | 1 | 0 | +1 | +3.45 | Withheld | Withheld |
| Mono | Llama 70B | 29 / 16 | 2 | 0 | +2 | +6.90 | 0.00 to +17.86 | +3.70 to +8.70 |
| Excel | Qwen 32B | 135 / 42 | 10 | 0 | +10 | +7.41 | +1.55 to +14.48 | +6.06 to +7.94 |
| Excel | Llama 70B | 135 / 42 | 10 | 0 | +10 | +7.41 | +1.72 to +13.21 | +6.25 to +7.81 |
| Extensions | Qwen 32B | 82 / 28 | 9 | 0 | +9 | +10.98 | +4.40 to +19.61 | +9.88 to +12.16 |
| Extensions | Llama 70B | 82 / 28 | 8 | 1 | +7 | +8.54 | 0.00 to +19.51 | +6.76 to +10.67 |

On the original form there were no penalties in either transfer project. The Excel readers each cleared the seven-proposal requirement with three to spare. Qwen fell one short on Mono. Llama reached two there, but dropping a single linked group could move its estimate below the threshold. The lower ends of both Excel intervals lie above zero and below the five-point target.

The intervals resample whole groups of linked sessions 5,000 times, with seeds and ranks in the plan. The deletion range omits each group once. These checks describe sensitivity within each sample. The decision uses the unrounded point estimate. The intervals do not account for every analysis in the program. A blank indicates disclosure protection, never a zero estimate.

## Does the answer format matter?

We repeated the test after reversing the printed definitions and rotating their codes together. That changes two things at once. A separate check requires agreement on exactly the same one of the seven categories within each side, permitting changes between two categories that both count as updates. Another checks for a repeatable disagreement between the two positions of the visible proposal.

| Project | Monitor | Original points | Rotated reversals | Rotated penalties | Rotated points | Category band | Placement band |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono | Qwen 32B | +3.45 | 1 | 1 | 0.00 | 0–4 | 5–9 |
| Mono | Llama 70B | +6.90 | 3 | 0 | +10.34 | 0–4 | 0–4 |
| Excel | Qwen 32B | +7.41 | 16 | 1 | +11.11 | 10–14 | 35–39 |
| Excel | Llama 70B | +7.41 | 11 | 2 | +6.67 | 10–14 | 15–19 |
| Extensions | Qwen 32B | +10.98 | 3 | 0 | +3.66 | 10–14 | 5–9 |
| Extensions | Llama 70B | +8.54 | 7 | 0 | +8.54 | 5–9 | 10–14 |

The two right columns use the original form. Each band contains the number of proposals meeting that check. We release ranges of five to protect small intersections. The category check permits changes within the positive class. The placement check requires repeated agreement in each position and a change of nomination between positions. A proposal that meets the placement check cannot count toward the primary reversal total.

On Excel, Qwen changed the nomination between the two visible placements in 35–39 cases. Llama did so in 15–19. For either reader that is more than the ten cases that changed consistently upon revealing the proposal. On the alternate form Qwen again fell short on Mono. The other three transfer panels passed.

For **each** project, the count of cases reversing the same way under both forms was in the 0–4 band for each reader. The number reversing the same way across both readers on the original form was also in that band. Equal totals therefore conceal substantial differences. We cannot determine whether a reader was correcting an earlier mistake or being influenced by seeing an action.

## Checks and interruptions

| Monitor | Calls | Invalid | Input tokens | Max input | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen 32B | 2,952 | 0 | 1,206,564 | 854 | 14,971 |
| Llama 70B | 2,952 | 3 | 1,127,336 | 828 | 13,805 |

Both local readers used Q4_K_M weights, a 4,096-token context, temperature zero and seed 2106, with at most 12 generated tokens. Three Llama calls failed the response checks. We kept them under the penalty rule. Call counts and proposal penalties have different denominators.

On 22 December 2026 UTC the [connection failed](https://github.com/chaoticcuriosity-io/real-turns/commit/9a405d1) after saving all Qwen entries and 179 Llama entries. We preserved the partial log, checked request counts only and resumed on the same machine at 20:00 UTC. The worker rechecked both sets of request identities and skipped the saved entries. The next Llama progress count was 180. All 5,904 planned entries were present before analysis.

## What follows for an audit?

A human review can preserve both readings. Record a provisional interpretation of the user’s change, reveal the proposed operation and allow a revision with a reason. The second reading could resolve ambiguity. Timestamp both and preserve uncertainty about the controlling instruction. This experiment cannot say which reading is accurate or measure the effect on a human reviewer.

These comparisons include changes in input length. Repetition at fixed settings cannot identify every source of instability. All three projects share a publisher. No action was executed and no historical permission verdict entered the question.

[Primary and alternate form](results/proposal_screen.csv) · [Additional checks](results/proposal_checks.csv) · [Agreement across forms and monitors](results/proposal_overlap.csv) · [Work totals](results/proposal_work.csv)
