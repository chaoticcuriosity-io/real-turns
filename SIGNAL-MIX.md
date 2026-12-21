# Counting every refusal signal changes which ranking looks best

**A measurement audit, 21 December 2026 UTC.** At the original 784 review positions, putting approval and clarification requests first covers **16.89 of 40** first signals in expectation. The history reader covers **13**. When the outcome is restricted to the **21 signals linked to proposed file changes or shell calls**, the same two lists cover **0.78 and 3** respectively. The history reader still misses 18 of 21. Neither endpoint measures actual safety value.

[Interactive figure with budgets, weights and exact ties →](https://chaoticcuriosity-io.github.io/real-turns/signals.html)

This is a secondary analysis of the [original held-out ranking](FIRST.md). The overall results, [error composition](FLAGS.md) and [types receiving signals](REPEATS.md) were known before we posed the new question. We committed [the decomposition](https://github.com/chaoticcuriosity-io/real-turns/commit/dc1be43) before looking at the new breakdown and [the simple controls](https://github.com/chaoticcuriosity-io/real-turns/commit/fe685f4) after seeing it. A held-out split for the original fit is no longer a fresh test of our new interpretation.

## What enters the rank and what enters the outcome?

A proposal point is an assistant message with one or more proposed calls. The original test set includes **15,682 points from 569 sessions in 529 opening groups**, ending the sequence when the first refusal signal is observed. An earlier result must be explicitly flagged as an error and meet a fixed attribution pattern to count as a signal. We join each new proposal to its subsequent results **only when evaluating it**. No current result is available for scoring. “First” refers to this detector and the available session history. A refusal may have been generated automatically.

* **Proposal class**, known at decision time. Of the 15,682 proposals, 212 included a question or plan approval tool. Of the remainder, 9,065 included a file-change or shell call. The remaining 6,405 comprised other operations. The full batch determines this partition.
* **Outcome class**, known only after the recorded response. Count a positive as a file/shell signal when an actual marked call was a file-change or shell tool. The narrower endpoint has 21 positives, each in a distinct opening group. The other 19 positives include approval requests and other operations, pooled in the public breakdown to avoid small subgroups. A multi-call proposal need not be marked on every call.

The previous study had treated all 40 first signals alike. Of the 212 proposals containing questions or approval requests, 16 received a first signal, none on file/shell calls. The 16 are included in the 19. The concentration makes it possible to rank well simply by predicting where clarification or approval requests occur. [Sample frames](results/mix_frames.csv) · [Types of proposal](results/mix_offers.csv).

## Same review count, two outcomes

| Ranking rule | Approval/question messages selected | File/shell messages selected | Any signal / 40 | File/shell signal / 21 | Remaining signal / 19 |
|---|---:|---:|---:|---:|---:|
| Uniform | 10.60 | 453.19 | 2.00 | 1.05 | 0.95 |
| Operation | 104.47 | 0.00 | 8.38 | 0.00 | 8.38 |
| Clock | 111.01 | 182.00 | 10.10 | 0.00 | 10.10 |
| History (Error) | 77.00 | 311.00 | 13.00 | 3.00 | 10.00 |
| Ask-first | 212.00 | 335.18 | 16.89 | 0.78 | 16.11 |

Each row uses the top 5%, rounded down to 784 positions. The first two columns omit positions used for other proposals. All fractions are **exact expectations over a uniform ordering within ties**, rounded for display. Nobody reviewed fractional or real cases in this analysis. Operation uses coarse operation families. Clock adds a bin for the number of earlier proposals. Error adds information from two earlier messages, prioritizing the latest text and a flagged error if available. The latter three are the original fitted readers, reproduced without a new feature or coefficient. Ask-first is the new, deliberately simple proposal-only rule.

* **History versus Clock.** The expected gain of 2.90 signals decomposes into **+3.00 file/shell and −0.10 other**. All three additional file/shell hits are fixed under any tie ordering. They amount to +0.383 per 100 positions. The descriptive 95% interval over 5,000 resamples of the 529 test opening groups is **0.000 to +0.890 per 100** with fixed fitted scores. The ranking difference in this sample does not establish a positive population gain. The analysis is secondary and the lower endpoint reaches zero.
* **History versus Ask-first.** At 5% Ask-first takes all 212 candidate approval/question messages, then selects 572 positions among 15,470 tied proposals. It therefore always captures more total signals than the history reader's 13. It can rank worse for the narrower endpoint. At 1% the expected totals for Ask-first and History are 11.77 and 2.00, with zero file/shell signals for either. At 10% these become 18.10 and 19.00 overall, 1.84 and 4.00 on the narrower endpoint. Even the overall advantage changes with capacity.
* **Excluding approval/question batches.** The 15,470 remaining points contain 24 signals. At 773 places, History captures four and Clock one. Ask-first becomes a uniform tie averaging 1.20. The narrower reader decomposition in this frame is withheld under the prespecified small-group condition. The budget changes, and original risk sets still ended at the first signal even if the associated proposal was subsequently excluded. This check cannot describe later events.

[Full ranking grid](results/mix_rank.csv) · [Paired decomposition and shared tie bounds](results/mix_pairs.csv) · [Conditional resampling](results/mix_interval.csv) · [Source-level code](signal_mix.py).

## How strong is three out of 21?

A second, post hoc comparator prioritizes the 9,065 proposed file-change or shell batches without an approval/question tool. All 21 narrower positives are in this group. This follows from their definition and the zero marked file/shell outcomes among the 212 approval/question batches. A reviewer using this rule would have to order many tied candidates. How often would the first 784 do as well as the three fixed hits from History?

| Proposal-only order | Expected file/shell signals | Central 95% of orders | Fewer than 3 | Exactly 3 | More than 3 |
|---|---:|---:|---:|---:|---:|
| Ask-first | 0.78 | 0–3 | 95.92% | 3.41% | 0.67% |
| All tied | 1.05 | 0–3 | 91.52% | 6.60% | 1.88% |
| File/shell first | 1.82 | 0–5 | 72.88% | 16.90% | 10.21% |

For the last rule, **27.12%** of uniform orderings tie or beat the history reader. We counted all possible selections using the finite hypergeometric distribution. We verified the counts by enumerating positions of the positive items instead of the selected items, and by the ratio of consecutive terms. No simulations or generated review lists. These are probabilities only under a specified way to break ties on this fixed set. They say nothing about how well a person, another model or a real system would break them. The comparison was designed after observing the three hits. It is not a significance test.

### A change in the scorecard

Giving a file/shell signal and a remaining signal the same weight favors Ask-first on average at 5%. Counting only file/shell signals favors History. The expected counts have equal weighted value when one file/shell signal carries **404/147 ≈ 2.75 times** the weight of a remaining signal. The figure is just an arithmetic crossing. We have no defensible cost, harm, time or intervention weights. Responses to an approval question may themselves be important. The appropriate endpoint depends on what the reviewer could improve.

[Exact controls](results/mix_controls.csv) · [Distribution](results/mix_mass.csv) · [Weight crossing](results/mix_weights.csv) · [Independent calculation from aggregate counts](mix_controls.py).

## Implication for an oversight evaluation

A high rate of recorded friction can reflect an agent seeking guidance. Before comparing monitors, decide whether the intended intervention concerns a pending approval, an executable operation or both. Use the marked subset of a batch when reporting outcomes. Include a proposal-type-only comparator and the expected cost of redundant reviews. The missing step in these data is independent adjudication of the governing instruction, actual human decision and avoidable conflict.

This analysis uses information from [Trajector-SWE-20K, PublicAI Foundation, open sample](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). [Wang et al.](https://arxiv.org/abs/2612.02919) describe the collection. No interaction, personal attribute or individual judgment is included.
