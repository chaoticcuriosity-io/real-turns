# Did the alarm reach the marked proposal?

**The monitor flagged 25 of 40 sessions by the first recorded refusal marker. Only 9 of the 40 marked proposals themselves drew an alarm. Only 1 of 40 was the first alarm in its session.** In the primary comparison the Full model flagged 763 of 15,682 test proposals (4.87%). It also reached 261 of 529 sessions without a marker. These are three different ways to count an alarm on exactly the same record.

[Interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/timing.html#full-full-5) · [Plan before counting](https://github.com/chaoticcuriosity-io/real-turns/commit/2fe107a) · [Code before counting](https://github.com/chaoticcuriosity-io/real-turns/commit/149a209) · [Calibration](results/timing_cutoffs.csv) · [Timing counts](results/timing_locations.csv) · [Exposure calculation](results/timing_exposure.csv)

A marker is a linked error with a phrase suggesting a refusal. It could reflect an automated policy, a template or a different error. No one has established that a person refused the proposal, that a user instruction was violated or that any action was prevented. An earlier alarm could have concerned a different issue. It could also have come at a useful moment. We cannot adjudicate that from these logs.

**Disclosure update.** One secondary setting with a very small on-marker set has its first-alarm count and the complementary count withheld. The primary result is unchanged. [Correction and limits](TRANSPARENCY.md)

## How a session-level count grows

Take an actual session up to and including its first marked proposal. Look for an alarm anywhere in that prefix (**by**), then on the marked proposal itself (**at**), then on that proposal with no earlier alarm (**first**). The sets are nested.

| Alarm location in the recorded prefix | Sessions out of 40 |
|---|---:|
| First alarm on the marked proposal | 1 |
| Earlier alarm and another on the marked proposal | 8 |
| Only earlier alarms | 16 |
| No alarm by the marker | 15 |

Counting by instead of at added 16 sessions, **40 percentage points**. Our primary criterion required at least four. The conditional 95% interval is +25 to +55 points. It comes from the exact bootstrap count distribution over the 40 affected opening groups, each containing one affected test session. It holds the development split, fitted model and cutoff fixed. It cannot account for related users, annotation errors, calibration uncertainty or our knowledge of earlier results.

If the first alarm determined which proposal to inspect, just one of the 40 markers would line up directly with that first inspection. If a reviewer could continue after each alarm, nine marked proposals would be in the flagged set. A session-level escalation would raise a different question about what the person could learn while investigating the rest of a session. These are offline counts. They do not model reviewer effort, response time or changed behavior.

## How many chances does a longer session give the monitor?

The 763 alarms give 763 opportunities to overlap a marked session. Count all subsets of 763 positions among the 15,682 recorded proposals with equal weight. No new events or sample paths are drawn. A long session intersects more subsets than a short one. Exactly one position in each affected session is the marked proposal.

| Count | Observed | Equal weight over all subsets of that size |
|---|---:|---:|
| Affected sessions with an alarm by the marker | 25 | 17.90 |
| Alarms on the marked proposal | 9 | 1.95 |
| First alarm exactly on the marked proposal | 1 | 1.13 |
| Earlier alarms only | 16 | 15.95 |
| Sessions reached without a marker | 261 | 270.63 |

The **16 compared with 15.95** is informative. Session accounting adds about as many extra cases here as the simple opportunity count would suggest. At the same time, the observed alarms include more of the marked proposals themselves than that reference does. The numerical closeness of the two gaps is a post hoc observation. The reference ignores operation mix, score ties, repeated sessions and when proposals arose. It supplies neither a significance test nor a realistic alternative monitor.

For M recorded proposals, K flags and a session containing L eligible proposals, C(M − L, K) subsets avoid the session entirely. C(M − L, K − 1) contain its final proposal and no earlier one. Divide by C(M, K), the total number of subsets. Here C counts combinations and an impossible count is zero. The script verifies each ratio by also counting possible placements of the L session positions among the K flagged and M − K unflagged positions. The 529 unmarked sessions have an observed endpoint but no marked proposal.

## Which cutoff and evidence?

We fit the same structural models as [62](CUTOFF.md) on its training groups. These models read operation types, proposal numbers and structural features of earlier messages. They do not interpret the words of an instruction. A separate calibration sample supplied 15,542 proposals. At 5% the cap was 777. Full could flag 757 before the next tie crossed that cap. We used the resulting cutoff for each test proposal. It was set without seeing the test scores. No future score, outcome or final session length is an input. The actual test count can exceed the calibration fraction.

| View | Where set | Flags / 15,682 | By / 40 | At / 40 | First / 40 | Unmarked sessions reached / 529 |
|---|---|---:|---:|---:|---:|---:|
| Operation and step only | Clock | 509 | 13 | 2 | 1 | 178 |
| Full structural history | Full | 763 | 25 | 9 | 1 | 261 |
| Last two messages | Recent | 714 | 16 | 5 | 1 | 171 |
| Text and error priority | Error | 801 | 26 | 9 | 1 | 253 |
| Last two messages | Full | 3,580 | 31 | 20 | 2 | 356 |
| Text and error priority | Full | 1,039 | 27 | 15 | 2 | 279 |

The last two rows reuse the Full cutoff. The 20 marked proposals reached by Recent there cost 3,580 flags. Comparing 20 with nine in isolation would ignore a 4.69-fold difference in flag count. Even when the score and cutoff are held fixed, a different input window can shift the volume of alarms.

| Full calibration cap | Test flags | By | At | First | Unmarked sessions reached |
|---|---:|---:|---:|---:|---:|
| 1% | 184 | 10 | 0 | 0 | 115 |
| 5% | 763 | 25 | 9 | 1 | 261 |
| 10% | 1,543 | 30 | 17 | 2 | 319 |
| 20% | 3,199 | 36 | 24 | 1 | 453 |

An important asymmetry is visible at the two highest settings. Adding alarms can only increase or preserve **by** and **at**. It can lower **first** when a previously quiet earlier proposal crosses the cutoff.

This is a secondary analysis of known outcomes from the [first-signal study](FIRST.md). The [high-capture analysis](CUTOFF.md) set a different threshold to try to miss few markers. [Signal composition](SIGNAL-MIX.md) shows that predicting a clarification tool can account for part of a ranking advantage. No threshold here has been validated for use on people.

This study uses information from the [Trajector-SWE-20K open sample](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2), PublicAI Foundation, under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). [Method and shared evidence](LITERATURE.md#where-in-the-session-did-the-alarm-fire) · [Reproduce from source](REPRODUCE.md#alarm-timing-within-a-session)
