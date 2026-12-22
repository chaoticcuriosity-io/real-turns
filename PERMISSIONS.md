# The log links a call to its return. Can it also show who approved it?

**22 December 2026 UTC · structural audit · two research projects.** Both publishers describe human decisions about spending and publication. In the two export formats with enough streams to report, almost every observed call linked to a tool return. **No call linked to a structured permission decision under the published rule.** The project-level statements and the measured return links answer different questions. We cannot recover which actions, if any, those approvals covered.

| Export | Streams contributing / available | Recorded calls | Result only | Decision only | Both | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Codex | 45 / 47 | 1,369 | 1,369 | 0 | 0 | 0 |
| Normalized Claude Code | 6 / 6 | 1,126 | 1,125 | 0 | 0 | 1 |
| Other Claude Code format | Below reporting floor / 2 | — | — | — | — | — |

[Files](results/permission_streams.csv) · [Call-level pair counts](results/permission_pairs.csv) · [Link checks](results/permission_coverage.csv) · [Wider field audit](results/permission_settings.csv)

A return means an output event can be associated with the recorded proposal. An error can be a return. We did not read the result text, verify execution, look for money changing hands or check publication. For the decision channel we looked for an explicitly named field and a unique backward reference to the affected proposal. Even a match would require an independent check of the actor, timing, scope and outcome.

## What survived the export?

The [registration](https://github.com/chaoticcuriosity-io/real-turns/commit/c111352) preceded access to the session files. The [first parser](https://github.com/chaoticcuriosity-io/real-turns/commit/ee73e5a) retained only structural fields and opaque keys. It exposed the names of already allowlisted fields and record types present in each format. The disclosure that matters most came **before** counting. The only format with a candidate decision field could never reach the five-stream reporting floor. The other two exposed none.

We documented this in [57A](protocols/57a-permission-map.md) and fixed the field mapping before any joins. A directional win for result links had become nearly inevitable. The informative measurements are how often the call–result join succeeds and how credible the search for a second channel is. We claim no independent statistical confirmation for the direction.

Two local parsers working from the same 55 files agreed on the canonical event sequences, including line positions, call families, identifiers and result references. All 19,657 nonempty JSON lines parsed. The grouping key is an exported stream. We required an earlier uniquely identified call and an unambiguous matching output of the same family. In the reportable formats there were no missing or repeated call keys, multiple returns per key, or reversed references. The one unmatched proposal had no matching return. We cannot infer the reason.

* Removing every stream sharing a call key with another stream within its format left both reportable panels unchanged. Neither had repeated complete call-key sequences. Task mirrors or retries with fresh identifiers can survive this check.
* After any single contributing stream was dropped, the excess of result links over decision links was at least **1,307** in Codex and **545** in the normalized format. Concentration matters. More than half of the normalized return links came from one stream. Six streams do not establish six independent operators.
* We withheld all linkage outcomes for the two other Claude Code streams, including counts of decision presentations. Two formats are from one release. Pooling would obscure both export differences and the reporting rule.

## Was the parser blind to another field?

A separate pass on verified source bytes checked envelope field names and event types for a wider set of English permission-related terms. This revealed 47 unmatched records in Codex. There were also 47 records carrying a known setting. Equality of these counts alone did not show that they were the same records.

We then published a [post hoc test](https://github.com/chaoticcuriosity-io/real-turns/commit/157ed23) using a short, fixed list of configuration fields from the [protocol definition](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/protocol.rs) and the [configuration reference](https://developers.openai.com/codex/config-reference/). The two sets overlapped exactly. All 47 wider matches occurred in turn contexts and met the configuration test, with **zero unresolved matches**. None had a named decision field or direct action reference in the inspected envelope. The normalized format had no wider match.

This test cannot see arbitrary field names, decisions embedded in prose or arguments, omitted records, separate approval services, operating-system interfaces, or messages outside the published files. A permission policy can automate handling. A supervisor could also have given genuine project-level permission before the first logged message. The alternative that no per-call decision was needed is consistent with these counts. This is an export-level finding. It does not measure the behavior of the underlying products.

## Why the distinction matters

For a safety evaluation, record the version of the rule available to the reviewer, the proposed action identifier, any request and its scope, the decision with its provenance, dispatch, and evidence of an effect as distinct observations. Logged refusal with follow-through and accepted work that never completes are different failure modes. [Deng et al.](https://arxiv.org/abs/2611.19237) study these boundaries with instrumented workflows. Here we tested which boundaries could be reconstructed from public exports.

If a selector omits a visible instruction, change the selector. If an approval exists outside the log, better retrieval over the same text cannot produce it. A monitor should keep that uncertainty visible. This audit provides no estimate of missed or unauthorized actions.

## Provenance and reproduction

* [mucahitrtn, Repro agent traces](https://huggingface.co/datasets/mucahitrtn/repro-agent-traces-claude-codex/blob/cecb3bb6654e925076fc01a0a375c70149eaa311/README.md), MIT tag. Claude Code and Codex exports, including orchestration.
* [ayodejiades, NeurIPS 2026 repro agent traces](https://huggingface.co/datasets/ayodejiades/neurips2026-repro-agent-traces/blob/55ccf4180d56cd8e22222d940d34edb277e62ca2/README.md), MIT tag. A normalized Claude Code export with omissions.

Entrants worked on [claims selected for a reproduction event](https://huggingface.co/Neurips-2026-MLIntern-Repro). The event incentivized public traces. We use only structural properties of those releases. The competition tasks, agents' answers and any uncertain user prompts do not enter the human-interaction tests. No recorded action was executed. [Source decision](protocols/57-permission-links.md) · [Reproduction](REPRODUCE.md#structural-permission-links) · [Field mapping](permission_links.py) · [Post hoc check](permission_settings.py)
