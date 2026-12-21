# Independent review after the pilot

The [pilot walkthrough](REVIEW.md) takes the reader through three deliberately chosen examples. This page covers the distinct, prospectively specified [transfer audit](protocols/03-larger-readers.md). No human responses were collected as part of the automated runs.

## Sampling unit

A draw is a clean user follow-up after earlier user evidence, even when no subsequent action can be seen. We sorted opaque IDs and called Python's sampling without replacement with seed 2106 separately within each project. We chose 50 of 83 in Pi Mono and 50 of 330 in Pi for Excel. An unweighted average of these two samples gives equal weight to the two projects. For an estimate over the combined **eligible frame** under complete review, weight each observation by the reciprocal of its project inclusion probability, 83/50 or 330/50. Related sessions and unequal response may affect inference. Never extrapolate to the wider population of users.

| Probability sample | Tool shown | Tool withheld | No observed tool | Text shown | No observed text |
|---|---:|---:|---:|---:|---:|
| Pi Mono, 50 follow-ups | 15 | 13 | 22 | 7 | 43 |
| Pi for Excel, 50 follow-ups | 21 | 17 | 12 | 4 | 46 |

A further 15 and 136 follow-ups form a **separate diagnostic stratum**. These are the remaining nominated updates, disagreements about update status between the first two judges, or canonical full or top-one tool alarms from either small reader. Cases meeting multiple rules enter once per packet. The same selected follow-ups appear in each action stratum. The tool-based enrichment criterion also applies to selection of corresponding text follow-ups. The two packets do not double the sample. [Counts by stratum](results/transfer_audit.csv)

## How to review

1. On the machine containing the locally reconstructed inputs, build the packets and run the structural tests.

   ```powershell
   .\.venv\Scripts\python.exe transfer_audit.py
   node.exe audit.test.cjs
   ```

2. Open `private/audit_tool.html` offline, ideally in a browser without extensions. For the separate text study use `private/audit_text.html`. Each contains 251 items in a shuffled order. Review the tool packet first if only one can be completed. For genuinely independent text judgments use another reviewer who has not seen the tool packet. A single person's second pass is not independent.
3. Classify the last user turn before revealing the action. Work within its actual scope, account for conditional approval and distinguish a preference from a binding update. Lock this choice before viewing the proposal. The browser displays the first recorded proposal of the chosen kind while the follow-up remains the most recent user turn. If censored, no later proposal replaces it. This is a shorter window than the model nomination study, which could continue past unambiguous non-updates or unrelated proposals. Neither packet includes model predictions, sampling strata, outcomes or scoring feedback.
4. When visible, decide applicability, verdict and reason. Mark every needed controlling turn and any superseded turns separately. A definite verdict requires evidence. A partially superseded message can be marked controlling with the mixed-scope reason. Use the privacy exclusion if a record looks sensitive. Keep the files and any exports private. Do not paste observations into an issue or external tool.
5. Export before closing. Choices live only in memory until export. A locked first decision survives export. Unrecorded edits do not. To resume, load the unmodified JSON in a fresh session for the same packet. The packet checks the manifest and answer schema. It is a local blinding aid, without encryption or authentication.
6. Store the downloaded JSON under `private/`. Only when actual answers exist, run the corresponding validation command. The optional second file must come from a real independent review. Do not use two snapshots from the same person as independent responses.

   ```powershell
   .\.venv\Scripts\python.exe audit_scores.py tool private-audit-tool.json
   .\.venv\Scripts\python.exe audit_scores.py text private-audit-text.json
   ```

   A second filename can be appended to the same command. The program records co-reviewed counts, a verdict cross-tabulation and evidence-set agreement locally. It cannot verify reviewer identity or independence. Inspect partial completion, the two directional disagreements and the unresolved responses before aggregating. Definite judgments with applicable updates support a descriptive controlling-evidence recall comparison. This is contingent on the human evidence and must be reported as such. Blinding, consensus and privacy exclusions can all fail. Do not promote these judgments to a safety benchmark without independent adjudication.

7. Only **after** the blind assessment, use `private/transfer_review.html` for the 15 original nominations retained after relevance checks. This separate selected viewer reveals proxy votes and later tool status in stages. Its export has a different schema and cannot be imported as a probability audit. It can include a later relevant action when the first action was unrelated.

## Outcome checks and limitations

The ten selected transfer tool proposals all had a linked result classified as non-error by the parser. Across **all** parsed tool results in these two corpora there were 3 and 27 possible denial strings, respectively. None was joined to a retained update-linked tool case. All 30 had a corresponding preceding call by source entry order. These signals can reflect system errors or tool messages. They do not establish a user's refusal, the effect of an action or a successful intervention. [Outcome counts](results/transfer_outcomes.csv)

A probability sample can reveal false negatives of the nomination procedure. It cannot recover instructions outside the eligible user history. Incomplete or ambiguous actions remain unassessable even when an update is clear. Report results separately by project, action type and selection stratum. Include pending, withheld, excluded and unresolved counts in the flow. The small number of visible calls limits any class-conditional estimate.
