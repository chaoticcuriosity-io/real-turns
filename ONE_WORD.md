# One eligible single-word correction, no usable comparison

We found **11 candidate conversations in 558,996 rows** under the frozen grammar. One single-word case and no binary cases survived the full checks. We withhold all measurements on that single case, including whether the two counters agreed and whether retrieval retained the instruction. We cannot report a compliance rate, a detector evaluation or a retrieval estimate. This failed search belongs to the separate chat study. It says nothing about whether a tool action was authorized.

[Registered search](protocols/46-one-word.md) · [Selection and counting code](one_word.py) · [Selection flow](results/one_flow.csv) · [Task sizes and withheld fields](results/one_tasks.csv) · [Privacy change to the subsequent study](protocols/47a-parent-size.md)

## Where the sample disappeared

| Stage | Conversations |
|---|---:|
| Rows in the original 560 storage groups | 558,996 |
| At least four messages | 221,826 |
| First qualifying standalone user message after the first two messages | 11 |
| No next reply or irregular roles | 0 |
| Failed the joint content, privacy or prose screen | 6 |
| Earlier reply shorter than five words or next reply had no word | 2 |
| Possible earlier instruction cue | 2 |
| Additional duplicate, near-match and prior-pass exclusions | 0 |
| Retained | 1 |

The five exclusion rows are mutually exclusive. We did not screen later messages for another chance after the first match. All observations were drawn from the same groups as the [direction study](CHAT.md). We left the other draws and the 28 reserved groups out of this search. Counts are neither independent users nor prevalence estimates.

## How narrow was the search?

We looked for a complete, short ASCII follow-up asking for a single word or exclusively a yes or no answer. A binary question alone did not qualify. A task and restriction combined in one message, longer explanations, many politeness forms, and instructions in other languages could all escape this grammar. We used two mechanical definitions per task. One counts Unicode words. Its counterpart counts whitespace-delimited chunks for the single-word task or accepts only a restricted set of surrounding punctuation for binary answers. No rule measures whether the reply was substantively right.

The scarcity predates the reader stage. An expanded grammar might find many more records, but choosing one after inspecting yield would be a new study. We kept the original search and did not open more groups or generate replacements. The proposed comparison required at least ten met, ten missed and ten contributing groups for a detection claim. Neither task came close.

## Reproduce and credit

Run `python program.py --one-word` in the pinned private environment after the earlier chat steps in [REPRODUCE.md](REPRODUCE.md). This rechecks release information, accesses only the registered fields, runs both counters and independently verifies their Boolean results locally. A completed local run can rebuild the release tables with `python one_word.py --offline`.

This study uses [Ai2’s filtered WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Zhao et al.](https://arxiv.org/abs/2405.01470) for the data and [IFEval](https://arxiv.org/abs/2311.07911) for related work on checkable properties of replies. This project uses observed responses only.
