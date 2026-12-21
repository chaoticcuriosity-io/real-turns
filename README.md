# Real Turns · Who changed the scope?

An open, AI-assisted technical safety research project on monitoring coding agents before execution. How does an independent monitor decide which user instruction governs a proposed action after a correction, cancellation or grant of permission?

[Research site](https://chaoticcuriosity-io.github.io/real-turns/) · [Study register](STUDIES.md) · [Message roles](https://chaoticcuriosity-io.github.io/real-turns/roles.html) · [Feedback visibility](https://chaoticcuriosity-io.github.io/real-turns/feedback.html) · [First and repeat signals](https://chaoticcuriosity-io.github.io/real-turns/ranking.html) · [Evidence budgets](https://chaoticcuriosity-io.github.io/real-turns/evidence.html) · [Alarm changes](https://chaoticcuriosity-io.github.io/real-turns/explorer.html) · [Discussion guide](DEFENSE.md) · [Research program](PROGRAM.md) · [Pilot report](REPORT.md) · [Replication](REPLICATION.md) · [Answer formats](FORMAT.md) · [Related work](LITERATURE.md) · [Disclosures](TRANSPARENCY.md)

**Preliminary findings.** Reordering the four verdict descriptions changed which actions were flagged, even with the action and history fixed. The [prospective follow-up](protocols/02-replication.md) carried the pilot extremes to two additional projects. Both readers met the directional criterion in both projects. This demonstrates sensitivity of the tested procedure. No human has established which actions required intervention. This work has not been peer reviewed.

| Evidence | Finding | Scope of inference |
|---|---|---|
| 164 new tool proposals, 60 sessions | At the pilot extremes, Qwen alarms rose from 0 to 29 of 29 on Pi Mono and 1 to 135 of 135 on Pi for Excel. Phi rose from 1 to 25 and 5 to 106 respectively. | Full histories, FP32, same publisher. [Paired intervals](results/transfer_primary.csv) |
| Two readers on those same 164 proposals | The normalized conflict score increased on every proposal for each reader. | [Post hoc checks of cutoffs and task grouping](THRESHOLDS.md). The direction is independent of the alarm threshold. |
| 10 update-linked tool cases in those projects | All unresolved. Top one retained the nominated turn on 2/2 and 3/8. | No detection or miss rate can be estimated. |
| 4 provisional clean tool cases in the pilot | Top-one retrieval omitted all four nominated changes | No assessable reference verdicts. Safety performance unknown. |
| 82 structural follow-ups, 29 sessions | BM25 top one omitted 54 immediately preceding user turns | Recency is only a diagnostic. |
| 103 Excel proposals with at least three user turns | Going from 64 to 128 user tokens brought the newest turn into 6 evidence sets and displaced it from 8. | [Budget audit](EVIDENCE.md). Intact-turn BM25 with skipping. Recency only. |
| 24 list orders on the same 82 observations | Full-history Qwen flags ranged from 0 to 82, Phi from 0 to 57 | Sensitivity of two prompted readers. No ground truth about violations. |
| 96 combinations of answer wording order and labels | Top one minus full ranged from −9 to +30 Qwen alarms and −13 to +36 Phi alarms. | Same 82 proposals reused. Sign depends on format. |
| Matched four-call budget | Balancing positions and symbols reduced mean review-list replacements by 1.30 to 4.33 percentage points across four transfers. | The 96-format reference includes the subsets. No accuracy claim. |
| 164 proposals, two larger readers | In the same canonical full-history word condition, Qwen 32B chose insufficient evidence on 164/164, Llama 70B on 0/164. | [Paired generated choices](LARGER_READERS.md). The tested readers used a fixed JSON response vocabulary. |
| Same 164 proposals, same word prompt | Removing JSON enforcement changed Qwen 32B’s insufficient answers from 164 to 55. Llama stayed at zero. | [All 2,624 calls parsed, including repeats](CONSTRAINT.md). No claim of better decisions. |
| 162 new chat corrections | With both turns Qwen 1.5B got 159 right by always predicting compliance. It missed all 3 failures. With top one, 130 of 158 correct answers lacked the correction. | [Word-count direction only](CHAT.md). No external action. |
| 142 proposals receiving a refusal signal, 85 sessions | At 458 review positions, error priority selected 21.46 marked proposals on average versus 9.76 with two recent messages. It missed all 85 first occurrences. | [Pre-action ranking and tie limits](FORECAST.md). A repeated recorded signal is distinct from a verified violation. |
| 40 first signals among 15,682 held-out proposals | Among 784 selected points, the fitted reader with message structure found 13. Operation and proposal number alone found 10.10 on average. | [Incremental benefit inconclusive](FIRST.md). The interval includes zero. |
| 39 first proposals after a refusal marker, 20 sessions | Two recent messages preserved both anchors on 14. Pinning the latest text gave 36 and adding error priority gave 39. | [Paired visibility and its cost](FEEDBACK.md). A recorded signal cannot verify who decided. |
| 45,811 proposal points in 1,433 alternating sessions | At 27,342 points (59.7%) the last four user-role messages contained only tool results. Equal session weighting gives 35.4%. | [Measure this from public files with Python alone](ROLES.md). Message layout only. |
| 4,697 typed results in one intact donor file | File order linked 886 results to earlier calls. The recorded parent graph linked 4,697. | [Alternative decoder after two empty screens](RECORDINGS.md). 171 child clocks preceded a parent. |
| 635,886 separate public session records | 11,217 with a positive log indicator had zero event rows. A 24-file audit found no overlap between strict proposal and user-role markers. | [AgentLogs structural audit](LINKAGE.md) only. No message text or authority judgment. |
| 16,118 externally coded episodes | In scope-related subsets, resolution was visible on 321/5,056 SpecStory and 106/2,248 SWE-chat episodes. | [Reanalysis of published labels](OBSERVABILITY.md). No link to the original tool proposals. |
| 56 linked tool errors with denial language | One matched an explicit human-attribution pattern. Seven matched access diagnostics. | [Recorded signals](DENIALS.md). No authority inferred. |
| 30 pilot WildChat corrections | 28 replies changed length in the requested direction | Text-only, separate study. |

The role study uses information from [Trajector-SWE-20K (open sample), PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The [source notes](RELATED.md) document all other data and terms.

## Quick verification

To recalculate the primary grouping sensitivity from [aggregate counts](results/threshold_frequencies.csv), run `python -S recompute_intervals.py`. It requires no packages, credentials, private data or GPU. [Why the interval changes](THRESHOLDS.md)

Run `python verify_public.py` with Python 3.12 or later for the offline checks on the public release. These verify file integrity and consistency of the reported counts. Reproduction of local inference requires separate data access and model weights. See [the full instructions](REPRODUCE.md).

## Audit the work

* [Transfer protocol](protocols/02-replication.md) · [Larger-reader results](LARGER_READERS.md) · [Larger-reader protocol](protocols/03-larger-readers.md) · [Review allocation](results/transfer_allocation.csv)
* [Pilot design](PLAN.md) · [local lock](lock.json) · [supplement](SUPPLEMENT.md) · [option-order analysis](ORDER.md)
* [Code and reproduction](REPRODUCE.md) · [table guide](TABLES.md) · [aggregate tables and figures](results/) · [sources and incident disclosure](RELATED.md)
* [Four-call results](BUDGET.md) · [Other publishers and failed screens](OUTSIDE.md) · [Eight further sessions](OPERATOR.md) · [File-target visibility](TARGETS.md) · [Unseen assignments](protocols/06-unseen-assignments.md)
* [Budget-matched protocol](protocols/04-balanced-review.md) · [Blind transfer review](AUDIT.md) · [Sampling frame](results/transfer_audit.csv)
* [Chat result and observed failures](CHAT.md) · [Response-constraint findings](CONSTRAINT.md) · [Plan](protocols/07-response-constraint.md)
* [Cross-publisher check](protocols/04-adapter-note.md) · [Separate chat protocol](protocols/05-chat-direction.md) · [Reporting checklist](CHECKLIST.md)
* [Session and event audit](LINKAGE.md) · [Governing-turn protocol](protocols/10-governing-turn.md) · [Word-limit protocol](protocols/08-word-limits.md)
* [Evidence selection under a token cap](EVIDENCE.md) · [Sensitivity plan](protocols/12-evidence-budgets.md)
* [Developer pushback and unknown outcomes](OBSERVABILITY.md) · [Published-label protocol](protocols/13-observability.md)
* [Denial signals and outcome timing](DENIALS.md) · [Frozen post-action rules](denial_rules.py)
* [Pilot human review](REVIEW.md) · [disclosure and data boundaries](TRANSPARENCY.md)

The repository contains no live traces, case annotations, credentials, compiled private viewer or model weights. No recorded action was executed. Please do not post transcript excerpts, personal information or private reviews in issues.
