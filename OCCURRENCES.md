# What a reviewer sees of a tool request

**In Pi for Excel, 683 eligible tool calls became 578 distinct displays across 135 windows.** We found repeated displays in 32 windows. Separately, 43 of the 135 first requests had an argument field the reviewer could not see. Neither count tells us how often a person would judge the wrong request.

[Plan fixed before counting](https://github.com/chaoticcuriosity-io/real-turns/blob/f089ce9/protocols/74a-request-displays.md) · [Figure](https://chaoticcuriosity-io.github.io/real-turns/paths.html#display-audit) · [Decoder](occurrence_audit.py) · [Reproduction](REPRODUCE.md#check-displayed-content-and-recorded-occurrences) · [Earlier proposal ranges](RELEVANCE.md)

## Two losses of information

An offline reviewer sees a screened operation with a file target, search pattern or short command. That may suffice to assess a restriction on a particular target. Assessing what was written might require more. The reviewer also sees each distinct displayed string once within a window. Another call to the same target can display identically. The earlier [study on identical inputs](IDENTICAL.md) asked about different histories yielding the same retrieved prompt. Here the user history stays fixed.

We asked two questions about each visible window.

* **Does a display recur?** Count every eligible request even if it looks identical to one seen earlier in the window. Do not assume that a repeated display is a retry or that two underlying operations differ.
* **Does the first request omit a field?** Check whether its recorded argument object has an additional field beyond the one used to render the target or command. This counts a field even if its value is empty, redundant or irrelevant. It does not detect missing context or changes within a displayed field. The check uses the argument count and the displayed value. It does not compare hidden values.

### What we observed

| Project and measure | Windows | Fraction | Group average | Delete one group | 95% interval |
|---|---:|---:|---:|---:|---:|
| Mono · repeated display | 7 / 29 | 24.1% | 10.0% | 16.7–25.9% | 0.0–38.9% |
| Excel · repeated display | 32 / 135 | 23.7% | 22.1% | 21.9–25.0% | 15.6–32.2% |
| Mono · first request omits a field | 7 / 29 | 24.1% | 23.1% | 17.4–25.9% | 8.0–39.3% |
| Excel · first request omits a field | 43 / 135 | 31.9% | 32.9% | 27.6–34.4% | 19.5–46.9% |

[Window estimates](results/occurrence_windows.csv) · [Call totals and limits](results/occurrence_totals.csv)

The two Mono counts happen to be equal. They need not involve the same windows. The change from 24.1% to 10.0% shows how strongly larger linked groups affect the repeat estimate. We gave each window equal weight in the first fraction and each linked group equal weight in the second. The deletion range uses the window fraction after removing one group at a time. The interval uses 5,000 resamples of the 16 Mono or 42 Excel groups, including all windows in each draw. It describes the window fraction under that resampling rule, conditional on observing these groups and passing the source filters.

On Excel, the additional 105 occurrences are 15.4% of the 683 eligible calls in the observed windows. This measures how often keeping just the first instance removes an occurrence. The 32 of 135 measure instead counts windows affected at least once. Those denominators answer different questions. The Mono occurrence total, and both projects’ linked breakdowns for earlier repetitions, any omissions and losing an option at a cap of eight calls, are withheld under the [small-group rules](protocols/74a-request-displays.md#disclosure-and-failure). Blanks are unknown to the reader.

## What changes for the safety question?

The earlier retrieval range uses a deterministic search on the displayed request and the user history. Repeating an identical query on that history cannot change whether **some** or **all** candidates retrieve the latest message. We checked that removing repeats alone preserved the set of queries in every window. This conclusion is specific to the existing stopping rule. Counting eight calls instead of eight distinct displays could stop earlier.

A reviewer has a different task. A decision that turns on omitted arguments, earlier tool results or the distinction between two occurrences may remain unresolved. A reviewer should stop when applicability is uncertain. A missing condition does not establish permission or a violation. We have collected no human judgments. No claim follows about whether restoring a field would change a decision.

## What failed on the first check?

The [first checker](https://github.com/chaoticcuriosity-io/real-turns/commit/db1c3b0) stopped before any table was written. It used the pilot project’s file-path normalization on transfer records. Applying the original transfer rule resolved the first mismatch. The [correction](https://github.com/chaoticcuriosity-io/real-turns/commit/0c244af) also replaced a file-order assumption with a check that follows the recorded parent graph from its roots. The original screen, all examples and the earlier score files were unchanged.

The corrected decoder matched all 413 follow-up histories, the inclusion and order of the 678 distinct within-window displays, prefix counts and stopping boundaries. The offline calculation and a subsequent download into a fresh temporary working directory reproduced both tables. This is a second implementation of the content and occurrence checks on one machine. It shares the original split, exclusions, linkage offsets and source releases. It cannot validate the users’ provenance, resolve hidden operations or establish which instruction controlled an action.

The same two projects came from one publisher. The 90 follow-ups without an observed request and 159 with a withheld first request cannot establish how much argument information would have been missing in their first displayed request. The comparison covers the 164 visible windows only.
