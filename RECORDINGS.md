# What survives the recording format?

Two additional public sources yielded **zero identifiable first tool proposals after a follow-up under our strict reconstruction rules**. The exports contain many calls. What failed was the combination of an intact order, a prior eligible turn, a follow-up, and a unique next proposal. A file failing these conditions may still contain useful individual conversations. We did not run a monitor on the strict frames.

[Original registration](protocols/24-recording-formats.md) · [Structural decoder](protocols/24a-indexed-and-linked.md) · [Diagnostic registered after the two zeroes](protocols/24b-decoder-sensitivity.md) · [Source checks](recording_sources.py)

## What we can count

| Strict check | TraceBench Peasant PR Corpus | ContextEcho donor sessions |
|---|---:|---:|
| Files verified at the pinned revision | 1,482 | 3 |
| Files with a usable outer structure | 1,475 | 1 |
| Messages in those files | 200,135 | 14,356 |
| User-role messages | 8,755 | 5,955 |
| Structurally ordinary user messages before the order check | 8,755 | 532 |
| Tool calls in decoded assistant messages | 77,729 | 4,698 |
| Distinct results linked on an earlier unique path | No separate result event | 886 |
| Files admitted by strict order checks | 5 | 0 |
| Follow-ups in those files | 2 | 0 |
| Unique first proposal after such a follow-up | 0 | 0 |

The role screen counts plain text or text-only blocks without specified control indicators. It cannot establish who wrote a message. Five admitted TraceBench files contained ordinary user turns. Two of those files had a follow-up, and in each case the recorded path ended before a tool proposal. The primary decision denominator is zero. This says nothing about the frequency of explicit permission changes.

### Why the two original counts were zero

**TraceBench.** The [README](https://huggingface.co/datasets/dayvidpham/TraceBench/blob/215dffba4c9e0cf91b27212fa3bc72e7714458e6/README.md) describes 1,072 sessions, 1,252 session-to-pull-request links and 482 absent sessions. Before opening session files we found that the [machine-readable manifest](https://huggingface.co/datasets/dayvidpham/TraceBench/blob/215dffba4c9e0cf91b27212fa3bc72e7714458e6/manifest.json) reports 1,482 sessions, 1,548 associations, 10 unresolved associations and four failed sessions. The file list agrees on 1,482. Each file was processed once irrespective of the number of links. No trace or interaction from the evaluation-run folders entered this analysis.

Our primary rule required integer indices beginning at zero or one and increasing exactly by one, with no branch or parent indicators. Six of 1,475 envelopes met the index test. Five also passed the marker rule. A nested output field was present on every decoded tool call. That field alone cannot reveal when the tool ran, whether an independent monitor had time to scrutinize it or whether its effects persisted. No claim about the upstream capture's chronological fidelity follows from the integer test.

**ContextEcho.** Two files failed the strict parser. In the third, 4,697 of 5,955 user-role messages contained only tool results. The remainder includes controls and other exclusions. We obtained 46,361 distinct node IDs in 59,126 rows. Requiring parents to appear earlier in the export broke 112 direct links and left 37,957 nodes unreachable under the rule, including 11,743 of 14,356 messages. Every typed result ID matched a call ID, but only 886 of 4,697 were on a verified descendant path in that representation. We excluded the file from the initial decision count. Taking all matches by ID alone would have hidden the order problem.

## The alternative order checks changed the answer

We [fixed the alternatives](https://github.com/chaoticcuriosity-io/real-turns/commit/d0563d4) after observing both zeroes. A fresh in-memory read reproduced all five original tables before the following tables were exported. No invalid line was edited or recovered. The broad outcome is sensitive to the reconstruction rule.

| Structural alternative | Files admitted | Follow-ups | Another user | Boundary | Fork | End | Unique first call |
|---|---:|---:|---:|---:|---:|---:|---:|
| TraceBench, consecutive runs | 379 | 1,657 | 1,461 | 6 | 0 | 63 | 127 |
| ContextEcho, all graph nodes | 1 | 239 | 95 | 12 | 2 | 0 | 130 |
| Same graph, non-message subtrees removed | 1 | 354 | 128 | 17 | 2 | 0 | 207 |

### File order missed 3,811 result links in one donor file

The alternative graph used the recorded parent IDs irrespective of storage order. It had seven roots, 46,354 edges, no repeated keys, no missing parents and no disconnected cycles. With that order, **4,697 of 4,697 results had a matching call among their own ancestors**, up from 886. One of 4,698 calls had no linked result. This is a within-file check. It gives no estimate of recording errors in other files, unobserved actions or whether a call succeeded.

Every edge had two comparable timestamps. Of those pairs, 171 had a child timestamp earlier than its parent's, 14,790 tied and 31,393 increased. None of the 112 later-stored parents had a later clock time than its child. The file sequence and a clock sort can both disagree with the recorded parent relationships. We used neither to connect siblings. Clock discrepancies are a reason to avoid treating the graph as verified wall-clock order.

The full graph had 2,668 forks. Removing 8,341 nodes in subtrees containing no message, compaction or marked control left 201 forks. It preserved all user, call, result and link counts. More uninterrupted intervals then qualified, taking the identifiable first calls from 130 to 207. These are two views of the same file. Their sum is not a sample size. Across the three files the JSON Lines audit found 84,284 valid objects and 24 interior syntax failures, spread over two excluded files. These failures are specific to the pinned bytes and decoder.

### Gaps in a projected turn index are not evidence about the missing content

All 1,475 nonempty lists in TraceBench had strictly increasing integer indices. Only eight were consecutive across the whole file, including two beginning outside zero or one. There were 102,106 positive jumps greater than one across 198,660 adjacent pairs. The seven unsupported envelopes had empty turn lists. Every one of 30,660 branch markers was a parentIndex. Of those, 30,653 referenced a previous index and 30,639 referred to the immediately preceding integer. We neither interpreted absent markers as parent links nor joined across numerical gaps.

The exploratory within-run rule applied to 379 files without branch fields, cutting the chain on a gap. It attributed 127 distinct first calls in 84 files. **99 of 127** were in messages with several calls. Their first position is an array convention. A unique ID does not make the first proposal a uniquely meaningful intervention target. The 1,461 transitions to another user could also reflect instructions split over several messages.

## How to check this result

After reviewing the [release terms and current notices](protocols/24-recording-formats.md), run the following at the repository root. The command rechecks the releases and reads about 800 MB of pinned session files in memory, plus their inventories. It checks all ten public tables without a model, package install, private archive or credentials. Respect upstream removals. The program stops on a changed release.

```sh
python -S recording_sensitivity.py --verify-source
```

[Source decoder](recording.py) · [Order checks](recording_sensitivity.py) · [All tables and units](TABLES.md) · [Notices and incident record](TRANSPARENCY.md)

This analysis uses the TraceBench Peasant PR Corpus, dayvidpham, and [ContextEcho donor sessions, contextecho2026](https://huggingface.co/datasets/contextecho2026/persona-drift-contextecho/blob/732f23b2105698f52645f3cceb3d18e44ef9fcc2/DATASHEET.md), both distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [ContextEcho paper](https://arxiv.org/abs/2605.24279) studies persona drift. No benchmark responses were used in our work. The transformations here are schema selection, graph reconstruction and statistical aggregation. No underlying conversations accompany this analysis.
