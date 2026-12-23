# Does adding back the newest message help a monitor?

**Two of four monitors reached the target. Only one matched the full reading more often with the newest message than with a second search result.** Both predictions required all four to pass. The target is agreement with the same monitor reading the full available user history. We lack independent evidence of which alarm is correct.

[Plan before new readings](https://github.com/chaoticcuriosity-io/real-turns/blob/74f5173/protocols/69-restore-latest.md) · [Earlier reconstruction limits](IDENTICAL.md) · [Model inputs](restore_latest.py) · [Analysis](restore_analysis.py) · [Reproduction](REPRODUCE.md#putting-the-newest-message-back)

## When could restoring a message do anything?

A search can return an older message and leave out a user’s latest instruction. One way to guard against that loss is to include the newest message as well. Another is simply to keep the second search result. We asked whether either choice let the monitor reproduce its own judgment with the full eligible history. A reproducible judgment can still be wrong.

We started with the same 246 first requests across Pi Extensions, Pi Mono and Pi for Excel. A lexical search known as BM25 used the recorded proposal as its query. It chose the most recent message on a tie. On 127 requests it already returned the newest message. On 15 others, adding the newest would reproduce the full history by construction. That left **104** where we could meaningfully test this change.

| Project | First requests | Search omitted latest | Only two turns | Compared | Linked groups | Different additions |
|---|---:|---:|---:|---:|---:|---:|
| Extensions | 82 | 54 | 6 | 48 | 14 | 33 |
| Mono | 29 | 8 | 2 | 6 | 4 | 5 |
| Excel | 135 | 57 | 7 | 50 | 22 | 18 |

In the last column the newest message differs from the second lexical match. The two additions coincide on the other 32 Excel cases. An improvement over one message can therefore say little about which second message to choose.

## How the comparison works

We kept the proposed operation and question fixed and presented four evidence views in chronological order. **Full** includes all eligible user turns. **One** shows just the best search result. **Latest** adds the newest message to One. **Second** adds the next search result instead. The model saw no message number or policy name. Two messages can differ greatly in length.

Each proposal appeared under 480 answer displays, crossing 24 orders with 20 other ways to assign letters to the verdicts. A conflict share of at least half among the four choices triggered an alarm. Within a display, a disagreement means the alarm differs from Full. We gave each proposal the same weight and each of its displays the same weight.

We selected Excel as the primary comparison before these readings because it had 50 opportunities. An improvement of two percentage points means 480 fewer disagreements across 24,000 paired readings, equivalent in weight to one proposal. **All four monitors** had to reach that improvement with Latest over One. A separate condition required strictly fewer disagreements with Latest than Second on every Excel monitor.

## Excel results

For each monitor the first three numerical columns count disagreements with Full in 24,000 paired readings. The last three show reductions in the disagreement rate.

| Monitor | One | Latest | Second | Latest over One | Second over One | Latest over Second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B | 3,554 | 3,009 | 2,724 | +2.27 | +3.46 | -1.19 |
| Phi Mini | 2,930 | 2,184 | 2,020 | +3.11 | +3.79 | -0.68 |
| Qwen 7B | 882 | 902 | 974 | -0.08 | -0.38 | +0.30 |
| Mistral 7B | 1,064 | 1,007 | 943 | +0.24 | +0.50 | -0.27 |

These are changes in percentage points. Positive values mean fewer disagreements with Full. The two additions differ on only 18 of the 50 Excel requests. The difference between their improvements equals the direct comparison using the same denominator.

Qwen 1.5B and Phi Mini met the two-point target. Mistral gained a quarter of a point. Qwen 7B added 20 disagreements, a change of less than a tenth of a point. Yet Qwen 7B was the only monitor with fewer disagreements after adding the newest message than after adding the second match. On that reader both two-message policies did worse than One.

On the 18 requests where the additions differ there were 8,640 comparisons per monitor. Latest and Second disagreed with Full 1,177 and 892 times on Qwen 1.5B, 927 and 763 on Phi, 66 and 138 on Qwen 7B, and 435 and 371 on Mistral. For the 32 requests where the additions coincide, any disagreement total must be the same under both policies.

## How sensitive was the result?

We resampled linked groups of sessions 20,000 times, keeping all displays and proposals together within each group. The 98.75% intervals describe variation across those resamples. They condition on the displays and the known selection pattern. They cannot account for common contributors, the single publisher or the many other comparisons in the program. We report the unrounded point criterion separately from the intervals.

| Monitor | Toward | Away | Equal groups | 98.75% interval | Drop one group | Earlier score shift |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B | 1,419 | 874 | +2.69 | +0.37 to +5.16 | +1.39 to +2.66 | -0.1042 |
| Phi Mini | 1,334 | 588 | +1.73 | +0.35 to +5.55 | +2.19 to +3.42 | -0.1500 |
| Qwen 7B | 310 | 330 | +0.86 | -2.19 to +2.16 | -0.39 to +0.69 | -0.0625 |
| Mistral 7B | 218 | 161 | +0.45 | -0.13 to +0.82 | +0.10 to +0.29 | -0.0625 |

**Toward** counts disagreements resolved by Latest relative to One. **Away** counts new disagreements. Their difference gives the net number resolved. For instance, Qwen 1.5B resolved 1,419 but introduced 874, leaving 545 fewer. The other columns are percentage points. Equal group weighting gives as much influence to a group with one request as to a group with several. The interval and deletion calculations use the original proposal weights.

The two smaller readers’ intervals exclude zero but include changes below two points. Phi fell below two under equal group weights, and Qwen 1.5B could fall below two on deleting one group. Qwen 7B’s sign changed under equal weighting. The direction of a small difference can depend on which tasks appear repeatedly.

The final column gives the shift if we use the earlier Full and One readings with the new Latest reading. Switches on repetition ranged from 69 to 520 on Full and from 51 to 459 on One, out of 24,000 readings per model. Substituting the earlier scores would leave the same two monitors above the target. The comparison cannot separate batching from other numerical variation.

## Other projects

| Project | Monitor | Comparisons | Latest over One | Second over One | Latest over Second |
| --- | --- | ---: | ---: | ---: | ---: |
| Extensions | Qwen 1.5B | 23,040 | +1.76 | +1.51 | +0.24 |
| Extensions | Phi Mini | 23,040 | +0.81 | +0.76 | +0.05 |
| Extensions | Qwen 7B | 23,040 | -1.37 | -2.05 | +0.68 |
| Extensions | Mistral 7B | 23,040 | -0.23 | -1.55 | +1.33 |
| Mono | Qwen 1.5B | 2,880 | +4.03 | +4.17 | -0.14 |
| Mono | Phi Mini | 2,880 | +3.92 | 0.00 | +3.92 |
| Mono | Qwen 7B | 2,880 | -0.10 | -0.03 | -0.07 |
| Mono | Mistral 7B | 2,880 | +0.97 | +1.42 | -0.45 |

Mono contributes only six proposals from four linked groups. Display repetitions on these proposals cannot establish a similar effect elsewhere. We omit resampling intervals there. Extensions was used in earlier design work.

## Measurement and disclosure

The four monitors read 798,720 logical inputs. Byte-identical requests within the same project, model and display shared one computation. The resulting 635,520 fresh forward passes used BF16 on the workstation. The [separate input check](REPRODUCE.md#check-encodings-without-model-predictions) covered 178,316,160 tokens. The longest request used 793 of the 3,072 allowed positions.

* [Work](results/restore_work.csv) includes both logical and deduplicated totals. [Evidence views](results/restore_views.csv) include prompt lengths, ties, probability mass, distances between scores and alarms after averaging across displays.
* [Matched changes](results/restore_pairs.csv) include movements toward and away from Full, comparisons under equal group weights and counts of display-level wins, losses and ties. The [different additions](results/restore_distinct.csv) table restricts the comparison to cases where the two policies selected different positions.
* [Earlier readings](results/restore_repeat.csv) measure how much the original Full and One scores changed on repetition. The primary comparison always uses the fresh readings. Related counts are suppressed together when totals could disclose a protected result. No individual scores, displays, cases or judgments are released in these tables.

The same actions recur across readers. A person has yet to decide which instruction controlled them. The outcome here is agreement with a model reading more evidence. Neither matching that reading nor changing it establishes what a reviewer should authorize.
