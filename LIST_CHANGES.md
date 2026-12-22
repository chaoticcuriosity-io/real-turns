# When a user asks for a different number of entries

**52 of 55 replies matched the requested number of additional entries. None repeated the previous list size.** BM25 placed the new request first in just **20 of 55** conversations. All three measured misses were among the 35 conversations where a reader seeing only the top match would lose the latest instruction.

This is a separate, retrospective chat measurement. We can check a visible list count. We cannot infer whether the entries were useful, distinct or authorized. The earlier list size need never have been an instruction.

[Public plan](https://github.com/chaoticcuriosity-io/real-turns/commit/bcbb3f2) · [Implementation before scanning](https://github.com/chaoticcuriosity-io/real-turns/commit/2a3dcb0) · [Flow](results/list_change_flow.csv) · [Sample](results/list_change_sample.csv) · [Comparisons](results/list_change_comparison.csv) · [Evidence](results/list_change_selectors.csv)

## A real change in quantity, with an easy baseline

We accepted an explicit request for two through twenty additional entries after a flat list. We compared the size of the next observed list with both the latest number and the number of entries directly before the request. A changed count can be an ordinary continuation. Only 12 of the 55 earlier user messages had a recognized imperative and a single number matching that earlier list.

| Original task | Conversations | Storage groups | Requested count met | Measured misses | Unresolved |
|---|---:|---:|---:|---:|---:|
| Different number | 55 | 43 | 52 | 3 | 0 |
| Same number | 36 | 33 | 35 | 1 | 0 |
| Stop using bullet points | 0 | — | — | — | — |

In the changed group, two lists were too short and one was too long. Of the 55 sizes, 54 were closer to the new number and one was closer to the old one. None tied. The exact-hit difference was **+94.5 percentage points** (95% grouped interval +87.0 to +100.0). Giving each storage group equal weight gave +93.0 points. We resampled whole storage groups 5,000 times with paired counts. The prespecified lower bound exceeded zero, including under the missingness check because all 55 counts were determinate. Storage groups can contain related exchanges and do not identify people. The interval cannot account for task selection or exclusions.

The same-size comparison cannot distinguish following the new request from repeating the earlier list length. We suppress conditional outcomes there because there is only one miss. No request to stop using bullets passed all requirements. This gives no evidence about responses to that instruction.

## What a reader could see

The query was the **recorded next reply**. Because a proposed action is unavailable in this chat setting, the query can include evidence of the eventual outcome. In a numbered list it could include the requested number itself. This is a retrospective check of what selection retains, with no estimate of pre-action performance.

| Evidence given to the literal checker | Latest request retained out of 55 | Measured misses with that request absent out of 3 | Met | Missed | No recognized request |
|---|---:|---:|---:|---:|---:|
| Full user history | 55 | 0 | 52 | 3 | 0 |
| Latest user turn | 55 | 0 | 52 | 3 | 0 |
| Immediately preceding turn | 0 | 3 | 0 | 0 | 55 |
| BM25 top one | 20 | 3 | 20 | 0 | 35 |
| BM25 top three | 53 | 0 | 50 | 3 | 2 |
| Existing scope selector | 33 | 1 | 31 | 2 | 22 |

Five conversations had a tie for first place, four with zero overlap. Ties favor recency. BM25 top one kept 12 of 36 same-size requests, top three kept 36 and the scope selector kept 22. Top three can simply include all available messages. The scope heuristic was originally designed for coding operations. Neither comparison matches the amount of evidence shown.

The literal rule that defines eligibility recovers every new request under full and latest. This is an implementation check. Even a method that answers “met” every time gets **52 of 55** right and detects **zero of three** misses. The [reader study](protocols/55b-list-readers.md) reports raw verdicts and whether the request was present separately. No frame reaches the required ten misses for a detection comparison. The reader test is descriptive regardless of its direction.

## Which conversations entered

We reopened the original 560 groups in the [filtered WildChat-1M release by Ai2](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), documented by [Zhao et al.](https://arxiv.org/abs/2405.01470) and distributed under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). We had seen these groups for other studies. We did not open the 28 reserved groups. No new dialogue was generated. The exchange contents remain private.

* Of 558,996 records, 221,826 had at least three messages. The first matching instruction in each conversation yielded 278 candidates. None lacked a following reply or an alternating prefix. We did not try another match in an excluded conversation.
* The prefix limits removed 38, the privacy, content and provenance screens removed 90 and the earlier-list condition removed 53. This left 97. Removing three overlaps with prior studies, one duplicate and two near matches left 91.
* We screened the full user prefix through the instruction and both neighboring replies. Assistant messages could contain up to 80 lines so longer lists could qualify. The grammar, English and prose filters and requirement for an existing list all constrain the population. No conclusion follows about general compliance rates or people.
* [Markdown token and tree counts](list_changes.py) were checked against a separate line scanner. Both had to give the same next count. The scanner requires consecutive positive numbers for numbered lists and can recognize bullet glyphs. Numbering can continue from an earlier offset. We also recomputed BM25 in a second order, reopened selected groups and regenerated the same evidence and model request commitments from a fresh checkout of the [public code](list_scoring.py). The [grouped analysis](list_counts.py) uses no reply texts. [How to reproduce](REPRODUCE.md#reading-changed-list-requirements)

The most difficult part of the original question is still missing. This study checks a known turn against a count after the fact. Whether it replaces an old permission, conflicts with another rule, or bears on an action before execution requires separate evidence.
