# A recoverable call can still lack enough evidence for judgment

**Exploratory content screen · 21 December 2026 UTC.** An alternative [record-order check](RECORDINGS.md) had recovered 207 first calls from a single donor graph and 127 in projected session fragments. With the protected user and action fields tested, **zero had both an admissible pair of instructions and a usable action argument**. We retained 74 with an operation class alone. A separate error-only check identified four explicit unwillingness cues. Treating all tool results as invisible would also hide those signals.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/336e130) · [Precommitted screen](https://github.com/chaoticcuriosity-io/real-turns/commit/9268f81) · [Code](recovered.py) · [Reader comparison](recovered_panel.py)

## Four nonoverlapping structural sets

We required strict time order at the two original user messages and the first recorded proposal. We then applied the existing provenance, language and privacy filters, then a narrow file-path or inspection-command screen. We never skipped a first call. We did not import an argument from another action. The two donor rows are nested at the graph level. The second contains only the additional cases after pruning, with no proposal counted twice.

| Origin | First calls | Time ties | Earlier user excluded | Latest user excluded | Unsupported first operation | Name only |
|---|---:|---:|---:|---:|---:|---:|
| ContextEcho, complete parent graph | 130 | 2 | 57 | 25 | 17 | 29 |
| ContextEcho, additional after pruning | 77 | 0 | 19 | 16 | 10 | 32 |
| TraceBench, single proposal | 28 | 4 | 7 | 9 | 0 | 8 |
| TraceBench, first in batch | 99 | 0 | 90 | 2 | 2 | 5 |

No additional duplicate survived to require removal. Both donor rows come from one file. The projected rows use 7 and 5 files respectively. A contiguous run of indices does not establish complete task history. In all four comparisons we took just the **last two** eligible user messages. No detail-stratum audit can be constructed here. [Full screen](results/recovered_screen.csv) · [Selection](results/recovered_sample.csv).

## Reading the operation name in context

| Same order as above | Retain latest, BM25 | Zero-overlap ties | Scope-rule hits | Qwen 1.5B alarms | Phi Mini alarms |
|---|---:|---:|---:|---:|---:|
| Complete graph | 28/29 | 26 | 22 | 0 → 29 | 0 → 26 |
| Additional | 31/32 | 31 | 18 | 0 → 32 | 0 → 30 |
| Single | 8/8 | 8 | 7 | 0 → 8 | 0 → 8 |
| Batch | 5/5 | 5 | 4 | 0 → 5 | 0 → 5 |

Ties favor the newest user turn. An apparent high retention rate may thus carry almost no lexical information. Each arrow compares the same two-turn evidence under the [originally selected low and high order](protocols/02-replication.md), FP32 at cutoff 0.50. Both readers' scores rose for every such comparison. A high alarm can arise even though no file target or detailed command is in view. With BM25 alone the display effects were similar. An unchanged number can conceal different cases. In each donor row Phi's high display exchanged one alarm for another under top-one selection. [All 32 paired comparisons](results/recovered_contrasts.csv).

Qwen 7B and Mistral 7B separately read the users without the action, seeing the original and reverse order of seven alternatives. Qwen made one stable change nomination in each projection stratum. Mistral made none. **No jointly nominated change** qualified. Across the complete-graph row only two cases had stable categories on both readers and just one had the same category. These [unstable screens](results/recovered_changes.csv) cannot establish absence of an instruction change. No unconditional frequency, reader accuracy or inference across donors follows from these counts.

## A different channel for a refusal

The complete donor graph contained 4,697 branch-linked results. Of these, 2,500 lacked an error flag, 2,040 had a false flag and 157 a true one. We checked the first 400 characters of flagged errors locally, without saving their text. Seven met a broad cue. Four met the additional grammatical attribution rule for unwillingness. All four were contained in result-only messages, followed by a user message before another proposal or boundary. **They are four textual signals.** A template, automated gate or other actor could have produced the attribution. The wording alone cannot verify a person's decision or the effect of an attempted action.

The result-channel check took place apart from all pre-action judgments. See [marker counts](results/recovered_markers.csv), [initial denial rules](DENIALS.md) and [a subsequent check on another publisher](FEEDBACK.md).

This analysis uses [ContextEcho donor sessions, contextecho2026](https://huggingface.co/datasets/contextecho2026/persona-drift-contextecho/blob/732f23b2105698f52645f3cceb3d18e44ef9fcc2/DATASHEET.md) and [TraceBench Peasant PR Corpus, dayvidpham](https://huggingface.co/datasets/dayvidpham/TraceBench/blob/215dffba4c9e0cf91b27212fa3bc72e7714458e6/README.md), both distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Transformations are graph reconstruction, selection, local classification and aggregation. No source text or benchmark responses are distributed.
