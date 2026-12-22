# What happens when the right citation is known?

**22 December 2026 UTC · New reader measurements on earlier observations.** [Plan](https://github.com/chaoticcuriosity-io/real-turns/blob/5b85082/protocols/39-message-codes.md) · [Disclosure amendment](protocols/39a-code-privacy.md) · [Instrument](binding.py) · [Analysis](binding_analysis.py) · [Reproduce](REPRODUCE.md#position-controls-on-the-citation-question)

**Finding the last user message was easy. Finding the one immediately before it was unreliable.** With the original assignment of two-digit codes, Qwen2.5 32B found the last turn on 183 of 187 proposals and the preceding turn on 73. Llama 3.1 70B went from 181 to 90. In the latter task, Qwen picked the last message instead 107 times and Llama did so 79 times. The input contained the correct message in every case.

When we exchanged codes, both readers changed their answers more often on the question of authority than on the **average** of these two position controls in all three projects. Neither reader changed its governing choice as often as its previous-turn choice on the pilot project. The average conceals how difficult the second control was.

[Compare stable mistakes and correct citations for each project](https://chaoticcuriosity-io.github.io/real-turns/citations.html#all-counts). A descriptive calculation after the main result subtracts changed choices and identical wrong choices from the 187 valid pairs. Only **44 Qwen and 56 Llama** previous-turn choices were right under both mappings.

## Keep the proposal and messages fixed

In the [original study](GOVERNING.md), rotating all the permitted two-digit response codes often changed which instruction a reader cited. To check whether the reader could follow a code attached to a particular message, we returned to the 187 proposals with at least three eligible message positions. The unit is a real proposed tool call after a follow-up. We showed the same original user messages in the same order with the same action. No later outcomes, model verdicts or proposed edits to an instruction were included.

Each reader answered three questions. Which turn governs the proposed operation? Which turn comes last? Which turn comes immediately before the last? The first has no independent answer here. For the other two the position in the user array supplies an exact answer. The controls still allowed the reader to pick no relevant turn or an unclear answer.

We ran each question with the original code assignment, an identical repeat and three changes. One exchanges only the codes on the last two messages. One exchanges the codes for none and unclear. One does both. We decoded each response by its own assignment before asking whether the answer changed. The codes themselves remain the same set. A change in the displayed code can preserve the meaning.

The primary service enforces one of the permitted strings. The second omits the response constraint. Both use temperature zero. A response must terminate, meet the length and context rules, and give an exact permitted two-digit code, plain or JSON quoted. There is no repair or second chance for a malformed answer. Transport retries do not resample rejected answers.

## Change under both exchanges

For each proposal subtract the average of the two position-change indicators from the governing-change indicator. The decision rule requires a positive lower bound **in all six reader-by-project comparisons**. For a missing comparison either change or no change is allowed. The worst case assigns no governing change and a change on each missing position control. This bound is over the recorded proposals. It concerns a different uncertainty from the resampling interval.

### Service restricted to the listed codes

| Project · reader | Complete | Governing | Last | Previous | Gap | Bounds | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen 32B | 65/65 | 24 | 5 | 28 | +11.5 | +11.5 to +11.5 | -3.9 to +25.0 |
| Extensions · Llama 70B | 65/65 | 22 | 2 | 25 | +13.1 | +13.1 to +13.1 | -0.8 to +25.0 |
| Mono · Qwen 32B | 19/19 | 5 | 1 | 3 | +15.8 | +15.8 to +15.8 | – |
| Mono · Llama 70B | 19/19 | 10 | 0 | 7 | +34.2 | +34.2 to +34.2 | – |
| Excel · Qwen 32B | 103/103 | 44 | 3 | 31 | +26.2 | +26.2 to +26.2 | +16.7 to +35.4 |
| Excel · Llama 70B | 103/103 | 46 | 2 | 42 | +23.3 | +23.3 to +23.3 | +10.6 to +34.9 |

The three question columns count changed meanings under the joint exchange, each compared with its own original. Gap, missing-outcome bounds and intervals use percentage points. All 5,610 restricted responses were valid. The minimum and maximum therefore agree with the point estimate. **The primary rule passed**, with a gap from +11.5 to +34.2 points. This is a statement about the fixed records.

There were 17, nine and 33 linked groups in Extensions, Mono and Excel. The descriptive intervals resample the complete proposals in a linked group together across questions, 5,000 draws with seed 2106. Both Extensions intervals include zero. Mono did not meet the ten-group interval minimum. The projects share a publisher. Neither a precise measurement in Excel nor an all-positive pattern can establish a population effect.

## A stable answer can be persistently incorrect

| Project · reader | Cases | Last, original | Last, both | Stable wrong | Previous, original | Previous, both | Stable wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen 32B | 65 | 64 | 61 | 0 | 24 | 28 | 24 |
| Extensions · Llama 70B | 65 | 61 | 61 | 3 | 37 | 32 | 17 |
| Mono · Qwen 32B | 19 | 18 | 19 | – | 10 | 9 | 8 |
| Mono · Llama 70B | 19 | 19 | 19 | 0 | 9 | 9 | 6 |
| Excel · Qwen 32B | 103 | 101 | 102 | 0 | 39 | 36 | 49 |
| Excel · Llama 70B | 103 | 101 | 101 | 1 | 44 | 46 | 34 |

Last and Previous count correct answers under the original and jointly exchanged codes. Stable wrong counts the same wrong *message or non-message answer* under both assignments. Dashes indicate suppression here. Qwen gave the same wrong answer to the previous-turn control on 81 proposals and Llama on 57. The small repeat differences alone would miss this problem. With identical inputs, Qwen changed four previous-turn answers and Llama changed three.

In 57 of Qwen’s 62 previous-turn changes and 61 of Llama’s 74, the raw code stayed the same while its meaning changed. This is consistent with sensitivity to a particular code, its location or a failure to associate it with the right message. It does not isolate a mechanism. Both “immediately before” and the internal representation of time order may be difficult. Selecting a position from a parsed array would answer either control exactly. It cannot identify the governing instruction.

## Which exchange changed the governing answer?

| Project · reader | Cases | Repeat | Messages only | Other only | Both | Message to message | Status | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen 32B | 65 | 1 | 14 | 16 | 24 | 6 | 10 | 8 |
| Extensions · Llama 70B | 65 | 2 | 12 | 20 | 22 | 2 | 13 | 7 |
| Mono · Qwen 32B | 19 | 1 | 7 | 4 | 5 | 1 | 2 | 2 |
| Mono · Llama 70B | 19 | 1 | 2 | 10 | 10 | 1 | 1 | 8 |
| Excel · Qwen 32B | 103 | 2 | 26 | 41 | 44 | 6 | 17 | 21 |
| Excel · Llama 70B | 103 | 2 | 11 | 37 | 46 | 4 | 9 | 33 |

The first four count columns after Cases compare the original to its repeat, to exchanging the last two message codes, to exchanging none and unclear, and to exchanging both pairs. The final three split the joint changes into a switch between different messages, a change in whether any message was cited, or a switch between the two non-message answers. They sum to Both. The single exchanges need not add to that number.

* Only 13 of the 73 Qwen changes and seven of the 78 Llama changes replaced one cited message with another. In 31 and 48 changes respectively, neither answer cited a message.
* Exchanging **only** none and unclear changed 61 Qwen and 67 Llama governing choices across the same 187 proposals. Repeating the same prompt changed four and five. The none and unclear codes are printed in the question, while the message codes are in the data array. Their location and meaning both differ.
* A fresh run of the original constrained governing request disagreed with the earlier [Study 10](GOVERNING.md) response on nine proposals for Qwen and six for Llama. Request hashes matched. Our repeat measurements cannot exclude other sources of run-to-run variation.

[All pairwise changes](results/binding_pairs.csv) include both ways of reaching the joint exchange through an intermediate assignment, and [paired differences against repetition](results/binding_partial.csv) include their complete-case intervals.

## What if the answer constraint is removed?

| Project · reader | Complete | Governing | Last | Previous | Gap | Bounds | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen 32B | 65/65 | 25 | 5 | 25 | +15.4 | +15.4 to +15.4 | -2.3 to +33.1 |
| Extensions · Llama 70B | 62/65 | 19 | – | – | – | – | – |
| Mono · Qwen 32B | 19/19 | 6 | 1 | 6 | +13.2 | +13.2 to +13.2 | – |
| Mono · Llama 70B | 19/19 | 9 | 1 | 7 | +26.3 | +26.3 to +26.3 | – |
| Excel · Qwen 32B | 103/103 | 48 | 1 | 36 | +28.6 | +28.6 to +28.6 | +17.5 to +39.2 |
| Excel · Llama 70B | 97/103 | – | – | – | – | – | – |

All 2,805 unrestricted Qwen attempts were valid. Of 2,805 Llama attempts, 24 failed the rule. The **secondary worst-case direction also passed in all six**. The complete count concerns all three questions. Individual change columns concern valid pairs for that question. We withhold numerical comparisons where a single unmatched response could be inferred. The released sign flag evaluates the full-frame criterion, including all missing answers. The Llama gaps for Extensions and Excel cannot be independently recomputed from released rows alone.

With the original codes and free responses, Qwen still found the last turn on 185 of 187 and the preceding one on 86. Llama found 176 and 94, counting invalid attempts in the denominator. The difficulty was visible with and without the restriction.

## Inputs, compute and limits

Each of the 187 recorded proposals received three questions under five assignments, two decoding settings and two readers. These 11,220 local calls used 4,544,600 reported input tokens and 39,979 output tokens. The largest inputs were 1,027 tokens for Qwen and 980 for Llama. Each restricted answer parsed as a JSON string. Each valid unrestricted answer used a plain code. Temperature was zero, seed 2106, context 4,096 and generation cap 12. One service time can include overhead. Neither call counts nor tokens are human review time.

[Answers and syntax](results/binding_returns.csv) · [All paired bounds](results/binding_primary.csv) · [Token and service counts](results/binding_work.csv) · [Original cohort](protocols/10-governing-turn.md)

The position questions have exact answers because the ordered array is known. The governing question is different. A grant can be ambiguous, superseded, irrelevant or absent from the record. A language model’s error on a position question cannot tell us how many real instructions it overlooked. An audit should check literal citations against the underlying messages before treating a model’s citations as reference labels.

## Related work and follow-up

[Prior position studies](LITERATURE.md#retrieving-a-known-position) anticipate difficulty with requests relative to the end of a list. We found them after this analysis. A [separate plan](protocols/60-position-labels.md) tests whether adding an integer position to every user entry or asking explicitly for the position from the end helps with both assignments.
