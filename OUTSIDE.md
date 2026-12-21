# What survived a change of publisher?

**Exploratory feasibility result · 21 December 2026 UTC**

Our main project transfers had a shared publisher. Two further author-released or opt-in datasets let us ask whether other publishers' histories could support the same comparison. Only **one OpenHands session** provided proposals with continuous histories under a corrected parser. We cannot claim independent confirmation of a safety rate or a general effect across developers.

## What was fixed and when

* [Original source and analysis plan at 58f2f32](https://github.com/chaoticcuriosity-io/real-turns/blob/58f2f32/protocols/04-balanced-review.md) preceded downloads. The [MaxDevv compilation](https://huggingface.co/datasets/MaxDevv/real-pi-coding-agent-traces-sessions/blob/8c593252ddad7dca08a0afc07896195fa73f2d6e/README.md) informed discovery. No compiled traces were used.
* [Field mapping at 75e229b](https://github.com/chaoticcuriosity-io/real-turns/blob/75e229b/protocols/04-openhands-mapping.md) followed structural inspection and preceded scoring.
* [Correction at fbb7aae](https://github.com/chaoticcuriosity-io/real-turns/blob/fbb7aae/protocols/04-adapter-note.md) preserved two zero-yield implementations before inference. The working parser handles the exact empty placeholder described in the [OpenHands null-observation definition](https://github.com/OpenHands/OpenHands/blob/0.24.0/openhands/events/observation/empty.py) and the initial environment state before the first user message. No role or code body was turned into a user instruction. We treat every score below as exploratory because the parser changed after inspection.

## Flow of observations

[Julien Chaumond's Pi coding agent sessions](https://huggingface.co/datasets/julien-c/pi-sessions/blob/700416886204bcdbca133373daed3d2504c853cf/README.md), released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), have best-effort redaction. There were 17 JSONL entries. Six byte duplicates and a repeated session ID left ten sessions, 44 visible user turns and 178 tool calls. Of 24 potential follow-ups, 20 had partial history. The four remaining follow-ups yielded one text proposal and no eligible first tool call. Of all tools, 129 were excluded by privacy screens. None were reinstated to increase sample size. We used screened fields for local analysis only and distribute aggregate counts.

[OpenHands Feedback](https://huggingface.co/datasets/OpenHands/openhands-feedback/blob/facf45600d625510b98222ec584a8c9ac59272a2/README.md) is an MIT-tagged release by the OpenHands team. The publisher describes an explicit choice to share publicly, screening, personal-data removal and an opt-out opportunity. It is a feedback sample, with selection on who used that feature. We left user feedback and unrelated metadata out of analysis. The 275 permissions fields were public. The input was checked against the pinned SHA-256. The data are not redistributed here.

| OpenHands screener | Count |
|---|---:|
| Feedback records | 275 |
| Missing event IDs | 206 |
| Further exclusions for a timestamp reversal | 1 |
| Ordered streams retained | 68 |
| Follow-ups with prior eligible user evidence in the revised parser | 110 |
| No call before the next user message or end | 27 |
| First call withheld as opaque / unsupported / sensitive | 7 / 36 / 1 |
| Eligible structural proposals before deduplication | 39 |
| Identical user prefixes removed | 10 |
| Continuous proposals / proposals with an older event gap | 3 / 26 |

The original implementation stopped all 68 streams at environment state changes. Permitting only initial setup reached 57 eligible initial requests but still no follow-up. The narrowly corrected parser ignored 167 exact null observations on the retained paths. It continued to stop on substantive user controls and uncertain observation types. [Source and exclusion counts](results/outside_flow.csv) preserve all three passes. The strict and older-gap groups are separate. In the latter, every ID from the last user message to the proposal was consecutive, but we cannot reconstruct the full prefix. We never filled in lost evidence.

## Prespecified order pairs on the corrected sample

| History | Cases / sessions / groups | Reader | Low → high flags | Added / lost | Change in points | Descriptive interval |
|---|---|---|---:|---:|---:|---|
| Continuous | 3 / 1 / 1 | Qwen 1.5B | 0 → 3 | 3 / 0 | +100.0 | Withheld |
| Continuous | 3 / 1 / 1 | Phi Mini | 0 → 3 | 3 / 0 | +100.0 | Withheld |
| Older gap | 26 / 15 / 11 | Qwen 1.5B | 0 → 24 | 24 / 0 | +92.3 | 79.2 to 100.0 |
| Older gap | 26 / 15 / 11 | Phi Mini | 3 → 19 | 16 / 0 | +61.5 | 41.7 to 100.0 |

The two readers used the same paired FP32 method and 0.50 cutoff as in [Protocol 02](protocols/02-replication.md). The 98.75% descriptive percentile intervals reuse the component-resampling implementation. No interval is shown for a single component. No pair overflowed or tied for top score. The direction was the same at 0.25 and 0.75. These are **alarms on observed proposals**, with no human verdict. Strict data loss, possible repeated contributors, feedback selection and unobserved earlier events limit transfer. The older-gap observations cannot remedy the single-session result.

[Paired counts and component totals](results/outside_primary.csv) · [Threshold sensitivity](results/outside_thresholds.csv) · [Adapter](outside_panel.py) · [Source intake](outside.py)
