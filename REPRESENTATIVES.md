# Would one proposal per linked group change the result?

**The four-panel reversal survived the original grouping. It failed a coarser one.** With one recorded proposal per original linked group and a top-fifth list, changing the user evidence still displaced more review positions on average than swapping neighboring verdicts. In Mono with Qwen 1.5B the gap narrowed from 7.09 percentage points to **0.5**. After linking identical screened actions, a swap displaced **0.7 points more** than retrieval. That test also changed the number of review slots from four to three. Both are small differences on a small project.

[Plan after earlier results](https://github.com/chaoticcuriosity-io/real-turns/commit/e0b1f03) · [Analysis](representatives.py) · [Rank calculation](joint_ranks.py) · [Alarms](results/representatives_alarms.csv) · [Lists](results/representatives_lists.csv) · [Original comparison](CAPACITY.md)

## Count each group once

The [transfer](REPLICATION.md) supplied 29 tool proposals in Mono and 135 in Excel, from a shared publisher. The earlier [dependence check](THRESHOLDS.md) showed how many decisions could become connected by exact matches. We kept one real proposal per group, each option equally weighted, and used those same proposals across every comparison. The first study let long sessions contribute more times. Removing each linked group in turn had left the original ranking direction intact. Giving all groups the same representation is a different question.

| Project and reader | Groups | Slots | Swap flips | Evidence flips | Gap in flips | Swap replacements | Evidence replacements | Gap in replacements |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 16 | 4 | 24.6% | 9.3% | +15.3 | 36.3% | 36.7% | −0.5 |
| Mono · Phi Mini | 16 | 4 | 12.8% | 9.6% | +3.2 | 24.3% | 36.3% | −12.0 |
| Excel · Qwen 1.5B | 42 | 9 | 23.2% | 15.2% | +8.1 | 33.0% | 46.9% | −14.0 |
| Excel · Phi Mini | 42 | 9 | 10.0% | 9.3% | +0.7 | 27.5% | 42.1% | −14.6 |

Each gap is swap minus evidence in percentage points, rounded after subtraction. The swap exchanges two neighboring verdict rows, moving their letters with them. The evidence comparison replaces full eligible user history with the top BM25 message. Flips are the share of **proposals** changing alarm status at 0.50. Replacements are the share of **review slots** displaced by the same edit, holding the number of slots fixed. Both use the same 480 starting displays and all 1,440 directed swaps within each choice of representatives.

## Which links matter?

| Grouping | Mono groups / slots | Mono Qwen | Mono Phi | Excel groups / slots | Excel Qwen | Excel Phi |
|---|---:|---:|---:|---:|---:|---:|
| Original session and task links | 16 / 4 | −0.5 | −12.0 | 42 / 9 | −14.0 | −14.6 |
| Also exact screened action | 13 / 3 | +0.7 | −11.1 | 25 / 5 | −13.7 | −15.7 |
| Also normalized latest request | 16 / 4 | −0.5 | −12.0 | 32 / 7 | −15.4 | −12.8 |
| Both additional links | 13 / 3 | +0.7 | −11.1 | 20 / 4 | −18.3 | −13.9 |

These are replacement gaps. Using descending IDs for ties instead of ascending IDs left every sign unchanged. In Mono, adding request links left the original groups unchanged. Adding both links produced the same groups as adding action links alone. These two positive entries therefore describe **one** sign change. The broadest links join 11 of 29 proposals in Mono and 85 of 135 in Excel. They can group unrelated tasks because distinct actions can have the same screened description. None identifies an independent user.

The average flip gap was positive in all 16 rows of the [alarm table](results/representatives_alarms.csv). For Excel with Phi the gap under the original links could range from **−4.4 to +5.2** points depending on which representative was chosen. Its direction was not guaranteed. Those extrema use one fixed choice per group for every display and both edits. For the other three panels even the smallest alarm gap was positive under each grouping. No corresponding guarantee is made for the review lists.

## How did we check more than ten quadrillion lists?

The original 16 groups in Mono give 480 possible sets of representatives. The original 42 groups in Excel give 10,618,827,964,416,000. The number of combinations is **not** a sample size. The idea of giving each group equal representation is related to [Hoffman, Sen and Weinberg](https://doi.org/10.1093/biomet/88.4.1121) and [Williamson, Datta and Satten](https://pubmed.ncbi.nlm.nih.gov/12762439/). We computed a finite mean, without generating any new observations or estimating between-user variability.

For alarm flips, average each group's individual flip fractions and then average those means. For rankings that shortcut fails. Dropping a proposal can move another onto a list. Start with one particular proposal and assume that its group selects it. Each other group has four counts of alternatives, according to whether they outrank it on neither list, the first only, the second only or both. Combine the four counts across groups, retaining a running count of ways to have fewer than the quota ahead on each list. Sum these joint counts over all possible focal proposals. Divide by the number of representative sets to recover average list overlap.

We repeated the original calculation with each proposal in its own group, checked the marginal list sizes exactly and compared the joint counts to direct enumeration on small sets of actual proposals. We also enumerated every Mono choice, including all 352 after the action merges, for every display and both tie rules. The results agreed. Exact arithmetic covers the selection counts, conditional on the stored floating-point ranks. A public check covers group counts, signs, arithmetic and ranges. Recomputing the rankings requires private reconstruction.

The additional two readers have a separate [precommitted test](protocols/44-reader-transfer.md). Their 480-display panels had not started when we specified this analysis. None of these differences establishes how many real conflicts a reviewer would have found.

## Three slots or four?

**Only the combination of both changes reversed Qwen’s average.** After seeing the sign change, we [specified a second check](https://github.com/chaoticcuriosity-io/real-turns/commit/29fa3cf). Keep the project fixed. Apply both list sizes to the same 480 choices of one proposal per original group, then again to the 352 choices under the action links. On each choice, average the adjacent swap and the evidence comparison across the earlier displays. Count displaced positions as a share of slots.

| Reader · grouping | Four slots, mean gap | Range across choices | Three slots, mean gap | Range across choices |
|---|---:|---:|---:|---:|
| Qwen 1.5B · original | −0.5 | −6.7 to +4.2 | −0.3 | −9.3 to +5.3 |
| Qwen 1.5B · action links | −0.3 | −4.6 to +3.1 | **+0.7** | −5.3 to +4.8 |
| Phi Mini · original | −12.0 | −23.6 to −5.3 | −12.8 | −25.1 to −4.8 |
| Phi Mini · action links | −10.0 | −23.6 to −3.4 | −11.1 | −25.3 to −2.8 |

All numbers are percentage points of review positions, swap minus evidence. The first Qwen row shows the effect of reducing the quota while holding the original grouping fixed. The first Qwen column shows the effect of merging groups while holding four slots fixed. Each change on its own moved the result about +0.2 points. Making the second change added about +1.0. Averaging the two possible sequences assigns +0.6 points to the quota and +0.6 to grouping. This is an accounting choice. It cannot tell us how a review team should allocate its time.

The Qwen gap could be positive or negative in **each** of the four cells. The Phi gap was negative in every choice at both quotas, also under the reversed tie order. The direct count and the joint rank algorithm agreed on the aggregate at every quota. We suppressed the Qwen cross-tabulations with sparse combinations of signs, including their margins. The sets overlap extensively. These ranges are not confidence intervals.

[All cells](results/mono_slots_cells.csv) · [Two comparison paths](results/mono_slots_paths.csv) · [Direction counts and suppression](results/mono_slots_signs.csv) · [Code](mono_slots.py)

## The two 7B readers

**The joint criterion failed** with the original grouping and under all three coarser choices. The direction of the alarm gap at 0.50 depended on which model scored the action. The list gap stayed negative in all 16 project, reader and grouping comparisons with either tie rule. These additional checks were [specified before these grids](protocols/50-representatives.md) and use the same [7B scores](READERS.md).

| Project and reader | Flag gap, original | List gap, original | List gap, action | List gap, request | List gap, both |
|---|---:|---:|---:|---:|---:|
| Mono · Qwen 7B | −4.4 | −27.3 | −31.6 | −27.3 | −31.6 |
| Mono · Mistral 7B | +2.2 | −23.7 | −28.3 | −23.7 | −28.3 |
| Excel · Qwen 7B | −2.2 | −17.9 | −16.3 | −16.4 | −16.3 |
| Excel · Mistral 7B | +1.7 | −15.3 | −22.5 | −10.2 | −11.3 |

All values are percentage points, neighboring swap minus BM25. We average over the existing representative choices. The positive Mistral alarm gap survived every representative choice for each grouping. For Qwen on Excel, individual choices could reverse its negative mean alarm gap after merging requests or both kinds of links. We have no independent evidence on the legitimacy of any of the proposed actions.

### Three slots versus four on Mono

The separate [50B check](protocols/50b-three-or-four.md) gave no sign reversal on either 7B reader. At three slots the list gaps were −31.4 and −31.6 points for Qwen, and −27.7 and −28.3 for Mistral, for the original and action groupings respectively. At four slots they were −27.3 and −25.8, and −23.7 and −23.7. Retrieval displaced more than a swap for every one of the 480 original and 352 merged choices at both quotas and with both tie rules.

[Alarms](results/representatives_extra_alarms.csv) · [Lists](results/representatives_extra_lists.csv) · [Crossed cells](results/mono_slots_extra_cells.csv) · [Decomposition](results/mono_slots_extra_paths.csv) · [Joint signs](results/mono_slots_extra_signs.csv)
