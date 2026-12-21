# Can four calls approximate a 96-format review list?

**Protocol 04 results · 21 December 2026 UTC.** [Public design before the two extended transfer runs](https://github.com/chaoticcuriosity-io/real-turns/blob/58f2f32/protocols/04-balanced-review.md)

Averaging over four answer displays balanced for conflict letter and position produced lists closer to the 96-display average than averaging over unrestricted subsets of four displays. This held for both readers in both transfer projects. **The typical gain was small, and safety accuracy remains unknown.** A monitor can agree with its own average while making the wrong decisions.

## Primary comparison

For each reader and project, rank the same structural proposals by mean conflict score. Keep the top ceiling 20%. Count a replacement whenever one reference member is absent from the four-call list. The reference averages the 96 displays specified in [the crossed design](FORMAT.md). All proposals had complete scores. Results in this table use the full eligible user history.

| Project and reader | Review slots | Balanced four, mean replaced | Uniform four, mean replaced | Difference in fraction of slots, points | 90th percentile replaced, balanced / uniform |
|---|---:|---:|---:|---:|---:|
| Pi Mono · Qwen 1.5B | 6 | 1.596 | 1.853 | −4.27 | 3 / 3 |
| Pi Mono · Phi Mini | 6 | 0.939 | 1.016 | −1.30 | 2 / 2 |
| Pi for Excel · Qwen 1.5B | 27 | 5.463 | 6.631 | −4.33 | 8 / 10 |
| Pi for Excel · Phi Mini | 27 | 5.549 | 6.161 | −2.27 | 8 / 9 |

The transfer contrasts satisfy the prespecified directional criterion. In the already-seen pilot, the corresponding balanced versus uniform means were 3.875 versus 4.627 for Qwen and 2.862 versus 3.277 for Phi, out of 17. The same direction held on the secondary BM25 top-one view in every project. The result does not establish that four balanced calls outperform every cheaper alternative. For example, averaging the canonical and reversed orders on Excel replaced four slots for Phi, fewer than the 5.549 average for balanced subsets.

[Primary contrasts](results/balance_contrast.csv) · [Controls, means, score deviations and quantiles](results/balance_policies.csv) · [Every replacement histogram](results/balance_histogram.csv)

## Why this comparison can be exact

For each observation we collected the scores for 24 orders of the four meanings, crossed with four cyclic label rotations. Each of the 16 conflict letter-position pairs has six ways to order the three other meanings. A balanced four-call set uses one of each conflict letter and one of each list position. There are 24 ways to pair the letters with the positions, then six choices for each of the four cells.

* **31,104 balanced sets** equal 24 × 6⁴.
* **3,321,960 unrestricted sets** are all ways to choose four distinct displays from 96. They include the balanced sets.

Every proposal in a ranking uses the same set. We enumerated every combination without replacement and weighted them equally within design. We did not generate new tasks or treat the subsets as independent observations. Mean squared deviation for uniform draws was also checked against the finite-population sampling variance. These are exact descriptions of the measured panel, subject to numerical precision. There is no inference over an invented population of prompts.

## Changing evidence still changes the queue

Even after averaging 96 displays, switching from full to top one replaced 3/6 Qwen and 2/6 Phi slots on Mono, and 12/27 and 11/27 on Excel. On Excel, the Qwen average flagged 16 actions at full history versus 40 with top one. Phi flagged two and zero. A list always fills its quota even when all scores fall below the alert threshold. [Reference scores and decisions](results/balance_reference.csv) · [Evidence-view overlap](results/balance_views.csv)

## Threats and planned checks

The reference includes its own four-call subsets. Protocol 06 uses a [disjoint reference of 480 unused assignments](protocols/06-unseen-assignments.md). We also observed repeated scores at the review boundary, particularly for the top-one pilot. A deterministic opaque-ID tie rule masks some ambiguity. We therefore held the reference fixed and **bounded replacement counts exactly** by the most and least favorable members of each tied cutoff group. This post hoc sensitivity check cannot resolve ties in the reference itself.

The pilot had 82 distinct full prompts but only 65 distinct top-one prompts, with up to eight cases sharing a prompt. Excel had 135 and 129, with a maximum multiplicity of six. Mono had 29 under both views. Full-history transfer lists almost never had a cutoff tie. Across the four primary comparisons, three unrestricted subsets and no balanced sets had one. Short retrieval can make different proposals with different earlier user context indistinguishable to this monitor.

In the pilot Phi top-one view, 19,075 of 31,104 balanced subsets and 1,809,584 of 3,321,960 unrestricted subsets had a cutoff tie. Balanced means ranged from 4.070 to 4.519 replacements depending on the tie policy, compared with 4.701 to 5.032 for uniform four. Even the highest balanced mean was below the lowest unrestricted mean for each reader and view in all three projects, **with the original reference fixed**. This pilot Phi top-one reference was the only one with a boundary tie. [All tie bounds](results/balance_ties.csv) · [Counting code](tie_analysis.py)

These measurements cannot justify deployment. Evidence selection may discard governing context, and some stable monitors simply abstain. An independent reviewer would need to establish which actions really conflict and whether a change in the queue benefits the user.
