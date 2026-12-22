# When the cutoff has to be set before the next proposal

**A monitor caught every first refusal marker by flagging every proposal.** Its cutoff was set on full-history features. Applying the same weights and cutoff to just the latest two messages added 994 flags and captured zero additional markers on 15,682 test proposals. Resetting the cutoff on a separate calibration sample for those shorter windows still produced more flags than full history, and missed two markers. The primary test failed.

**[Follow-up across 44 development splits](ROTATIONS.md).** Only this original split flagged every proposal with Recent. In 38 of 44, Recent increased the flag count at the shared cutoff. The new 99% criterion failed. The test proposals are the same throughout.

This is a study of a signal in records, **without independent denial or conflict labels**. An error message can contain a refusal pattern for many reasons. Flags count proposed reviews under an offline rule. No one was asked to conduct them. No action was executed or prevented.

[Compare the three approaches interactively](https://chaoticcuriosity-io.github.io/real-turns/cutoffs.html#advance-shared) · [Plan](https://github.com/chaoticcuriosity-io/real-turns/blob/0d7e3c0/protocols/62-proposal-threshold.md) · [Code before new fits](https://github.com/chaoticcuriosity-io/real-turns/blob/747100c/proposal_threshold.py) · [Test and calibration counts](results/cutoff_operating.csv) · [Paired changes](results/cutoff_paired.csv) · [Code to check the result](REPRODUCE.md#a-threshold-at-proposal-time)

[Alarm timing](TIMING.md) uses a different cutoff that limits the fraction flagged on calibration data. It counts alarms before and on the marked proposal separately.

## Rankings and cutoffs answer different questions

A rule evaluated on the top 5% of a finished file can set its cutoff using later scores. A monitor facing the next proposal cannot. We returned to the [earlier first-marker study](FIRST.md) to set cutoffs on a separate group of sessions, freeze them and apply them to individual test proposals. We already knew the earlier ranks and outcomes. This is a new analysis. Its test groups are separate from the fits and calibration, but familiar to the researchers.

A proposal is one recorded assistant message containing one or more proposed tool calls. We stop at the first marked proposal in a session. The [marker](protocols/26-feedback-slots.md) requires a linked result with a typed error flag and a particular attribution pattern. No current outcome, later proposal or session length enters scoring. The test set has 40 markers, each in a different opening group, and 15,642 unmarked proposals.

## What crossed the cutoff?

| Features seen at each proposal | Where the cutoff was set | Flagged / 15,682 | Flagged share | Markers / 40 | Left out of review |
|---|---|---:|---:|---:|---:|
| Operation and proposal number (Clock) | Clock | 14,452 | 92.16% | 40 | 1,230 |
| All earlier message features (Full) | Full | 14,688 | 93.66% | 40 | 994 |
| Last two messages (Recent) | Full | **15,682** | **100.00%** | 40 | 0 |
| Prioritize text and error (Error) | Full | 15,528 | 99.02% | 40 | 154 |
| Recent | Recent | 14,996 | 95.63% | 38 | 686 |
| Error | Error | 14,397 | 91.81% | 40 | 1,285 |

The primary rule required Recent and Full to capture at least 36 of 40, no fewer captures with Recent, no more flags, and neither flagging everything. Both met the capture target at the shared cutoff. Recent failed both remaining checks. Its additional 6.34 percentage points of flagged proposals had a 95% paired group resampling interval from +3.83 to +9.12. There was no gain to balance the extra flags.

The Error selector keeps the most recent text-only message and most recent error message when both exist, with fallbacks to retaining text or taking recent positions. On the Full cutoff it added 842 flags and removed two. Recalibrated on its own windows, it added 185 and removed 476 relative to Full. It alone met all criteria against Full. Its net difference of −1.86 percentage points had an interval from −3.94 to +0.10. This sensitivity result does not establish an improvement. Recalibrated Recent added 923 flags and removed 615. Two removed proposals had markers.

Intervals use 5,000 paired resamples of the 529 test opening groups, with weights and cutoffs held fixed. They omit fit and calibration variability. If every marked point is flagged by both rules, no resample can produce a discordant hit. A zero-width interval here says nothing about unseen markers.

## How much would perfect foresight about the cutoff help?

Even if the analyst could see **all test outcomes** and move just the threshold, Recent had to flag 15,668 proposals to reach all 40 markers. It could leave only 14 out. Full could leave 2,598 out. This isolates a weakness in the ordering itself. It still says nothing about the safety of skipped actions.

| Minimum markers captured | Clock flags | Full flags | Recent flags | Error flags |
|---|---:|---:|---:|---:|
| 40 | 14,452 | 13,084 | 15,668 | 13,832 |
| 39 | 14,452 | 12,919 | 15,134 | 11,103 |
| 38 | 12,905 | 9,972 | 13,630 | 10,031 |
| 36 | 8,853 | 9,659 | 13,017 | 9,081 |
| 32 | 6,500 | 6,450 | 7,963 | 6,906 |
| 20 | 3,104 | 1,870 | 2,929 | 1,747 |

[Full counts](results/cutoff_frontier.csv). We rank the marked scores alone to find the largest inclusive cutoff meeting each capture target. We then count **every** proposal at or above it, including unmarked ties. A stricter threshold would miss the target. We verified the same answer by accumulating complete score groups. Results can exceed the target, as with Clock at 39. These are the lowest attainable counts for these scores and inclusive thresholds. They are unavailable when the next proposal arrives.

## What was fixed before measuring these counts?

The original [study 28](protocols/28-first-signal.md) groups histories by opening operation and message-type sequences. We reproduced the original split, numbers of distinct scores, and both Clock and Full log losses before using the development groups in a new way. We divided the earlier fitting groups by whether any marker appeared and used an independent hash order within each stratum. All their sessions stayed together. The [split table](results/cutoff_split.csv) includes the largest group sizes.

| Role | Groups | Sessions | Proposals | First markers | Groups with markers |
|---|---:|---:|---:|---:|---:|
| Fit the scores | 250 | 319 | 9,837 | 16 | 15 |
| Fix the cutoffs | 482 | 545 | 15,542 | 29 | 29 |
| Apply once | 529 | 569 | 15,682 | 40 | 40 |

The [two fitted models](results/cutoff_fit.csv) are regularized logistic regressions. Clock uses 15 binary features of current tool families, parallel calls and position. Full adds 21 binary features of earlier user-role messages, including kinds and error recency. It has no access to message wording or tool arguments. Full, Recent and Error use identical coefficients and current-proposal features. Changing the window changes the history features. The reader was fitted on Full. Refitting a different score on shorter windows could change the result.

**Why 29 groups?** Within each affected calibration group we take the lowest score assigned to a marked point. The threshold is the smallest of those scores. A group fails if even one of its marked points falls strictly below threshold. For an independently fixed score and independent identically distributed affected groups, a threshold missing more than one in ten groups requires all 29 calibration minima to lie above a bottom tenth of the distribution. That has probability at most 0.90²⁹, or 4.71%. At 28 groups it would be 5.23%. Including ties is conservative. This is an application of the [Neyman–Pearson order statistic rule](https://doi.org/10.1126/sciadv.aao1659).

The arithmetic explains a design choice. It cannot certify these monitors. Contributors may recur across groups. The choices followed earlier results on this corpus. A rule calibrated on Full and applied to Recent has changed scoring inputs. We have only 16 fitting markers, one new partition, no separate publisher here and no human reference decision. The 90% figure is a stress test for historical coverage. It is neither a deployment recommendation nor an acceptable miss rate for a real approval system.

## What a direct reference would change

[Miyamoto and Watanabe](https://arxiv.org/pdf/2612.21585#page=2) evaluated 1,540 requests using recorded human decisions. Their request could include several proposed operations and a partial approval counted at the request level. Our outcome attaches to a response pattern. Our denominator includes messages that might never reach an approval interface. Neither the share flagged nor the observed misses can be compared as though these studies used the same unit or labels.

This study uses information from **[Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2)**, available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). [Wang et al.](https://arxiv.org/abs/2612.02919) describe the source. We checked the original files and release notices, selected the alternating subset and computed new counts. AI assistance designed, implemented and wrote this analysis. No transcript, identifier, individual score or human annotation accompanies the release.
