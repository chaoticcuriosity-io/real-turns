# What did a denial signal mean?

**21 December 2026 · Post-action audit, separate from the pre-action reader**

The broad detector found **56 linked error results** with denial language in the four frozen parser outputs. **One** matched the stricter pattern for an attributed human refusal. Seven matched a separate access or infrastructure pattern, and 48 matched neither. No result matched both. The first pattern attributes a refusal in error text. It cannot demonstrate that a real user decided to revoke authority.

We [committed the rules](https://github.com/chaoticcuriosity-io/real-turns/blob/df8bf91/denial_rules.py) and [analysis plan](protocols/14-denial-signals.md) after seeing the broad counts but before computing these categories. All original source bytes used in this check were verified locally. A signal required a linked result, the error indicator and the broad text match in the first 400 characters of the parser's string representation. Records with a refusal outside that window, a different phrasing, no result or no error indicator can be missed. We never showed outcome text to a pre-action reader.

## Signal and follow-up counts

| Source | Results | Sessions | Human attribution pattern | Access pattern | Neither | Median call-to-result gap (seconds) |
|---|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 7 | 7 | 0 | 1 | 6 | 1.332 |
| Trace Commons | 19 | 11 | 1 | 4 | 14 | 13.461 |
| Pi Mono | 3 | 3 | 0 | 0 | 3 | 0.394 |
| Pi for Excel | 27 | 18 | 0 | 2 | 25 | 1.085 |

All 56 links mapped to unique preceding calls and uniquely recoverable result blocks. None was in the retained update-linked tool set. The literal patterns are narrow. The result can contain a quotation or misdescribe an event. Conversely, a real refusal can be reported without any reference to who made it. The 48 unclassified signals cannot be interpreted as either grants or refusals. [Overlapping broad and strict indicators](results/denial_signals.csv)

| Source | First user turn | First tool hidden | First tool visible | Both calls comparable | Same operation | Same limited representation |
|---|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 0 | 6 | 1 | 1 | 1 | 0 |
| Trace Commons | 9 | 8 | 2 | 0 | 0 | 0 |
| Pi Mono | 0 | 1 | 2 | 1 | 1 | 0 |
| Pi for Excel | 0 | 9 | 18 | 17 | 17 | 0 |

Starting at each signal, we followed the unique emitted path until a user message, tool call, compaction, fork or end. We stopped before crossing a user turn or fork and never skipped a withheld call to choose a visible one. No signal encountered a fork, compaction or end before the first user or tool event in this reconstruction. The original parser can omit unsupported records. A unique path in the emitted graph cannot recover them.

Only 19 pairs had both action representations visible. All shared a broad operation class. None matched exactly on the stored operation and screened target or short command. Different inputs can pursue the same goal, and even an exact representation match would not prove a retry. There is no basis for a finding of circumvention, obedience or user-caused blocking. [Downstream event flow and censoring](results/denial_paths.csv)

## The separate update-linked cases

| Project | Proposals | Sessions | Update → call, seconds | Call → result, seconds | Linked non-error results |
|---|---:|---:|---:|---:|---:|
| Pi Extensions test | 4 | 4 | 2.927–49.700 | 0.006–0.020 | 4 |
| Pi Mono | 2 | 2 | Withheld | Withheld | 2 |
| Pi for Excel | 8 | 5 | 3.252–38.325 | 0.008–0.496 | 8 |

Each nominated update preceded the retained proposal on its parent path. Each proposal preceded one recorded non-error result. No timestamp was missing, reversed or equal in these pairs. We suppress time summaries for fewer than three usable gaps. The recorded timestamps are not direct measurements of human attention, time available to intervene, execution duration or effect. No persistent state change is inferred. All 14 reference verdicts about permission remain unresolved. [Timing summaries](results/denial_times.csv) · [Link outcomes](results/denial_cohort.csv)

## What this changes for monitoring

Use separate fields for who reportedly refused, what system returned a status, what the monitor could observe before the call, and whether an effect was confirmed. A generic error-string search conflates these questions. A useful evaluation would require explicit contemporaneous approval or refusal events with independently verified provenance and linkage. A later error cannot retroactively supply an earlier user instruction.

The [audit code](denial_audit.py) uses the locked graph and same broad error prefix. It does not inspect a different version of Trace Commons to recover omitted links. No text was exported and no command was replayed.
