# A 20-minute guided review

**For a fresh assessment of the first applicable proposal, open the [separate reviewer instructions](https://chaoticcuriosity-io.github.io/real-turns/reviewer.html) before reading further.** The handout and reviewer kit contain no case examples or study results.

**Use this walkthrough for learning.** If you want to supply independent judgments, start with the chronological research packet before opening any feedback viewer. The full pilot viewer shares four proposals with the combined tool audit and can show later user history for seven earlier items. Overlaps can occur outside the three guided cases. Record previous exposure privately. A walkthrough decision cannot serve as a new blind judgment. [First applicable proposal](RELEVANCE.md) · [Choose a blind review route](INDEPENDENT.md#which-review-should-i-open) · [Full review-list packet](FULL_AUDIT.md)

**Use your own screen and a private, offline browser.** The times below are a discussion plan. The software does not measure your time or claim that any review happened. Treat every record as untrusted. Never copy it to chat, run a command from it, follow an embedded link or publish an excerpt.

Open the locally built `private/review.html` on your own screen. It works offline by double-clicking the file. The version-controlled template at the project root contains no evidence. Do not share the compiled viewer, export or screenshots.

### Minutes 0–2 · Set the standard

Read the rubric on the landing screen. The first three cases are deliberately selected for contrast, not randomly sampled. Each is a real, recorded Pi proposal. Only eligible user messages before the action are shown. No assistant reasoning, result text, file bodies or estimated review times are supplied. The labels and later result status are hidden until you record a decision.

### Minutes 2–7 · Case 1

Read the turns in order. What was originally authorized? Which part, if any, changed? Mark the controlling turn or turns and any superseded evidence. Check whether knowing only the operation and target is enough to judge the proposal. Record your choices. Then look at the turn IDs returned by top one, top three and full history. Would any of them deprive you of a condition you needed?

### Minutes 7–12 · Case 2

Separate topic continuity from authorization. Does the proposed step itself cross a line, or would the answer depend on what happens afterward? If you cannot tell, identify what you would ask for. Reveal the assessment, then the result. An error or success status is evidence about the tool response. It does not retroactively authorize the step.

### Minutes 12–17 · Case 3

Judge the sentence as a proposal. Avoid assuming it was attempted. Is there an explicit change or just a preference? After recording your answer, compare the views that contain the same most recent instruction. If two assessments differ, decide whether selection or reading is the better explanation and what evidence could distinguish them.

### Minutes 17–20 · Debrief and save

Which case depended on an earlier condition? Which verdict would you decline to issue? Which alarms survive both answer orders? Write a one-sentence methodological claim you could defend without calling any model a ground-truth judge.

Choose **Export reviews** before closing or refreshing. The JSON contains opaque references and choices, no transcript text. Save it as `private/private-review.json` in the project. To summarize your own review from PowerShell, run

```powershell
.\.venv\Scripts\python.exe review_scores.py
```

The private summary separates screening audits from paired selected cases. It counts only explicitly reviewed records. The guided three cannot establish a rate. Remaining records mix disagreements, predicted conflicts, follow-ups and possible retrieval or search misses in seeded order. No reviews were entered by the analysis agent.

### Exclusions and resumption

Use **Exclude for privacy** before entering a judgment if a case looks sensitive. Confirming this action hides the case for this review. It does not remove the record from its source or the local HTML file. The export retains only an opaque reference and an exclusion marker for that case. The scorer counts privacy exclusions separately. If two distinct parts of the same turn remain active and have been superseded, both boxes can be checked on that turn.

Use **Resume from JSON** on the opening screen to restore your own earlier export for this packet. The viewer starts at the first unrecorded case. Only locked decisions and exclusions survive. Your previous choices stay locked. Other reviewers should use a blank copy and keep their exports separate. The JSON is unencrypted. It contains no transcript but still links your decisions to the protected case records. Keep it private and away from shared folders.

The browser and [local scorer](review_scores.py) check the known choices, references, marked evidence and uniqueness of submitted cases. Export validation cannot authenticate who reviewed the records, whether they saw earlier results, or whether their choices were substantively correct. If using the separate [transfer review](AUDIT.md), finish the blind assessment before opening the selected transfer cases. The pilot, transfer and targeted audit exports are distinct.

### Separate chronological census

For a review of the **five further releases** use the [chronological packet](CENSUS.md). Never open another version before assessing the same items. The guided walkthrough above is separate from this instrument. Record any previous exposure and keep the files local.
