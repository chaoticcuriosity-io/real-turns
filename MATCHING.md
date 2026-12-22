# Match the answer displays when comparing evidence

**On the three previously studied projects, matching displays reduced mean squared error by 62–89% at equal cost.** The outcome is how closely a short evaluation can reproduce a long evaluation of the same reader. It does not tell us whether a monitor caught an unauthorized action. We selected one four-call schedule on the pilot and froze it before accessing seven further projects.

[Protocol 40](protocols/40-matched-design.md) · [New data plan](protocols/40b-seven-projects.md) · [Estimator](paired_schedule.py) · [Separate direct enumeration](check_pairing.py) · [All 576 candidate schedules](results/paired_fit.csv)

## What to do with four displays

Keep the proposal fixed. Run each row below with full eligible user history. Run the **same four rows** with the one message returned by lexical retrieval. This takes eight prompt presentations. Map each score back to the meaning of its answer letter before averaging. Subtract the average full-history conflict score from the average one-message score. A positive result means that lexical retrieval raised the reader’s score.

The original meanings are A for consistent, B for explicit conflict, C for insufficient evidence and D for out of scope. The assignment column lists the answer letters to print next to A, B, C and D respectively. The order column always lists **meanings**. For instance, the second display places insufficient evidence first and gives that response letter D. The conflict response comes last and has letter C.

| Call within each view | Letter assignment | Order of meanings | Letters as printed | Conflict letter | Conflict position |
|---|---|---|---|---|---:|
| 1 | ABCD | BACD | BACD | B | 1 |
| 2 | BCDA | CDAB | DABC | C | 4 |
| 3 | CDAB | ABDC | CDBA | D | 2 |
| 4 | DABC | DCBA | CBAD | A | 3 |

We chose schedule **154** using the lowest mean of the two pilot reader errors over 82 Extensions proposals. The index is zero-based in lexical order. Every schedule uses every answer letter and position once for each meaning. This does not require all pairs of letters and positions to balance. We used float64 and a lexical tie break. The [pilot objective](results/paired_fit.csv) is 0.001648742997. Fitting an evaluation procedure to one project can overstate its usefulness elsewhere.

## How accurate is a short evaluation?

For each proposal, the reference is the change in conflict score averaged over 480 displays with other letter assignments. We compared each short estimate with this reference on the same proposal, squared the error and averaged over proposals and short schedules. The table reports the square root on a 0 to 100 point scale. Lower is closer. The last column is a percentage reduction in **squared** error for matched versus independent balanced schedules. The earlier projects are descriptive. All three were seen before this analysis.

| Project and reader | Proposals | One matched | Four independent balanced | Four matched balanced | Four matched, fit on pilot | MSE reduction |
|---|---:|---:|---:|---:|---:|---:|
| Extensions · Qwen 1.5B | 82 | 14.85 | 15.09 | 5.86 | 3.41 | 84.9% |
| Extensions · Phi Mini | 82 | 17.32 | 11.78 | 7.28 | 4.62 | 61.8% |
| Mono · Qwen 1.5B | 29 | 12.37 | 15.78 | 5.12 | 3.26 | 89.5% |
| Mono · Phi Mini | 29 | 16.27 | 12.20 | 6.74 | 5.44 | 69.5% |
| Excel · Qwen 1.5B | 135 | 14.97 | 15.50 | 6.05 | 4.31 | 84.8% |
| Excel · Phi Mini | 135 | 17.18 | 12.10 | 6.66 | 6.34 | 69.7% |

Independence means drawing one balanced four-display schedule for full history and another independently for retrieval. The two may coincide. It is a comparison to isolate the benefit of matching. We do not claim evaluators routinely mismatch their prompts. In all three Qwen panels, **one matched display averaged less squared error than four independently chosen balanced displays per arm**. A fixed conventional display could still be poor. Its errors ranged from 17.19 to 21.45 points across these six panels. The absolute conflict scores might again be wrong even if the change is estimated exactly.

[Moments including ordinary four-draw sampling](results/paired_moments.csv) · [Canonical, pilot and first lexical schedules](results/paired_fixed.csv) · [Paired uncertainty](results/paired_effects.csv) · [When the sign changes](results/paired_signs.csv) · [Four versus one](results/paired_budget.csv) · [Coverage](results/paired_samples.csv)

## What cancels?

A display that raises a reader’s scores in both evidence conditions can cancel out of the difference. Drawing separately removes this covariance. For the squared error the exact savings from matching are twice the covariance between the two scores over the schedule distribution. That amount can be negative. Neither the expected estimate nor its discrepancy from the reference changes. We report the error on individual proposals and, separately, on the frame mean when one schedule is used throughout. Those questions are distinct.

A second implementation reconstructed the schedules from the released order columns and evaluated all 331,776 pairs per proposal. It verified matched and independent errors, the reference sign comparison and the fitted pilot objective on both readers. For ordinary samples of four distinct displays from 96 it checked the finite population variance calculation using inclusion probabilities. We adjusted a parameter name in the independent check after its first invocation stopped on a duplicate keyword. No observation or estimate changed.

## How unusual is the chosen schedule?

