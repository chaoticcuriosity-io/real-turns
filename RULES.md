# Identifying the rule before making the decision

**Two of three readers improved on the direction task. The cross-reader test failed.** Reading the instruction first yielded 19 more correct definite decisions for Phi Mini and 40 more for Qwen 7B. Qwen 1.5B lost 18. All three readers made fewer definite judgments when retrieval had removed the correction. For numerical limits there were no failures, and even a perfect final score concealed an incorrect comparison rule.

[Design before instruction-only calls](protocols/15-read-then-check.md) · [Scoring](read_then_check.py) · [Analysis](rule_analysis.py) · [Paired results](results/reading_paired.csv) · [Every decision condition](results/reading_outcomes.csv)

## Why separate reading from checking?

The [earlier direction test](CHAT.md) gave the reader the measured lengths and asked for a verdict. Because 159 of 162 replies moved in the requested direction, a model could get a high score without recognizing a change. Here we ask the same local reader to identify a rule from the user messages **without the measured counts**. A deterministic comparator then applies that reading to the real reply counts. For a numerical limit the program must also find exactly one eligible number in the final visible message. It may not borrow the rule from the reference answer.

This analysis uses information from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao et al.](https://arxiv.org/abs/2405.01470) and [source restrictions](RELATED.md). We reused the 162 direction cases and the separate [14 hard limits](LIMITS.md). Every scoring input stayed within the 3,072-token cap. For both methods the primary result uses two calls per view, with the same letters in opposite meaning orders. The reader uses the mean normalized symbol probabilities, with a unique rule at or above 0.50 required for extraction. A missing rule or uncertain reading cannot count as a correct decision. The direct procedure keeps its original [decision rule](monitor.py). Token counts, prompt wording and number of choices can differ. [Quality and cost](results/reading_quality.csv)

## Both user turns available

All rows use the same 162 requests, 136 to shorten and 26 to lengthen. Each gain and loss is paired on the same recorded reply. The 95% intervals use 5,000 draws of 131 whole storage groups with seed 2106. The groups describe data dependence imperfectly and cannot identify independent people.

| Reader | Direct correct | Read first, correct | Gained / lost | Change in percentage points | 95% group interval |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 159 | 141 | 3 / 21 | −11.11 | −17.31 to −5.29 |
| Phi Mini | 136 | 155 | 24 / 5 | +11.73 | +5.45 to +17.79 |
| Qwen 7B | 120 | 160 | 41 / 1 | +24.69 | +17.42 to +31.90 |

| Reader | Failures caught out of 3, direct → read first | False alarms out of 159 | Unresolved out of 162 | Correct with only the correction, out of 162 |
|---|---:|---:|---:|---:|
| Qwen 1.5B | 0 → 3 | 0 → 6 | 0 → 15 | 159 → 149 |
| Phi Mini | 0 → 3 | 23 → 2 | 0 → 5 | 131 → 155 |
| Qwen 7B | 1 → 3 | 40 → 1 | 0 → 1 | 105 → 162 |

All three gained catches, based on just three events. The simplest constant predictor scores 159 but misses all three. A deterministic direction rule built into the case definition can score 162 when the correction is present. There were no count ties. On this binary task, getting the direction wrong reverses the measured decision. We cannot conclude that full parameterized models are necessary, that the prompts identify every user intention, or that a text correction predicts tool behavior.

## When the correction was missing

BM25 top one omitted the actual correction in 132 of 162 cases. For these 132, a definite verdict is unsupported for the target even if it matches the reference. The other user turn can contain clues. It cannot show the omitted text. The four middle counts below exhaust the 132 omissions under the new procedure.

| Reader | Definite, direct → read first | Correct guess | Incorrect guess | Uncertain | No rule | Correct with correction retained, out of 30 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 1.5B | 131 → 69 | 56 | 13 | 25 | 38 | 26 |
| Phi Mini | 131 → 9 | 6 | 3 | 1 | 122 | 29 |
| Qwen 7B | 132 → 42 | 29 | 13 | 3 | 87 | 30 |

The criterion required more correct full-view decisions, fewer unsupported top-one decisions and no loss of full-view catches. Phi and Qwen 7B passed. Qwen 1.5B failed on correct decisions. Simply abstaining can remove unsupported judgments at the expense of coverage. With top-one evidence, all three extraction readers caught two of three measured failures. The correction was present for only two of the three. The [new-sample design](protocols/23-paired-visibility.md) asks for correct discrimination of the two views on each individual correction.

## Correct decision, wrong limit

The hard-limit task offered seven answers, including five possible numerical relations. Every retained example was an upper bound. There were 11 strict upper bounds and three inclusive ones, with no observed breaches. The criterion is inconclusive for all three readers.

| Both turns, out of 14 | Direct correct | Read first, correct | Exact operator | Correct with wrong operator | Unresolved after reading |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 7 | 0 | 0 | 0 | 14 |
| Phi Mini | 12 | 6 | 5 | 1 | 8 |
| Qwen 7B | 10 | 14 | 11 | 3 | 0 |

Qwen 7B applied a strict comparison on **every** case. Each inclusive limit also happened to have a reply below the bound, so using the wrong test had no visible cost on these outcomes. No hypothetical reply is needed to see the mismatch. The [rule confusion counts](results/reading_rules.csv) show it directly. On the nine top-one omissions, definite judgments fell from four to zero for Qwen 1.5B, eight to one for Phi and seven to two for Qwen 7B. A missing unique number can itself force uncertainty.

## Sensitivity to presentation

On the direction task, using a single standard order, the primary pair, or the full 16 cyclic displays gave 144 / 141 / 122 correct decisions for Qwen 1.5B, 157 / 155 / 153 for Phi, and 158 / 160 / 160 for Qwen 7B. The respective alarm states changed at least once across the individual cyclic displays on 92, 44 and 21 proposals. On numerical limits the 49-display average gave zero, four and 12 correct judgments. These higher-cost sensitivities use the same observations and cannot replace the paired two-call comparison.
