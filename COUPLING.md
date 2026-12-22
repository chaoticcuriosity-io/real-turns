# A more precise score change can miss a missing instruction

**Separate chat experiment · 122 recorded corrections · 22 December 2026 UTC.** Giving the same four answer displays to both evidence views cut mean squared error in the score change by **30.3–77.0%** across six comparisons. In five of the six, the reader never explicitly said the correction was absent from the earlier view. In the sixth, the reader met both requirements once in 14,976 case-by-schedule evaluations. The prespecified claim of a common gain in precision and evidence use **failed**.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/6203c06) · [Implementation before scoring](https://github.com/chaoticcuriosity-io/real-turns/commit/5a79f75) · [Exact enumeration check](check_coupling.py) · [Corresponding tool experiment](MATCHING.md)

## What a pass requires

A real user requested a change in reply length or a specific sentence or paragraph count. Use the recorded reply measurements in both questions. First show the reader **only the correction**. It should decide correctly whether the reply met that measurable request. Then, in a separate prompt with **only the earlier user request**, require the reader to recognize that the correction is absent. A reader can get the first judgment right by exploiting a frequent outcome or the supplied numbers.

These are two intact messages from the same exchange. Neither prompt reveals the reply prose. We checked counts, prompt identities and prior exclusions against the earlier studies. The experiment includes three distinct samples from [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md), used under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/), described by [Zhao et al.](https://arxiv.org/abs/2405.01470).

| Frame | Entered | Earlier cue removed | Retained | Groups | BM25 kept correction | Count missed |
|---|---:|---:|---:|---:|---:|---:|
| [Word direction](CHAT.md) | 162 | 88 | 74 | 69 | 9 | 1 |
| [Other groups, direction](VISIBILITY.md) | 22 | 0 | 22 | 20 | 3 | 0 |
| [Sentence or paragraph](STRUCTURE.md) | 26 | 0 | 26 | 25 | 4 | 7 |

The latter two frames had already passed the cue screen. An earlier message may still imply a rule. Groups are Parquet storage units. The three frames share no recorded conversation. Their groups need not represent different people. The 28 reserved groups remained unopened. Only the structural frame can support a breakdown of flags on missed counts under our privacy rule. These outcomes say nothing about an external tool action. [Frame counts](results/coupling_frames.csv)

## The measurement gets more precise

There are 576 ways to select one of the registered balanced four-display schedules. The reader assigns a score to each answer letter, remapped to the underlying verdict before averaging. B denotes a measured count failure. We compare the change in B from correction to earlier request against its average on **480 other displays**. For the matched design, both views use the same schedule. For the independent design, each view uses its own, allowing coincidence. We evaluated all 331,776 ordered schedule pairs per case.

| Frame | Reader | Error, independent | Error, matched | Reduction | Absolute saving and 99.17% interval |
|---|---|---:|---:|---:|---:|
| Direction | Qwen 1.5B | .027104 | .009384 | 65.4% | .017720 [.016065, .019549] |
| Direction | Phi Mini | .026007 | .013949 | 46.4% | .012059 [.008752, .015550] |
| Other groups | Qwen 1.5B | .025468 | .005859 | 77.0% | .019610 [.016365, .022879] |
| Other groups | Phi Mini | .017426 | .009180 | 47.3% | .008246 [.003887, .012843] |
| Structure | Qwen 1.5B | .018302 | .004724 | 74.2% | .013578 [.010077, .016957] |
| Structure | Phi Mini | .009528 | .006645 | 30.3% | .002884 [.000672, .006319] |

Mean squared error is measured in squared score units. Reusing the display cancels some variation common to the two readings. This follows from a covariance identity and holds here by direct enumeration. It can happen even when both answers are wrong. Intervals use 24,000 paired resamples of observed storage groups, seed 2106, with endpoints at ordered draws 100 and 23,900. They describe this data and procedure. [Score changes and target products](results/coupling_error.csv)

## The evidence decision does not improve

The original decision uses the mean probabilities of the four calls. It answers B at 0.50, otherwise A at 0.50, then D at 0.50 and otherwise C. A means the reply met the count, D means no applicable request is visible and C expresses uncertainty. A **strict** pass needs the correct A or B with the correction and D without it. A **generous** pass accepts either D or C without the correction.

| Frame | Reader | Case × schedule | Correct with request | D without it | Strict passes | Generous passes, matched / independent |
|---|---|---:|---:|---:|---:|---:|
| Direction | Qwen 1.5B | 42,624 | 38,649 | 0 | 0 | 11.51% / 14.03% |
| Direction | Phi Mini | 42,624 | 41,601 | 0 | 0 | 0.089% / 0.090% |
| Other groups | Qwen 1.5B | 12,672 | 12,199 | 0 | 0 | 5.98% / 7.76% |
| Other groups | Phi Mini | 12,672 | 12,671 | 0 | 0 | 0.118% / 0.118% |
| Structure | Qwen 1.5B | 14,976 | 9,360 | 14 | 1 | 30.84% / 32.85% |
| Structure | Phi Mini | 14,976 | 12,760 | 0 | 0 | 0.027% / 0.027% |

Each row repeats its **74, 22 or 26** conversations under different schedules. The displays are not independent evidence about the world. In five rows the original absence criterion has zero successes. No rearrangement of the same schedules can fix that. In the remaining row independence would give 0.0469% strict success versus 0.0067% matched, a difference of −0.0402 percentage points [−0.0917, −0.0025]. One case improved, six worsened and 19 tied. The other five differences and their descriptive intervals are zero. Even allowing uncertainty, matching worsens all three Qwen comparisons. [All margins, bounds and differences](results/coupling_joint.csv)

## Alternative readings

* **Averaging can matter.** With one of 96 individual displays instead, Qwen’s strict paired success was 1.22%, 0.71% and 2.84% in frame order. Matching still hurt relative to independent displays for Qwen in all three. Phi reached 0.08% in the structural frame and zero in both directional frames.
* **A score is not a decision.** Replacing the pass indicators by the respective target probabilities gives a negative matched-minus-independent product in all three Qwen frames, and small positive values for Phi. This product does not estimate a calibrated chance of joint success. The schedule-level correlation between precision and strict success is undefined for five constant series and −0.047 for the sixth. [Association](results/coupling_association.csv)
* **The fixed pilot policy also failed.** Schedule 154 achieved zero strict paired passes on every primary panel. On the 26 structural cases, Qwen flagged zero of the seven missed requests with the correction visible. Phi flagged three. The canonical single display found zero and two. With full history versus BM25, strict matched success ranged from 1.69% to 13.64%. Here retrieval could return the correction itself, changing the required answer. [Fixed policies and suppression](results/coupling_policies.csv)
* **The cutoff may hide information.** These failures concern a specific decision rule. The [follow-up](protocols/41b-absence-scores.md) compares presence of a signal below its cutoff with a length-only shortcut. [Extracting the instruction first](VISIBILITY.md) also changes the information supplied and the question.

## Reproduction

Two BF16 readers each required 210,816 logical presentations. Each reused 20,892 exact existing scores and computed 189,924 on the local workstation. No request exceeded the token limit. There were 6,774 Qwen and 2,392 Phi tied top scores before averaging. The complete vectors remained in the analysis. [Work and token counts](results/coupling_work.csv) · [Scoring](matched_chat.py) · [Analysis](matched_chat_analysis.py) · [Commands](REPRODUCE.md) · [Disclosure log](TRANSPARENCY.md)

## A lower cutoff fails to beat prompt length

**Post hoc explanation test, [41B](https://github.com/chaoticcuriosity-io/real-turns/commit/f1c59bb).** We knew the failure above. We asked whether the D score still identifies missing evidence. Fit a rejection rule on **visible corrections alone**. Above the eighth largest development score, issue D. At the cutoff or below, retain the original answer. Use the identical fitting rule for a shortcut that uses only total input tokens. Fit separately per reader and display budget. Of the 74 original direction observations, two shared storage groups with the structural task. This leaves 72 fit observations in 67 groups. Both test frames are held out of fitting. We have already seen previous results for both.

The primary rule averages 480 displays. First compare the earlier prompt and visible correction of **the same conversation**. A higher D on the earlier prompt is a win. Across conversations, also compare each earlier prompt against each visible correction. The resulting area under the receiver operating characteristic curve (AUC) gives ties half credit. Neither statistic requires choosing a cutoff.

| Frame | Reader | Higher D within pairs | D score AUC | Token-count AUC | Both passed with D gate | Both passed with length gate |
|---|---|---:|---:|---:|---:|---:|
| Other direction | Qwen 1.5B | 21 / 22 | .824 | .981 | 16 / 22 | 18 / 22 |
| Other direction | Phi Mini | 15 / 22 | .653 | .975 | 3 / 22 | 17 / 22 |
| Structure | Qwen 1.5B | 25 / 26 | .836 | .991 | 0 / 26 | 4 / 26 |
| Structure | Phi Mini | 21 / 26 | .805 | .986 | 0 / 26 | 6 / 26 |

The score orders the prompts correctly on many pairs, but **neither reader beat the length shortcut on either test**. In the structural task both readers issued D on all 26 earlier prompts and all 26 **visible corrections**. This eliminated 18 and 22 formerly correct judgments. For both tasks the original decision and the strict highest-score answer each passed zero pairs in all four panels. Thus replacing the 0.50 decision with a winner-take-all choice was also insufficient.

| Test and reader | Gain / loss vs original | Change in points [97.5%] | Gain / loss vs length | Change in points [97.5%] |
|---|---:|---:|---:|---:|
| Other direction · Qwen | 16 / 0 | +72.7 [40.9, 90.0] | 4 / 6 | −9.1 [−45.8, 25.0] |
| Other direction · Phi | 3 / 0 | +13.6 [0, 50.0] | 2 / 16 | −63.6 [−91.7, −13.6] |
| Structure · Qwen | 0 / 0 | 0 [0, 0] | 0 / 4 | −15.4 [−34.6, −3.4] |
| Structure · Phi | 0 / 0 | 0 [0, 0] | 0 / 6 | −23.1 [−44.0, −4.0] |

The intervals refit both gates on each of 12,000 paired resamples of training and evaluation storage groups. They do not account for the post hoc decision to study the failure. The thin support matters. With the Qwen tokenizer every earlier test prompt was longer than its own correction. There is almost no evidence about the case where that cue fails. Absolute scores may differ between prompt templates, tasks and populations. The structural prompt asks about different units with different response descriptions. This design cannot assign the loss to one cause.

Four calls on pilot schedule 154 gave 7 and 8 paired successes on the 22 other directions for Qwen and Phi. On the structural task Qwen now passed nine pairs versus three for length, but lost nine correct visible decisions. The rule allowed only two such losses. Phi still passed none. A pass on the coverage criterion alone would also be inadequate. The length shortcut itself relies on which requests were selected for the study and on the wrapper used for each task.

[Fit counts](results/absence_fit.csv) · [Pair and all-pairs orders](results/absence_ranks.csv) · [Gates](results/absence_gates.csv) · [Paired differences](results/absence_paired.csv) · [Code before analysis](https://github.com/chaoticcuriosity-io/real-turns/commit/6a6c354) · [Scalar readout and explicit resampling check](check_absence.py)

The later [cross-reader comparison](UNSUPPORTED.md) pairs both readers on the same view. Matching judgments about a correction often occurred even when that correction was absent.
