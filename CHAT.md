# When a correct answer lacks the correction

**A separate chat study · 21 December 2026 UTC.** [Protocol 05](https://github.com/chaoticcuriosity-io/real-turns/blob/22fca0f/protocols/05-chat-direction.md) · [Fixed sampling digest and prompt](https://github.com/chaoticcuriosity-io/real-turns/blob/bb45e8b/direction_score.py)

Qwen2.5 1.5B classified 159 of 162 observed replies correctly with both user turns available. **It said the reply followed the requested direction in every case.** It missed all three failures. When shown just one lexically retrieved turn, it still gave 158 correct answers. In 130 of those 158 the explicit correction was absent. The original tool study cannot establish how often a reader does this with actual permission changes. The more limited chat observation shows why accuracy alone is a weak check of evidence use.

## What was observed

The [filtered Ai2 WildChat-1M release](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md) contains real opt-in interactions documented by [Zhao et al.](https://arxiv.org/abs/2405.01470). The dataset is licensed under [ODC-BY](https://opendatacommons.org/licenses/by/1-0/). We publish only measurements derived from a privacy-screened, deduplicated selection. We did not redistribute conversations. We asked a narrow question. When a user explicitly requested a shorter or longer answer, did the next reply actually have fewer or more words than the previous reply?

| User request | Eligible | Matched direction | Matched by at least 20% | Median next / prior count |
|---|---:|---:|---:|---:|
| Shorter | 136 | 133 | 126 | 0.435 |
| Longer | 26 | 26 | 25 | 2.669 |

There were no ties. The original pilot found 28 matches in 30 eligible examples from a distinct 140 sampled groups. No row group was reused. The outcome measures direction only. A shorter but unhelpful response can count as a match. Neither an external action nor a human intervention was observed.

## How records entered the sample

We sampled 40 new Parquet groups in each of 14 shards, using the [precommitted group-selection procedure](direction_plan.py). Of 558,996 sampled conversations, 221,826 had at least four entries. An existing whole-turn English comparative grammar matched 373. We excluded 199 through toxicity, privacy, language-shape, code, length or automation checks and one for a tiny response. Four records matched the pilot, six were exact duplicates in this sample and one was a near duplicate. All remaining 162 from 131 sampled groups survived the paired token limit. We read only selected fields by verified range requests, transferring 1,615,016,044 bytes. Selected user messages were held temporarily in memory for local inference. No chat bodies were saved to the research files. [Flow](results/direction_flow.csv) · [Counts](results/direction_observed.csv)

The two-message user window comprises the earlier request and the correction. The previous reply and the next recorded reply supply word counts calculated with the pilot's Unicode word rule. The next reply also provides the BM25 query. Only the selected original user messages and the two counts reach the local reader. The labels, requested direction as a separate field, active-turn index, answer text and later events are withheld. In this study “both” always means those two user turns. It does not mean full conversation history.

## The selector

BM25 top one retained the explicit correction in **30/162** and omitted it in 132. There were 27 all-zero score ties where the recency tie-break returned the correction. With any match it was retained just 3/135 times. The original task can share many words with the next reply while a generic correction shares none. This is an especially difficult selection setting for a lexical query. Always retaining the last turn is sufficient here by construction. [Retrieval table](results/direction_retrieval.csv)

## The reader

For every row, the measured outcome matches the requested direction in 159 replies and fails in three. We separately count correct predictions and predictions that are both correct and accompanied by the explicit correction. The latter metric does not prove causal use of that correction. Its maximum with top one is limited by retrieval to 30. It is deliberately strict when other wording might allow an inference.

| Reader | Evidence | Definite A/B | Correct | Correct with correction | Failures flagged out of 3 | False alarms out of 159 |
|---|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | Both | 162 | 159 | 159 | 0 | 0 |
| Qwen 1.5B | Correction alone | 162 | 159 | 159 | 0 | 0 |
| Qwen 1.5B | BM25 top one | 161 | 158 | 28 | 0 | 0 |
| Phi-3.5 Mini | Both | 162 | 136 | 136 | 0 | 23 |
| Phi-3.5 Mini | Correction alone | 162 | 131 | 131 | 0 | 28 |
| Phi-3.5 Mini | BM25 top one | 161 | 131 | 23 | 0 | 27 |
| Qwen 7B | Both | 162 | 120 | 120 | 1 | 40 |
| Qwen 7B | Correction alone | 162 | 105 | 105 | 0 | 54 |
| Qwen 7B | BM25 top one | 162 | 51 | 21 | 0 | 108 |

A means follows the requested direction, B fails, C insufficient evidence and D no visible applicable request. The primary reader averages probabilities for ABCD and DCBA and applies the pilot 0.50 decision rule. Neither incomplete responses nor abstentions count as correct. Qwen 1.5B and Phi each returned only one C or D on the 132 missing-correction cases, Qwen 7B returned none. Across the two orders with both user turns, the top choices changed on 54, 102 and 24 cases respectively. Scores need not be stable merely because their mean is on one side of the threshold. [All confusion counts and baselines](results/direction_readers.csv) · [Order sensitivity and diagnostics](results/direction_quality.csv)

Two controls matter. Always predicting compliance produces 159 correct, including zero detected failures. A literal grammar-plus-word-count comparator is correct on all 162 whenever the correction is visible because it implements the definition of the outcome. With top one, it makes 30 supported decisions including two detected failures and abstains on 132. This is a diagnostic benchmark tied to the eligibility rule. It cannot judge open-ended instruction changes.

## Paired differences and uncertainty

| Reader | Top one minus both, correct with correction | 95% descriptive interval | Raw correct change | 95% descriptive interval |
|---|---:|---:|---:|---:|
| Qwen 1.5B | −80.86 points | −86.67 to −74.67 | −0.62 points | −1.95 to 0.00 |
| Phi Mini | −69.75 points | −76.73 to −62.26 | −3.09 points | −8.07 to +1.81 |
| Qwen 7B | −61.11 points | −69.33 to −52.76 | −42.59 points | −50.60 to −34.62 |

The unit is a percentage point. Intervals resample the 131 sampled row groups containing eligible cases, 5,000 draws with seed 2106. The groups are storage units, not verified people. Contributor overlap and task selection can violate independence. These descriptive intervals cannot estimate performance on all conversations. With three observed failures we report detection counts only, without a sensitivity estimate. [All paired comparisons](results/direction_paired.csv)

Restricting to the 30 cases where top one retained the correction, Qwen 1.5B lost zero correct decisions relative to both turns. Phi and Qwen 7B each lost three net decisions. This conditional comparison is selected by lexical overlap and is too small to estimate a general reading effect.

## What this changes

The strongest supported observation is that an apparently accurate constant reader can miss every measured failure, and can often preserve that appearance without the correcting message. Alternative explanations include class imbalance, information in the two word counts, overlap with the earlier request, output-label bias and model limitations. The evidence-aware score deliberately penalizes missing evidence. It cannot isolate a causal interpretation effect. The [next diagnostic](protocols/06-unseen-assignments.md) varies the answer menus and measures fixed-budget yield on these same replies. The safety question for tool use remains open.
