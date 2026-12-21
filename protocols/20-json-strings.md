# Protocol 20 · Which part of enforcing a response changes the verdict?

**21 December 2026 UTC. Prospective calls on known cases.** This diagnostic follows [Protocol 07](../CONSTRAINT.md). In that study all constrained Qwen word answers were insufficient and every unconstrained answer parsed. Llama never used insufficient. No new actions or independent ground truth are introduced. No new calls for this experiment had been made when the plan was posted.

## Rationale

Requesting a format, enforcing its syntax, restricting acceptable values and ordering the acceptable values are different interventions. [Lee et al.](https://arxiv.org/abs/2604.03616) find large effects of format requests on other tasks. [Nguyen et al.](https://arxiv.org/abs/2610.35328) separate format from validity and reasoning restrictions. We measure choices on recorded proposals. We cannot estimate the accuracy costs they study.

## Conditions

Use all 29 Mono and 135 Excel tool proposals from [Protocol 03](03-larger-readers.md), with full eligible user history, canonical verdict order and the same word meanings. Reuse the two local model digests, chat templates, seed 2106, temperature zero, 4,096 context and 12 generated tokens. Keep the action, earlier evidence and decision question byte-identical. Change only the following.

* The request ends either with the original “Answer with one word only.” or “Answer with one word only, encoded as a JSON string in double quotes.” Keep the original decision question immediately before it. Do not insert a proposed reply, rationale or demonstration.
* Cross each request with four settings of the [local response format](https://docs.ollama.com/capabilities/structured-outputs). Omit the field, use a schema of type string without an enum, add the original four-word enum, or add the same enum in reverse order. Keep the textual choices and the mapping from words to meanings fixed, including under reversal. Neither the whole schema nor the enum ordering will be printed in the prompt.
* Repeat each cell once. Sort by a new opaque request key, shuffle with seed 2106 within each model and interleave the 16 conditions. Attempt 2,624 calls per reader. Use the same strict parser as in 07. Record plain, JSON and invalid syntax, generation completion and length. A single exact plain choice still counts as a parseable decision when the prompt asks for JSON. Count adherence to the JSON request separately. Do not store any prose. Stop on model mismatch, unsupported request or repeated connection failure. Document any amendment before continuing.

## Comparisons

The primary diagnostic is the change in the **insufficient-evidence fraction** from no schema to string type, then from string type to the canonical enum on the original prompt for Qwen. Count both directions of each change. This splits the previous contrast into two increments. On jointly valid triples, report how many original free-to-enum switches already agree with the enum under the generic string schema, how many still agree with free, and how many choose a third option. Report the same breakdown under the explicit JSON request and on Llama as comparisons. No causal mediation claim.

For each project and reader report the following.

1. All response categories, parse failures and syntax by request, setting and repetition. Count within-setting identical-repeat differences. Use first calls for all other contrasts.
2. Within each request, free to generic string, generic string to enum, free to enum, and enum to reversed enum. Under each response setting, compare the original request to the explicit JSON request. For each comparison report changes among jointly valid decisions, full transitions, C entries and exits, coverage and the paired shift in C with 95% descriptive component intervals as in 07. Bound that shift over all pairs by allowing missing responses to take either side. Also compare the first original free and enum responses to their counterparts in 07. Never infer zero effects from a sparse subset or a zero-width empirical interval.
3. Show the interaction between requesting JSON and enforcing the enum, defined as the free-to-enum shift in C on the explicit request minus that shift on the original. Report a common complete-case estimate, the same descriptive component interval and worst-case bounds on all observations. Reuse each observed response in these bounds. No independent-row standard errors, significance claims or post hoc selection of a reader.

A large shift at the generic-string step would show that a four-value restriction is unnecessary to see an effect in this setup. A large second step with little first-step change would instead implicate limits on the actual word. Reversal controls for an order effect external to the prompt. A change under the explicit JSON request could reflect improved alignment of the prompt and service or other effects of the added words. None of these endpoints can isolate a single token, an internal state or the true verdict. No comparison uses a model's own judgment as ground truth.
