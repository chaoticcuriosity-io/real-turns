# A different citation can leave the same policy ahead

**Moving the answer codes changed 68 of 187 Qwen responses and 70 of 187 Llama responses. It did not reverse the winner of any of the six two-message comparisons.** One tie became a win. In the pilot, the two judges favored opposite policies under both assignments. This is an analysis of already collected model citations. There is no verified correct policy.

[Analysis commitment](protocols/38-label-dependence.md) · [Code](label_effects.py) · [Response changes](results/labels_changes.csv) · [All policy hits](results/labels_coverage.csv) · [Paired changes](results/labels_shifts.csv)

## Hold the evidence fixed

Use the [same 187 tool proposals](GOVERNING.md) with at least three eligible user turns. Treat one model’s answer to the governing question as a proposed reference. For every proposal reserve two slots for messages. Fill them with either the two highest lexical matches, or the newest message plus the highest ranked other match. Both views keep original messages in time order. A policy scores one hit only when the judge names a message the policy kept. Neither “none” nor “unclear” earns a hit. Both are part of the denominator. No response was invalid here.

The number below is the net hit advantage of saving a place for the newest message, across all proposals. Positive favors that policy. Each proposal is evaluated under both assignments of arbitrary two-digit codes. The last column divides the **change** in net hits by all proposals, in percentage points. Intervals are descriptive 95% intervals from 5,000 paired resamples of linked groups. Mono has only nine groups.

| Project and judge | Proposals | Specific references, original → moved | Original net | Moved net | Identical repeat net | Change in points [95% interval] |
|---|---:|---:|---:|---:|---:|---|
| Pilot · Qwen 32B | 65 | 38 → 41 | +7 | +7 | +5 | 0.00 [−5.13, +3.90] |
| Mono · Qwen 32B | 19 | 10 → 12 | +2 | +1 | +2 | −5.26 |
| Excel · Qwen 32B | 103 | 40 → 42 | +2 | +2 | Withheld | 0.00 [0, 0] |
| Pilot · Llama 70B | 65 | 40 → 36 | −3 | −1 | −2 | +3.08 [−3.08, +11.63] |
| Mono · Llama 70B | 19 | 7 → 7 | +2 | +2 | Withheld | 0.00 |
| Excel · Llama 70B | 103 | 38 → 44 | 0 | +2 | 0 | +1.94 [0, +4.27] |

Only 56/187 selections differ. A citation change cannot affect the relative score anywhere else. Even when the selections differ, changing one citation to another may have no effect. Six pilot Qwen cases changed their relative contribution and canceled exactly. In Excel, 42 Qwen answers changed without changing a single two-place relative contribution. Identical requests can also differ on this inference service. Results that could isolate a single changed repeat are withheld.

## Was the reader just repeating the code?

| Reader | Changes of meaning | Same code among changes | Different messages | Citation gained or lost | None ↔ unclear |
|---|---:|---:|---:|---:|---:|
| Qwen 32B | 68 | 25 | 8 | 29 | 31 |
| Llama 70B | 70 | 23 | 10 | 26 | 34 |

The three rightmost columns partition the changes. The same-code column overlaps them. The rotation deliberately gives every code a different meaning. Reusing the old code accounts for some changes and cannot account for most of them. No internal explanation follows from this comparison. In particular, a change between two non-citations counts as a different judgment even though neither policy can score.

## A reversal at one slot

In the secondary test, latest alone versus lexical top one reversed **once in six**. On Excel, original Qwen citations gave latest 22 hits and lexical 20 among 40 specific nominations. After moving the codes, latest scored 19 and lexical 20 among 42. The signed change was −3/103, or −2.91 points [−8.20, +2.38]. The shift summed to zero over the 32 proposals receiving a citation both times. All three net hits came from a change in **which proposals got a citation**. This illustrates why restricting evaluation to whichever examples a judge resolves can be misleading even when the judge and proposals stay fixed.

## How much could the missing evidence matter?

Holding all specific nominations fixed, allow an unresolved reference to favor either policy wherever the two sets differ. All twelve two-message ranges under the original and moved codes include zero. For instance, the original pilot Qwen gap of +7 can range from −1 to +15, and the original Llama gap of −3 from −13 to +7. These are bounds on a single-message target. They do not cover errors in the fixed nominations or the need for multiple conditions. See the [blind review design](COVERAGE_AUDIT.md) for a way to judge the 56 consequential disagreements without a model reference.
