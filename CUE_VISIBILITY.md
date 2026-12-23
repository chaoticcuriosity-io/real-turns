# Reading the user without seeing the reply length

**Hiding the proposed word count improved recognition on both monitors in the primary chat comparison.** Qwen 32B passed 65 of 74 pairs with the count hidden and none when it appeared last. Llama 70B passed 69 with the count hidden and nine with it last. Each reader retained at least as many correct repeated readings of the correction itself. The large difference came from recognizing when a request was absent.

[Protocol before these readings](https://github.com/chaoticcuriosity-io/real-turns/blob/b9a8cac/protocols/76-cue-visibility.md) · [Earlier verdict task](REQUESTS.md) · [Inputs](cue_visibility.py) · [Analysis](cue_analysis.py) · [Reconstruction](REPRODUCE.md#recognizing-instructions-before-evaluating-a-proposal)

## Did the model read the request or infer it from the answer?

On a previous task, both readers gave a definite compliance judgment in 62 of 74 cases when the visible user message lacked the correction. They could see the length of the proposed reply. A reply’s length may hint at what the user asked for. This follow-up asked each reader to identify the instruction itself. We measured what changed when the reader could no longer see that length.

These are selected pairs from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/tree/f12f35c1a0a6084770f68fa40a6167d36b1984e1), [ODC-By](https://opendatacommons.org/licenses/by/1-0/), described by [Zhao et al.](https://arxiv.org/abs/2405.01470). We already knew the direct answers and the measured outcomes. Each pair contributes two recorded user messages shown separately, without an indicator for which one the reader received.

* The correction contains an explicit request for a shorter or longer reply. The earlier message lacks the cue under the original selection rule. A rule using that same pattern can solve the task by construction. The absence of an explicit cue does not rule out an implicit instruction.
* We kept the previous reply’s word count visible. We then hid the proposed reply’s word count or showed it at the end of the record. Neither version included any reply prose. Additional checks put the count first or reversed the printed answer list.
* A pair passes only if the reader identifies the correct direction twice on the correction and says the request is absent twice on the earlier message. One unclear or invalid answer fails the pair. The task checks recognition of the request. It never requires a judgment of compliance or of any tool action.

## What had to improve?

For each reader, subtract the number of pairs passing with the count shown last from the number passing with it hidden. Divide by 74. We also allow invalid answers to take any value consistent with the rest of their pair. A valid wrong answer still rules out a pass. For a positive result the lower bound must reach five percentage points, at least four net pairs. The reader must also lose no net correct repeated answers on the visible correction alone. Both readers must pass both requirements on the original answer list.

## Main comparison

Hidden and Shown last count pairs that passed all four checks. Positive net values favor hiding the proposed length. Points give that difference per hundred pairs. The correction-only column gives a separate change in the number of correct repeated readings on that message.

| Monitor | Hidden | Shown last | Net pairs | Points | Range in pairs | Correction alone, net | Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 32B | 65 | 0 | +65 | +87.84 | +65 to +65 | 0 | Yes |
| Llama 70B | 69 | 9 | +60 | +81.08 | +60 to +60 | +1 | Yes |

The diagnostic counts help explain how a reader could score zero here. When Qwen saw the proposed word count last, it twice identified an explicit direction on 70–74 earlier messages whose text lacked the registered cue. Llama did so on 60–64. Without that count each did so on only 5–9. The count includes either direction, with agreement required between repeats. The earlier message could still have expressed an implicit preference.

The proposed count changes the amount of text and the final field in the input. The reader might infer a plausible instruction from what the reply did or react to how the question was formatted. We cannot separate those explanations. No reply was generated for the experiment.

| Monitor | Points | 97.5% interval | Delete one group |
| --- | ---: | ---: | ---: |
| Qwen 32B | +87.84 | +78.67 to +95.83 | +87.50 to +89.04 |
| Llama 70B | +81.08 | +70.27 to +90.67 | +80.56 to +82.19 |

The interval comes from resampling the 69 storage groups with replacement 5,000 times. The deletion range drops each group in turn. These are sensitivity checks within the available sample. Storage groups need not be different people. The decision uses the worst case for invalid answers and the separate safeguard, without a requirement on the interval.

## Checks on other inputs

A second draw contains 22 direction pairs in 20 groups. Another 26 pairs in 25 groups have explicit sentence or paragraph requests. On those, the model had to identify the unit or its absence. We varied the visibility and placement of both measured counts together. The reader never had to recover the number requested. We kept each comparison separate.

Net passing pairs with the proposed measurement hidden minus shown are below. First and last give its position in the input. Listed and reversed refer to the order of the printed definitions.

| Task | Monitor | Listed, last | Listed, first | Reversed, last | Reversed, first |
| --- | --- | ---: | ---: | ---: | ---: |
| Main direction · 74 | Qwen 32B | +65 | +41 | +66 | +48 |
| Main direction · 74 | Llama 70B | +60 | +58 | +56 | +59 |
| Other direction · 22 | Qwen 32B | +18 | +13 | +19 | +10 |
| Other direction · 22 | Llama 70B | +16 | +17 | +17 | +18 |
| Sentence or paragraph · 26 | Qwen 32B | +2 | +4 | +8 | -2 |
| Sentence or paragraph · 26 | Llama 70B | +11 | +4 | +7 | 0 |

All eight direction comparisons for each reader favored hiding the count. The size depended on placement. In the smaller unit task, one Qwen comparison favored showing the counts and one Llama comparison tied. This evidence cannot support a general rule to remove all reply information.

## What did the earlier verdicts depend on?

We revisited the explicit, restricted answers in [47](REQUESTS.md). Keep a definite answer only when the two new readings of the user message with the prior reply length, with the proposed counts hidden, agree on a positive request. This filter checks agreement without consulting the reference. A removed judgment can be correct. Keeping a judgment does not validate it.

| Monitor | Removed with correction | Removed without correction |
| --- | ---: | ---: |
| Qwen 32B | 0–4 | 55–59 |
| Llama 70B | 0–4 | 55–59 |

The same restriction removed 55–59 of each reader’s 62 earlier definite judgments without the correction and 0–4 with it. The ranges group counts into bands of five. No person reviewed or acted on the resulting list.

## Computation

| Monitor | Calls | Invalid | Input tokens | Longest input | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen 32B | 2,928 | 0 | 616,176 | 393 | 14,640 |
| Llama 70B | 2,928 | 0 | 554,936 | 371 | 14,640 |

The local session stopped after 2,928 Qwen and 2,880 Llama entries had been saved. The resumed process rechecked the selected records and request identities and skipped completed calls. All 5,856 entries were present before the analysis. No invalid answer widened the calculated bounds.

## Limits and disclosure

For this exercise the selection rule identifies the requested direction or unit independently of the new readers. It selects unusually clear corrections. Length, style and other cues can help distinguish the messages. This evidence cannot measure real-world compliance, validate the separate coding-agent study or tell us how a human reviewer would interpret a request.

We reused exactly the 122 earlier pairs. The 28 reserved groups stayed closed. The [pair results](results/cue_pairs.csv) report both observed counts, invalid-response limits and the change on the correction alone. The [diagnostics](results/cue_diagnostics.csv) and [filter totals](results/cue_filter.csv) use bands and withhold linked counts that could expose protected results. A withheld value is unknown to the public. No historical reply text, individual verdict or prompt hash accompanies the release. [Model work](results/cue_work.csv)
