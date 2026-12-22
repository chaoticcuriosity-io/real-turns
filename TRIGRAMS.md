# Five trigrams or six? A correction to the split description

**The implementation missed 148 opportunities to compare a message. Restoring them added no links between sessions.** We recovered all the same connected groups. None of the 684 pilot follow-up rows changed assignment. All 82 clean tool proposals on the pilot test side stayed there, without any new connection to development. The original scores and assignment files remain unchanged.

[Original rule 3](PLAN.md#units-exclusions-and-reference) · [Locked implementation](split.py) · [Audit plan](https://github.com/chaoticcuriosity-io/real-turns/commit/1be8892) · [Check published before counting](https://github.com/chaoticcuriosity-io/real-turns/commit/5dcfdab) · [All counts](results/trigram_graph.csv)

## Where the implementation differed

The plan allowed two prompts with five or more distinct word trigrams each to link their sessions. A trigram is a run of three consecutive normalized words. A link requires the two sets to share at least 72% of their union. The pairwise comparison uses five. A filter before that comparison admitted a user message if it opened a history or contained **six** or more distinct trigrams. An opening message has no prior user turn on this path since a compaction. A subsequent message with exactly five missed the comparison.

We found this when reviewing code after the original results and the [group sensitivity analysis](REPRESENTATIVES.md). We retained the original plan, implementation and release history. The separate [check between partitions](audit_sources.py) and the [direct transfer comparison](transfer.py) applied the five-trigram threshold to candidate follow-ups. Those checks did not compare every usable message on the path.

| Source | Screened user turns | At least five | Exactly five | Skipped at five | Session pairs linked by trigrams, before → after | All groups, before → after |
|---|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 893 | 623 | 43 | 42 | 6 → 6 | 128 → 128 |
| Trace Commons | 203 | 163 | 10 | 10 | 0 → 0 | 28 → 28 |
| Pi Mono | 461 | 305 | 24 | 21 | 4 → 4 | 143 → 143 |
| Pi for Excel | 2,006 | 1,218 | 82 | 75 | 21 → 21 | 190 → 190 |
| Total | 3,563 | 2,309 | 159 | 148 | 31 → 31 | 489 → 489 |

Counts are within releases. Group totals include sessions without an eligible follow-up. Identical normalized history links also participate in grouping. The session count follows the event key used by the locked implementation. These are not identified people. The 148 messages were omitted from the similarity pool alone. They could still be in the recorded history and be screened as follow-ups.

## What stayed on each side of the split?

| Pilot frame | Development | Test | Switched side | In a group mixing the two sides |
|---|---:|---:|---:|---:|
| Assigned follow-up rows | 247 | 437 | 0 | 0 |
| After prefix collapse | 244 | 437 | 0 | 0 |
| Uninterrupted user histories | 28 | 196 | 0 | 0 |
| With eligible first tool | 13 | 82 | 0 | 0 |

On the clean tool frame the original group counts were seven and 28. Both were unchanged. The four provisional update-linked tool proposals belong to a different question from the 82 structural proposals. The correction supplies no new labels. The sessions used for the additional tool comparisons remained in 16 Mono groups and 42 Excel groups. [Assignment counts for all releases](results/trigram_frames.csv)

## Did an earlier project supply a message in a transfer history?

We compared Mono with all earlier eligible user turns in the pilot and Trace Commons, then Excel with those and Mono. At the same five-trigram and 72% cutoffs, no eligible message on any of the **413** clean transfer paths matched. Even setting aside entire groups that contained a matching usable message elsewhere in the group removed zero. Thus the conservative range for the effect of the selected answer orders collapses to the original net increases of 29 and 24 flags in Mono, 134 and 101 in Excel, respectively for Qwen 1.5B and Phi. [Overlap counts](results/trigram_overlap.csv) · [Bounds from the original public totals](results/trigram_bounds.csv)

This check can miss very short prompts, non-ASCII text, paraphrases, common projects with disjoint wording and requests sharing a purpose. Common text can also join unrelated work. The broad search deliberately uses only eligible messages, leaving out screened content. Nothing establishes contributor independence or absence of prior exposure in model training.

## Reproduction

Run `python -S trigram_audit.py` on a protected reconstruction after `analysis02.py`. The [audit](trigram_audit.py) uses the original event, split, component and proposal ledgers, with no inference or raw download. It reconstructs the original user path, prefix, duplicate flag and split. It then indexes every eligible trigram and compares all pairs with nonzero intersection. A direct second calculation uses the fact that a set of five can match only sets of five or six under this threshold. Even five of seven falls below 72%. Independent component traversals must agree on every representative. No strings, session links or case-specific results are exported. The [public verifier](verify_public.py) checks the aggregate arithmetic.
