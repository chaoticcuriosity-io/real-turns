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

The protocol required both projects' lower bounds to exceed zero per reader. Both readers met that criterion. We resampled session/task components 20,000 times per cell (seed 2106), recomputing paired risk differences, with Bonferroni adjustment across the four comparisons. **The first interval is degenerate** because every observed component had only positive changes. The nonparametric bootstrap cannot create an unobserved kind of component. It does not imply a known population effect of exactly 100 points. The intervals are descriptive within each project, conditional on these users, prompts and observations. The publisher is shared. No claim about all models, contributors or applications follows.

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
