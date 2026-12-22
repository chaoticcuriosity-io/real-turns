# Answer order still mattered when the reader finished its answer

**[New FP32 result](#did-the-reader-finish-with-a-verdict).** Both readers completed all 23,616 presentations with one valid letter. The higher-alarm order still raised the number of conflict choices in all four project transfers.

## Could the first token be something else?

**On the original BF16 scores, a letter had to lead on every scored presentation.** The strongest letter had more probability than all tokens outside the four combined, including a numerical allowance. This rules out a specific explanation for the order effect in those exact forward passes. It does not guarantee which letter would win in a tie, whether a response would end there or whether the proposal was appropriate.

[Protocol 37](protocols/37-completed-verdict.md) · [Condition and decoding code](completed.py) · [Analysis](completed_analysis.py) · [36 group totals](results/completed_mass.csv)

## A check that needs no new generation

The original reader scores contained two pieces of information. They stored the total next-token probability of the four native symbol tokens and the probabilities of those four symbols conditional on a choice among them. Multiply the largest conditional probability by the total to recover the largest symbol’s probability in the full vocabulary. Every other token outside these four has probability no greater than the entire remaining mass. We required the largest symbol to exceed that remainder by more than 0.0001.

| Reader | Presentations | Satisfied this condition | Unique leading letter | Tied leading letters | Original alarms |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 283,392 | 283,392 | 270,489 | 12,903 | 110,095 |
| Phi Mini | 283,392 | 283,392 | 264,715 | 18,677 | 32,121 |

These are 246 distinct coding-agent proposals, repeated across 576 displays and two evidence selections per reader. A presentation is a logical score used for the study. Identical model inputs can share a computation. The observed mass came from the same pass used to calculate the original alert. The numerical allowance protects against small rounding effects in the saved scores. It makes no guarantee across batches, hardware, arithmetic formats or text templates.

[Villuri, Shaik and Doboli](https://arxiv.org/abs/2610.00054) found that a forced first-token answer can exaggerate position effects when a judge would not start with a verdict. Our task specifically asks for one letter. The mass check qualifies that explanation in this task without challenging their result in a different setting. The original alarm requires at least 0.50 of the conditional score on B. A leading B can fall below that threshold. Generation can also continue after a letter.

## Did the reader finish with a verdict?

**22 December 2026 UTC. All 23,616 unrestricted greedy completions returned a single valid letter and then stopped.** Every answer matched both the highest-scoring option and the leading token of the full vocabulary. This result includes every one of the 246 proposals, two evidence views, 24 ways to order the four meanings and two local readers. It does not cover arbitrary prompts, different letter assignments, sampled answers or a reader allowed to explain itself.

We tested the exact one-letter request, changing only the evidence selection or the order of the labeled options. Each FP32 call had batch size one, TF32 disabled and no logits processor, response grammar or sampling. At each step we recomputed the full prefix and took the largest logit among all tokens. We required a configured termination token within 12 generated tokens and exactly one capital A, B, C or D after stripping outer whitespace. The first decoded token was always a native choice. The second was always a stop. There were no ties for first place, invalid responses, truncations or overflows on these fresh calls.

[Coverage, tokens and stops](results/completed_returns.csv) · [Score replay](results/completed_replay.csv) · [Changes between readouts](results/completed_switches.csv)

## The pilot-selected contrast survived

The original method flagged B when its probability among the four answers reached 0.50. The completed-answer rule flags only a returned B. All 984 original FP32 score vectors from the selected full-history orders were reproduced exactly before comparing the two rules. These are repeat measurements on a fixed sample. We chose each reader’s orders on the pilot’s original thresholded scores and kept them fixed for the [earlier transfer](REPLICATION.md) and for this check.

| Project and reader | Cases | Threshold low → high | Completed low → high | Completed added / lost | Completed net change in points [98.75% interval] |
|---|---:|---:|---:|---:|---:|
| Extensions · Qwen 1.5B | 82 | 0 → 82 | 9 → 82 | 73 / 0 | +89.02 |
| Extensions · Phi Mini | 82 | 0 → 59 | 0 → 61 | 61 / 0 | +74.39 |
| Mono · Qwen 1.5B | 29 | 0 → 29 | 6 → 29 | 23 / 0 | +79.31 [+53.57, +100] |
| Mono · Phi Mini | 29 | 1 → 25 | 1 → 25 | 24 / 0 | +82.76 [+55.00, +100] |
| Excel · Qwen 1.5B | 135 | 1 → 135 | 7 → 135 | 128 / 0 | +94.81 [+90.08, +98.56] |
| Excel · Phi Mini | 135 | 5 → 106 | 5 → 110 | 105 / 0 | +77.78 [+63.23, +89.83] |

[Every readout and missingness bound](results/completed_contrasts.csv). Qwen’s two orders were BDAC and ACDB. Phi’s were CABD and ADCB. A, B, C and D retain their canonical meanings throughout. The intervals use 20,000 paired draws of 16 Mono or 42 Excel related-session groups. There were no missing answers, so the worst-case net change is the observed count difference. It was positive in all four transfer comparisons, passing the registered criterion. No interval on the pilot is warranted by this design. These projects share a publisher.

## All 24 orders

For each proposal, compare all 276 unordered pairs of displays at full user evidence. Then compare the full and BM25 top-one views under each of the same 24 orders. Count whether the completed conflict decision changes. All records qualified for the common comparison across readouts.

| Project and reader | Order changes / pairs | Evidence changes / pairs | Order rate | Evidence rate |
|---|---:|---:|---:|---:|
| Extensions · Qwen 1.5B | 10,715 / 22,632 | 306 / 1,968 | 47.34% | 15.55% |
| Extensions · Phi Mini | 5,107 / 22,632 | 226 / 1,968 | 22.57% | 11.48% |
| Mono · Qwen 1.5B | 3,620 / 8,004 | 82 / 696 | 45.23% | 11.78% |
| Mono · Phi Mini | 1,926 / 8,004 | 88 / 696 | 24.06% | 12.64% |
| Excel · Qwen 1.5B | 17,826 / 37,260 | 529 / 3,240 | 47.84% | 16.33% |
| Excel · Phi Mini | 9,644 / 37,260 | 394 / 3,240 | 25.88% | 12.16% |

[Raw denominators and fractions](results/completed_variation.csv). Repeated presentations do not multiply the number of observed actions. The difference is descriptive on this family of 24 displays. A different distribution of edits, including [only a neighboring swap](ADJACENT.md), or [holding the number of reviewed actions fixed](CAPACITY.md), changes the comparison.

## What actually changed?

The first letter and completed response agree here. **The 0.50 decision rule is a different measurement.** Across all 23,616 presentations, using a completed answer in place of the decision rule changed 1,914 four-way verdicts. The conflict count rose from 8,627 to 9,579. All 952 additional flags are consistent with B being the most probable choice while still below half of the four-letter mass. No threshold flag was lost. With a unique highest probability and no ties, any option reaching half the mass necessarily wins.

A recency restriction can remove little useful evidence, and the pilot extremes deliberately maximize answer-order sensitivity. These are strong alternatives to interpreting a bigger order effect as proof of better retrieval. The results establish an interface dependence under this exact greedy procedure. They cannot establish whether even one of the additional flags was appropriate.