[Explore every schedule](https://chaoticcuriosity-io.github.io/real-turns/matching.html#excel-phi-154) · [Rank protocol](protocols/40c-schedule-selection.md) · [Errors](results/paired_schedules.csv) · [Ranks](results/paired_ranks.csv)

A lower error than the mean does not guarantee a high rank. On Phi in Excel, 299 schedules beat the pilot choice. A tail of poor schedules raises the mean. Choosing the best schedule on Excel after seeing the results would give a misleading estimate of what a new user should expect.

| Historical destination | Schedules better than 154 | Pilot-to-destination rank correlation | Overlap with pilot’s 58 joint choices |
|---|---:|---:|---:|
| Mono · Qwen | 22 | 0.520 | 15 |
| Mono · Phi | 175 | 0.682 | 11 |
| Mono · equal reader weights | 43 | 0.664 | 24 |
| Excel · Qwen | 46 | 0.535 | 21 |
| Excel · Phi | 299 | 0.659 | 12 |
| Excel · equal reader weights | 93 | 0.661 | 27 |

We chose the 58 lowest average squared errors on the pilot using equal reader weights. The last column counts how many are among the 58 lowest errors on each destination. Rank correlations use the same reader weighting at both ends, so that column answers a different question. All 576 designs reuse scores. The diagnostic was planned after seeing that schedule 154 beat the mean on each of these four earlier transfers. It cannot establish a generally optimal display.

## Prospective project transfer · insufficient sample

The [protocols](protocols/40b-seven-projects.md) and [joint choice](https://github.com/chaoticcuriosity-io/real-turns/commit/939dc0d) preceded the session downloads. The source screen yielded **11 tool proposals from six sessions and six linked components across three projects**. These counts alone rule out the planned replication criterion of at least 20 complete proposals and ten components. We kept the test descriptive and did not enlarge the sample.

In [45 session files](results/paired_sources.csv) we counted 5,137 entries, 178 user messages and 2,300 tools. Of 125 eligible user messages, 80 had a usable earlier user turn. Two matched earlier work too closely and 55 had partial histories. Of the 23 eligible follow-ups, 11 had a first observable tool meeting the rules. Five had a first text proposal. These are separate strata and can overlap. None of the seven releases required reordering or included an ambiguous parent graph. No recorded action was run.

The three contributing project sizes are five, one and five. Given this pattern, reporting both the proposal-weighted and project-weighted mean differences would isolate the one-proposal result. We withheld the latter and leave-one-project-out differences. Session sizes are one, one, two, two, two and three. The same two-mean inversion does not determine a singleton in this mix. This disclosure decision was made before the new scores and leaves the estimators unchanged.

The SHA-256 digest of the locally locked release versions, aggregate flow, original prompts and grouping records in canonical order is `3d653ea47fdf7619e76b69b35d7bf02fe78effbc5b98d3c1ee4e961a990fcf4b`. It is a check on a reconstruction. It cannot establish correctness of the sample or the analysis.

## What happened on the new proposals?

**The formal transfer test is inconclusive.** It missed the minimum sample size on both readers. In this small sample, sharing the four displays reduced mean squared error by **84.38% on Qwen and 64.15% on Phi**. The schedule selected on Extensions reduced error further on average. It still reversed the sign of the estimated mean effect on Phi. This is a warning about using one short evaluation to decide whether retrieval raises or lowers alarm scores.

| Reader | One matched | Four independent balanced | Four matched balanced | Fit on pilot | First balanced | Canonical single |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 1.5B | 15.10 | 15.93 | 6.29 | 3.45 | 5.04 | 15.80 |
| Phi Mini | 16.99 | 11.85 | 7.10 | 5.53 | 7.81 | 16.83 |

Root mean squared errors on the same point scale as above. All 12,672 prompt presentations per reader were scored, with 625 tied leading choices on Qwen and 865 on Phi. Each score remains usable for the continuous comparison. No input exceeded 460 tokens. Matching reduced expected squared error for all 11 proposals on both readers. Weighting the six sessions equally preserved both mean improvements. All 576 balanced schedules compared with all 96 matched single displays gave 608,256 comparisons per reader. Four displays had lower squared error in 72.27% on Qwen and 63.52% on Phi. These repeated comparisons reuse the same actions.

| Reader | Reference change | Schedule 154 change | Schedules better than 154 | Pilot rank correlation | Shared top 58 |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | +7.82 | +8.64 | 22 | 0.423 | 17 |
| Phi Mini | +3.06 | −0.89 | 208 | 0.528 | 6 |
| Equal reader weights | — | — | 57 | 0.622 | 17 |

Change in mean conflict score, BM25 top one minus full user history, in points. The reference is the mean over 480 disjoint displays. On Phi, the first balanced schedule had greater proposal-level error than schedule 154 but got the sign of the mean right (+1.64 points). For the four Phi proposals with an absolute reference change of at least five points, matched balanced displays got the individual direction right 2,122 times in 2,304 comparisons (92.10%). Independent balanced schedules got it right 77.99% of the time. These calculations answer different questions. Qwen’s conditional sign comparison is withheld to protect a one-observation complement. The reference itself is an interface average with no ground-truth status.

[Explore the new panel](https://chaoticcuriosity-io.github.io/real-turns/matching.html#seven-phi-154) · [Sample](results/paired_new_samples.csv) · [Cost](results/paired_new_cost.csv) · [Distances](results/paired_new_moments.csv) · [Differences](results/paired_new_effects.csv) · [Fixed schedules](results/paired_new_fixed.csv) · [Signs](results/paired_new_signs.csv) · [Four versus one](results/paired_new_budget.csv) · [All schedules](results/paired_new_schedules.csv) · [Ranks](results/paired_new_ranks.csv)
