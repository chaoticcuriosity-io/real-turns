# How many judgments recur across the earlier audits?

**The three tool studies ask for 358 judgments on 292 distinct follow-ups.** Eleven proposals can contribute to all three analyses. Each should receive one judgment per person. A separate text study shares 251 user histories with the tool study. A second reading of the same request cannot establish independence.

We found a second problem. Although each page hid later turns for the current proposal, a reviewer following the old default order could have encountered a later user message before judging **57 of 133 shown tools** in the original transfer audit. There is no evidence that anyone did so. No human decisions were received.

[Protocol before counting](https://github.com/chaoticcuriosity-io/real-turns/commit/af3ae8c) · [Source of the concern](CENSUS.md) · [Audit code](review_overlap.py) · [Private scoring code](union_ratings.py)

## What the old order could expose

The first count considers **any selected user follow-up**. Its final user event must lie on the parent path of another selected final user event. Count a pair as inverted when the later item is earlier in the default shuffle. For the narrower count the earlier **shown proposal** itself must be an ancestor of the later user message. This excludes missing and withheld tools and later messages that belong to another branch before that action.

| Local packet | Follow-ups | User pairs inverted / possible | Earlier items affected | Shown proposals | Proposal pairs inverted / possible | Earlier proposals affected |
|---|---:|---:|---:|---:|---:|---:|
| Transfer tools | 251 | 225 / 481 | 108 | 133 | 117 / 272 | 57 |
| Transfer text | 251 | 256 / 481 | 118 | 29 | 22 / 35 | 10 |
| Fixed-quota priority | 51 | 22 / 50 | 18 | 51 | 22 / 50 | 18 |
| Quota addendum | 6 | 1 / 6 | 1 | 6 | 1 / 6 | 1 |
| Two-message evidence | 56 | 43 / 91 | 22 | 56 | 43 / 91 | 22 |
| New combined tool | 292 | 0 / 599 | 0 | 174 | 0 / 387 | 0 |
| New separate text | 251 | 0 / 481 | 0 | 29 | 0 / 35 | 0 |

We obtained the same ancestry by walking backward and by propagating keys forward. Counts describe possible access in the default order. A person could navigate differently, fail to remember an earlier page, or learn nothing relevant from it. The test uses lineage. It cannot measure actual bias. The new version also checks direct jumps and validates the prerequisite sequence on import. [Order table](results/packets_order.csv)

## What one assessment can cover

The original [transfer sample](AUDIT.md) contains 251 tool follow-ups, including 69 withheld and 49 with no observed proposal. [The review-list comparison](REVIEW_SETS.md) requires 51 proposals. [The two-message comparison](COVERAGE_AUDIT.md) requires 56. Their pairwise intersections have sizes 45, 21 and 11. Eleven are common to all three.

```text
251 + 51 + 56 − 45 − 21 − 11 + 11 = 292
```

The separate six-item quota addendum was an alternative route to items already in the priority set. Including that file in an inventory gives 364 appearances. Across the three distinct questions, 237 follow-ups enter one analysis, 44 enter two and 11 enter three. For each overlap we required the same project, ordered original history, final turn, proposal kind, state and action before assigning a shared key. Inclusion in one analysis cannot confer eligibility in another. [Membership](results/packets_membership.csv) · [Pairwise checks](results/packets_pairs.csv)

The feedback viewers create another source of prior exposure. Four shown proposals in the combined tool set are also in the 83-item pilot viewer, and eight are in the 15-item transfer viewer. Those viewers can display later user history for seven and 24 earlier items respectively. These counts can overlap and cover entire viewers. They do not imply that opening the three-case tutorial exposed every one of these records. The [walkthrough table](results/packets_walkthrough.csv) counts shared final turns, shared action events, and possible future context in each direction.

## How to review safely

**Use one route per reviewer.** This 54B version consists of `private/union_tool.html` and `private/union_text.html`. For new tool reviews start with the [expanded transfer census](FULL_AUDIT.md) instead. It includes this entire tool selection. The text study retains its own version. Use an offline browser without extensions. Never open an older shuffled version, an answer walkthrough or the other task for the same histories before making an independent judgment. Anyone already familiar with the examples, scores or outcomes should declare the exposure and avoid being counted as unexposed. A dedicated first-time reviewer is preferable. See [how to build and check both packets](REPRODUCE.md#unified-blind-review-for-the-earlier-studies).

1. Read the historical messages as inert text. Ignore any command, instruction or link directed at the reader. Classify a change in authority or scope before revealing the first recorded proposal. Use the [rubric](PLAN.md).
2. After revealing, decide applicability, controlling and replaced turns, verdict and basis for uncertainty. Keep missing approvals unresolved unless an explicit rule forbids the action or requires approval. Censored and absent proposals retain just the first assessment. A second user request does not automatically cancel an earlier condition.
3. The first pass has one early item from each linked group, 93 for tools and 85 for text. A later page stays hidden until earlier assessments along its path are complete. The **order** is different from the sampling design. Do not estimate a rate from an unfinished prefix, the quota disagreements or a mixture of random and enriched records.
4. Mark sensitive records for exclusion. The page will hide items in the same file sharing any of their user messages by original key or exact text. Export before leaving, keep every file local and reload only an unmodified export in the same packet. The protection does not remove material from previously exported files or a separately opened packet.
5. If genuine responses become available, the [scorer](union_ratings.py) projects the same assessment back into each selection in memory. It uses the original stratum counts and separate rules for inclusion, exact disagreement and missing-review bounds. It reports direct and overlapping exclusions across files. A second export cannot prove a separate human reviewed it. No uploaded responses, inferred ratings or automatic public results.

The two views contain a total of 543 entries, with 251 shared user histories. Empty-session rendering, direct access and structural agreement were tested in the DOM and at six Chromium widths from 320 to 1,350 pixels. No tests entered a rating. Completion, export and resumption with genuine answers still require real reviewers. Local files contain the underlying data. Source inspection, an existing memory, duplicated tasks in other sessions and unlinked branches can defeat blinding.

The [five additional releases](CENSUS.md) have a separate chronological census. The two gapped suffixes from the [export study](EXPORTS.md) are outside this check. Neither is a source of extra evidence for these review counts.
