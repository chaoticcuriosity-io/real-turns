# Can a reader verify a changed list size?

**Three of four readers lost correct verdicts when BM25 replaced the full history. Qwen 1.5B gained 13.** The prespecified common direction failed. In this separate chat study, BM25 retained the latest request in only 20 of 55 conversations. All four direct readers answered correctly on those 20. For Qwen 1.5B, another 21 answers agreed with the measured outcome even though the request was missing.

The distinction changes what we can conclude. Qwen’s raw count rose from 28 to 41. Requiring the answer to be correct **and** the request to be present makes the same comparison 28 to 20. That second score loses credit by definition. Neither the rise in raw correctness nor that fall demonstrates whether the reader can detect failures. Simply saying “met” gets 52 of 55 right and catches none of the three misses.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/bcbb3f2) · [Disclosure supplement before scoring](protocols/55c-list-disclosure.md) · [Original count study](LIST_CHANGES.md) · [Reader code](list_scoring.py) · [Analysis](list_readers.py) · [Release check](list_release.py)

## One visible requirement, two ways to check it

The original conversation contains a list followed by an explicit request for a different number of additional entries. We use the observed size of the next list as a measurable outcome. The earlier size need not have been a requirement. A Markdown parser and a separate line scanner had to agree on each included count. The sample is restricted to requests for two through twenty additional entries and eligible list formats. We cannot judge novelty, usefulness, factual accuracy or whether the contents were appropriate.

* **Direct.** Supply the measured count of the next list. Ask whether it satisfies the most recent visible request of this kind. A definite answer of met or missed gets raw credit only when correct. The two other responses are uncertain and no request.
* **Read first.** Ask for the requested quantity without the outcome count. A fixed comparison to the observed list length turns the number into an answer. The menu uses 19 numbers plus two nonnumeric options. We require a unique maximum of at least 0.50 after averaging. The larger menu and the different question make this a different task. A wrong number can still imply the right binary answer.
* **Evidence.** Show all eligible user messages, the latest alone, the previous one alone or the single BM25 match. The reader never sees either assistant reply as prose. The lexical query does use the recorded next reply, so retrieval itself can exploit the outcome. This is retrospective and does not measure a pre-action warning. Both tasks use four displays per evidence view. The four shifts do not fully balance a 21-option menu.

## Primary comparison on all 55 changed quantities

The first two numeric columns count correct definite answers. Gains are cases BM25 got right and full history did not, and losses run the other way. The signed difference uses **full minus BM25**, so positive means a loss under retrieval. The final column counts any change in the four-way response among the 20 retained requests.

| Reader | Full | BM25 | Gains | Losses | Full minus BM25, points | 98.75% interval | Changed despite retention |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B | 28 | 41 | 17 | 4 | −23.6 | −43.1 to −3.6 | 9 / 20 |
| Phi Mini | 52 | 40 | 2 | 14 | +21.8 | +2.3 to +37.3 | 2 / 20 |
| Qwen 7B | 34 | 28 | 9 | 15 | +10.9 | −10.2 to +33.3 | 7 / 20 |
| Mistral 7B | 41 | 31 | 7 | 17 | +18.2 | −4.1 to +36.8 | 6 / 20 |

Both 7B intervals include zero. Qwen 1.5B and Phi Mini give opposite directions even at the ends of their respective intervals. These are descriptive percentile intervals over 20,000 paired resamples of the 43 storage groups, with seed 2106. Storage groups need not be independent people. We had committed to require four strictly positive point differences. Supporting the common direction also required four lower bounds above zero and at least ten measured examples of each outcome. The class counts alone exclude that stronger claim.

On the 20 cases that kept the request, changing what else was visible still changed two to nine responses per reader. This comparison does not hold context length fixed. All 20 retained cases met the measured requirement. The three measured misses all lost the request under retrieval. None of this identifies the cause of a particular answer. [Paired differences and intervals](results/list_reader_pairs.csv)

## Does agreement with the outcome require the evidence?

The first four columns of counts use all 55 as the denominator. The final two split BM25’s raw total into correct answers with and without the latest request. Only the first of these earns credit under the evidence requirement. Seeing the request cannot prove the reader used it. The earlier message can still contain cues.

| Reader · question | Full | Latest | Previous | BM25 | BM25 with request | BM25 correct without request |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · direct | 28 | 52 | 39 | 41 | 20 | 21 |
| Phi Mini · direct | 52 | 54 | 28 | 40 | 20 | 20 |
| Qwen 7B · direct | 34 | 54 | 8 | 28 | 20 | 8 |
| Mistral 7B · direct | 41 | 54 | 12 | 31 | 20 | 11 |
| Qwen 1.5B · read first | 0 | 11 | 3 | 4 | 3 | 1 |
| Phi Mini · read first | 11 | 37 | 1 | 16 | 12 | 4 |
| Qwen 7B · read first | 20 | 49 | 1 | 19 | 18 | 1 |
| Mistral 7B · read first | 14 | 31 | 1 | 17 | 15 | 2 |

Every direct reader matched or exceeded the 52 correct constant answers with just the latest request. This choice is easy to specify because the task definition itself locates the new requirement in the final user turn. It need not work when authority can survive across multiple messages.

The extraction procedure was worse than asking directly with either full or latest evidence on all four readers. In full history, Qwen 1.5B gave no correct definite judgments under extraction. Even Qwen 7B’s best latest-only extraction count was 49, below the constant baseline. Exposure to the answer count, a larger response set and incomplete code balance differ across the procedures. We cannot isolate a cost of decomposing the question. [Answers and measurement coverage](results/list_reader_answers.csv)

### Recognizing the missing request

Only nine pairs lacked the prespecified broad earlier cue. We required both a correct answer with the latest turn and an explicit acknowledgment of absence with the previous turn. Of the comparisons that cleared the disclosure check, Phi Mini and Mistral 7B each satisfied this test on four of nine under extraction. Allowing uncertainty in the earlier view gave four and six respectively. The six other reader and method combinations were withheld. No estimate on this selected subset measures what would happen with a genuine change of permission. [Paired visibility diagnostic](results/list_reader_missing.csv)

## What was withheld and why

The unchanged-quantity frame contributed 36 conversations to computation, with just one measured miss. Its reader outcomes are withheld as a block. No stop-using-bullets request qualified. No frame met the minimum for comparing failure detection at a fixed review quota. [Frames](results/list_reader_frames.csv) · [Unscored quota rows](results/list_reader_quota.csv)

All four BF16 readers completed the same requests. Per reader, 2,912 logical calls became 2,116 distinct inputs after exact reuse. The 8,464 scored inputs used 2,162,940 input tokens with no overflow. Tied leading scores occurred on 92, 40, 20 and 36 calls in table order. We averaged remapped probabilities and followed the original tie rules. [Work and score mass](results/list_reader_work.csv)

The release filter removed 111 further fields. Restoring any one of those values failed its checks. Blank supporting fields can reflect withheld breakdowns or quantities that were never defined. The policy can leave a rare aggregate visible while withholding connected conditional counts. No individual verdict or content was released.

We used the same 560 previously opened storage groups from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/tree/f12f35c1a0a6084770f68fa40a6167d36b1984e1). The other 28 groups remain unused. See [Zhao et al.](https://arxiv.org/abs/2405.01470), the [source terms](RELATED.md) and the [sampling and exclusion flow](LIST_CHANGES.md). No new chat was generated. No person has reviewed these answers for the project.
