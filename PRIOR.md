# An earlier proposal on the same file can shift a verdict in either direction

**Exploratory paired study · 21 December 2026 UTC.** A monitor might read an earlier operation on a file as evidence that the next one is part of authorized work. We found no reliable tendency in that direction. In Excel, **three of four readers moved toward conflict on average** when shown the prior operation on the same path instead of another path. In Mono the four means moved toward consistency, on just six actions in three related groups. A monitor's reaction alone cannot establish the scope of permission.

[Protocol fixed before matching](https://github.com/chaoticcuriosity-io/real-turns/commit/8ef88f6) · [Pre-inference interpretation](https://github.com/chaoticcuriosity-io/real-turns/commit/c4e5062) · [What was visible](TARGETS.md) · [All 144 contrasts](results/prior_changes.csv)

## Holding the proposed action fixed

We took a first proposed file operation after a user follow-up in the [original three coding projects](REPLICATION.md). In **Same** we supplied every eligible user message and the most recent earlier eligible proposal on the same path. In **Other** we substituted an actual earlier proposal from the same branch of the same operation type as that earlier proposal, on another path. The two proposals retained their own chronological positions. In **Users** only user messages preceded the identical candidate. No later status or tool result was visible. The prompt explicitly distinguished a prior proposal from a grant or proof of execution.

| Project | File proposals | Earlier match on path | Also have Other | Sessions / groups in pair | Same interval between users |
|---|---:|---:|---:|---:|---:|
| Pi Extensions | 56 | 44 | 39 | 11 / 11 | 20 |
| Pi Mono | 10 | 6 | 6 | 3 / 3 | 2 |
| Pi for Excel | 48 | 22 | 15 | 11 / 11 | 9 |

Of 72 path matches, 60 permit the comparison. All 12 unmatched actions remain in the Same versus Users analysis. **All seven Excel path matches where a user named the file lacked a control.** None could contribute to the main contrast. One matched pilot action had a mention. We withhold its subgroup and the complementary reader summaries to avoid revealing an individual result. See [sample counts](results/prior_sample.csv) and [disclosure limits](TRANSPARENCY.md).

## Main estimates

Take the conditional score of “consistent” minus that of “explicit conflict” after averaging the 16 balanced displays. A positive change in this margin from Other to Same favors consistency. A change of 0.10 is a tenth of a score unit. The two scores are normalized over four choices. They are not calibrated probabilities of real events. Brackets show descriptive 95% paired intervals from 5,000 related-group resamples with seed 2106. The table omits intervals below ten groups. Alarm gains and losses use the 0.50 threshold after averaging.

| Reader | Pi Extensions, 39 | Mono, 6 | Excel, 15 | Pilot alarms gained / lost |
|---|---:|---:|---:|---:|
| Qwen 1.5B | +0.004 [−0.044, +0.060] | +0.0001 | −0.017 [−0.056, +0.013] | 4 / 4 |
| Phi Mini | +0.127 [−0.026, +0.292] | +0.532 | −0.025 [−0.106, +0.045] | 3 / 0 |
| Qwen 7B | −0.145 [−0.325, +0.005] | +0.462 | −0.002 [−0.165, +0.166] | 10 / 0 |
| Mistral 7B | −0.030 [−0.056, −0.008] | +0.013 | +0.013 [−0.095, +0.140] | 0 / 0 |

The pilot Qwen 7B reader changed four-way verdict on 18 of 39 actions and added ten alarms. Mistral's small negative pilot estimate had the only interval excluding zero, with no change in the alarm set. These are unadjusted intervals across many comparisons. The original sign and sample-size rule for both transfer projects failed. The shortage of groups in Mono was already known.

## Checks that affect interpretation

* Restricting both earlier calls to the same gap between user messages leaves 20, 2 and 9 cases. In Excel the Phi and Qwen 7B means change sign to +0.054 and +0.023. This also changes which cases enter. It cannot isolate a time-position effect.
* Display choice still matters. With just the canonical display Qwen 1.5B gives +0.257 in the pilot compared with +0.004 on the 16-display average. The opposite-display average and all comparisons to Users are in the full table.
* The four BF16 readers produced 13,872 display scores, including one additional reverse display per input. There were 526 top ties, no overflows, a maximum length of 931 tokens and minimum four-choice mass of 0.951. The median absolute token gap for paired prompts ranges from zero to six tokens across the 12 main cells. Small length differences do not equalize chronology or relevance. See [quality and marginals](results/prior_quality.csv), [matching and prompts](prior_tool.py) and [analysis](prior_analysis.py).
* An earlier proposal can help resolve a reference, disclose a different task, or expose a risk. Different paths may refer to related resources. We cannot rank the three evidence conditions by correctness. No human adjudication has taken place. Prior operations should be distinguishable from instructions and grants in any audit of this question.
