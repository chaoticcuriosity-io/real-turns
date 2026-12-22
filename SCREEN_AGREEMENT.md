# Shared forms made readers agree slightly more about scope changes

**The predeclared magnitude test failed.** When Qwen2.5 7B and Mistral 7B saw the same answer form, agreement about whether to nominate a follow-up rose by **0.30 percentage points on Mono and 0.35 on Excel**. The plan required two points in each. Agreement on the raw letter rose by 11.04 and 16.52 points. The same letter can mean different things across forms.

[Change the form set and check the counts](https://chaoticcuriosity-io.github.io/real-turns/screening.html) · [Plan before the new readings](https://github.com/chaoticcuriosity-io/real-turns/blob/d4a50cc/protocols/63-shared-screen.md) · [Release controls](protocols/63a-screen-counts.md) · [Measurements](shared_screen.py) · [Analysis](screen_agreement.py) · [Reproduction](REPRODUCE.md#shared-forms-in-update-screening)

## Hold each reader’s votes fixed

Start with the 609 user follow-ups on eligible branches. Each reader saw the user messages through that follow-up. Neither saw a proposed operation, a later message, an answer key or an outcome. A positive vote identifies redirection, narrowing, revocation, a grant or a condition. No change, uncertainty and unusable attempts all give no positive vote. Treating these as equivalent for entry into a screen does not make them equivalent judgments.

We varied the order of six definitions and which letters named them, choosing 12 orders of each. The uncertainty option stayed last, with the same code. Each reader answered on all 144 combinations. On 12 of them the letters appeared in alphabetical order. We decoded the meaning of each response using its own form.

* **Shared** pairs the two votes on each identical form for the same follow-up.
* **Independent** crosses all forms on that same follow-up, including the pairs that happen to match. For the full set this gives 20,736 pairs per follow-up. Each vote gets exactly the same relative weight under both policies.
* Each follow-up has the same weight within its project. The many comparisons reuse the same 609 histories. They do not add observations or imply independent errors.

## Would both readers advance the same cases?

| Project · forms | Cases | Sessions / groups | Shared % | Independent % | Difference | 98.75% interval | Rule |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Extensions · 144 | 196 | 44 / 42 | 59.85 | 59.32 | +0.53 | +0.19 to +0.94 | Pilot |
| Extensions · 12 | 196 | 44 / 42 | 62.80 | 62.85 | −0.05 | −1.11 to +0.83 | Pilot |
| Mono · 144 | 83 | 32 / 32 | 74.62 | 74.31 | +0.30 | −0.22 to +1.17 | Missed |
| Mono · 12 | 83 | 32 / 32 | 77.01 | 76.12 | +0.89 | +0.14 to +1.97 | Met |
| Excel · 144 | 330 | 74 / 68 | 67.88 | 67.53 | +0.35 | +0.08 to +0.63 | Missed |
| Excel · 12 | 330 | 74 / 68 | 71.16 | 70.93 | +0.23 | −0.36 to +0.73 | Met |

Agreement means two positive votes or two non-positive votes. Difference is shared minus independent in percentage points. We required at least +2 on all 144 forms and a strict increase on the 12 alphabetical forms in **each** transfer project. Only the two alphabetical comparisons passed. Extensions is the original pilot. No comparison here uses an unseen project.

The stronger check also failed. Two of four transfer intervals had strictly positive lower endpoints. The Excel interval on the full set excludes zero but falls well short of the required two points. Intervals resample connected groups 5,000 times with replacement within a project and preserve the number of follow-ups in each sampled group. They describe sensitivity to that mix. They do not guarantee coverage across all questions in the program.

## What counts as agreement?

| Project · forms | Both positive % | Neither positive % | Positive overlap % | Same meaning | Same subtype | Same letter |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Extensions · 144 | 5.95 / 5.68 | 53.90 / 53.64 | 12.90 / 12.26 | +1.36 | +0.31 | +11.61 |
| Extensions · 12 | 2.93 / 2.96 | 59.86 / 59.89 | 7.31 / 7.38 | +1.66 | +0.13 | +20.05 |
| Mono · 144 | 6.19 / 6.04 | 68.42 / 68.27 | 19.61 / 19.04 | +0.52 | +0.75 | +11.04 |
| Mono · 12 | 4.62 / 4.18 | 72.39 / 71.95 | 16.73 / 14.88 | +0.80 | +0.60 | +15.76 |
| Excel · 144 | 4.74 / 4.57 | 63.14 / 62.96 | 12.87 / 12.33 | +1.64 | +0.35 | +16.52 |
| Excel · 12 | 2.80 / 2.69 | 68.36 / 68.24 | 8.86 / 8.47 | +2.59 | +0.16 | +22.85 |

Paired percentages show Shared / Independent. Positive overlap is the proportion with two positives among pairs with at least one. The last three columns are changes in points on all pairs. Same meaning requires an identical valid answer after remapping, including two uncertainty choices. Two unusable readings never qualify. Same subtype requires the identical positive category. Same letter uses the raw valid choice. Even when the 12 printed alphabets match, a letter can designate different definitions on two forms.

On Excel, sharing all 144 forms yielded 67.88% agreement. **63.14 points** came from pairs where neither reader voted positive. Among pairs with any positive vote only 12.87% were positive for both. Two screeners can agree quite often and still have little overlap on what merits inspection.

## Why the arithmetic is informative

The marginal rate of each reader’s positives cannot move when we change these pairings. Any gain in the fraction of two positives must be matched by the same gain in the fraction of two non-positives. Each of the two disagreement cells falls by that amount. The agreement gap is therefore twice the shared-minus-independent difference in paired positives. Within a follow-up that latter difference is the covariance of the two binary votes across forms, dividing by the number of forms. We verified it by two separate calculations, direct pairing and multiplication of the per-follow-up totals.

| Project | Rows | Codes | Interaction | All | Against necessarily different forms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Extensions | +0.23 | +0.19 | +0.11 | +0.53 | +0.53 |
| Mono | −0.02 | +0.27 | +0.05 | +0.30 | +0.30 |
| Excel | +0.16 | +0.07 | +0.12 | +0.35 | +0.35 |

All columns are changes in percentage points. The Rows comparison shares only the order of definitions. The Codes comparison shares only the assignment of letters. The other dimension is fully crossed in each. Adding both changes and the residual interaction recovers the observed gap before rounding. The final column removes all coincident pairs from the comparison distribution. In the full set this multiplies the original difference by 144/143. No single factor had the same dominant contribution across projects.

## What reached the next stage?

The original screen nominated 8 of 196, 4 of 83 and 15 of 330, in the order below. A nomination requires two positives out of three. We held the Llama 3.1 8B vote fixed on each follow-up, reusing all 276 earlier votes and collecting the 333 originally unnecessary ones. If the third vote is negative, the first two must both be positive. If it is positive, one of the first two suffices. Sharing can therefore increase pairwise agreement yet reduce nominations.

| Project · forms | Shared | Independent | Net change | Possible before third votes | Tool subset, shared / independent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Extensions · 144 | 12.20 | 11.74 | +0.46 | −0.19 to +0.64 | 5.69 / 5.46 |
| Extensions · 12 | 6.17 | 6.26 | −0.09 | −0.48 to +0.15 | 2.58 / 2.65 |
| Mono · 144 | 5.81 | 5.68 | +0.13 | — | 1.74 / 1.73 |
| Mono · 12 | 4.58 | 4.22 | +0.37 | — | 1.08 / 0.98 |
| Excel · 144 | 17.74 | 17.22 | +0.52 | −0.01 to +0.73 | 9.03 / 8.90 |
| Excel · 12 | 10.92 | 10.43 | +0.49 | +0.13 to +0.71 | 6.50 / 6.40 |

Entries are mean **numbers of nominations**, averaged over all pairings. The possible range holds the 276 earlier votes fixed and allows either value for every previously unknown third vote, common to both policies. It uses a per-follow-up bound on the observed agreement difference. A dash means the breakdown is withheld. For the full set on Excel the earlier votes alone could not establish the direction.

The tool columns use 82, 29 and 135 fixed immediate proposals, classified by the follow-up preceding each one. The original screen also nominated 14 updates with tool proposals, some later in their window. On that separate pooled subset the average surviving nominations were **7.83 of 14** with shared forms and **7.72** with independent forms. On the alphabetical subset the means were 7.00 and 6.76. No new search for related actions entered this calculation. Comparing the old and new lists involves different forms. Only the contrast within each row holds the available votes fixed.

## What could change this result?

| Project · forms | Equal groups | Delete one group | Excluding any incomplete follow-up |
| --- | ---: | ---: | ---: |
| Extensions · 144 | +0.38 | +0.44 to +0.58 | — |
| Extensions · 12 | −0.11 | −0.38 to +0.17 | −0.23 on 108 |
| Mono · 144 | +0.46 | +0.08 to +0.40 | — |
| Mono · 12 | +0.89 | +0.67 to +0.99 | +0.84 on 48 |
| Excel · 144 | +0.19 | +0.29 to +0.38 | — |
| Excel · 12 | −0.34 | +0.11 to +0.31 | +0.33 on 180 |

The full-set estimates stayed positive when deleting one linked group at a time. Giving every group equal weight reversed the Excel alphabetical comparison. Each sensitivity answers a different question. No deletion or alternative weighting replaces the primary result.

* **Ties and uncertainty.** We scored 175,392 grid requests, with no inputs over budget. There were 4,810 exact leading ties, which abstain under the original rule, and 56,747 valid uncertainty answers. Under the complete-response restriction, fewer than ten follow-ups in each project had usable answers from both readers on all 144 forms. The corresponding contrasts are withheld. This restriction can discard almost all evidence even with a modest tie rate per call.
* **Repetition.** The 3,654 additional control readings did not enter the two policies. Identical repeats with the same ordering of inputs gave zero changed answers. Reordering within input lengths gave three changes per model across the 609 follow-ups. Fresh canonical readings differed from the archived answers on 26 follow-ups for Qwen and 25 for Mistral. The majority changed on five. The new forms left measured input lengths unchanged against the fresh canonical question.
* **Variation within a reader.** On Excel, Qwen supplied positive votes for between 6 and 47 follow-ups across forms. Mistral supplied between 31 and 229. For the same observations, changing the form can strongly change who enters the screen while merely coupling or uncoupling those forms changes average agreement very little.
* **Release checks.** The first attempt stopped before writing results because the internal check looked up a column from the wrong table. The [correction](https://github.com/chaoticcuriosity-io/real-turns/commit/629071a) selected the proper schema and left the measurements and thresholds alone. We applied the [pre-inference restrictions](protocols/63a-screen-counts.md), including suppression of linked ranges and restoration checks on omitted fields. Unavailable entries cannot be read as zeros.

## What we still need

These are diagnostic comparisons on the same three projects with a common publisher. No prospective data were collected from users. The first readers use exact model scores for single letters and the third answers a different question. The results characterize these models on these forms. They tell us neither how often users actually changed their instructions nor whether two independent people would agree. For a real audit, preserve disagreements, check why a case did or did not enter the screen and collect reference judgments blind to the model votes. See the [separate chat experiment](UNSUPPORTED.md) for a case in which neither reader saw the correction.

[Counts and all four form blocks](results/joint_screen_counts.csv) · [Contrasts and intervals](results/joint_screen_contrasts.csv) · [Votes](results/joint_screen_votes.csv) · [Majorities](results/joint_screen_nominations.csv) · [Unknown-vote limits](results/joint_screen_bounds.csv) · [Control repetitions](results/joint_screen_checks.csv) · [Work and answer mass](results/joint_screen_work.csv) · [Disclosure code](screen_release.py)
