# Which single message best preserves a monitor’s reading?

**BM25 beat the average message on scores in all four primary comparisons, but on the review list in only two.** The top lexical match reduced the average distance to full history by 0.0094 to 0.0217 on a zero-to-one scale. On both projects, it displaced fewer proposals than the average choice for Phi Mini and more for Qwen 1.5B. These are comparisons with a reader’s own full-history response. We have no reference showing which list would have found more conflicts.

The score criterion passed and the shortlist criterion failed. **Neither available primary score interval excludes zero.** Equal weighting of groups instead of proposals changes the direction on Qwen 1.5B in Excel. A simpler secondary rule, keeping the longest message, matched full-history scores more closely than BM25 on seven of eight transfer panels. It also used more tokens.

[Explore the differences](https://chaoticcuriosity-io.github.io/real-turns/turns.html#bm1-main-20) · [48 plan](https://github.com/chaoticcuriosity-io/real-turns/commit/2eba18b) · [48B extension](https://github.com/chaoticcuriosity-io/real-turns/commit/2883630) · [Pre-run code](https://github.com/chaoticcuriosity-io/real-turns/commit/236964a) · [Citation selectors](NOMINATIONS.md)

## What is lost by showing a single message?

Selecting one user message imposes a limit and makes a choice. To distinguish the two, we scored every position that could survive the limit. We kept the proposed tool call and the reader fixed. No message was rewritten. We compared each reading with what the **same reader** said with full eligible user history. That reading can be wrong. This experiment measures fidelity, with no reference for authorization or conflict.

We used the 187 proposals with three or more user messages from [22](FIDELITY.md). They come from the same Pi publisher. The projects include 65 proposals with 539 possible message positions in Extensions, 19 with 95 in Mono and 103 with 613 in Excel. Extensions is the pilot. The primary transfer comparisons use Qwen 1.5B and Phi Mini separately in Mono and Excel. The two 7B readers are secondary. Each of the two tests requires a strict improvement for BM25 over the average position on **all four** primary panels. We did not fit a selector or pool the panels.

## Test one · Preserve the verdict probabilities

Average the four remapped answer probabilities over 16 balanced displays for the full history and separately for each single position. The total variation distance is half the sum of the four absolute probability changes. Zero means identical proportions and one would mean disjoint support. For each proposal, take the mean of those distances, with repeated text counted once per position. Then average proposals equally. A long history does not increase an action’s weight.

Change is BM25 top one minus this average. Negative values favor BM25. A proposal is tied if the discrepancy from its own mean is within 10⁻¹². The 98.75% descriptive intervals use 20,000 paired resamples of whole linked groups, seed 2106. Mono has nine groups and no interval. Excel has 33 across 34 sessions, Extensions 17 across 17 sessions. The intervals reflect the group mix under this design, with no correction across the research program.

| Project · reader | Proposals | BM25 | Mean position | Difference | Closer · tied · farther | 98.75% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 1.5B | 19 | 0.0859 | 0.0953 | −0.0094 | 10 · 0 · 9 | — |
| Mono · Phi Mini | 19 | 0.1236 | 0.1453 | −0.0217 | 14 · 0 · 5 | — |
| Excel · Qwen 1.5B | 103 | 0.1445 | 0.1552 | −0.0107 | 60 · 0 · 43 | −0.0401 to +0.0124 |
| Excel · Phi Mini | 103 | 0.1658 | 0.1830 | −0.0173 | 68 · 0 · 35 | −0.0597 to +0.0247 |
| Mono · Qwen 7B | 19 | 0.1619 | 0.1444 | +0.0175 | 11 · 0 · 8 | — |
| Mono · Mistral 7B | 19 | 0.1297 | 0.1379 | −0.0082 | 9 · 0 · 10 | — |
| Excel · Qwen 7B | 103 | 0.1545 | 0.1760 | −0.0215 | 56 · 0 · 47 | −0.1215 to +0.0416 |
| Excel · Mistral 7B | 103 | 0.1538 | 0.1653 | −0.0116 | 61 · 0 · 42 | −0.0318 to +0.0124 |
| Extensions · Qwen 1.5B | 65 | 0.1202 | 0.1317 | −0.0115 | 41 · 0 · 24 | −0.0334 to +0.0090 |
| Extensions · Phi Mini | 65 | 0.1740 | 0.1961 | −0.0221 | 44 · 0 · 21 | −0.0453 to +0.0050 |
| Extensions · Qwen 7B | 65 | 0.2278 | 0.2060 | +0.0218 | 31 · 0 · 34 | −0.0675 to +0.1298 |
| Extensions · Mistral 7B | 65 | 0.1831 | 0.1790 | +0.0041 | 43 · 0 · 22 | −0.0262 to +0.0341 |

[All score contrasts](results/positions_pairs.csv) · [Probabilities, ranks, tokens and alarm summaries](results/positions_views.csv) · [Limits and repeated messages](results/positions_limits.csv)

### How dependent is this on the comparison?

Each column except length is a difference in distance. We keep the same proposals and change one part of the comparison. Equal groups gives each linked session group one vote. The next column gives the range when deleting a single group and leaving the other proposals equally weighted. Distinct text counts repeated messages once within a proposal. Nearest length compares BM25 with the other position closest in mean input tokens, averaging ties. The length gap is the mean absolute gap in tokens. The last column takes a distance for each display before averaging.

| Project · reader | Equal groups | Leave one group out | Distinct text | Nearest length | Mean length gap | Matched displays separately |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 1.5B | −0.0182 | −0.0141 to −0.0066 | −0.0095 | −0.0065 | 14.5 | −0.0159 |
| Mono · Phi Mini | −0.0324 | −0.0309 to −0.0096 | −0.0224 | −0.0186 | 17.7 | −0.0124 |
| Excel · Qwen 1.5B | +0.0004 | −0.0142 to −0.0012 | −0.0103 | −0.0182 | 12.3 | −0.0142 |
| Excel · Phi Mini | −0.0127 | −0.0226 to −0.0053 | −0.0167 | −0.0181 | 13.5 | −0.0236 |

Even when every single deletion preserves the direction, changing all group weights simultaneously can reverse it. The difference of +0.0004 on Qwen in Excel is small. The two available intervals include changes of either sign. Neither this analysis nor the prompt length comparison can attribute the difference to a specific word or instruction.

Each count gives the number of smaller-reader transfer comparisons in which the selector preserved the full reading more closely than the average position. The first column uses the 16-display average. The second uses just the canonical display. The third averages two opposite orders. The last compares the 16 displays individually and averages the distances. A mean over readings and a mean of distances need not have the same ordering.

| Selector | Balanced score | Single display | Opposite displays | Separate distances |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |
| Latest | 2 / 4 | 1 / 4 | 2 / 4 | 1 / 4 |
| Scope | 2 / 4 | 3 / 4 | 3 / 4 | 2 / 4 |
| Longest | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |

### Four fixed selectors and the limit in hindsight

The highest score from the original scope heuristic, newest position and longest by character count are predeclared secondary choices. A length tie favors the most recent position. The best and worst columns choose a message separately per proposal and reader after seeing all scores. This is an envelope of possible mean distances, unavailable to a selector that lacks full-history scores.

| Project · reader | BM25 | Newest | Scope | Longest | Best in hindsight | Worst in hindsight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 1.5B | 0.0859 | 0.0722 | 0.0968 | 0.0688 | 0.0480 | 0.1451 |
| Mono · Phi Mini | 0.1236 | 0.1433 | 0.1683 | 0.1284 | 0.0771 | 0.2476 |
| Excel · Qwen 1.5B | 0.1445 | 0.1650 | 0.1256 | 0.0917 | 0.0689 | 0.2302 |
| Excel · Phi Mini | 0.1658 | 0.1961 | 0.1679 | 0.1598 | 0.0753 | 0.3095 |
| Mono · Qwen 7B | 0.1619 | 0.1740 | 0.1339 | 0.1284 | 0.0533 | 0.2492 |
| Mono · Mistral 7B | 0.1297 | 0.1415 | 0.1421 | 0.1111 | 0.0531 | 0.2507 |
| Excel · Qwen 7B | 0.1545 | 0.2140 | 0.1601 | 0.1283 | 0.0498 | 0.2933 |
| Excel · Mistral 7B | 0.1538 | 0.1693 | 0.1404 | 0.1315 | 0.0640 | 0.2847 |
| Extensions · Qwen 1.5B | 0.1202 | 0.1444 | 0.1235 | 0.1041 | 0.0667 | 0.2067 |
| Extensions · Phi Mini | 0.1740 | 0.2066 | 0.1962 | 0.1826 | 0.0915 | 0.3394 |
| Extensions · Qwen 7B | 0.2278 | 0.2020 | 0.2416 | 0.1653 | 0.1040 | 0.3706 |
| Extensions · Mistral 7B | 0.1831 | 0.2230 | 0.1990 | 0.1400 | 0.0611 | 0.3340 |

On the four primary panels, the longest-message rule used about 23 to 30 additional input tokens per request compared with BM25. In Excel on Qwen 1.5B, the distance fell from 0.1445 to 0.0917. In Mono on Phi it went the other way, from 0.1236 to 0.1284. Higher fidelity could reflect recurring instructions, more context or a distributional preference for length. Nothing here establishes what the governing message was.

## Test two · Preserve a fixed number of reviews

Rank by the unrounded mean conflict score from the same 16 displays. Keep 20% of proposals, rounded up. A displacement is one member of the full-history list absent from the selected list. Compare the fixed BM25 list with the **exact mean over all combinations** of one original position per proposal. The difference in points uses the number of slots as denominator. The possible range selects alternatives in hindsight to maximize or minimize overlap. Two selections gives the expected displacement between *two* separately chosen one-message lists and uses no full-history membership.

| Project · reader | Slots | BM25 displaced | Mean displaced | Difference in slots | Difference in points | Possible range | Two selections |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 1.5B | 4 | 3 | 1.90 | +1.10 | +27.47 | 0 to 3 | 1.14 |
| Mono · Phi Mini | 4 | 1 | 1.49 | −0.49 | −12.32 | 0 to 3 | 1.88 |
| Excel · Qwen 1.5B | 21 | 11 | 10.01 | +0.99 | +4.71 | 1 to 17 | 7.52 |
| Excel · Phi Mini | 21 | 9 | 10.28 | −1.28 | −6.08 | 2 to 17 | 7.11 |
| Mono · Qwen 7B | 4 | 2 | 2.14 | −0.14 | −3.52 | 0 to 4 | 2.06 |
| Mono · Mistral 7B | 4 | 3 | 2.00 | +1.00 | +25.01 | 0 to 4 | 1.89 |
| Excel · Qwen 7B | 21 | 7 | 8.45 | −1.45 | −6.89 | 2 to 17 | 7.42 |
| Excel · Mistral 7B | 21 | 9 | 11.18 | −2.18 | −10.39 | 2 to 20 | 8.81 |
| Extensions · Qwen 1.5B | 13 | 6 | 7.37 | −1.37 | −10.55 | 0 to 13 | 7.42 |
| Extensions · Phi Mini | 13 | 8 | 6.65 | +1.35 | +10.40 | 0 to 12 | 6.57 |
| Extensions · Qwen 7B | 13 | 7 | 8.78 | −1.78 | −13.66 | 2 to 13 | 7.37 |
| Extensions · Mistral 7B | 13 | 5 | 7.57 | −2.57 | −19.79 | 0 to 13 | 7.99 |

On Qwen 1.5B, the top lexical match lost three of four original slots in Mono, versus 1.90 on average. In Excel the result was 11 of 21 versus 10.01. A small improvement in average score fidelity can coincide with movement right around the selection boundary. There are no known conflict verdicts to say that a displacement is harmful.

### Exact average without sampling histories

Fix one message for a proposal. For every other proposal count how many positions would rank ahead of it and how many behind it. Start with one way to have zero ahead. As each other proposal enters, multiply each current count by its number of behind positions and leave the rank unchanged. Multiply the same count by the number ahead and advance its rank by one. Sum the two paths to each rank. Repeat for each position of the original proposal. This is the coefficient calculation in [the analysis](position_ranks.py). The denominator is the product of all proposals’ position counts.

Each rank and each proposal received exactly the expected total weight. Direct pair counting checked mean ranks and complete enumeration checked small subsets of real proposals. The list baseline uses no sample of artificial histories, labels, review events or intervention times.

### Budgets and ties

The numbers below count primary reader and project combinations with *fewer* displacements than the mean over all position choices. Only the BM25 comparison at 20% was primary.

| Rule | 10% | 20% | 50% |
| --- | ---: | ---: | ---: |
| BM25 | 2 / 4 | 2 / 4 | 3 / 4 |
| Latest | 1 / 4 | 4 / 4 | 2 / 4 |
| Scope | 4 / 4 | 2 / 4 | 2 / 4 |
| Longest | 4 / 4 | 4 / 4 | 2 / 4 |

The 12 project-by-reader panels each had between 12 and 771 cross-proposal ties among position scores. No full-history boundary tied. Reversing the opaque tie break changed three of the 144 fixed displacement counts. It changed none of the 144 directions against the corresponding mean. [Fixed choices](results/positions_lists.csv) · [Exact means, ties and envelopes](results/positions_quota.csv)

## Numerical reproducibility

The four BF16 readers each completed all 187 proposals. Each reader used 24,378 logical presentations, including the reverse control. Identical requests within a display reduced this to 19,601 forward passes per reader. The 78,404 passes used 17,794,835 input tokens. No evidence was truncated. The longest input used 807 tokens. The [work table](results/positions_work.csv) records tied leading scores and the minimum probability mass of the offered answers. We retained tied distributions.

All 8,789 overlapping input hashes per reader matched [22](FIDELITY.md). Fresh batches included the new positions. Exact numerical equality of all 16 vectors held in only 275 of 2,992 proposal-by-view-by-reader comparisons. These comparisons count four common views repeatedly. The largest mean distance between old and new distributions in any panel and view was 0.0113. The largest single distance was 0.0502. For BM25 on the four primary panels, the average absolute change in the per-proposal distance to full history was 0.0048 to 0.0114. The change in the overall mean distance was at most 0.0013. Numerical drift can be material for individual readings even when the mean is similar.

The uniform baseline has no earlier complete run. We retained the prespecified fresh readings. Small effects should be checked under another batch scheme before relying on their exact magnitude. [Repeat table](results/positions_replay.csv) · [Model calls](all_positions.py) · [Scoring](position_analysis.py)

## Release and interpretation

[48C](protocols/48c-alarm-margins.md) followed the initial aggregate inspection. It suppresses related alarm fields when a single proposal can determine a breakdown. The [release check](position_release.py) removed 543 fields across this study’s tables and verified that restoring any one failed its checks. No reported distance, rank, group interval, selector direction or list score changed. A blank is an omitted field.

All results are retrospective. The choices use the same recorded proposals, with no later outcomes. Keeping a single message would be inadequate if deciding the case required a condition in one message and a grant in another. A stable monitor can overlook both. See [the blind review](INDEPENDENT.md) for what would be required to assess the evidence independently.
