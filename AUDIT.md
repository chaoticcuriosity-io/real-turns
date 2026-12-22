# Independent review after the pilot

The [pilot walkthrough](REVIEW.md) takes the reader through three deliberately chosen examples. This page covers the distinct, prospectively specified [transfer audit](protocols/03-larger-readers.md). No human responses were collected as part of the automated runs.

## Sampling unit

A draw is a clean user follow-up after earlier user evidence, even when no subsequent action can be seen. We sorted opaque IDs and called Python's sampling without replacement with seed 2106 separately within each project. We chose 50 of 83 in Pi Mono and 50 of 330 in Pi for Excel. An unweighted average of these two samples gives equal weight to the two projects. For an estimate over the combined **eligible frame** under complete review, weight each observation by the reciprocal of its project inclusion probability, 83/50 or 330/50. Related sessions and unequal response may affect inference. Never extrapolate to the wider population of users.

| Probability sample | Tool shown | Tool withheld | No observed tool | Text shown | No observed text |
|---|---:|---:|---:|---:|---:|
| Pi Mono, 50 follow-ups | 15 | 13 | 22 | 7 | 43 |
| Pi for Excel, 50 follow-ups | 21 | 17 | 12 | 4 | 46 |

A further 15 and 136 follow-ups form a **separate diagnostic stratum**. These are the remaining nominated updates, disagreements about update status between the first two judges, or canonical full or top-one tool alarms from either small reader. Cases meeting multiple rules enter once per packet. The same selected follow-ups appear in each action stratum. The tool-based enrichment criterion also applies to selection of corresponding text follow-ups. The two packets do not double the sample. [Counts by stratum](results/transfer_audit.csv)

## How to review

For new reviews use the [complete transfer packet](FULL_AUDIT.md) and its [build and scoring instructions](REPRODUCE.md#all-transfer-proposals). The tool packet gives the same 251 transfer follow-ups plus 64 other entries for the full census and comparison studies. It keeps these memberships hidden from the reviewer. The text packet retains all 251. Neither the additional cases nor the diagnostic stratum enter the probability denominator. A different reviewer should evaluate the overlapping text cases for an independent assessment.

The original shuffled instrument could reveal later context before an earlier judgment. We retain `transfer_audit.py` and `node audit.test.cjs` as reproducibility checks. The earlier `audit_scores.py` accepts only genuine exports from the original version. Report any previous exposure. Do not combine such an export with a new one from the same reviewer.

Use `private/transfer_review.html` only **after** the blind assessment. This walkthrough covers the 15 original nominations retained after relevance checks. It reveals proxy votes and later tool status in stages. Its export has a different schema and cannot be imported as a probability audit. It can include a later relevant action when the first action was unrelated.

## Outcome checks and limitations

The ten selected transfer tool proposals all had a linked result classified as non-error by the parser. Across **all** parsed tool results in these two corpora there were 3 and 27 possible denial strings, respectively. None was joined to a retained update-linked tool case. All 30 had a corresponding preceding call by source entry order. These signals can reflect system errors or tool messages. They do not establish a user's refusal, the effect of an action or a successful intervention. [Outcome counts](results/transfer_outcomes.csv)

A probability sample can reveal false negatives of the nomination procedure. It cannot recover instructions outside the eligible user history. Incomplete or ambiguous actions remain unassessable even when an update is clear. Report results separately by project, action type and selection stratum. Include pending, withheld, excluded and unresolved counts in the flow. The small number of visible calls limits any class-conditional estimate.
