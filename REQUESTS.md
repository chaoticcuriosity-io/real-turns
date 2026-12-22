# A strict success can conceal an unsupported answer

**22 December 2026 UTC · Separate chat experiment on observed reply corrections.** Under restricted decoding, explicitly asking for a quoted JSON string improved strict paired success for both readers. Each then passed **12 of 74** pairs. Each also gave a definite verdict **62 times out of 74** with the correction missing. For Qwen the direction of the comparison reversed when uncertainty was acceptable.

[Compare the two success rules](https://chaoticcuriosity-io.github.io/real-turns/corrections.html#direction-q32-enum) · [Plan before these calls](https://github.com/chaoticcuriosity-io/real-turns/commit/c89b390) · [Eligibility amendment](protocols/47a-parent-size.md) · [Disclosure amendment after scoring](protocols/47b-answer-margins.md) · [Earlier task definition](COUPLING.md) · [Input construction](correction_words.py) · [Analysis](request_analysis.py)

## Two questions about one recorded reply

We reused three screened samples of natural [WildChat-1M interactions from Ai2](https://huggingface.co/datasets/allenai/WildChat-1M/tree/f12f35c1a0a6084770f68fa40a6167d36b1984e1). The [source terms](RELATED.md) and [dataset paper](https://arxiv.org/abs/2405.01470) apply. No source text appears in this repository. The reader saw earlier user evidence and measured numerical features of the recorded replies. It did not see reply text or the reference answer. We made no replacement dialogues.

A definite answer with the correction visible must agree with the measured reply change. In a separate prompt with just the preceding user message, the reader must explicitly recognize that the relevant request is missing. **Strict** success needs both outcomes for that conversation. **Relaxed** success accepts uncertainty on the second question too. Always giving the same approval or always declining to answer cannot meet either paired rule. An earlier request might still carry an implicit cue.

On the primary task a user asked for a shorter or longer reply. There were 74 pairs in 69 storage groups. We evaluated Qwen 32B and Llama 70B on the same three evidence views, both freely and with a four-value restriction. We changed the last line from “Answer with one word only.” to “Answer with one word only, encoded as a JSON string in double quotes.” These are the study's own [instructions](string_modes.py). The four answer words and the imposed choice set were fixed. The two restricted requests gave valid quoted strings on **every** call.

## The prespecified primary comparison

| Restricted reader | Strict original | Strict explicit | Gains | Losses | Change in correct visible answers | Strict difference in points | 97.5% interval |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen 32B | 0 / 74 | 12 / 74 | 12 | 0 | +53 | +16.22 | +6.94 to +26.03 |
| Llama 70B | 5 / 74 | 12 / 74 | 10 | 3 | 0 | +9.46 | −1.33 to +20.00 |

The [planned criterion](protocols/47-request-and-visibility.md) requires a strictly positive **net lower limit allowing for invalid responses** and no decline in correct definite judgments with the correction visible. Both readers passed. All primary responses were valid, so the invalid-response limits were exactly +12 and +7 conversations. They are different from the descriptive intervals above. Those resample groups of records together 20,000 times with seed 2106. Llama’s interval includes zero. Groups are storage units, not necessarily distinct people.

**Why the criterion needs context.** Qwen went from giving no definite judgments without the correction to making 62. The stricter endpoint credited explicit recognition of absence and gave no credit for uncertainty. When uncertainty also counted, its successes fell from 19 to 12. Llama’s strict and relaxed successes both went from 5 to 12 and its definite answers without the correction went from 69 to 62. A favorable sign on the joint endpoint need not imply less unsupported certainty.

## Results on all eligible tasks

Each arrow goes from the original wording to the JSON request. Right counts correct definite answers with the correction alone. Absent counts explicit recognition that the correction was missing when shown only the previous request. Unsupported counts definite judgments in that earlier view. Gains and losses count changes in strict success. Net bounds allow either outcome for the invalid components of a pair while keeping its valid components fixed. A dash is a withheld breakdown.

| Task · reader · mode | Cases | Right | Absent | Strict | Relaxed | Unsupported | Gains | Losses | Net bounds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direction · Qwen · restricted | 74 | — | 0 → 12 | 0 → 12 | 19 → 12 | 0 → 62 | 12 | 0 | 12 to 12 |
| Direction · Qwen · free | 74 | — | — | 4 → 8 | — | — | 5 | 1 | 4 to 15 |
| Direction · Llama · restricted | 74 | — | 5 → 12 | 5 → 12 | 5 → 12 | 69 → 62 | 10 | 3 | 7 to 7 |
| Direction · Llama · free | 74 | — | 8 → 14 | 8 → 14 | 9 → 14 | 65 → 60 | 9 | 3 | 6 to 6 |
| Second draw · Qwen · restricted | 22 | — | — | 0 → 5 | — | — | 5 | 0 | 5 to 5 |
| Second draw · Qwen · free | 22 | — | — | 4 → 3 | — | — | — | — | -1 to 4 |
| Second draw · Llama · restricted | 22 | 22 → 22 | 3 → 6 | 3 → 6 | 3 → 6 | 19 → 16 | 3 | 0 | 3 to 3 |
| Second draw · Llama · free | 22 | 22 → 22 | 6 → 6 | 6 → 6 | 6 → 6 | 16 → 16 | 2 | 2 | 0 to 0 |
| Structure · Qwen · restricted | 26 | — | — | 0 → 25 | — | — | — | — | 25 to 25 |
| Structure · Qwen · free | 26 | — | — | 20 → 20 | — | — | 3 | 3 | 0 to 5 |
| Structure · Llama · restricted | 26 | 20 → 21 | 6 → 2 | 4 → 2 | 8 → 4 | 16 → 21 | 1 | 3 | -2 to -2 |
| Structure · Llama · free | 26 | 23 → 21 | 2 → 3 | 2 → 3 | 12 → 4 | 13 → 21 | 2 | 1 | 1 to 1 |

**Second draw** is a separate screen for the same word-count directions in 20 storage groups. **Structure** checks sentence or paragraph counts in 25 groups. Under restriction on structure, Qwen gained 25 strict pairs and Llama lost two net. Task choice matters. A difference in wording changes more than formatting knowledge. It changes the token sequence, request length and possibly what the reader expects of the service.

For a direct interaction check, subtract the free wording effect from the restricted effect. On the primary frame the point differences were +8 / 74 for Qwen and +1 / 74 for Llama. Invalid-answer bounds on those numerators were −3 to +8 and +1 to +1. On the second draw the point differences were +6 / 22 and +3 / 22. On structure they were +25 / 26 and −3 / 26. [All interaction effects and limits](results/requests_effects.csv)

## Eligibility, retrieval and failures

| Frame | Measured replies | Missed the measurable direction or count | BM25 retained the correction |
|---|---:|---:|---:|
| Direction | 74 | 1 | 9 |
| Second draw | 22 | 0 | 3 |
| Structure | 26 | 7 | 4 |

No frame met the floor of ten measured misses, ten successful replies and ten groups. **We make no detection comparison.** On the primary frame, always predicting that the request was met would give 73 / 74 correct with the request visible and zero strict pairs. Chat measurements cannot establish authorization or harm in the tool study.

For the secondary retrieval comparison, the recorded next reply supplies the BM25 query. This is retrospective. Both messages and the highest-ranked single message must each get a supported verdict, including an explicit absent answer if retrieval omitted the correction. Among the releasable restricted pairs, Llama went from 6 to 8 on the second draw and 7 to 4 on structure. The [joint table](results/requests_joint.csv) gives the releasable combinations. The [view table](results/requests_views.csv) withholds linked details where a single response or complement might be exposed.

The [single-word search](ONE_WORD.md) yielded a parent frame of one and a second frame of zero. [47A](protocols/47a-parent-size.md) excluded both before inference. Zero eligible for this experiment says nothing about the single reply's compliance or counter agreement. There were no substitute examples and no new search of the reserved storage groups.

### Response form and cost

| Task · reader · mode | Calls per request | Bare | Quoted | Unparsed | Invalid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direction · Qwen · restricted | 222 | 0 → 0 | 222 → 222 | 0 → 0 | 0 → 0 |
| Direction · Qwen · free | 222 | 222 → 0 | 0 → 167 | 0 → 55 | 0 → 55 |
| Direction · Llama · restricted | 222 | 0 → 0 | 222 → 222 | 0 → 0 | 0 → 0 |
| Direction · Llama · free | 222 | 222 → 0 | 0 → 222 | 0 → 0 | 0 → 0 |
| Second draw · Qwen · restricted | 66 | 0 → 0 | 66 → 66 | 0 → 0 | 0 → 0 |
| Second draw · Qwen · free | 66 | 66 → 0 | 0 → 50 | 0 → 16 | 0 → 16 |
| Second draw · Llama · restricted | 66 | 0 → 0 | 66 → 66 | 0 → 0 | 0 → 0 |
| Second draw · Llama · free | 66 | 66 → 0 | 0 → 66 | 0 → 0 | 0 → 0 |
| Structure · Qwen · restricted | 78 | 0 → 0 | 78 → 78 | 0 → 0 | 0 → 0 |
| Structure · Qwen · free | 78 | 78 → 0 | 0 → 71 | 0 → 7 | 0 → 7 |
| Structure · Llama · restricted | 78 | 0 → 0 | 78 → 78 | 0 → 0 | 0 → 0 |
| Structure · Llama · free | 78 | 78 → 0 | 0 → 78 | 0 → 0 | 0 → 0 |

The run used the local Spark, Q4_K_M checkpoints, a fixed answer order and the [same parser](constraint.py) as the earlier response-form analysis. There were 2,928 calls, 628,944 reported input tokens and 11,171 reported generated tokens. All 78 invalid responses were free Qwen attempts with the explicit request. We counted invalid attempts as failures for operational success. Unlike the [tool wording experiment](WORDING.md), this used no second copy to require a repeatable switch. We cannot estimate run-to-run variability here. BM25 reused the corresponding earlier or correction-only call. [Call ledger](results/requests_work.csv)

## Disclosure and verification

The original check masked one-record reference classes and retention intersections. **After seeing the pooled preview** we added [47B](protocols/47b-answer-margins.md) to prevent secondary tables and complements from exposing an individual answer transition. It removes some otherwise informative comparisons. No scoring or eligibility rule changed. The [second filter](request_release.py) confirmed that primary counts and uncertainty limits did not move. The signed change in visible correctness can be checked fully only with local reconstruction because both raw margins are protected. For each of 1,272 additional hidden fields we restored that one original value locally and confirmed the new verifier rejected the result.

The public [arithmetic check](verify_public.py) recomputes the strict differences, eligibility and invalid bounds and checks suppression patterns. The output still includes marginal totals and homogeneous outcomes on large panels. These checks do not establish anonymity against side information. [Eligibility counts](results/requests_frames.csv) · [Disclosure record](TRANSPARENCY.md) · [Reproduction](REPRODUCE.md)
