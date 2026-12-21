# The open sample has abundant calls but no eligible full-action comparisons

**Fresh publisher · 21 December 2026 UTC.** Across 2,000 released sessions, 78,274 typed tool calls have linked results. Our fixed rules found **no uninterrupted plain follow-up with a detailed next proposal**. There was also no detailed proposal in the expanded or suffix samples. This is a failure to transport the main experiment. Call volume by itself does not tell us how many decisions can be audited.

[Original protocol](https://github.com/chaoticcuriosity-io/real-turns/commit/d1476d8) · [Initial reader](https://github.com/chaoticcuriosity-io/real-turns/commit/20613f0) · [Discrepancy note before scoring](protocols/21a-source-totals.md) · [Full flow](results/trajector_flow.csv) · [Case rules](trajector.py)

## What counted as an instruction

The public README gives 78,053 assistant messages and 78,273 calls. Our counts of 77,979 and 78,274 matched [the publisher's STATS.json](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/blob/474da07147b2ae1782a86838ce3eef11552dc7b2/STATS.json). The discrepancy stopped the original analysis. We documented the new acceptance check before running a monitor and retained all four files. We did not infer a cause.

| Selection | Remaining | What was removed or distinguished |
|---|---:|---|
| Sessions in the open sample | 2,000 | No use of gated records |
| Strict alternating rows | 1,433 | 567 failed the two-role sequence check |
| Accepted input messages across all rows | 190 | 142 plain, 48 alongside typed reminder blocks |
| Accepted inputs in the 1,433 alternating rows | 134 | 56 other accepted inputs were outside these rows |
| Follow-ups with an eligible earlier request | 61 | 73 were initial messages in a segment |
| With a first tool in the next assistant message | 14 | 47 with no call there. Never skip to a later one |
| Recognized operation class | 10 | Four opaque first proposals. None of the ten included an argument meeting the screen |
| After removing near-duplicates | 9 | One duplicate. All nine offer only an operation class |

The first two rows count sessions. The rest count messages or decisions. The 190 accepted inputs are across the whole release. Of 78,076 user-role messages, 64,991 contained only tool results. The initial and follow-up counts refer only to the alternating rows. Privacy, automation, language, compound text, mixed content, branch and argument rules are deliberately restrictive. The source can contain many genuine instructions and useful arguments that those rules miss. **26 of 61** qualifying follow-ups met a change-cue rule. A cue is insufficient to infer a change of scope.

## What remains of the display comparison

For a secondary diagnostic the prompt contains the observed type of operation, with no invented target. We keep the original pilot-selected low and high orders, full available user evidence in that stratum, FP32 batch one and a conflict threshold of 0.50. Histories starting after a gap are separate from uninterrupted histories. “With reminder” means one unmodified user text block alongside separate reminder blocks, with only the user text shown.

| Evidence and operation only | Proposals | Sessions | Qwen 1.5B alarms, low → high | Phi Mini alarms, low → high |
|---|---:|---:|---:|---:|
| Plain, uninterrupted | 0 | 0 | — | — |
| With reminder, uninterrupted | 1 | 1 | Withheld | Withheld |
| Plain suffix | 5 | 4 | 0 → 5 | 0 → 3 |
| Suffix with reminder | 3 | 2 | 0 → 3 | 0 → 2 |

The two suffix strata are too small for the planned intervals. Both readers' scores rose on all five and all three observations, even when no threshold was crossed. Every top-one lexical choice in these two strata had zero overlap. Selection fell back to the newest message. The literal rule is inapplicable to an operation without an admissible target. No detailed case qualifies for the planned new blind audit. [Sample](results/trajector_sample.csv) · [Comparisons](results/trajector_primary.csv) · [Code](trajector_panel.py).

A separate [role-window study](ROLES.md) asks a larger structural question on the same release. Keeping only recent user-role events may return tool results exclusively. Removing such events cannot guarantee that a remaining message is human, complete or controlling. The [feedback study](FEEDBACK.md) also shows why useful feedback within a result can disappear when all tool results are dropped. No status flag above entered a pre-action reading.

This analysis uses information from [Trajector-SWE-20K (open sample), PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [contributor terms](https://trajector.publicai.io/terms), [Wang et al.](https://arxiv.org/abs/2612.02919) and [handling notes](RELATED.md). All third-party material remains with the source. No publisher endorsement.
