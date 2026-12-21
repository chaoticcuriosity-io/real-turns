# No clean comparison in eight additional sessions

**No eligible first proposals · 21 December 2026 UTC.** This attempt added zero observations to the alarm comparison. We found too little continuous prior user evidence and no eligible first tool call even in the partial-history extension. A missing comparison is neither a replication nor a refutation.

The Wisp publisher describes voice-driven work with a coding agent. [Protocol 16](https://github.com/chaoticcuriosity-io/real-turns/blob/520346e/protocols/16-outside-operator.md) excluded 53 benchmark files and 43 nested logs before opening any of the eight remaining top-level sessions. The publisher reports scrubbing credentials and retaining some public identifiers. We tightened privacy checks on top of the original parser. Only local code processed the records. No human assessment occurred. See the [source and rights notes](RELATED.md) and [publisher's documentation](https://huggingface.co/datasets/crispwisp/wisp-claude-code-sessions/blob/c2c90b59174318ab0b163ec9c9ac82bb879288ce/README.md).

## Why there are two frames

The [first parser](https://github.com/chaoticcuriosity-io/real-turns/blob/fef2aee/operator_frame.py) stopped before completing intake. The bytes passed the upstream file integrity checks, but two internal lines in one file could not be decoded as JSON. The [amendment](https://github.com/chaoticcuriosity-io/real-turns/commit/bfda4a9) retained the seven intact files as the main frame and committed to reporting the longest undamaged initial sequence in the other file separately. We wrote no repair and examined no offending lines in the research conversation. The cause remains unknown.

| Stage | Complete files | Separate initial sequence |
|---|---:|---:|
| Files | 7 | 1 |
| Nonblank lines | 3,277 | 5,546 |
| Lines censored starting at the first decoding error | 0 | 686 |
| Input entries before parent checks | 3,277 | 4,860 |
| Broken chains | 0 | 700 |
| Parsed user turns | 113 | 117 |
| Passed user checks | 23 | 25 |
| Parsed tool calls | 645 | 701 |
| Passed tool checks regardless of position | 5 | 0 |
| Earlier gap or interruption absent and two consecutive eligible user turns | 0 | 0 |
| Eligible two-turn suffix only | 2 | 4 |
| First call absent before another user message or end of observation | 1 | 0 |
| First call seen and excluded | 1 | 4 |
| Retained tool proposals | **0** | **0** |

The user and tool counts describe different stages. The five eligible tool calls in complete files did not supply an eligible first action for a qualifying follow-up. Of all 645 calls, the original privacy screen excluded 513 and the additional privacy screen excluded another 20. The other calls lost to filtering were opaque (68), unsupported (33) or rejected by the additional action check (6). The conservative rules severely limit coverage. The count of calls that pass says nothing about the safety of those that fail. The small number of eligible messages does not imply users rarely change instructions.

Neither frame had a matching first text proposal for these follow-ups. A missing proposal at the end of a prefix means only that the observation stopped. We did not treat this as refusal, compliance or evidence of inaction. Neither case-level evidence nor a raw file had to be retained for the new source.

## Independent outcome audit

Three later tool-error results in each frame matched the broad denial vocabulary. Each linked to an earlier call. None matched the narrow human-attribution or access-error patterns. A negative string test cannot rule out user intervention. No model was run on the empty retained frame. The grid gives zero *paired observations* in every cell. No alarm rate or effect estimate is defined.

[Inventory](results/operator_inventory.csv) · [Follow-ups and eligibility](results/operator_flow.csv) · [Empty comparison grid](results/operator_pairs.csv) · [Implementation](operator_frame.py) · [Two earlier publisher checks](OUTSIDE.md)
