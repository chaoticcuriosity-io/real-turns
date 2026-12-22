# Only one of 44 splits flagged everything

**The extreme result depended on the split.** In [62](CUTOFF.md), changing the inputs of a fitted monitor to the two most recent messages flagged all 15,682 proposals. That happened only in the original split. The nearer-term concern is a higher review count. Recent produced more flags than Full in **38 of 44** configurations, with a median paired increase of **648**. All 44 used the same 40 first markers. These are repeated measurements on a single test panel.

[Explore ranges and medians](https://chaoticcuriosity-io.github.io/real-turns/cutoffs.html#rotation-shared) · [Plan after seeing the first result](https://github.com/chaoticcuriosity-io/real-turns/blob/09a8c6d/protocols/62b-development-rotation.md) · [Original code](https://github.com/chaoticcuriosity-io/real-turns/commit/b2ddba7) · [Fix before inspection](https://github.com/chaoticcuriosity-io/real-turns/commit/91dd729) · [Fit checks](results/rotation_design.csv) · [Reproduction](REPRODUCE.md#rotating-the-calibration-groups)

## Did the large change recur?

Our primary criterion **failed**. We required Recent with the Full cutoff to flag at least 99% of proposals and more than Full in a strict majority of configurations. It did so in **14/44**, including the original, or 13/43 after removing that result. We chose 99% after the original 100%. All 44 Recent and Full comparisons at the shared cutoff retained at least 36 of the 40 first markers. Recent caught the same number in 41 and one additional marker in three. It passed the prior test of replacing Full without increasing flags in only six configurations.

| View | Cutoff | Flags, min to max | Median flags | First markers captured / 40, range | All 40, splits |
|---|---|---:|---:|---:|---:|
| Clock | Clock | 10,718–15,582 | 14,099.5 | 38–40 | 9 |
| Full | Full | 12,224–15,513 | 14,619 | 37–40 | 12 |
| Recent | Full | 13,702–15,682 | 15,137.5 | 38–40 | 12 |
| Error | Full | 12,186–15,651 | 14,734.5 | 38–40 | 12 |
| Recent | Recent | 12,201–15,568 | 14,881.5 | 35–40 | 4 |
| Error | Error | 11,761–15,490 | 14,381.5 | 37–40 | 9 |

[Operating counts](results/rotation_policy.csv) · [Paired changes](results/rotation_pairs.csv). With 44 observations, medians average the two middle values. The median change uses differences within each configuration. It can differ from the gap between two column medians.

**Separate calibration helped one selector more often.** Error prioritizes a text-only message and an error message when available. At the Full cutoff it reduced flags without lowering marker capture in 21/44 configurations. With its own cutoff it did so in **34/44**, including 33/43 after removing the original. At its own cutoff the change ranged from 1,560 fewer to 267 more flags relative to Full, median 329.5 fewer. It captured fewer markers in four configurations. It could be preferable for these signals without being useful for detecting violations.

**The same flag count need not send the same proposals to review.** Full flagged 10,091 proposals in every split. The remaining 5,591 appeared only sometimes. Of the 40 markers, 35 appeared every time and five sometimes. For Recent with the Full cutoff, 12,349 proposals appeared every time and 3,333 sometimes. Thirty-eight markers appeared every time and two sometimes. We do not give the corresponding conditional marker breakdown in two small-cell comparisons.

## Why a shorter window raised scores on the original split

The structural monitor is a logistic regression. The coefficients fitted on the full prefixes stay fixed within a configuration. We multiplied each one by the observed change in its binary input. These products add exactly to the change in log odds, up to rounding. We checked that identity on every test proposal before aggregating. This accounts for how this reader computed its output. It cannot tell us what the agent or user intended.

| Mean contribution, shorter view minus Full | Recent | Error | Recent on the 994 Full omitted |
|---|---:|---:|---:|
| Message kinds present | +0.5153 | +0.1992 | +0.9912 |
| Last retained kind | 0 | +0.0184 | 0 |
| At least two messages | 0 | 0 | 0 |
| Distance to latest text-only message | +0.7002 | 0 | +1.2378 |
| Distance to latest flagged error | +0.0601 | +0.0001 | +0.1419 |
| **Total logit change** | **+1.2755** | **+0.2177** | **+2.3709** |

[Score components](results/rotation_blocks.csv). Distances include a category for an absent message. The operation and proposal number never changed. For Recent, the last retained kind stayed fixed as well. All 994 proposals excluded by Full gained score. The kinds present changed in all 994, and the distance to text changed in 984, with each of those changes increasing the score. This last panel was selected for the absence of a Full alarm. It serves as a diagnostic only.

There is evidence of a substantial change in inputs. Of 15,682 proposals, **13,249 (84.5%)** had a Full feature vector also seen in fitting that model. The counts fell to **2,853 (18.2%)** for Recent and 11,177 (71.3%) for Error against that same training set. Among the 994 proposals Full omitted, 780 Full vectors had an exact training match, compared with **six** Recent vectors. Matching all 36 features is a strict criterion. A novel combination can have familiar parts. The match rate alone does not explain a prediction or imply an error. [Support counts](results/rotation_support.csv)

## One test set, many development choices

Within the 732 development groups we rotated the calibration selection around the original hash ordering. Every affected group was in calibration 29 times and in training 15 times. The 688 unaffected groups appeared 28 or 29 times in calibration. Each fit used 250 groups spanning 6,729–11,377 proposals with 15 or 16 first markers. All 88 fits passed the gradient check. Every threshold used only that configuration’s calibration observations.

The 44 fits of each reader are dependent. They give a specified sensitivity analysis, without an uncertainty interval for new users or organizations. We cannot infer actual review work, user disapproval, missed authorization conflicts or prevented actions from these signals.

This analysis uses information from the [PublicAI Foundation Trajector-SWE-20K open sample](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Wang et al.](https://arxiv.org/abs/2612.02919) and the [original marker criteria](protocols/26-feedback-slots.md). New aggregate calculations and text were prepared by an AI assistant. No human review labels or new individual traces were collected.
