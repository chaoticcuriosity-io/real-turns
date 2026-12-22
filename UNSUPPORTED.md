# Agreement about an instruction neither reader saw

**Separate chat study · 22 December 2026 UTC.** Neither reader saw the correction. They still gave the **same definite verdict** in 57.13%, 64.99% and 43.20% of the paired readings across three recorded chat samples. Giving them the same answer form instead of pairing the available forms independently changed these rates by **−0.95, −0.31 and +1.54 percentage points**. Our prediction of an increase of at least one point in all three samples **failed**. The high absolute agreement mostly survives independent choice of form.

[Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/agreement.html) · [Analysis plan](https://github.com/chaoticcuriosity-io/real-turns/commit/eecabaf) · [Code before new pairing](https://github.com/chaoticcuriosity-io/real-turns/commit/6f0087f) · [Input study](COUPLING.md) · [Pair counts](results/unsupported_counts.csv) · [Effects](results/unsupported_contrasts.csv) · [Persistence](results/unsupported_persistence.csv)

## What was missing?

An earlier user request and a later correction were real recorded messages in one conversation. Both Qwen2.5 1.5B and Phi Mini saw the earlier request alone together with measurements of the reply. The visible prompt omitted the original correction and the reply prose. For a length correction, for instance, the reader could see two word counts. We excluded earlier requests with the specified task cues. A previous message can still imply an instruction or help a model guess it. A reply measurement can be informative on its own.

**Unsupported agreement** means both said the reply met the requested count property or both said it missed. They can guess right while lacking the message containing that request. A disagreement, a pair of uncertain answers or two answers explicitly recognizing the absent instruction do not count. We can establish the absence of that particular user message. We cannot infer satisfaction, intent, external actions, authorization or correctness in the wider conversation.

This study uses the [Ai2 filtered WildChat-1M release](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/), described by [Zhao and colleagues](https://arxiv.org/abs/2405.01470). The 122 conversations are the three earlier [eligible groups](COUPLING.md#what-a-pass-requires). After the first 74 direction requests, the second set of 22 came from a separate draw. The final 26 concern sentences or paragraphs. No new records or model calls entered this follow-up. The prior single-reader results were known at design time.

## The two comparisons keep each reader’s answers fixed

Each reader already answered on all 24 assignments of letters to verdicts crossed with all 24 orders of the four definitions. A shared form pairs the readers on each of the 576 identical layouts. Independent pairing uses every 576 × 576 combination on that same conversation, including the 576 equal pairs. Both policies use precisely the same distribution of responses for each individual reader on each conversation. Only the pairing differs. The policies never mix conversations.

| Earlier message alone | Shared agreements / readings | Shared | Independent | Change, points | 98⅓% interval |
|---|---:|---:|---:|---:|---:|
| Direction, 74 conversations | 24,352 / 42,624 | 57.13% | 58.08% | −0.95 | −1.67 to −0.21 |
| Other direction sample, 22 | 8,235 / 12,672 | 64.99% | 65.29% | −0.31 | −1.22 to +0.43 |
| Sentence or paragraph, 26 | 6,470 / 14,976 | 43.20% | 41.66% | +1.54 | +0.95 to +2.20 |

We average across displays within each original reply, then across replies. Each interval resamples the original storage groups together 5,000 times, using 69, 20 and 25 groups respectively. Equal-group estimates were −0.86, −0.33 and +1.54 points. Deleting any one group preserved the signs. The intervals reflect variation in the observed groups. A group need not be a person, and the thousands of readings are repeated measurements. There is no inference to other chat services or model families.

On shared single-call forms, Qwen made a definite claim in 88.12%, 90.51% and 67.49% of readings. Phi did so in 98.86%, 98.97% and 98.48%. The readers **both withheld** in only 43, 14 and 61 readings respectively. In zero shared readings in these three samples did both explicitly report the absent request. No conversation had both readers giving a definite verdict under every possible pair of single-call forms. High average agreement can coexist with sensitivity on every single conversation.

## Code assignment and row order can pull in opposite directions

Sharing just the displayed row order, while crossing code assignments, moved agreement down in both direction samples. Sharing just the assignment moved it up. The last column is the additional change after accounting for both. Each value compares with fully crossed pairing, in percentage points. The components sum to the full effect before rounding.

| Sample | Share row order | Share codes | Interaction |
|---|---:|---:|---:|
| Direction | −2.60 | +1.31 | +0.35 |
| Other direction | −1.42 | +0.75 | +0.37 |
| Sentence or paragraph | +0.28 | +0.75 | +0.51 |

Requiring the forms to differ when crossing them gave shared-minus-different effects of −0.95, −0.31 and +1.55 points. But the distribution of allowed forms matters. Restricting the menu to the 24 layouts with letters in alphabetical order moved the first two contrasts from negative to strongly positive. These are prespecified sensitivities.

| Sample | Alphabetical letters, 24 | Cyclic assignments, 96 | Balanced four-call schedules, 576 |
|---|---:|---:|---:|
| Direction | +9.09 | −1.06 | +1.32 |
| Other direction | +7.18 | −0.40 | +0.90 |
| Sentence or paragraph | +0.99 | +2.71 | +0.004 |

Each cell is the change in percentage points within that family of forms. The four-call policy averages each reader’s scores over a balanced set before applying the same verdict rule. Under matched four-call schedules, unsupported agreement reached 73.13%, 86.30% and 41.61%. On eight of 74 and two of 22 direction requests, both readers **always** gave the same definite verdict under every pair of these schedules, even if their schedules differed. That happened on none of the 26 structural requests. The cost and display mix differ across families. We cannot conclude that four calls reliably increase agreement.

## What changes when the correction is visible?

With the correction alone, same-form definite agreement was 69.04%, 74.36% and 62.21%. With both messages it was 61.33%, 66.72% and 53.28%. Here the readers had access to the target instruction. These rates count matching claims irrespective of whether they were true. We withhold separate verdict-specific counts that could expose results on rare mismatches. See [41](COUPLING.md) for performance on a different test requiring a correct visible judgment and recognition of missing evidence on another prompt.

The practical lesson is to check the presence of the controlling instruction before treating matching verdicts as corroboration. A different layout can change responses, and independent choice of layout still leaves substantial agreement without direct support. We cannot infer how much comes from the supplied measurement, the frequency of particular replies, correlated model behavior or guesses based on earlier text.

## Verification

[The analysis](unsupported_agreement.py) rebuilds and compares all six earlier tables first. It counts every pair of verdicts on each reply and checks that result against multiplication of the observed margins. For each item the difference in same-definite rates also equals the sum of the two cross-reader covariances for the two definite categories. This is an identity for the observed display family, without any assumption about independence of model errors. [The public verifier](verify_public.py) checks 99 panels, 36 contrasts and 12 persistence rows, including the subtraction, marginals, logical bounds and decomposition. [Reconstruction commands](REPRODUCE.md#two-readers-without-the-correction).
