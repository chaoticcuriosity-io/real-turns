# Does retrieval change the same alarms in different displays?

**Prospective check on five further projects · 22 December 2026 UTC.** Whether retrieval changed an alarm depended on answer order for 9 of 30 Qwen cases and 7 of 30 Phi cases from the original publisher. For Phi, retrieval added two alarms on net under one order and removed one under each of two others. A separate publisher yielded just 11 proposals in five linked groups, below the threshold for confirmation. [Pre-score sample record](https://github.com/chaoticcuriosity-io/real-turns/commit/f09707f)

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

## Retrieval can add alarms in one display and remove them in another

For each reader the low and high orders were selected in the pilot, before opening the five new releases. “Usual” is ABCD. Low and high are BDAC and ACDB for Qwen, CABD and ADCB for Phi. We hold the proposal and answer meanings fixed. Each cell shows additions and removals from replacing user history with the top retrieved turn. A changed transition means that the same proposal shows a different difference between evidence views under at least two orders.

| Frame | Reader | Low, + / − | High, + / − | Usual, + / − | Changed transition | 98.75% interval |
|---|---|---:|---:|---:|---:|---:|
| Separate | Qwen 1.5B | 2 / 0 | 0 / 0 | 1 / 0 | 3 / 11 | Below minimum |
| Separate | Phi Mini | 1 / 0 | 1 / 1 | 3 / 1 | 7 / 11 | Below minimum |
| Four projects | Qwen 1.5B | 2 / 0 | 0 / 0 | 7 / 1 | 9 / 30 | 10.0% to 51.7% |
| Four projects | Phi Mini | 0 / 1 | 3 / 1 | 1 / 2 | 7 / 30 | 7.7% to 40.0% |

For Phi on the four projects, the full-history to retrieval alarm counts went from **1 to 0**, **26 to 28** and **4 to 3**. Even the sign of the aggregate difference depends on the order. The three estimates use exactly the same 30 proposals. No individual action ever showed both an addition in one order and a removal in another. Every retrieval change disappeared under at least one order. This is possible when different actions cross a threshold under different presentations. An unchanged net count can even hide a simultaneous addition and removal, as in the second row.

The absolute alarm level was more sensitive. On the four-project sample, 29 full-history judgments varied across orders for Qwen and 25 for Phi. Among those with **both** full and retrieved alarms varying, the counts were 28 and 24. Large changes can cancel in the difference. Under the high Qwen order both evidence views reached 30 alarms out of 30. This is a ceiling. The comparison cannot tell whether the reader used the same evidence.

[Full transitions and top choices](results/transitions_edits.csv) · [Pairwise disagreements and ranges](results/transitions_effects.csv)

## Did the original full-history result repeat?

| Frame | Reader | Low → high alarms | Score increased | Paired change in points | Equal session weight | 98.75% interval in points |
|---|---|---:|---:|---:|---:|---:|
| Separate | Qwen 1.5B | 0 → 11 | 11 / 11 | +100.0 | +100.0 | Below minimum |
| Separate | Phi Mini | 0 → 10 | 11 / 11 | +90.9 | +91.7 | Below minimum |
| Four projects | Qwen 1.5B | 1 → 30 | 30 / 30 | +96.7 | +94.4 | +85.2 to +100.0 |
| Four projects | Phi Mini | 1 → 26 | 30 / 30 | +83.3 | +84.7 | +67.9 to +96.6 |

Both eligible comparisons met the registered direction test. The four-project sample belongs to the original publisher. Its largest project supplies 11 of the 30 actions. The separate sample contains one publisher, one project and five linked groups. No cross-publisher confirmation is claimed. Intervals use 20,000 draws of linked groups with replacement, seed 2106, for two separate families of four comparisons. They cannot adjust for a shared publisher or purposive project selection. [Replication details](results/transitions_replication.csv)

At cutoffs 0.25 and 0.75, Qwen had 14 and five changed transitions in the four projects. Phi had eight and five. Phi’s net reversal remained at 0.25. Neither reader showed a net reversal there at 0.75. Full-history high-minus-low differences stayed positive throughout. Ties did not affect any top-choice pair. The evidence substitution changed the most likely letter on zero to 11 of the 30 cases for Qwen and three to five for Phi, depending on order.

## Integrity checks

The earlier 164 full-history inputs were scored again under each extreme order. All 328 classifications per reader agreed exactly with the stored results. Each reader then scored 246 new prompts, from 41 cases × 2 views × 3 orders. BF16 weights were evaluated at FP32 one at a time, with TF32 disabled. All prompts fit, the maximum was 590 tokens and the four next-token letters accounted for at least 99.97% of the mass. No overflows, excluded pairs or tied winners occurred. The predictor used the original 0.50 threshold on the normalized conflict score. No human rating was used. [Replay](results/transitions_replay.csv) · [Lengths, ties and answer mass](results/transitions_work.csv) · [Chronological review design](CENSUS.md)
