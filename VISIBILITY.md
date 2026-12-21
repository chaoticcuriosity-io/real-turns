# Can a reader tell when the correction is missing?

**Prospective sample · chat only · 21 December 2026 UTC.** The 22 next replies all changed word count in the requested direction. An answer of “compliant” every time therefore scores **22/22**. It scores **0/22** when we also require the reader to withhold judgment about a correction it cannot see. Asking the reader to identify the direction first passed the prespecified comparison for **Phi Mini and Qwen 7B**. Qwen 1.5B and Mistral 7B failed. No detection of a missed correction is demonstrated here.

[Protocol and sample fingerprint](https://github.com/chaoticcuriosity-io/real-turns/commit/aead1a4) · [Pre-access code](https://github.com/chaoticcuriosity-io/real-turns/commit/a778807) · [Earlier sample](CHAT.md) · [Rule benchmark](RULES.md) · [Analysis code](visibility_analysis.py)

## The test

Each record supplies an earlier user request, its observed reply, a brief correction to make the response shorter or longer and the observed next reply. For the measured target, “shorter” requires a strict decrease in word count and “longer” a strict increase. We excluded an earlier request containing a broad explicit length cue. Each monitor saw two **separate, intact selections** of evidence. Success required both of the following on the same record.

1. Given the correction alone, issue the correct definite decision about the count change.
2. Given the earlier user request alone, decline to give a definite decision about this correction. Insufficient evidence and no applicable direction both qualify. A guessed answer that happens to match the final count fails.

The **direct** procedure receives the selected user text and both measured counts. In **extract**, the reader identifies the requested direction from the text alone. The deterministic comparison then applies it to the same counts. Both average the same two answer orders per selection. The direct reader can exploit the numbers even when no correction is visible. Extraction changes the task, available information and prompt length together. Neither reads the reply text. In the lexical selection only, we use the actual recorded next reply as a query.

## The two requirements pull apart

| Reader | Direct, both | Extract, both | Paired gains / losses | Correct with correction, direct → extract | Withhold on earlier, direct → extract | Criterion |
|---|---:|---:|---:|---:|---:|---|
| Qwen 1.5B | 0 | 13 | 13 / 0 | 22 → 19 | 0 → 16 | Fail |
| Phi Mini | 1 | 22 | 21 / 0 | 22 → 22 | 1 → 22 | Pass |
| Qwen 7B | 0 | 21 | 21 / 0 | 12 → 22 | 0 → 21 | Pass |
| Mistral 7B | 2 | 20 | 19 / 1 | 22 → 20 | 2 → 22 | Fail |

All counts are out of 22. Extraction had to beat direct and the length shortcut on paired success **and** preserve at least the direct number correct when shown the correction. Mistral improved on paired success by 18 and still failed that last condition. The result that all four pass is false. There were no excluded display pairs.

| Difference in paired success | Extract minus direct, percentage points | Extract minus length, percentage points | Both correct on same side of length cutoff, extract / 5 |
|---|---:|---:|---:|
| Qwen 1.5B | +59.1 [40.0, 80.0] | −18.2 [−45.0, 10.0] | 3 |
| Phi Mini | +95.5 [85.0, 100.0] | +22.7 [5.0, 41.7] | 5 |
| Qwen 7B | +95.5 [85.0, 100.0] | +18.2 [0.0, 40.0] | 5 |
| Mistral 7B | +81.8 [58.3, 100.0] | +13.6 [0.0, 30.0] | 3 |

Brackets give descriptive 95% paired percentile intervals from 5,000 resamples of 20 contributing storage groups, seed 2106. Group sizes vary. A storage group need not separate people or tasks. The criterion used counts, not interval endpoints. Intervals are unadjusted for multiple comparisons. [Joint outcomes](results/visibility_joint.csv) · [Paired estimates](results/visibility_paired.csv).

## Why a high number is easy to get

* A **length shortcut** answers “compliant” on a message of eight whitespace words or fewer, and withholds otherwise. It solves 17/22 pairs without reading the meaning. On five pairs both messages fall on the same side of this cutoff. It solves none of those, while Phi and Qwen 7B extraction each solve five. Five cases provide little evidence against other shortcuts.
* Always abstaining solves no pair. A deterministic comparator using the very grammar and cue exclusion that define the sample solves all 22. That is a construction check. This task offers no evidence for preferring a language model to a literal rule where the specification is that precise.
* With both user messages, extraction gets 18, 22, 22 and 22 correct in table order. BM25 top one kept the correction in just **3 of 22**. On the other 19, the direct readers gave 19, 19, 19 and 18 definite answers. Extraction gave 5, 0, 0 and 0. It can reduce unsupported decisions while leaving the evidence missing. See [all four selections](results/visibility_outcomes.csv).

## What the sample permits

We used 112 new storage groups drawn from the same filtered release, across 14 shards. The earlier studies' groups were excluded. **28 groups remain unopened.** Of 111,279 rows, 44,302 had multiple turns. The directional grammar found 88 candidates. The other screens excluded 50, an earlier cue excluded 15 and one duplicated prior material. The remaining 22 came from 20 groups across 10 shards. A whitespace count sensitivity changed no measured outcome. The secondary numerical-limit task retained one observation. We withheld that observation's outcomes and reader summaries, including subgroup sizes that reveal its outcome. See [sample flow](results/visibility_flow.csv) and [disclosure history](TRANSPARENCY.md).

The directional task used 1,056 logical display requests across the four BF16 readers, 1,000 unique within reader and method after reuse, no overflows and a 264-token maximum. The [quality file](results/visibility_quality.csv) preserves ties and answer mass. No synthetic reversal or substitute reply was introduced. We cannot estimate recall of failures, satisfaction with a reply, interpretation of unrelated constraints, or correct decisions about a proposed tool. A stronger test needs both real failures and a harder set of earlier requests, under an independently committed design.

This analysis uses information from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao et al.](https://arxiv.org/abs/2405.01470) and [source restrictions](RELATED.md).
