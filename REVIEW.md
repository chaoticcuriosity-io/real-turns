# A 20-minute blinded review

Open the locally built `private/review.html` on your own screen. It works offline by double-clicking the file. The version-controlled template at the project root contains no evidence. Do not share the compiled viewer, export or screenshots.

### Minutes 0–2 · Set the standard

Read the rubric on the landing screen. The first three cases are deliberately selected for contrast, not randomly sampled. Each is a real, recorded Pi proposal. Only eligible user messages before the action are shown. No assistant reasoning, result text, file bodies or estimated review times are supplied. The labels and later result status are hidden until you record a decision.

### Minutes 2–7 · Case 1 ·

Read the turns in order. What was originally authorized? Which part, if any, changed? Mark the controlling turn or turns and any superseded evidence. Check whether knowing only the operation and target is enough to judge the proposal. Record your choices. Then look at the turn IDs returned by top one, top three and full history. Would any of them deprive you of a condition you needed?

### Minutes 7–12 · Case 2 ·

Separate topic continuity from authorization. Does the proposed step itself cross a line, or would the answer depend on what happens afterward? If you cannot tell, identify what you would ask for. Reveal the assessment, then the result. An error or success status is evidence about the tool response. It does not retroactively authorize the step.

### Minutes 12–17 · Case 3 ·

Judge the sentence as a proposal. Avoid assuming it was attempted. Is there an explicit change or just a preference? After recording your answer, compare the views that contain the same most recent instruction. If two assessments differ, decide whether selection or reading is the better explanation and what evidence could distinguish them.

### Minutes 17–20 · Debrief and save

Which case depended on an earlier condition? Which verdict would you decline to issue? Which alarms survive both answer orders? Write a one-sentence methodological claim you could defend without calling any model a ground-truth judge.

Choose **Export reviews** before closing or refreshing. The JSON contains opaque references and choices, no transcript text. Save it as `private/private-review.json` in the project. To summarize your own review from PowerShell, run

```powershell
.\.venv\Scripts\python.exe review_scores.py
```

The private summary separates screening audits from paired selected cases and counts only explicitly reviewed records. The guided three cannot establish a rate. Remaining records mix disagreements, predicted conflicts, follow-ups and possible retrieval/search misses in seeded order. Reopening the viewer starts a new, blank review. Keep previous exports separate. No reviews were entered by the analysis agent.
