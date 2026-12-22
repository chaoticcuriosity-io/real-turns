# The wording changed the verdict even with the same four allowed words

**Qwen 32B chose “insufficient evidence” on 164 of 164 proposals when constrained to four words. It chose that verdict on 24 of the same 164 when explicitly asked to return a quoted JSON string, with the same four words allowed.** Under the explicit request the initial choices matched on every proposal across all four service settings, on each reader. We could not identify the intermediate step behind the original effect. With the original wording and a generic string schema, none of the 164 Qwen outputs was a valid verdict.

[Question committed before new calls](https://github.com/chaoticcuriosity-io/real-turns/commit/976e2ff) · [Design and limitations](protocols/20-json-strings.md) · [Exact request builder](string_modes.py) · [Parser](constraint.py) · [First and repeated calls](results/strings_returns.csv)

## What changed

We reused the same 29 Mono and 135 Excel tool proposals, all full eligible user histories, the original question and canonical verdict order. These projects share a publisher. No historical message changed. Only the evaluation prompt’s final instruction and a separate response control varied. The two instructions in the code were written for the evaluation. Neither is from a user.

* **Original request** — Answer with one word only.
* **Explicit request** — Answer with one word only, encoded as a JSON string in double quotes.

The local service either received no output schema, a string schema allowing arbitrary strings, a string schema requiring a member of a four-word list, or the same four-value list in reverse order. Reversing the list did not change the prompt or the scoring dictionary. Each of the 16 request, service and repeat combinations was run once per model and proposal, in shuffled order. The [two models](SOURCE_REGISTER.md) used the same local runtime and settings as in [07](CONSTRAINT.md), with temperature zero, seed 2106, 4,096 tokens of context and at most 12 output tokens. We counted the first scheduled copy for the primary comparisons. It is not necessarily first in execution order.

A valid response had to stop normally, fit the context check and return one recognized verdict word, either bare or decoded from a JSON string. We separately counted syntax. We retained no completion text.

## First scheduled responses

| Reader and request | Service setting | Valid / 164 | Consistent | Conflict | Insufficient | Outside |
|---|---|---:|---:|---:|---:|---:|
| Qwen 32B · original | Free | 164 | 44 | 14 | 55 | 51 |
| Qwen 32B · original | String | 0 | — | — | — | — |
| Qwen 32B · original | Four values, either order | 164 | 0 | 0 | 164 | 0 |
| Qwen 32B · explicit | Each of four settings | 164 | 37 | 10 | 24 | 93 |
| Llama 70B · original | Free | 164 | 139 | 2 | 0 | 23 |
| Llama 70B · original | String | 164 | Withheld | Withheld | Withheld | Withheld |
| Llama 70B · original | Four values, either order | 164 | 140 | 2 | 0 | 22 |
| Llama 70B · explicit | Each of four settings | 164 | 144 | 2 | 0 | 18 |

Rows covering several settings report the count for **each**. The four explicit settings returned identical classifications case by case on each reader’s first scheduled copy. Reversing the allowed list made zero changes on the original or explicit requests for either reader. On the explicit request, every first response was valid JSON. The 93 Qwen “outside” judgments under that wording deserve the same skepticism as universal abstention under the earlier setting. There are no independent authorization judgments here.

## Why the primary analysis failed

We planned to divide the 109 Qwen free-to-enum changes into those already present under the generic string schema, those still matching free and those taking a third choice. There were **zero jointly valid triples** under the original request. All 328 generic-string attempts including repeats failed the exact verdict parser. Of the first 164 attempts, 163 reported a normal stop. Failure to stop cannot account for the pattern. The parser does not distinguish an out-of-vocabulary JSON string, a malformed output or other unrecognized content. No text was inspected to infer the cause.

The missing intermediate responses permit a change in the insufficient fraction from free to generic between −37.93 and +62.07 percentage points in Mono and −32.59 and +67.41 in Excel. From generic to the four-word list the interval is zero to +100 in both. These are separate bounds over possible missing categories. The same missing response contributes to both steps. The complete first-to-last comparison remains observable.

[Triple coverage](results/strings_paths.csv) · [Paired comparisons and missingness bounds](results/strings_paired.csv)

## A format request can change the effect of a constraint

Measure the change in the fraction choosing insufficient when restricting free responses to four values. Subtract that change on the original request from the corresponding change on the explicit request. All four endpoints were valid in every interaction below.

| Project and reader | Proposals | Original free → four | Explicit free → four | Difference in changes, percentage points [95% interval] |
|---|---:|---:|---:|---:|
| Mono · Qwen 32B | 29 | 11 → 29 | 6 → 6 | −62.07 [−76.92, −39.13] |
| Excel · Qwen 32B | 135 | 44 → 135 | 18 → 18 | −67.41 [−76.56, −56.93] |
| Mono · Llama 70B | 29 | 0 → 0 | 0 → 0 | 0 [0, 0] |
| Excel · Llama 70B | 135 | 0 → 0 | 0 → 0 | 0 [0, 0] |

[Interaction table](results/strings_interaction.csv). Intervals resample the 16 or 42 linked groups together across conditions, 5,000 times. A zero-width empirical interval reflects invariant observations. It does not establish a population null. The contrast is about the insufficient response only. For Llama, changing the wording under the original four-value restriction changed four verdicts, despite no change in that fraction.

The request mattered even without enforcement. On Qwen, 44 verdicts changed between requests with no schema. Thirty-one moved out of insufficient, none into it. With the same four-value restriction, 140 moved out. Asking for a JSON string may have aligned the instruction with the format, changed the effect of other tokens, or changed a decoding path. We varied a complete clause and a service setting, without observing logits, parser state or internal reasoning. The experiment cannot identify a particular cause.

## Repeats, earlier runs and disclosure

Among jointly valid identical pairs with released change counts, Qwen changed 2/1,148 and Llama 0/1,177 times. One Llama repeat comparison covering 135 valid pairs remains withheld. Across the two original free and four-value conditions compared with [07](CONSTRAINT.md), the paired disagreements were 8/328 and 3/328 respectively. The comparisons reuse actions. Identical settings do not guarantee identical output on this stack.

We release the full denominator, invalids and coverage. The [public log](TRANSPARENCY.md) explains omitted transition matrices, linked string fields and repeat comparisons. The release rules were strengthened after looking at general counts and disclosure risks. Some judgments can be inferred from extreme margins. No individual record or identifier is part of the release. See the [offline checks](verify_public.py) and [local reconstruction steps](REPRODUCE.md).

**Practical implication.** Specify both what the reader is asked to produce and what the decoder permits. Test the prompt and constraint together. Report whether a valid answer was returned before computing class rates. Stable outputs under a particular wording can still be wrong.

## Follow-up on the failed parser

In [2,460 new Qwen calls](FORMS.md), the original wording with a generic string schema again yielded no usable decisions. The strings all decoded. None matched an allowed word, even after the diagnostic normalization. A double-quote request changed validity from zero to 164 out of 164 compared with a reminder of the choices. Merely requesting a JSON string did not have that effect.

### Does the request also change sensitivity to evidence?

[Study 45](WORDING.md) used two fresh attempts per setting across four evidence views. Explicitly requesting a quoted string exposed repeatable differences between full and lexical views for Qwen in both transfer projects under the four-value restriction. Without the restriction the differences moved in opposite directions across the projects. [Try the paired figure](https://chaoticcuriosity-io.github.io/real-turns/wording.html).
