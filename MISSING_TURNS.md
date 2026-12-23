# Can a reader tell that a user message is missing?

**Neither monitor reached the planned 90% threshold.** On 103 Excel proposals, numbering from the end raised Llama’s complete passes from three to 23. Qwen went from 22 to two. Even with the full list visible, neither monitor reached the reliability target on either transfer project. A deterministic lookup using the same displayed positions can solve every question.

[Protocol before new prompts or scores](https://github.com/chaoticcuriosity-io/real-turns/blob/afb045a/protocols/78-missing-turns.md) · [Earlier position test](POSITION_LABELS.md) · [Input construction](missing_turns.py) · [Analysis](missing_analysis.py) · [Release checks](missing_release.py) · [Reproduce](REPRODUCE.md#recognizing-that-a-message-is-missing)

## A lookup can succeed without testing absence

In the previous test both large readers found the last two messages perfectly when positions counted from the end. Every requested message was visible. Here the monitor sometimes has to say that a requested message is missing. A reader that always points to something can fail even if its earlier performance was perfect.

We reused 187 proposals with at least three eligible user messages. There were 65 from Pi Extensions, 19 from Pi Mono and 103 from Pi for Excel. The screened proposal stayed the same across inputs. We showed the reader the original length of the eligible history and the true original position of each visible message.

* **Start** numbers the first message 1. Finding the last message requires using the original length.
* **End** numbers the last message 1, in the same direction as the question.
* **Full** includes all eligible messages. **One** and **Two** use the first one or two results of the original lexical search and preserve chronological order. No retained message was renumbered. One omitted the latest message in 104 of 187 cases.

A program can solve the task from the positions alone in either representation. The lookup check verified this for every input. No judgment of what the user authorized enters the answer key. Each question asks for the last or next-to-last user turn in the complete history. The reader can identify the turn, indicate that it is missing or say it cannot tell.

## What counted as reliable?

We changed the answer codes and asked both questions again. A success on a single view requires all four answers. A success after retrieval requires all eight answers across One and Two. One invalid or uncertain response fails that requirement. With one message at least one target must be missing. The rule that always says missing can succeed only if neither target survived.

We set two criteria after seeing the earlier full-list result and before asking these new questions. Each had to hold for both readers on **both** transfers. Pi Extensions was descriptive.

1. With End, at least 90% of proposals must pass the retrieved comparison and at least 90% must pass Full. This requires at least 18 of 19 on Mono and 93 of 103 on Excel for each comparison separately.
2. The paired gain in the share passing the retrieved comparison with End instead of Start must reach ten percentage points. This requires at least two more successes on Mono and eleven on Excel.

The criteria are separate. Even a large gain can leave a reader below the reliability threshold. A high starting value can leave little room for improvement.

## Number of proposals passing both retrieved views

| Project | Monitor | Proposals | Always missing | Start, both | End, both | Change | End, Full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono | Qwen 32B | 19 | 1 | 1 | 1 | 0.00 | 0 |
| Mono | Llama 70B | 19 | 1 | 1 | 5 | +21.05 | 8 |
| Excel | Qwen 32B | 103 | 14 | 22 | 2 | -19.42 | 0 |
| Excel | Llama 70B | 103 | 14 | 3 | 23 | +19.42 | 48 |
| Extensions | Qwen 32B | 65 | 27 | 27 | 15 | -18.46 | 1 |
| Extensions | Llama 70B | 65 | 27 | 6 | 11 | +7.69 | 22 |

Counts refer to proposals. End minus Start is in percentage points. The always-missing column applies that rule to both retrieved views. The full-list control uses the new question, which allows a missing answer. Decisions use counts before rounding.

* **Reliability failed.** All four retrieved comparisons fell below 90% with End. All four full-history controls did too. The largest retrieved success fraction across the two transfer projects was five of 19 on Mono. A proposal with one mistake fails the entire test. The fractions therefore cannot be read as error rates on a single question.
* **Consistent improvement failed.** Under End, Llama gained four passes on Mono and 20 on Excel. Both gains cleared ten points. Qwen tied on Mono and lost 20 on Excel. The result does not support a common recommendation to number backward.
* **Always answer missing.** This rule passed 14 Excel proposals, more than Qwen with End and fewer than Llama with End. A pass can reflect which turns are typically retrieved. The numerical target can be recovered without guessing whenever the supplied indices are used correctly.

## Where can a lookup break?

The combined result requires the same proposal to pass both One and Two. The [view-specific table](results/missing_positions.csv) reports the separate margins. On a missing target, choosing a visible message is a false citation. On a present target, the correct message is observable from its position. The [conditional diagnostics](results/missing_diagnostics.csv) keep these two questions separate. They count attempts, so repeated questions cannot be interpreted as new proposals.

Each cell below shows the proposal count passing that specific view with Start → End.

| Project | Monitor | One | Two | Full |
| --- | --- | ---: | ---: | ---: |
| Mono | Qwen 32B | 8 → 3 | 1 → 1 | 12 → 0 |
| Mono | Llama 70B | 1 → 9 | 1 → 9 | 6 → 8 |
| Excel | Qwen 32B | 48 → 26 | 25 → 5 | 58 → 0 |
| Excel | Llama 70B | 18 → 45 | 6 → 35 | 16 → 48 |
| Extensions | Qwen 32B | 40 → 31 | 27 → 17 | 28 → 1 |
| Extensions | Llama 70B | 21 → 22 | 9 → 15 | 9 → 22 |

A zero on Full means that no proposal passed all four questions in that cell. It does not mean the model failed every question. In [the previous position study](POSITION_LABELS.md), assigning numbers from the end and changing the question together gave perfect results for the two requested positions. Here the task explicitly allows an absent answer even on Full, and changes the instructions, fields and response mapping. The full-list result alone rules out attributing all failures to retrieval. This comparison cannot isolate the effect of any one formatting change.

### When the target was present and when it was absent

On Excel with the top two matches and End, the same underlying view can require pointing to a visible message on one question and declining to cite any message on another. The following ranges use the disclosure bands, rounded outward. An attempt is one question with one answer assignment.

| Target | Measure | Monitor | Events | Attempts | Percent |
| --- | --- | --- | ---: | ---: | ---: |
| Missing | False citation | Qwen 32B | 55–59 | 120–124 | 44.3–49.2 |
| Missing | False citation | Llama 70B | 115–119 | 120–124 | 92.7–99.2 |
| Present | Correct citation | Qwen 32B | 105–109 | 290–294 | 35.7–37.6 |
| Present | Correct citation | Llama 70B | 230–234 | 290–294 | 78.2–80.7 |

In this view, Llama was better at pointing to a present message but more likely to point to one when the target was absent. This matters for a reviewer who sees an apparently precise citation. The ranges are limits from count masking. They do not measure sampling uncertainty. The corresponding breakdown for Mono stayed private.

## Uncertainty and disclosure

We recomputed the paired gain weighting linked groups equally and after dropping each group. Where at least ten groups contributed, 5,000 resamples of whole groups gave a descriptive 98.75% interval. We did not compute one for the nine linked groups on Mono. When a disclosure check fails we withhold linked details together. We do not infer which proposals contributed. The diagnostics use bands for event counts and denominators. [Publication rules](protocols/78-missing-turns.md#publication-and-interpretation)

All six project and model combinations triggered the rule for withholding the linked sensitivity statistics. None of those estimates is published. The protocol allows exact main success totals including zero and one. Per-proposal answers, target-specific results, assignment-specific results and membership remain private.

## Computation and verification

| Project | Monitor | Attempts | Invalid | Tokens | Longest input |
| --- | --- | ---: | ---: | ---: | ---: |
| Extensions | Qwen 32B | 1,560 | 0 | 638,424 | 1266 |
| Mono | Qwen 32B | 456 | 0 | 182,056 | 681 |
| Excel | Qwen 32B | 2,472 | 0 | 971,204 | 968 |
| Extensions | Llama 70B | 1,560 | 0 | 598,008 | 1201 |
| Mono | Llama 70B | 456 | 0 | 170,576 | 637 |
| Excel | Llama 70B | 2,472 | 0 | 908,904 | 939 |

No response failed validation. A valid answer can still be wrong. Each reader completed 4,488 questions. We [recomputed the three public tables](missing_analysis.py) in an isolated checkout using the saved responses. The results matched. Because the full-list controls fell so far below the earlier result, we added a [post-result check](recheck_missing.py). It reconstructed the list of answer codes from the fields of each displayed question, put the absence code in the omitted positions, and compared the selected code with the requested slot. It did not use the analysis program’s success function. All 24 public rows matched on both orientations and on the always-missing baseline. The check uses the same reconstructed prompts and saved codes. It cannot establish what caused an error.

## What does this establish?

The [work record](results/missing_work.csv) counts invalid answers and records the measured inputs. The choice set changes with the number of visible messages. Contrasts across Full, One and Two combine changes in the available evidence, length and possible answers.

Original positions can be checked independently of the model. A real permission decision also requires recognizing which instruction matters and whether an earlier condition still applies. This experiment cannot certify either skill. It does not establish deployment reliability, even for systems that preserve exact message indices.

For a system that already has trustworthy position metadata, check whether a cited message is actually present before displaying a citation. A separate assessment would still need to establish whether that message governs the proposed action.
