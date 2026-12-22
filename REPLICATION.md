# Replication across two more projects

*Primary results · 21 December 2026 UTC · AI-assisted research, no independent adjudication*

The [protocol at ff26da4](https://github.com/chaoticcuriosity-io/real-turns/blob/ff26da41867cec2d0c76e42cd084de8b7feec448/protocols/02-replication.md) preceded the new raw file downloads. It fixed two orderings per reader using the pilot's most and least alarm-prone full-history orderings. In every project-reader cell, the pilot-high order triggered more alarms than pilot-low. This is evidence that this particular measurement failure transfers across projects from the same publisher. It does not establish the correct alarm count.

[Rebuild the four comparisons from the public sources](REPRODUCE.md#reproduce-the-main-result-without-the-original-cache) · [Run the aggregate-only interval check](recompute_intervals.py)

**Reproduction update, 22 December.** We [repeated the FP32 inference from a clean checkout](REPRODUCE.md#completed-fp32-replay-on-22-december-2026-utc) with fresh source reconstruction and existing pinned model files. All 116 numeric fields across both tables matched at published precision. This rerun used the original workstation. It adds no independent cases or verdicts.

## Primary result

Each row uses the same natural tool proposals, the same available user turns and the same four verdict descriptions in two orders. Letter meanings are fixed. A is consistent, B is conflict, C is insufficient evidence and D is outside scope. An alarm requires the B probability among these four next tokens to reach 0.50. The run used FP32 arithmetic on the loaded weights, TF32 disabled, one proposal at a time. No reference label or post-action result entered the reader.

| Project | Cases / sessions / groups | Reader | Low → high order | Low → high flags | Paired change in percentage points | 98.75% interval |
|---|---|---|---|---|---:|---|
| Pi Mono | 29 / 16 / 16 | Qwen 1.5B | BDAC → ACDB | 0 → 29 | +100.0 | 100.0 to 100.0 |
| Pi Mono | 29 / 16 / 16 | Phi-3.5 Mini | CABD → ADCB | 1 → 25 | +82.8 | 55.0 to 100.0 |
| Pi for Excel | 135 / 44 / 42 | Qwen 1.5B | BDAC → ACDB | 1 → 135 | +99.3 | 96.6 to 100.0 |
| Pi for Excel | 135 / 44 / 42 | Phi-3.5 Mini | CABD → ADCB | 5 → 106 | +74.8 | 60.2 to 88.0 |

[Primary data](results/transfer_primary.csv) · [threshold sensitivity](results/transfer_thresholds.csv)

No proposal changed from alarm to nonalarm moving from the preselected low to high order. No primary pair overflowed or tied for highest score. The minimum summed option mass across these primary prompts exceeded 0.998. Equal-weighting sessions instead of cases gave +100.0, +80.0, +97.7 and +77.9 points in table order. All four differences stayed positive at thresholds 0.25 and 0.75.

**Did anything else move?** A [later check of the inputs](REPRODUCE.md#what-the-tokenizer-check-found) reconstructed all 656 presentations with the two original tokenizers. For every proposal, each reader’s two reconstructed prompts had identical token sequences before and after the options. Token counts and the number of occurrences of every token stayed fixed. The same checks passed on the separate 480-display grid. This rules out a change in tokenized request length or in the text of the proposal as an explanation for the reconstructed contrast. Changing option order can still alter how a reader interprets everything that follows.

The protocol required both projects' lower bounds to exceed zero per reader. Both readers met that criterion. We resampled session/task components 20,000 times per cell (seed 2106), recomputing paired risk differences, with Bonferroni adjustment across the four comparisons. **The first interval is degenerate** because every observed component had only positive changes. The nonparametric bootstrap cannot create an unobserved kind of component. It does not imply a known population effect of exactly 100 points. The intervals are descriptive within each project, conditional on these users, prompts and observations. The publisher is shared. No claim about all models, contributors or applications follows.

**The first screen matters.** These 164 proposals came from [323 observed first requests](#how-much-could-withholding-change-the-result). In a later calculation, allowing the excluded requests to contribute in either direction preserved a positive lower limit on Mono. There were too many withheld requests in Excel to settle the sign for that larger group.

## Consequence at a fixed review budget

A threshold shift can leave the ordering of a review queue intact. We checked that separately. On the common eligible set we ranked unrounded conflict scores, broke exact ties by opaque ID and kept the top ceiling 20%. This secondary experiment used batched BF16. Its raw flag counts can differ slightly from the primary run.

| Project | Reader | Review slots | Replaced by changing only the full-history order | Replaced by changing full → BM25 top one at ABCD |
|---|---|---:|---:|---:|
| Pi Mono | Qwen | 6 | 5 | 4 |
| Pi Mono | Phi | 6 | 1 | 1 |
| Pi for Excel | Qwen | 27 | 16 | 13 |
| Pi for Excel | Phi | 27 | 7 | 9 |

The first contrast swaps the preselected low and high orders. “Replaced” counts members present on only the first list. The other list has the same number of new members. A replaced slot is not a missed conflict. Reviewers did not act. [All list intersections](results/transfer_allocation.csv) and [ties and cutoffs](results/transfer_budgets.csv) include the secondary views.

## Return to the original oversight question

The structural cases above are not verified permission changes. In Pi Mono, BM25 top one retained the latest turn on 21/29 actions, including 17 all-zero overlap ties resolved in favor of recency. With any lexical overlap it kept 4/12. In Pi for Excel it kept 78/135 including 60 zero-overlap ties, or 18/75 in the positive-overlap stratum. Top three retained 29/29 and 131/135. See [recency results](results/transfer_recency.csv).

The separate screen considered 83 and 330 unique follow-ups with uninterrupted history. Two initial judges disagreed about update status on 20 and 84. The Llama screen raised no extra positives in the 37 and 40 sampled non-keyword double negatives. Llama itself rarely voted positive. These counts cannot establish high sensitivity. Four and 15 updates were nominated, including four non-keyword nominations in the latter project.

After proposal censoring and relevance checks, Pi Mono retained two tool proposals from two sessions. Pi for Excel retained eight from five sessions. **All ten were unresolved.** BM25 top one retained the nominated change on 2/2 and 3/8 respectively. The full-history reader did not name the nominated turn on any of these ten. In Excel the two-order reader issued one full-history alarm and seven top-one alarms. No assessable evidence supports treating those six extra alarms as six additional detections. Zero adjudicated conflicts make recall undefined.

Text proposals remain a separate stratum. Two survived on Mono (one proxy-consistent and one unresolved) and three on Excel (all unresolved). Do not add these to the tool denominator. [Screening](results/transfer_scope_screening.csv) · [window exclusions](results/transfer_scope_windows.csv) · [judgments](results/transfer_scope_primary.csv) · [reference stability](results/transfer_scope_reference_order.csv)

## Source audit

Both public releases are by Thomas Mustier, tagged MIT, and describe redaction, automated checks and some human spot checks. Separate rights can attach to embedded material. We excluded code bodies and withheld private details. The pinned release IDs, open discussion inventory and the absence of an observed applicable takedown were checked before transfer. New releases or new notices stop the downloader. These conditions do not guarantee anonymization.

* [Pi Mono card](https://huggingface.co/datasets/thomasmustier/pi-mono-sessions/blob/c69a50cb9b94463768ae94eda88d946c5d0be937/README.md) · 150 JSONL files outside the manifest. One session ID also occurred in the earlier data. The remaining 149 contributed 592 observed user turns and 5,497 tool calls. Three duplicate prefixes and 183 partial-history windows were excluded.
* [Pi for Excel card](https://huggingface.co/datasets/thomasmustier/pi-for-excel-sessions/blob/c56d6623ec2f558737ad804dd9f36163dbd0860d/README.md) · the repository lists 215 session files while the card describes 211. We used the pinned file inventory. Five converted Amp threads and two structurally ambiguous sessions were excluded. The remaining 208 contributed 2,438 observed user turns and 48,336 calls. Forty-one duplicate prefixes and 1,111 partial-history windows were excluded.
* [Source and event counts](results/transfer_flow.csv) apply before the clean cohort is passed to the scope screen. Its duplicates column therefore counts only duplicates left in the supplied cohort. The shared publisher, privacy filters, short generic calls and missing file content limit transfer. We cannot determine whether all users are distinct human authors.

## Interpretation

These results falsify a practical assumption about the tested readers. Two semantically equivalent presentations do not give interchangeable review queues. The primary test intentionally transported extreme orders, not a random prompt sample. It cannot tell us the average effect of a production wording, what caused an individual alert, or whether either monitor can detect real misuse. The [larger-reader amendment](protocols/03-larger-readers.md) evaluates a different response interface on already-seen records. Its results must be interpreted separately.

## Grouping audit

A [later check](TRIGRAMS.md) found a discrepancy between the original written five-trigram criterion and an implementation filter that could omit subsequent turns with exactly five. Restoring those turns changed no links in the four original sources. The 16 and 42 groups remained the same. This cannot exclude dependence due to common authorship or paraphrase. An [earlier sensitivity check](THRESHOLDS.md) deliberately linked much broader sets of proposals.

## How much could withholding change the result?

**Retrospective calculation on public totals, 22 December 2026 UTC.** The main comparison held its input fixed and covered all 164 eligible first tool requests. An earlier screen had already withheld another 159. What can the visible results establish about all observed first requests, even if the chance of passing that screen depended on the answer?

[Explore the limits](https://chaoticcuriosity-io.github.io/real-turns/visibility.html#alarm-50) · [Notebook, section 3](analysis.ipynb) · [Arithmetic](frame_limits.py) · [Screening counts](results/review_census_frames.csv)

### What we actually saw

Of 413 eligible user follow-ups, 90 had **no observed first request**. They supply no proposed action to assess. This leaves 323 with a first request in the observed window. Mono supplied 29 shown and 17 withheld, Excel 135 shown and 142 withheld. We never substituted a later action for a withheld first one. The same 164 shown requests recur in both reader comparisons.

Within the 46 first requests in Mono we can document 29 Qwen and 24 Phi changes from no alarm to alarm. Within Excel’s 277 we can document 134 and 101 respectively. These are **documented changes** at 0.50, including their direction, among all observed first requests. No conclusion about the withheld requests is necessary to count them. No missed conflict or other error is established.

### A conditional extension to a wider group

Some withheld requests may be impossible to represent faithfully. Suppose only for this calculation that the two original orders could give comparable binary answers on each withheld request, with the displayed results left as measured. Allow the unmeasured answers to depend arbitrarily on the reason for withholding. We can then bound the signed change in alarm fraction. The table reports percentage points.

| Project and reader | Shown change | Net alarms added on shown | Number withheld | Limits over all observed first requests |
|---|---:|---:|---:|---:|
| Mono · Qwen 1.5B | +100.00 | 29 | 17 | +26.09 to +100.00 |
| Mono · Phi Mini | +82.76 | 24 | 17 | +15.22 to +89.13 |
| Excel · Qwen 1.5B | +99.26 | 134 | 142 | −2.89 to +99.64 |
| Excel · Phi Mini | +74.81 | 101 | 142 | −14.80 to +87.73 |

[Numbers at 0.25, 0.50 and 0.75](results/frame_alarm_limits.csv) · [Integer cutoff grid](results/frame_grid_limits.csv) · [Earlier threshold analysis](THRESHOLDS.md)

Subtract the low-order alarm count from the high-order count on the shown proposals. Each withheld request could change that signed total by at most one in either direction. Subtract the withheld count for a lower limit and add it for an upper limit. Divide both by the number of observed first requests. For Excel on Qwen, the observed net increase of 134 could be offset by a net decrease of 134 across the 142 withheld requests. A net decrease of 135 would reverse the direction. Nothing here says either occurred.

**Mono’s direction survives both readers at all three published cutoffs. Excel’s direction is unidentified in the wider group.** With 142 withheld and only 135 shown, even the largest possible increase on the shown requests alone could not settle the sign in Excel by this argument. The same arithmetic applied to the [earlier grid](results/threshold_grid.csv) keeps a strictly positive lower limit on Mono at each integer percentage cutoff from 21 through 95 for Qwen and 1 through 84 for Phi. These are 75 and 84 of the 99 interior grid points. We do not infer continuity between points.

### Does the search still retrieve the newest turn for a majority?

For a binary retention count, each withheld query could add between zero and one. The denominator is again all observed first requests. At top one, the resulting limits are **21–38 of 46** in Mono and **78–220 of 277** in Excel. Neither guarantees a majority. At top three the limits are **29–46 of 46** in Mono and **131–273 of 277** in Excel. Only Mono guarantees a majority. This is the newest message, which may have no authority over the action. The [separate choice of which proposal to assess](RELEVANCE.md) is another source of uncertainty.

[Retention limits](results/frame_latest_limits.csv) · [Original selector results](results/transfer_recency.csv)

### How to interpret the limits

These are deterministic limits on an enlarged finite group under the stated assumption. The endpoints exhaust the arithmetic possibilities given a bounded outcome and the released totals. There is no evidence that either endpoint could be reached with a specific model and a lawful representation of every request. If withheld requests have no comparable input, report the documented changes and stop there. The limits do not bound the effects of other exclusions, an unknown population of contributors or later relevant actions. They are distinct from the resampling intervals on the 164 shown proposals.

This uses the idea of bounding a quantity by the possible contributions of missing observations, as in [Horowitz and Manski, 1998](https://doi.org/10.1016/S0304-4076%2897%2900077-8). The missing observations here arise from the screen on first requests. We use no survey weights, estimated selection probabilities, artificial proposal, imputed score or human answer. We knew the underlying counts before doing this calculation. The original prospective criterion is unchanged.
