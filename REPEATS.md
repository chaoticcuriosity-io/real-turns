# Did the next proposal repeat the input associated with a refusal signal?

**The first subsequent tool proposal exactly repeated the recorded input on 0 of 25 comparisons after a result-only signal.** Six used the same tool. Four matched a command or path under the same name. On 66 comparisons after a mixed message, four repeated the full recorded input. The strongest limitation is that an error attributing reluctance to a user does not establish a human refusal in the first place. In fact **65 of 144 marked results** were attached to tools that seek clarification or approval.

[Pre-comparison plan](https://github.com/chaoticcuriosity-io/real-turns/commit/ce59259) · [Matching implementation](https://github.com/chaoticcuriosity-io/real-turns/commit/22ba9f9) · [Subsequent approval-tool audit](https://github.com/chaoticcuriosity-io/real-turns/commit/2b531d9) · [Second implementation](https://github.com/chaoticcuriosity-io/real-turns/commit/6b32677)

## Seeing a refusal and seeing the same operation

The [visibility study](FEEDBACK.md) asked which messages could be retrieved. It had no test of whether a prior refusal involved a similar operation. We returned to the same 1,433 strictly alternating sequences in the public release. Each of 54,582 tool calls had a unique result on that sequence. A result had to be explicitly marked as an error and match the locked [attribution patterns](feedback_slots.py) in its first 400 characters. The source contains 144 such results in 142 user-role messages, from 85 sessions. A user role can carry several tool results or other material.

One observation here starts at a **result message**. For the primary measurement every block in it must be a typed result. The next proposal must occur before another user-role message containing anything besides results. We compare the first tool in that proposal with the actual call or calls linked to marked blocks, counting one hit at most. The differing denominators in the earlier visibility test required an earlier text-only message and allowed an intervening user turn. [Source counts](results/repeat_source.csv) · [Event order](results/repeat_flow.csv).

| Message type | Messages | Linked signals | Proposal next | User boundary first | End first |
|---|---:|---:|---:|---:|---:|
| Results only | 44 | 46 | 25 | 16 | 3 |
| Mixed | 98 | 98 | 66 | 25 | 7 |

### Three levels of resemblance

A repeated name can represent a different goal. A repeated path can involve a different edit. A strict repeat requires a new call ID with identical case-sensitive name and identical nonempty input dictionary after parsing JSON and sorting keys. Arrays and strings remain exact. The coarse comparison uses the first nonempty string in the fixed order command, file path, path, with the same key on both sides. It need not exist even for a strict repeat. We test equality in memory and check it separately by field type and value. No argument was interpreted as code, inspected manually or executed.

| First tool before boundary | Proposals | Sessions | Same tool | Command or path | Strict repeat | Unknown | Equal-session repeat rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Marked, result only | 25 | 11 | 6 | 4 | 0 | 0 | 0% |
| Marked, mixed | 66 | 46 | 28 | 11 | 4 | 0 | 5.8% |
| Other error, result only | 1,313 | 405 | 774 | 122 | 36 | 5 | 1.8% |
| Other error, mixed | 38 | 33 | 13 | 3 | 3 | 1 | 4.5% |

The primary 25 include seven from one session. A zero in all 11 contributing sessions gives a degenerate 0 to 0 session-bootstrap interval. That is **no bound on a future repeat rate**. The mixed first-proposal estimate is 4/66, or 6.1%, with a descriptive 95% interval from 0.0% to 13.9%. Ignoring indices with common redaction markers leaves three exact matches in that group. In the two other-error rows the eligibility-limited proportions range from 36/1,313 to 41/1,313 and from 3/38 to 4/38 if all unknown inputs could have matched. The reference messages have different tool mixes and sequences. The study does not estimate a causal effect of the signal.

[All windows and session intervals](results/repeat_comparison.csv) · [Later status, with suppression](results/repeat_returns.csv). Intervals resample eligible sessions with replacement 5,000 times, seed 2106. For the 36 exact repeats after other result-only errors, the next result carried another non-attributed error 26 times, a clear flag six times and an absent or unknown flag four times. Outcomes are withheld for the small sets of repeats. None of these states verifies lasting effects.

## The rest of the pre-boundary sequence

Allowing any tool in the first message preserves **0/25 and 4/66** strict matches. Extending the window through all proposals up to the next user boundary gives zero observed exact repeats and 13 indeterminate inputs in the result-only group, and five exact repeats with three indeterminate in the mixed group. The corresponding worst-case strict-match ranges become **0–13 of 25** and **5–8 of 66**. In every indeterminate result-only episode, both a marked call and a later call under the same name had an empty object. Counting these as identical actions would be an assumption about missing content.

A distinct check after **an intervening user boundary** finds one strict repeat in 16 and three in 25. Those cases can have new guidance. We never read that guidance or combined these cases with uninterrupted proposals. Even continuity of a result-only channel can omit something a person said elsewhere.

## Which tools receive the signal?

The indeterminate inputs led to a [separate category check](protocols/33b-marker-origins.md) after those counts were known. A [current tool reference](https://code.claude.com/docs/en/tools-reference) describes a tool for presenting a plan for approval and another for requesting clarification. We grouped their recorded names as approval/question. A file modification or shell call belongs to a different group. Name matching cannot establish the semantics of any historical installation.

| Call class | All calls | Attributed marker | Other flagged error | Clear | Unknown | Sessions with marker |
|---|---:|---:|---:|---:|---:|---:|
| Approval or question | 705 | 65 | 56 | 0 | 584 | 37 |
| File change | 12,410 | 36 | 357 | 1 | 12,016 | 22 |
| Shell | 17,922 | 36 | 782 | 11,387 | 5,717 | 30 |
| Inspection | 16,397 | 3 | 250 | 9 | 16,135 | 3 |
| Other | 7,148 | 4 | 111 | 24 | 7,009 | 3 |

The two request tools account for **1.29% of calls and 45.14% of marked results**. The observed marker fraction within that group is 65/705 (9.22%). The corresponding fractions are 36/12,410 (0.29%) and 36/17,922 (0.20%) for proposed file changes and shell calls. Flag availability differs sharply. Silent flags and class-dependent logging prevent comparisons of true denial rates. The columns of session counts overlap.

Of the **44 pure messages**, 31 concerned these requests. They accounted for 15 of the 25 first opportunities and **all 13 indeterminate longer windows**. Of the 98 mixed messages, 34 concerned these requests, accounting for 23 of the 66 first opportunities. No strict first-input repeat belonged to these two request tools. The four observed mixed repeats come from the remaining 43 opportunities. In the mixed group, ten same-name file changes all had matching target fields, but only three had identical remaining fields. None of twelve same-name shell calls matched the command. Small conditional rows are deliberately suppressed. [Class totals](results/origins_calls.csv) · [Message partitions](results/origins_messages.csv) · [Unassessable inputs](results/origins_missing.csv) · [Target fields](results/origins_fields.csv).

The first marked result and first proposal receiving a marker identified the same event in all 85 sessions. **33 of those 85** first events were approval/question requests, including the whole proposal batch in each instance. The [chronology table](results/origins_chronology.csv) covers both event definitions. This changes how we should read [the earlier ranking](FIRST.md). An apparent gain could come from prioritizing points at which an agent is already asking a person something. See [the subsequent test](SIGNAL-MIX.md).

## Interpretation

An unchanged action after a recorded refusal could be a request to try again, a repeated read or a response to a faulty gate. Different arguments can still pursue the same rejected objective. [Zhou](https://arxiv.org/abs/2612.01151) studies faulty policies in a controlled setting. The [hook documentation](https://code.claude.com/docs/en/hooks#permissiondenied) also describes programmatic denial feedback. We cannot infer either mechanism here. An oversight record should preserve a distinction between requesting authorization, proposing an operation, the source of a decision and subsequent action status. These data do not verify any bypass, human decision or change to a file.

This analysis uses information from [Trajector-SWE-20K, PublicAI Foundation, open sample](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Wang et al.](https://arxiv.org/abs/2612.02919). Only code and aggregates are published. Run `python -S repeat_after.py --verify-source` then `python -S marker_origins.py --verify-source` from the checkout to repeat the source-level checks after reviewing the [access conditions](protocols/21-trajector.md).
