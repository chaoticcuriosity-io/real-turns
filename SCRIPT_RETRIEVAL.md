# When the correction wins a tie at zero

**On 31 recorded language changes the original retriever ranked the correction first 4 times using the preceding reply as the query, and 13 times using the next reply. All of those hits came from the tie rule.** The tokenizer discarded every term in each correction. Resolving equal scores in favor of older messages gives zero hits with both queries. A higher top-one score here provides no evidence that the retriever matched the content of a correction.

[Plan before the scan](https://github.com/chaoticcuriosity-io/real-turns/blob/c86d356/protocols/67-script-retrieval.md) · [Code before the scan](https://github.com/chaoticcuriosity-io/real-turns/tree/df7fb64) · [Counts](results/query_script_queries.csv) · [Paired comparisons](results/query_script_paired.csv) · [Rebuild](REPRODUCE.md#paired-retrieval-across-writing-systems)

## What changed between searches?

A user asked for a response in Chinese, writing that request in Han characters. Immediately before the request the recorded reply was mostly in the Latin alphabet. Both searches used the same original user messages up to and including the new request. Only the query changed. The earlier query was available when the user made the request. The next recorded reply can be used when examining a proposed reply, but would not be available when choosing evidence for generating it. Neither query was generated for the experiment.

The default [BM25 implementation](monitor.py) retains only ASCII letters and digits after normalization, with a stop list. Each retained term with a match contributes a positive score. The new request has no such terms and therefore scores zero. It can win only if **every earlier message also scores zero**. Our tie rule always takes the most recent message in that situation. This is a property of the scoring function, known before the scan. The measured quantity is how often changing the recorded query produced that situation.

| Outcome with the next reply | Earlier query hit | Earlier query missed |
|---|---:|---:|
| Hit | 4 | 9 |
| Missed | 0 | 18 |

The gain was **9/31, or 29.03 percentage points**. The 95% interval from resampling the 27 storage groups was +14.29 to +43.75 points. It met the two planned conditions of a gain of at least 20 points and a positive lower endpoint. The interval includes effects smaller than 20. Giving each storage group the same weight yielded +27.78 points. Removing one group at a time yielded +26.67 to +31.03 points. Storage groups need not correspond to independent users or tasks. This interval does not address selection of the language, the screen or the study question.

**The finding is weaker with incomplete replies.** Forty prefixes survived in the primary group. Nine had no usable next reply. The preceding query retained the request in two of those nine. The smallest possible net increase is seven hits and the largest is sixteen. Over all 40 requests the range is **+17.50 to +40.00 points**. A positive increase survives, but a gain of at least 20 points is no longer guaranteed. These are logical limits on the missing indicators, separate from sampling uncertainty.

## Do additional characters help?

| Terms | Preceding query | Next query | Change in points | Possible change over all 40 |
|---|---:|---:|---:|---:|
| Original | 4/31 | 13/31 | +29.03 | +17.50 to +40.00 |
| Add single Han characters | 3/31 | 10/31 | +22.58 | +12.50 to +35.00 |
| Add adjacent Han pairs | 3/31 | 7/31 | +12.90 | +5.00 to +27.50 |

With individual characters, ten changed to hits and three to misses. The secondary interval ran from 0.00 to +43.33 points. The character controls allow a genuine match to the request. They also allow more matches to older messages. Fewer recent-first hits need not imply poorer understanding. Small complementary counts prevent releasing detailed tie breakdowns and the paired breakdown for adjacent pairs. For the original method, the oldest-first result follows exactly from the grammar and nonnegative scores, without needing to release any small cells. No tokenizer was selected as a winner.

For the recorded next reply, 19/31 passed a separate check of at least 20 alphabetic characters with at least 90% Han. None passed the corresponding Latin test. The other 12 include mixed or short answers. Lowering the threshold to 80% while holding the prefix fixed gave 23, zero and eight respectively. A script count cannot identify the language reliably or judge the answer. We did not analyze any individual's satisfaction, intent or consent. [Script measurements](results/query_script_scripts.csv)

## From 558,996 rows to 31 pairs

We returned to the 560 previously selected storage groups of [Ai2's filtered WildChat-1M release](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Earlier [word-count](CHAT.md) and [edit-screen](EDIT_SCOPE.md) results were known. The grammar and paired contrast were public before this scan. We did not open any reserved groups.

Of 221,826 rows with at least three messages, 279 matched a narrow whole-turn grammar at an eligible follow-up position. Safety, formatting and prefix screens excluded 205. Fourteen more lacked a sufficiently long, opposite-script preceding reply. Of 60 remaining prefixes we removed four by matching the normalized preceding user message, preceding reply or similar user trigrams, taking transitive closure. This selection did not use the next reply. A separate read found the observed replies. The other three combinations of request script and target each fell below the reporting floor. We publish no comparisons for them. [Flow](results/query_script_flow.csv) · [Groups](results/query_script_frames.csv)

The two BM25 computations agreed on the scores, the legacy selector agreed on message indices, and separate script counters agreed on the letter counts. Both queries kept the known correction in the candidate set. The latest-message baseline would always select it. The harder question of which earlier instructions still govern an action remains open.

**What to report in a monitor evaluation.** Separate unique retrieval wins, tied wins and queries with no overlap. Show both tie directions. Check that the representation preserves the relevant writing systems. State when the query became available. If recent instructions are kept by policy, credit that policy explicitly.
