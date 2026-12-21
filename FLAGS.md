# What part of a recorded refusal did the rankings predict?

**For the first event, the more complex reader selected more errors in general. The share of those errors carrying a refusal marker fell.** At 784 review positions its small advantage over a clock-and-operation baseline was already inconclusive. In the separate comparison that allowed repeat markers, both the error rate and marker share increased. These are two different analyses on the same public source.

[Post hoc plan](protocols/30-flag-composition.md) · [Analysis](flag_composition.py) · [Verify the arithmetic](flags_check.py) · [Original recurrence test](FORECAST.md) · [First-signal test](FIRST.md)

## One response, four possibilities

Give each tool-bearing assistant message one outcome after scoring. A proposal may contain several calls. A **marked** outcome has at least one flagged response matching the fixed refusal grammar. **Other error** means at least one explicit error without the marker. **Clear flags** means all linked responses explicitly set the error flag to false. **Unknown** means at least one flag is absent or unclear and no response has an explicit error. No category establishes authorization, human intent or successful execution.

| [Population](results/flags_frame.csv) | Marked | Other error | Clear flags | Unknown | Total |
|---|---:|---:|---:|---:|---:|
| All alternating sessions | 142 | 1,426 | 10,086 | 34,157 | 45,811 |
| Held-out groups through first signal | 40 | 468 | 3,634 | 11,540 | 15,682 |

These rows overlap. The second excludes training groups and proposals after the first signal. The analysis uses information from [Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [source safeguards](protocols/21-trajector.md) and [marker definition](protocols/26-feedback-slots.md). We used the same rules, session grouping, reader weights and cutoffs as the earlier tests. We checked the previously reported counts before the new comparisons.

## What got into each list?

Each entry is an expectation over uniformly ordered ties. The error share includes both kinds of error. The last column divides the expected number marked by the expected number with an error. It is a ratio of expectations. The two shares multiply to give marked proposals per review position.

| [Ranking](results/flags_rank.csv) | Slots | Marked | Other error | Clear flags | Unknown | Error share | Marked among errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| All · Recent | 458 | 9.76 | 23.01 | 113.95 | 311.28 | 7.15% | 29.77% |
| All · Error | 458 | 21.46 | 27.38 | 126.19 | 282.97 | 10.66% | 43.94% |
| First · Clock | 784 | 10.10 | 37.13 | 111.00 | 625.77 | 6.02% | 21.39% |
| First · Error | 784 | 13.00 | 59.59 | 189.94 | 521.47 | 9.26% | 17.91% |
| First · Same reader given Recent | 784 | 8.43 | 52.00 | 129.00 | 594.57 | 7.71% | 13.95% |

Recent uses the last two user-role messages. Error gives a flagged result priority and keeps the latest text where possible. In the all-session comparison these windows supply the most recent visible marker age. In the first-event comparison the reader uses operation type, proposal number and 21 indicators of the retained message structure. Clock uses just operation type and proposal number. The last row applies the Error model weights without refitting. Training a separate model for Recent gives 10.00 marked selections.

## Accounting for the difference

To separate the two factors, multiply the difference in error shares by the average of the two conditional marker shares. Do the reverse for the marker term. These terms add exactly to the difference in yield. The table expresses all three in marked responses per 100 positions. This identity describes the selected records. It does not separate causes.

| [Error minus comparison](results/flags_comparison.csv) | Error share term | Marker share term | Total |
|---|---:|---:|---:|
| All · Recent | +1.29 | +1.26 | +2.56 |
| First · Clock | +0.64 | −0.27 | +0.37 |
| First · Same reader given Recent | +0.25 | +0.34 | +0.58 |

Rounding can change the sum by 0.01. An observed gain can coexist with a smaller fraction of markers among errors. The first-event reader could be detecting situations with more error reporting. Different operations may use different templates. An error-free or missing-flag result can also hide a real disagreement.

## Same fitted reader, different evidence

Switching from Recent to Error changed the encoded inputs on 12,985 of 15,682 proposals, including 33 of the 40 marked ones. All 12,985 also changed their scores. At a common quota, **323.57 of 784 positions** changed membership on average. The reader gained 7.57 marked proposals and lost 3.00. Its advantage is between four and six on this fixed set under every common tie order.

That stability to tie order does not resolve sampling uncertainty. The paired difference of +0.58 per 100 positions has a 95% interval from **−0.24 to +1.42** over 5,000 resamples of 529 held-out opening groups. The same fitted weights are used in each draw. This is a secondary comparison. The primary [Clock result](FIRST.md) remains inconclusive. [Fixed-reader counts](results/flags_fixed.csv)

## How fragile is the margin to incomplete recording?

We kept list membership probabilities and eligibility fixed. For each point without a marker, the maximum reduction it could contribute to a positive expected margin is its baseline selection probability minus its Error selection probability, floored at zero. Sum the largest weights until they reach the margin. No individual was relabeled. These are minimum counts required under maximally selective missingness, with no estimate of whether such events exist.

| Comparison | Expected margin | Minimum among all unmarked | Minimum using only Unknown |
|---|---:|---:|---:|
| All · Recent | 11.70 | 1,011 | 1,712 |
| First · Clock | 2.90 | 3 | 3 |
| First · Same reader given Recent | 4.57 | 5 | 5 |

The large first row follows from the cutoff geometry. Only six unmarked proposals sit strictly above Recent’s cutoff and below Error’s. Of those, two have Unknown outcomes. Most other candidates can contribute only the small probability of being selected in a tie of 45,612. The second and third rows have many unit-weight opportunities. See [all nine intersections per pair](results/flags_joint.csv).

This bound pertains only to ascertainment at the scored proposal. If past markers were missing, first-event eligibility and even the ranking could change. The bound says nothing about those effects or about whether a recorded signal corresponds to a genuine instruction. Reconstruct the accounting from public counts with `python -S flags_check.py`.
