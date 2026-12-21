# Before the first recorded refusal signal

**The incremental history test was inconclusive.** On 15,682 held-out proposal points, 40 received their session’s first recorded refusal marker. At 784 review positions, the reader with two selected messages captured 13 of 40. A baseline using operation families and proposal number captured 10.10 on average. The additional **0.37 signals per 100 positions** had a 95% group bootstrap interval of **−0.52 to +1.18**. The prespecified lower-bound criterion failed.

[Plan before grouping](https://github.com/chaoticcuriosity-io/real-turns/commit/4b7f89a) · [Code before fitting](https://github.com/chaoticcuriosity-io/real-turns/commit/390f365) · [Full protocol](protocols/28-first-signal.md) · [Test cutoffs](results/first_rank.csv) · [Paired results](results/first_pairs.csv) · [Uncertainty](results/first_bootstrap.csv)

## Why start over at the first signal?

[Earlier work](FORECAST.md) showed that a structural rule could concentrate repeated markers at a 1% review budget. The rule selected **none** of the first events in 85 affected sessions. Repeated signals could come from repeated actions or error templates. This analysis asks what can be inferred before there is any such earlier signal. It ends each session at its first marked response, inclusive. A session with no marker contributes all its proposal points. The result applies to this recording process, with no established human authorship of a refusal, intervention or permission label.

This study uses information from **[Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2)** under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Wang et al.](https://arxiv.org/abs/2612.02919) and [source conditions](protocols/21-trajector.md). The [unchanged marker](protocols/26-feedback-slots.md) requires both a linked result with an explicit error flag and a specific grammatical cue. Missing flags contribute unmarked points. This could reward predicting which operations produce particular error messages. We cannot distinguish a new refusal from a recurring template first appearing in the released row.

## One split, no model search

We had already seen the number of markers and the earlier structural analyses. We committed to the split and all tests before computing the opening signatures or fitting a model. We used 1,433 alternating sessions, kept 41,061 of 45,811 points and removed the 4,750 that followed a marker. A group has the same sequence of operation indicators and preceding role kinds for the first 12 proposals or the shorter observed sequence. Its hash assigned the entire group to fitting or testing. No opening signature crosses the split. These groups can mix unrelated histories and separate related tasks. Publisher and contributor independence are unknown.

| [Split](results/first_split.csv) | Groups | Sessions | Proposal points | First signals | Groups with a signal |
|---|---:|---:|---:|---:|---:|
| Fit | 732 | 864 | 25,379 | 45 | 44 |
| Test | 529 | 569 | 15,682 | 40 | 40 |

The opening signature is used only for splitting and uncertainty. Each predictor sees only the current operation indicators, the number of proposals so far or structural features of earlier messages, as specified for that model. Tool arguments and user prose are absent. We compared binary features using logistic regression with fixed unit L2 penalty on the summed loss, excluding the intercept. The 36-feature model includes seven operation and batch indicators, eight ordinal bins and 21 features describing retained message types and recency. No hyperparameters, odds cutoffs or tie policies were chosen on the test fold.

## Which records reached the top of the list?

Numbers are expected marked points selected out of **40**. Fractional counts average over ties, using the same ordering in paired comparisons. Bold identifies the primary comparison. All log losses use the unrounded logits on the same test points. Smaller average log loss means better probabilistic prediction of the recorded endpoint.

| Reader | Top 156 (1%) | Top 784 (5%) | Top 1,568 (10%) | Log loss |
|---|---:|---:|---:|---:|
| Fit proportion | 0.40 | 2.00 | 4.00 | 0.017929 |
| Operation alone | 1.67 | 8.38 | 16.75 | 0.016979 |
| Operation and proposal number | 2.11 | **10.10** | 18.01 | 0.016669 |
| Two recent messages | 1.00 | 10 | 15.22 | 0.016910 |
| Pin the latest text | 1.11 | 11 | 17.44 | 0.016627 |
| Pin text and prioritize errors | 2 | **13** | 19 | 0.016486 |
| End priority after a possible update | 1 | 10 | 17 | 0.016716 |
| Entire earlier prefix | 1 | 12 | 19 | 0.016319 |
| Error-priority history alone | 0.25 | 4.65 | 8.53 | 0.017562 |
| Error-trained reader given two recent messages | 0.38 | 8.43 | 15 | 0.017008 |

The five message selectors from Recent through Entire prefix augment operation and proposal number with the same feature definitions. Full prefix summarizes the accessible message types and distances. It never reads unbounded text. Models were fitted separately, except for the last row which reuses the error-priority fit unchanged. The historical signals remain observations. All scores in this table are new model outputs.

**Primary comparison.** Error priority selected 13 marked points above its tie and zero among the 117 points tied at the cutoff. The baseline had ten above and four in its tie of 308, with eight places left. The mean gain was 2.90 points at 784 positions. Over all common tie orders the gain ranged from −1 to +3. Omitting the prespecified largest positive-contributing group removed 283 test proposals and one marker. At the resulting 769-place budget the difference was +3. This is a sensitivity check on the same fit.

**Same reader, different evidence.** In the secondary comparison, keeping the fitted weights fixed and replacing the error-priority view with the two most recent messages reduced the expected count from 13 to 8.43. The difference was between four and six for all common tie orders on this sample. Fitting directly on two recent messages raised that estimate to ten. This illustrates a distribution change when a reader receives a different view at inference. These descriptive cutoffs do not replace the primary result or establish a transferable advantage.

**A probability warning.** The model with error priority assigned a summed probability of 29.90 against 40 observed test positives. The corresponding full-prefix figure was 30.48. Training had a lower event fraction than test. A favorable ranking at one capacity does not validate a probability threshold or identify the cause of this difference.

## Auditing the inference

The [5,000 paired draws](results/first_bootstrap.csv) resample all 529 test groups, recalculate the top 5% size and recompute the cutoff ties. The models remain fitted. This interval covers variation across the test groups under that sampling procedure. It omits alternative split choices, fitting variability, missing events, rating errors and differences across sources. No replication on a new publisher has occurred.

Run `python -S first_check.py` to check the split, gradients, 40 rankings and 20 contrasts from pooled counts. After checking the source conditions, `python -S first_signal.py --verify-source` also regenerates the features, fits and bootstrap in memory with Python 3.12 and no external packages. The [implementation](first_signal.py) checks the distance features independently on every prefix, then joins later results. It compares grouped and individual log losses and uses an independent linear-system residual check. [Optimization diagnostics](results/first_fit.csv) report the final gradient in billionths for compact display. [Score diagnostics](results/first_scores.csv) include all test levels and summed probabilities. No record-level forecast or participant identifier is included.

A [secondary check of the error flags](FLAGS.md) found that the Error reader selected more recorded errors in general. The fraction of these errors carrying the marker was **lower** than for Clock. Using exactly the same fitted weights on two different evidence views gave an inconclusive difference under resampling.

## Later qualification

The subsequent [audit of what the ranking counted](SIGNAL-MIX.md) separated a first marked approval request from a marked file change or shell call. At 784 places a simple proposal-type comparator beat the history reader on total signals. The history reader led on file/shell signals with just three of 21. Its advantage over Clock on that endpoint had a resampling interval reaching zero. This new question was chosen with the original results already known.
