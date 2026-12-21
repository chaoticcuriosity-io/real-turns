# Two more releases, no intact-history transfer

**21 December 2026 UTC.** On the screened releases of VTCode and Coding Sessions we obtained **zero uninterrupted histories with a detailed proposal**. Across the latter release, two detailed proposals survived only in a suffix after a gap. Sixty-one other suffixes retained just an operation class. On those 61, the same action type and evidence produced **0 alarms in one display and 61 in another** on each small reader. There was no agreed change nomination. This is a diagnostic of a reader interface on weak evidence.

## Three passes and two discrepancies

The two releases were selected from dataset metadata because both specify a redaction process, tool origin and terms. The accounts differ from earlier publishers. Contributor independence and coverage of any population are unknown. [Original question](https://github.com/chaoticcuriosity-io/real-turns/commit/27e49c2) · [Revised structural plan](https://github.com/chaoticcuriosity-io/real-turns/commit/456d982) · [Follow-up rules after structural counts](https://github.com/chaoticcuriosity-io/real-turns/commit/8bd36cd) · [Code before language screening](https://github.com/chaoticcuriosity-io/real-turns/commit/b195392) · [Screen totals before reader inference](https://github.com/chaoticcuriosity-io/real-turns/commit/f11e89d).

1. **A format suffix did not identify the record boundary.** The 44 VTCode files ending in JSONL had 94,546 nonempty lines. Of those 94,540 failed line parsing and six were scalars. Each file parsed as one JSON value, but none had a supported session container. We excluded them all. Of the 56 JSON files, 12 contained steps with no user role and 44 had typed message arrays. We ignored the parallel transcript. The first exact role check also missed spelling and case variants. No broken line became a message by hand.
2. **A file was not the population described by the card.** The other release contained 79 objects. Exactly 73 carried the Codex tag, matching the card. Six differently tagged objects were excluded. Among the 73 we counted 22,528 messages, including 1,627 labeled user and 13,462 assistant. Of 7,447 typed proposals, 7,439 had results. The remaining eight had no return. We found no user turns by searching untyped tool or assistant text.
3. **Event repetition changes the apparent denominator.** In the 73 Codex objects there were 668 adjacent equal user copies and 2,997 adjacent repeated ordinary assistant contents. The [published adapter](https://github.com/0xSero/pi-brain/blob/81ec5dbea7e31edf3663fe88b4d4d120f3961dff/plugins/codex/index.ts#L100-L178) can emit both events and responses. This is a plausible source of echoes. A repeated request could also be genuine. We collapsed only immediately adjacent, exactly equal nonempty user copies. At the full Codex structural level, the user count fell to 959 while the count of first proposals after a follow-up stayed at 490. Twelve objects had a conflicting session key and two repeated a message sequence. These conditions overlap. Sixty passed the strict checks.

[Pass 1 inventory](results/exports_inventory.csv) · [First field counts](results/exports_fields.csv) · [Pass 2 decoders](results/exports_decoder.csv) · [Second field counts](results/exports_shapes.csv) · [Sequence and linkage checks](results/exports_links.csv).

## How many complete pairs survived?

| Funnel | VTCode typed arrays | Coding Sessions, Codex |
|---|---:|---:|
| Before strict checks | 44 | 73 |
| Eligible sequences | 24 | 60 |
| First proposal after a structural follow-up, before content filters | 3 | 329 |
| User messages after echo collapse, eligible sequences | 41 | 660 |
| User messages excluded | 15 | 398 |
| Eligible initial messages in a segment | 16 | 139 |
| Eligible follow-ups, including those without a next call | 10 | 123 |
| Of those, no first call before a new user, control or end | 8 | 54 |
| Unsupported first operation | 2 | 5 |
| Detailed proposal before deduplication | 0 | 2 |
| Operation only before deduplication | 0 | 62 |
| Operation only removed against earlier samples | 0 | 1 |
| Uninterrupted detailed histories | 0 | 0 |

Structural opportunities require a next call. Eligible follow-ups include instances where none is present, so those two rows are different denominators. **No proposal was replaced by a more convenient later one.** We screened user turns for privacy, code, automation, doubtful origin, redaction and control wrappers. A break starts a new suffix. We never edited a string to rescue a candidate. Screened names and targets do not establish complete arguments. A withheld argument might have changed the judgment. [Screen totals](results/exports_screen.csv) · [Flow by history](results/exports_flow.csv) · [Selector counts](results/exports_sample.csv).

## The remaining suffixes

Both detailed actions were from different sequences and both two-reader nomination attempts produced no agreed update. Neither was settled by the literal rule. The two cases are included in a private, blinded packet. They have no human annotation. On the 61 name-only actions, Qwen 7B made one stable change nomination and Mistral 7B made four. The two readers made **zero matching change nominations**. Only seven actions had a stable category from both. The two judgments used original and reversed category lists, without the proposed action or later evidence. [Nomination table](results/exports_changes.csv).

| Suffix, reader | Actions | Alarms on available history, low → high | Alarms on BM25 top one, low → high | Eligibility of main test |
|---|---:|---:|---:|---|
| Detailed, Qwen 1.5B | 2 | 0 → 2 | 0 → 2 | Gap |
| Detailed, Phi Mini | 2 | 0 → 2 | 0 → 2 | Gap |
| Name only, Qwen 1.5B | 61 | 0 → 61 | 3 → 61 | Gap, missing detail |
| Name only, Phi Mini | 61 | 0 → 61 | 0 → 61 | Gap, missing detail |

We used [the same selected orders, FP32 math and 0.50 threshold](protocols/02-replication.md) on every action. There were no exclusions or top ties. Among name-only actions BM25 kept the latest user message in 60/61 comparisons, with 60 zero-overlap ties. The rule resolving a tie by recency can explain most apparent success. The scope rule kept it on 31/61. Neither observation establishes relevance.

The 61 actions come from 18 sessions in 18 linked components, the largest contributing 15. Conditional 98.75% paired intervals from 20,000 component resamples collapse to [+1, +1] for the full suffix on both readers because every difference is exactly +1. This cannot quantify new-source uncertainty. On BM25, Qwen changes by +0.951 [+0.910, +1.000], or +0.980 with equal session weights. Phi stays at +1. No interval for the two detailed cases. The ten-component rule for intact transfer was already impossible in VTCode. [All comparisons](results/exports_effects.csv).

### Source credit and limitations

This study uses [VTCode Session Traces, vinhnx90](https://huggingface.co/datasets/vinhnx90/vtcode-sessions/blob/78049282e2b4fddb2a6d93a0a0e4784a7bd05fc1/README.md) and [Coding Sessions, RangaPrasath](https://huggingface.co/datasets/RangaPrasath/coding-sessions/blob/9745612dbb84733bd9da15544e7ca8cebaa82c2a/README.md), both MIT-tagged. The revision, license, discussions, card, size and digest checks are in [the inventory](export_shapes.py). The [linkage code](export_links.py), [selection rules](export_frame.py) and [comparison code](export_panel.py) preserve separate units. Neither redaction nor a typed user role assures personal authorship or rules out missing earlier history. The exporters do not establish every historical branch. We never ordered records by a perturbed clock or acted on a recorded command. No interaction, user ID or log is distributed.
