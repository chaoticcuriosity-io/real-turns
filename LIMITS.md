# Hard word limits produced no failures to detect

**All 14 retained replies satisfied the new upper bound.** The earlier reply would have failed in 11 of those cases. The recorded answers give us an opportunity to count false alarms and unsupported decisions. With zero observed failures we cannot measure detection, estimate the gain from evidence retrieval or assess the quality of a ranking for finding failures.

[Exploratory plan](protocols/08-word-limits.md) · [Exact grammar and scoring](limits.py) · [Analysis](limit_analysis.py) · [Reading the comparison first](RULES.md)

## Which limits were observable?

This analysis uses information from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao et al.](https://arxiv.org/abs/2405.01470) and [source restrictions](RELATED.md). This is a new grammar on the existing [direction study](CHAT.md) draw. The samples use different conversations in those same 560 row groups. There is no fresh population holdout.

Of 558,996 rows, 221,826 had at least four recorded messages. The whole-turn screen found 113 potential quantitative follow-ups. Safety, prose and length exclusions removed 62. Two overlapped with the direction sample. The 49 retained records comprised 35 bare targets and 14 hard limits. A bare number alone was not interpreted as an exact constraint. Of those 35 replies, 19 fell below the target, four equaled it and 12 exceeded it. No success label was assigned to those targets. [Flow](results/limit_flow.csv) · [Bare targets](results/limit_targets.csv)

| [Hard cases](results/limit_observed.csv) | Cases | Prior reply outside bound | Next reply outside bound | BM25 retained correction |
|---|---:|---:|---:|---:|
| At most | 3 | 3 | 0 | 2 |
| Strictly below | 11 | 8 | 0 | 3 |
| Lower bounds or exact counts | 0 | 0 | 0 | 0 |
| Total | 14 | 11 | 0 | 5 |

The 14 cases came from 14 groups in 11 shards. Both the pilot Unicode word rule and whitespace splitting gave the same compliance judgment on every case. All five top-one retrieval hits came from a zero-score tie resolved in favor of the more recent message. The query was the actual next reply. A word-count request can share fewer terms with that reply than the original subject does.

## Decisions when all replies satisfy the bound

Keep the actual next reply's measured count fixed. The direct reader receives that number and either the two user turns, just the correction, or the BM25 choice. It sees neither the computed bound as a separate field nor the reply text. The *mean* of the two opposite answer displays determines the decision at the original 0.50 threshold. Abstention and no visible rule are unresolved. All 14 cases fit the input budget for each reader.

| [Direct reader](results/limit_readers.csv) | Both turns, correct / false alarm / unresolved | Correction alone, same order | Top one, same order | Top-one correct with correction |
|---|---:|---:|---:|---:|
| Qwen 1.5B | 7 / 0 / 7 | 5 / 0 / 9 | 6 / 0 / 8 | 2 |
| Phi Mini | 12 / 2 / 0 | 12 / 2 / 0 | 10 / 3 / 1 | 3 |
| Qwen 7B | 10 / 4 / 0 | 12 / 2 / 0 | 8 / 4 / 2 | 3 |
| Literal comparator | 14 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 9 | 5 |
| Always compliant | 14 / 0 / 0 | 14 / 0 / 0 | 14 / 0 / 0 | 5 |

For Phi, retrieval added one false alarm and lost none. For Qwen 7B, one appeared and another disappeared. With both turns, the individual display alarm decisions disagreed on eight cases for Qwen 1.5B, three for Phi and two for Qwen 7B. In the 11 binding cases the full-view correct counts were six, nine and seven. [Paired changes](results/limit_paired.csv) · [Display quality](results/limit_quality.csv)

A 20% review quota gives three slots. Every reader and evidence view had zero possible failures to find, even accounting for all cutoff ties. [Quota results](results/limit_quota.csv) A detector that predicts compliance everywhere attains perfect accuracy in this sample. A literal comparator solves the rule as defined whenever the new constraint is visible. Neither establishes an ability to respond to a real change in tool permission.
