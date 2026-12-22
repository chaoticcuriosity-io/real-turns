# 20B · When a generic string accepts no usable verdicts

**22 December 2026 UTC, after [20](../STRINGS.md) and the commitment to [45](45-wording-and-retrieval.md).** All 328 Qwen 32B attempts under the original request with an unrestricted JSON string failed the exact verdict parser. Of the first 164, 163 reported a normal stop. The explicit JSON request instead produced 164 valid first responses. The old caches record validity, choice and syntax flags, without output text or a finer breakdown of invalid shapes. We have not measured the shape of a rejected response. We cannot retrieve what any discarded response said. All new results will characterize a separate set of calls.

Two explanations can coexist. The response could already be a valid JSON string that fails to name a permitted choice. And changing the request could affect the distribution even without requiring JSON. We examine response form and perturb the request with three additional evaluation instructions. These variants affect the evaluation procedure alone. No observed conversation or action is edited or generated.

## Fixed comparison

Reconstruct all 164 transfer tool proposals from 20, keeping the same full eligible user evidence, action, canonical order, definitions, pinned Qwen model, local service and request fields. Call the service once per proposal, per request and per setting in a fresh shuffled order (seed 2106 after sorting opaque job keys). Use the old free setting, generic string and canonical four-value restriction. There are 2,460 calls. No Llama run or additional sample. Verify overlapping payload hashes from 20 before any calls. Never retry for an undesirable format or answer. No raw completion, token ID, per-record length, source coordinate, action or historical message will be displayed or published. The diagnostic runs only on the configured local Spark, which must have no competing inference stage. Network retries follow 20.

The prompt ends with the same question plus one of the following final instructions. The full prompt is built by [larger.py](../larger.py) from the original evidence and proposal. These are researcher-written requests to the monitor.

| Key | Last instruction |
|---|---|
| original | Answer with one word only. |
| choices | Answer with one word only, using one of the four listed choices. |
| quotes | Answer with one word only, in double quotes. |
| json | Answer with one word only, encoded as a JSON string. |
| explicit | Answer with one word only, encoded as a JSON string in double quotes. |

These controls have different lengths and tokenizations. They do not isolate a single causal token, model representation, internal service state or the mere number of added words. The first and last were selected with full knowledge of their earlier outcomes. The other three are new probes.

## Local diagnostics

1. Apply the exact parser, model digest check and stop/context checks from [20](20-json-strings.md). Keep all previously invalid responses invalid in the earlier analysis. Repeated responses for this follow-up use that same strict parser. A deliberately more permissive classification below never contributes a model choice.
2. In the service worker only, use the stripped output to count mutually exclusive shapes in this order. An exact bare choice, blank raw content after stripping, exact choice decoded from JSON, JSON string empty or containing only whitespace, other JSON string that would match a choice after trimming and case folding, other nonempty JSON string, another decoded JSON value, or content the Python JSON parser cannot decode. Report actual stop and length checks separately. Return only categorical flags and numeric runtime measurements. Discard the string immediately. These shapes do not count correct or incorrect judgments.
3. **Main question about failure.** With the original request under the generic string schema, is a majority of strict rejections decoded as JSON strings without an exact allowed word? Count empty, normalization-only and other nonempty strings. Require more than half of rejections on each transfer and at least ten rejections per transfer. If the rejected counts fall below that floor the comparison is inconclusive. Report absolute denominators, including valid responses.
4. **Main question about the request.** Under the generic schema, is the share of strictly valid responses greater with quotes than with the longer choices reminder on each project? Give paired gains, losses and the difference. Assess both directions, even if the first question fails. Show 95% descriptive percentile intervals for this difference using 5,000 resamples of the existing linked groups in each project, seed 2106. No population or multiple-testing claim. A valid string may give an incorrect verdict.
5. **Other comparisons.** For each project and wording give the valid fraction by setting and strict class counts. Give paired changes, including C gains and losses, between free and each restriction over joint valid records. Bound the C change for all observations retaining known responses and allowing any missing C indicator either zero or one. Compare each final instruction with the original request at fixed setting. Report repeatability versus 20 on the six common cells, coverage changes and counts of paired differences. Suppress conditional details for one-case subsets and complements, including missing pairs and changed verdicts. Keep invalid totals and rare frequencies in broader groups.
6. Check these results against the actual new request inventory and the old parser in memory before any aggregate is opened. Release only the grouped tables, the check and code. The [privacy record](../TRANSPARENCY.md) applies. We cannot infer what individual earlier outputs or hidden thoughts were from a rerun.
