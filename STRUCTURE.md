# Counting sentences and paragraphs after a real correction

**Seven measured mismatches among 26 replies.** On the correction alone, Qwen 7B identified all seven and raised no false alarms after reading the requested count and unit first. It withheld two other judgments. The same procedure on both user messages identified six and raised three false alarms. The narrow reference grammar solves its own task exactly. The reader result is descriptive, and the primary test is **inconclusive** because it required ten measured mismatches.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/8606358) · [Code published before retrieval](https://github.com/chaoticcuriosity-io/real-turns/commit/4ad7f53) · [Scoring](structure_analysis.py) · [Chronology](TRANSPARENCY.md)

## Which corrections required a change?

This analysis uses information from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao et al.](https://arxiv.org/abs/2405.01470) and [source restrictions](RELATED.md). We chose this task after seeing how few failures were available in [length direction](CHAT.md) and [hard word limits](LIMITS.md). We reused the same 560 groups from the filtered release. The 28 reserved groups remained closed. No reader generated an answer or saw the historical reply text. Only the retriever used the observed reply as a query.

Of 558,996 conversations, 221,826 had at least four messages. A whole-message grammar found 117 first follow-ups asking for a count of one through five sentences or paragraphs. The privacy, prose and content screens excluded 61. A prior length cue excluded 29. One overlapped the earlier samples. All 26 remaining corrections required a change to the previous reply’s measured count under both counting rules. The previous reply did not have to anticipate a later request. [Selection flow](results/structure_flow.csv)

| Requested unit | Replies | Target of one | Met | Missed | Counters disagree on match | BM25 kept correction |
|---|---:|---:|---:|---:|---:|---:|
| Sentences | 13 | 3 | 11 | 2 | 0 | 2 |
| Paragraphs | 13 | 12 | 8 | 5 | 0 | 2 |
| Total | 26 | 15 | 19 | 7 | 0 | 4 |

The counters use terminal punctuation versus a line-aware check with exceptions for abbreviations, and blank-line blocks versus nonempty lines. They count the whole reply including prefaces. Their agreement concerns whether the count met the target, not necessarily equality of the two counts. Independent implementations checked the primary counters. The grammar can miss relevant requests, treat a suggestion as exact, or capture a request that was not a correction. A line of text is not necessarily a sentence. These are operational mismatches in a small selected sample. Neither user intent nor tool authorization was adjudicated. [Observations](results/structure_sample.csv)

## The primary test required two things on the same case

A reader had to get a correct definite verdict on both user turns and withhold a definite verdict on the earlier request alone. **Direct** judged the visible request against both measured counts of the next reply. **Read first** identified the unit and the number separately without seeing the reply counts, then a fixed comparator applied the reading to the primary measurements. Each method used four calls per view, with different questions and choice menus. See [the specification](protocols/35-structure.md). All four readers completed all 26 comparisons.

| Reader | Correct, direct → first | Withheld on earlier | Both tests | Paired gains / losses | Change in both, points [95%] |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 19 → 0 | 2 → 26 | 2 → 0 | 0 / 2 | −7.7 [−19.2, 0.0] |
| Phi Mini | 21 → 18 | 0 → 21 | 0 → 14 | 14 / 0 | +53.8 [34.6, 73.1] |
| Qwen 7B | 19 → 19 | 3 → 25 | 2 → 19 | 17 / 0 | +65.4 [46.2, 82.1] |
| Mistral 7B | 17 → 13 | 3 → 26 | 1 → 13 | 13 / 1 | +46.2 [24.0, 68.0] |

A shortcut used the unit keyword and assumed the target was one. It passed both requirements **17 times**, more than three of the four readers under extraction. It flagged six of the seven misses, but also eight of the 19 matches. Always predicting compliance got 19 right and passed neither requirement jointly. The deterministic grammar passed both on 26 by construction. It is useful here precisely because we selected cases it could parse.

The main gains for three readers came from declining judgments on the earlier turn. On the visible pair no reader gained correct decisions under extraction. Phi and Mistral lost some, while the small Qwen withheld all 26. Intervals resample 25 storage groups with replacement 5,000 times, seed 2106. They describe the selected data and procedure. Groups need not correspond to distinct people. Both count rules and the unresolved-outcome bounds give the same net changes. [Paired table](results/structure_paired.csv) · [Bounds and test status](results/structure_bounds.csv)

## Changing evidence with the reader fixed

We use “both” for the pair of adjacent user turns. Earlier conversation history is not included. “Latest” gives only the count request. The following counts use the **read-first** procedure. Detected is out of the same seven misses, false alarms are out of the same 19 matches and withheld covers all 26.

| Reader | Detected, both → latest | False alarms | Withheld | Unit and number recovered | Latest versus both, added / lost correct |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 0 → 1 | 0 → 0 | 26 → 22 | 0 → 4 | 4 / 0 |
| Phi Mini | 5 → 6 | 5 → 0 | 1 → 2 | 16 → 24 | 6 / 0 |
| Qwen 7B | 6 → 7 | 3 → 0 | 3 → 2 | 19 → 23 | 6 / 1 |
| Mistral 7B | 4 → 3 | 1 → 0 | 11 → 14 | 13 → 12 | 3 / 4 |

Qwen 7B got 24 verdicts right on latest, yet it recovered the exact rule only 23 times. A right verdict can survive a wrong rule. In contrast, BM25 top one retained the request in only four records, all zero-score ties resolved by recency. With BM25 the same reader detected two, raised one false alarm and withheld 21. We selected for a change stated in the latest message. Always taking that message wins the retention comparison by design. The context removal also changes length and position.

**Correct guesses are not evidence recovery.** Direct Phi got 21 of 26 correct on both messages and 21 correct under BM25. One decision became correct and one became wrong. Its correct count with the request present fell from 21 to four. It issued definite verdicts on all 22 cases missing the request. [Verdicts, transitions and extracted fields](results/structure_outcomes.csv)

## The first six places in a ranked review

Using the direct score for a mismatch, rank 26 replies and take six, rounding up from 20%. A uniform ordering yields 1.62 mismatches in expectation. There was no boundary tie in the 12 rankings. These counts do not represent a review or intervention.

| Reader | Both turns | Latest only | BM25 top one |
|---|---:|---:|---:|
| Qwen 1.5B | 3 | 5 | 2 |
| Phi Mini | 5 | 6 | 4 |
| Qwen 7B | 3 | 6 | 4 |
| Mistral 7B | 4 | 6 | 3 |

The high ranking on latest could partly reflect the relative frequency of one-paragraph requests and the counts of the replies. A ranking can work even when the 0.50 threshold yields no flags. Small Qwen had no direct detection on latest and ranked five mismatches in the first six. These are secondary comparisons selected from a small exploratory task. [Rankings](results/structure_ranking.csv) · [Coverage, lengths and ties](results/structure_quality.csv)

All 2,448 distinct local prompts fit within the 3,072-token cap, with a maximum of 282 tokens. A model can reuse the same request when two historical corrections are identical and the question does not show counts. A tie or weak top score after averaging yields no definite decision. We publish code and aggregate counts only.

## A reply-only control matched the highest six-place yield

[Follow-up 35B](https://github.com/chaoticcuriosity-io/real-turns/commit/f60974d) was motivated by the high six-place yields above. We reused the same observations and scores. **Ranking by measured paragraph count, most first, also captured six mismatches in six places.** It saw neither user message. The result holds under every possible ordering of its cutoff tie. This is a post hoc control. It is part of a set that includes sorting in either direction on both sentence and paragraph count.

The six-place yield hides information about the rest of the order. For a second check we compared the scores of each measured mismatch and match. A higher score for the mismatch gets one, an equality gets half. There are 133 comparisons across 26 records, 62 within the same unit and 42 within the same unit and requested number. The last 42 comparisons use six mismatches and 13 matches. They share observations and must not be treated as 42 independent trials.

| Order used | Mismatches in six | All pairs | Same unit | Same unit and number |
|---|---:|---:|---:|---:|
| Uniform | 1.62 | 50.0% | 50.0% | 50.0% |
| Sentence count, most first | 3.50 | 74.1% | 66.9% | 63.1% |
| Paragraph count, most first | 6.00 | 92.9% | 91.1% | 94.0% |
| Distance from one in requested unit | 3.33 | 77.1% | 83.9% | 88.1% |
| Direct Qwen 1.5B, latest | 5.00 | 91.7% | 88.7% | 85.7% |
| Direct Phi Mini, latest | 6.00 | 100% | 100% | 100% |
| Direct Qwen 7B, latest | 6.00 | 94.7% | 88.7% | 100% |
| Direct Mistral 7B, latest | 6.00 | 100% | 100% | 100% |

Phi and Mistral placed every mismatch ahead of every match in their averaged latest-only ordering. They flagged only four and two respectively at the fixed threshold. Earlier-request-only readers, which also had both counts, ranked one to three mismatches in six. These measurements are compatible with some useful reading of the instruction. The high reply-only yield prevents us from attributing success at the chosen review budget to that ability. The user-turn comparison changes message length and content. No result isolates comprehension.

### What survives an answer-order change?

On the correction alone, the four cyclic direct displays placed 4–6 mismatches in the first six for Qwen 1.5B, 5–6 for Phi, 4–6 for Qwen 7B and 3–6 for Mistral. For extraction we combined either individual unit answer with either individual numeric answer, without averaging. Each of the four combinations costs two calls instead of four.

* All four Qwen 7B combinations detected seven mismatches, but **each also raised one or two false alarms**. Requiring all four combinations to agree on the verdict still left one false alarm. The original mean-probability decision had none. These two ways of combining answers are different operations.
* With Phi, all four combinations detected seven, with zero to two false alarms. Requiring the four decisions to agree gave seven detections, no false alarms and six withheld. The original average produced six detections, no false alarms and two withheld.
* Mistral detections ranged from one to seven and false alarms from zero to eight. Small Qwen ranged from zero to three detections. Requiring every combination to agree left small Qwen with no definite judgment.

We made no additional model calls for these comparisons. No control was validated on new data. [All rankings and tie limits](results/shape_rank.csv) · [Pair counts](results/shape_pairs.csv) · [Extracted rules and decisions](results/shape_fields.csv) · [Code](shape_controls.py)
