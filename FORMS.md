# The JSON string was valid. The verdict was missing.

**Qwen 32B · 2,460 new local calls on the same 164 proposals.** In the generic JSON-string setting the request for one word produced zero usable verdicts. All 164 responses decoded to nonempty strings. None was one of the four allowed words, even after trimming and case folding. Reminding the reader to choose from the list yielded zero valid verdicts again. Asking for double quotes yielded 164. We cannot determine what the rejected strings meant or whether a valid verdict was warranted.

[Original failure](STRINGS.md) · [Plan before new calls](https://github.com/chaoticcuriosity-io/real-turns/blob/f73063a/protocols/20b-response-shapes.md) · [Disclosure amendment](protocols/20c-pairing.md) · [Response categories](response_shapes.py) · [Local analysis](form_analysis.py) · [All counts by project](results/forms_returns.csv)

## What exactly produced a verdict?

We kept the same 29 Pi Mono and 135 Pi for Excel proposals, eligible full user histories, canonical ordering, definitions, local Qwen model and output budget throughout. Both projects share a publisher. Only the final instruction to the monitor and the service's response restriction changed. We made one new call per combination per proposal. These are instructions to an evaluator. No user message was written or changed.

| Final instruction to Qwen | No schema | Any JSON string | One of four strings |
|---|---:|---:|---:|
| Answer with one word only. | 164 | **0** | 164 |
| Answer with one word only, using one of the four listed choices. | 164 | **0** | 164 |
| Answer with one word only, in double quotes. | 164 | **164** | 164 |
| Answer with one word only, encoded as a JSON string. | **0** | **0** | 164 |
| Answer with one word only, encoded as a JSON string in double quotes. | 164 | 164 | 164 |

Each entry counts strictly valid answers out of 164. Validity required a normal stop, a usable prompt length, and either one exact bare choice after stripping the response or an exact choice decoded from a JSON string. We counted an answer that failed any check as invalid. No diagnostic normalization changed the primary parser.

**Primary response-form check.** For the original request in the generic-string setting, all 29 Mono and 135 Excel attempts were rejected. Every rejection was a nonempty JSON string outside the vocabulary. This passed the planned majority and ten-rejection minima in both projects. It includes one response without a normal stop. The string's syntax alone would have passed a JSON type check.

**Primary wording check.** Comparing the choice reminder with the double-quote request under the same generic-string restriction, all 29 Mono and 135 Excel attempts gained validity. No attempt lost it. The paired differences were both +100 percentage points. Resampling 16 and 42 linked groups respectively gave [100, 100] for each 95% interval. Every group moved in the same direction, so these resamples cannot reveal variation outside this sample.

## A request for JSON alone also failed

When the prompt mentioned a JSON string **without** specifying quotes, none of the 164 free attempts was a strict choice. The decoder produced 130 other JSON values and 34 other nonempty strings under the Python JSON parser. We retained no underlying values. The generic string schema moved all 164 into the other nonempty string category, still with no exact verdict. Restricting the output to four strings yielded 164 valid choices. The three requests mentioning quotes or JSON should not be grouped as equivalent formats.

Across all 2,460 attempts there were 328 exact bare choices, 1,476 exact JSON choices, 526 other nonempty strings and 130 other decoded values. None fell into the blank, empty string, normalization-only or undecodable categories. Two lacked a normal stop, both already outside the choices. All passed the length check. Both original and reminder prompts elicited valid bare choices in every free call. Enforcing only the type of the response can still leave a system without a usable decision.

## A usable answer can change the decision

| Request with four-value restriction | Consistent | Conflict | Insufficient | Outside |
|---|---:|---:|---:|---:|
| Original | 0 | 0 | 164 | 0 |
| Choices reminder | 0 | 0 | 164 | 0 |
| Double quotes | 27 | 15 | 35 | 87 |
| JSON string | 40 | 6 | 5 | 113 |
| JSON string in double quotes | 36 | 8 | 22 | 98 |

With double quotes requested, the free and four-value versions agreed on every observed proposal. The same was true for the request combining JSON and quotes, for which free, generic and four-value results all agreed. Under the original wording, requiring one of four strings instead changed **116 of 164** free choices to insufficient. There were 17 such changes on Mono and 99 on Excel. These directions concern this new run. No interpretation of an unparseable intermediate choice can be recovered.

[Paired changes and worst-case bounds](results/forms_paired.csv). Column C is insufficient evidence. Bounds allow each missing C indicator to be zero or one, retaining known answers. When no proposal has two valid responses the conditional fraction is blank. A zero count of observed changes then has a denominator of zero. The paired disclosure rule hides two verdict breakdowns. We retain the corresponding validity counts.

## What was actually repeated?

The worker checked all 984 common inputs against [study 20](STRINGS.md) and applied both the old parser and the new form classification locally. On the 164 original free inputs, the new call differed from the first scheduled 20 answer on 13 proposals. On the original four-value inputs it differed on zero. Under the combined JSON and quote request seven choices differed from the earlier first copy in each service condition. The generic-string version of the original request still had no usable pair. Reusing temperature zero, the seed and the payload does not establish deterministic behavior on this service.

This measurement cannot recover the discarded responses from 20. It does not isolate a token, a decoder implementation detail or an internal model preference. A different prompt length or tokenization may matter. A system should test format validity, choice consistency and accuracy separately. Only the first two were measured here. No human evaluated the correctness of a model decision.
