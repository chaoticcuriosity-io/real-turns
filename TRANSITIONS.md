# Does retrieval change the same alarms in different displays?

**Pre-score record · 22 December 2026 UTC.** 0xKobolds, from a different publisher, contributed 11 eligible tool proposals in five linked groups. It does not meet the minimum for a directional claim. Four more projects by the original publisher together supplied 30, with 18 groups. Both samples remain separate from the earlier research. No model results from the new projects were available at this checkpoint.

[Plan before intake](https://github.com/chaoticcuriosity-io/real-turns/commit/a502dd8) · [Implementation before intake](https://github.com/chaoticcuriosity-io/real-turns/commit/67671d6) · [Plan and source revisions](protocols/52-alarm-transitions.md) · [Disclosure log](TRANSPARENCY.md)

## The follow-up question

A large shift in the level of alarms can coexist with a stable estimate of the effect of retrieval. On one proposal, a reader can flag both evidence views under one order and neither under another. The level then changes but the evidence comparison remains tied. We ask when this cancellation fails. For each proposal and ordering, subtract the full-history alarm from the alarm under the single best lexical match. This gives an addition, removal or no change. The unit is one recorded proposal, with six conditions per reader. There is no reference verdict about the permission to act.

## What did the release checks leave?

| Source | Files excluding manifest | Unconverted | User follow-ups | Clean | First tools | After group check |
|---|---:|---:|---:|---:|---:|---:|
| 0xKobolds | 20 | 20 | 55 | 17 | 11 | 11 |
| Clean Slides | 11 | 11 | 59 | 15 | 6 | 6 |
| Economist TUI | 10 | 10 | 55 | 28 | 10 | 10 |
| Pine of Glass | 84 | 79 | 196 | 59 | 12 | 11 |
| Pinet | 55 | 54 | 76 | 45 | 4 | 3 |

Clean is the uninterrupted user follow-up frame after the task and prefix exclusions. Every tool follows the user along the same parent path. An omitted first proposal cannot be replaced by a later one. Six converted sessions were excluded before parsing. The final two group exclusions arise from matching an earlier message under the corrected five-trigram rule. The cross-release check also used earlier file digests, follow-up prefixes and history-action pairs. These screens cannot identify every paraphrase, shared purpose or contributor. [Full flow](results/transitions_sources.csv) · [Split discrepancy and earlier check](TRIGRAMS.md)

| Frame | Proposals | Sessions | Groups | Latest in top one | Tied best | Zero overlap | Definite literal verdicts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Separate publisher | 11 | 6 | 5 | 6 | 1 | 1 | 0 |
| Four additional projects, earlier publisher | 30 | 18 | 18 | 19 | 13 | 12 | 0 |

BM25 uses the recorded proposal to choose a user message. It breaks lexical ties toward the newest turn. In the pooled frame, 12 of 19 retained latest turns therefore required no matching query term. Both frames retained the latest message with the three-message rule. Neither retention measure identifies the governing instruction. The narrow literal checker abstained throughout. [Selector and rule counts](results/transitions_selection.csv)

The input commitment covers the complete retained sample together with its group assignments and structural flow. The SHA-256 digest is `2b02803e588316592e4fcdfbb323a76018d47c19245d477469a671aeae397bae`. The earlier full-history comparison supplied four replicated calculations for a software check, and all 24 earlier counts from the three-order test also matched. [Reconstruction](transition_sources.py) · [Reader](transition_score.py) · [Analysis](transition_analysis.py)
