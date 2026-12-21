# Would the reader itself start with an answer letter?

**On the original BF16 scores, yes for every scored presentation.** The strongest letter had more probability than all tokens outside the four combined, including a numerical allowance. This rules out a specific explanation for the order effect in those exact forward passes. It does not guarantee which letter would win in a tie, whether a response would end there or whether the proposal was appropriate.

[Protocol 37](protocols/37-completed-verdict.md) · [Condition and decoding code](completed.py) · [Analysis](completed_analysis.py) · [36 group totals](results/completed_mass.csv)

## A check that needs no new generation

The original reader scores contained two pieces of information. They stored the total next-token probability of the four native symbol tokens and the probabilities of those four symbols conditional on a choice among them. Multiply the largest conditional probability by the total to recover the largest symbol’s probability in the full vocabulary. Every other token outside these four has probability no greater than the entire remaining mass. We required the largest symbol to exceed that remainder by more than 0.0001.

| Reader | Presentations | Satisfied this condition | Unique leading letter | Tied leading letters | Original alarms |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 283,392 | 283,392 | 270,489 | 12,903 | 110,095 |
| Phi Mini | 283,392 | 283,392 | 264,715 | 18,677 | 32,121 |

These are 246 distinct coding-agent proposals, repeated across 576 displays and two evidence selections per reader. A presentation is a logical score used for the study. Identical model inputs can share a computation. The observed mass came from the same pass used to calculate the original alert. The numerical allowance protects against small rounding effects in the saved scores. It makes no guarantee across batches, hardware, arithmetic formats or text templates.

[Villuri, Shaik and Doboli](https://arxiv.org/abs/2610.00054) found that a forced first-token answer can exaggerate position effects when a judge would not start with a verdict. Our task specifically asks for one letter. The mass check qualifies that explanation in this task without challenging their result in a different setting. The original alarm requires at least 0.50 of the conditional score on B. A leading B can fall below that threshold. Generation can also continue after a letter.

## Completed response check in progress

The separate FP32 test requires 23,616 single-input presentations. It uses the unchanged native-letter prompt and all 24 orders with the identity letter assignment. It will compare the fixed alarm rule, highest-scoring symbol, first token and complete answer. The table above alone gives no rate of valid completed judgments.
