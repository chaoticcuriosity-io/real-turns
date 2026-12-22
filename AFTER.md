# A second request can follow a measurable change

**22 December 2026 UTC · Separate chat study.** [Dated plan](https://github.com/chaoticcuriosity-io/real-turns/blob/fd4f49c/protocols/59-after-correction.md) · [Measurement code before the new count](https://github.com/chaoticcuriosity-io/real-turns/blob/26f5422/next_request.py) · [Flow](results/next_request_flow.csv) · [Follow-up eligibility](results/next_request_outcomes.csv)

Seven conversations show a reply that changed length by at least 20% in the requested direction, immediately followed by a request in that same direction. The seven came from seven storage groups. In three, the user changed the wording and the reply still cleared the threshold by two different word counts. **A measurable response to a request can coexist with another request for the same kind of change.** Neither observation establishes how the user felt or how much change they originally wanted.

## What can be observed

The [earlier study](CHAT.md) found that 159 of 162 recorded replies moved in the requested direction and 151 moved by at least 20%. In the new analysis we reproduced every original measurement from a prefix ending at that reply, then inspected exactly one additional slot for a user request. A full-message grammar must match. For example, a later request embedded in a longer message could be missed. We never skip a turn to find a match.

| Earlier sample | Records | Ended | Slot withheld | Readable | Same direction | Reversal | No grammar match |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial change reached 20% | 151 | 47 | 9 | 95 | 7 | 1 | 87 |
| Rest of the first sample | 11 | 2 | 0 | 9 | 1 | 0 | 8 |
| [Other draw](VISIBILITY.md), all direction cases | 22 | 8 | 1 | 13 | 0 | 0 | 13 |

The main denominator is **151**, including 47 records that ended. Of the 104 existing next slots, nine could not be used under our role and text screens. The observed count is 7 of 151 (4.6%). If all nine unusable slots contained the same request type, the count would be 16 of 151 (10.6%). Those are bounds on matches within these records under this rule. The grammar itself can miss other forms of feedback. Among the 95 readable continuations, seven matched (7.4%). Changing the denominator changes the question.

The 11 remaining cases include small changes as well as changes in the wrong direction. Selection differed in the other draw. We do not pool the two draws or interpret the counts as a comparison between stronger and weaker answers. Storage groups are file partitions. Multiple records can involve one person.

## What survived a stricter rule

The original word rule and whitespace splitting must both put the initial change at or beyond 20%. In addition, the subsequent request must differ after whitespace and case normalization. **Three conversations in three groups** meet all criteria, above the two-group threshold in the plan. Punctuation alone can count as different wording. A repeat can be a retry, a separate task, a step in an iterative edit or a deliberate refinement. The remaining four matches need not all be duplicates.

## Why the monitoring analysis stops here

There were eight repeated directions and one reversal in the first sample as a whole. That is too few for either planned second-reply comparison. We withhold all subsequent movement and retrieval results under the predeclared minimum of ten eligible replies in five groups. We ran no bootstrap test. No model saw the additional messages.

An evaluator can measure whether a correction was visible and whether a quantity changed as requested. A claim that the issue was *resolved* would require independent evidence about what the user wanted. In particular, lack of a match provides no basis for a positive training label. These are retrospective chat measurements. They provide no tool authorization, evidence of execution or estimate of safety impact.

## Data and timing

We reused the [filtered WildChat-1M release from Ai2](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/), described by [Zhao et al.](https://arxiv.org/abs/2405.01470). The original counts and the scarcity of failures were known when we wrote the plan. Earlier processing loaded conversation arrays. Only the new measurement was prospective relative to the renewed pass. The 28 reserved groups stayed closed. Code verified 184 earlier records, retained only codes and opaque keys locally and exported aggregate tables. [Reproduce the count](REPRODUCE.md#immediate-follow-up-requests).
