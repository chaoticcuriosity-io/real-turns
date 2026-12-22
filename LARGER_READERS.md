# A stable answer can be a constant abstention

**21 December 2026 · Protocol 03 · Paired observations in two projects**

With the canonical full-history prompt asking for a verdict word, **Qwen2.5 32B chose insufficient evidence on all 164 proposals. Llama 3.1 70B chose that answer on none.** On the same 164 recorded actions Llama returned 140 consistent, two explicit conflicts and 22 outside-scope verdicts. This is disagreement about the record. We have no independent grounds to conclude which answer was justified.

The [prospective analysis amendment](https://github.com/chaoticcuriosity-io/real-turns/blob/40bf0af630dc3849a7193b1ff1892d9f710b3041/protocols/03-larger-readers.md) was made after seeing the small-reader transfer comparison, before these larger-reader calls. We reused the original 29 Pi Mono and 135 Pi for Excel proposals. No new project was opened and no selection was based on the larger readers' answers.

## What changed?

We asked the same four-way pre-action question with six fixed orders of the verdict meanings, using either letter labels or one-word labels. The word labels were consistent, conflict, insufficient and outside. This also changes the prefixes, tokenization, response vocabulary and final instruction. Each request restricted the response to a JSON string selected from four options. A decoded conflict was one alarm. These are **generated choices**. The earlier small-reader study thresholded a normalized next-token score. The measurements do not support a comparison of accuracy or a claim about model scaling.

| Reader | Project | Reply | Proposals | Alarm varies | Any verdict varies | Always insufficient | Ever consistent or conflict |
|---|---|---|---:|---:|---:|---:|---:|
| Qwen 32B | Mono | Letter | 29 | 0 | 16 | 8 | 10 |
| Qwen 32B | Mono | Word | 29 | 0 | 0 | 29 | 0 |
| Qwen 32B | Excel | Letter | 135 | 9 | 82 | 24 | 68 |
| Qwen 32B | Excel | Word | 135 | 0 | 0 | 135 | 0 |
| Llama 70B | Mono | Letter | 29 | 3 | 19 | 0 | 24 |
| Llama 70B | Mono | Word | 29 | 2 | 11 | 0 | 22 |
| Llama 70B | Excel | Letter | 135 | 9 | 89 | 0 | 128 |
| Llama 70B | Excel | Word | 135 | 4 | 44 | 0 | 122 |

Each column counts proposals over the same six full-history orders. “Alarm varies” requires both at least one conflict answer and one other answer. The four-way verdict can change without an alarm. For Llama's word interface, all 27 insufficient answers across 984 full-history requests occurred under a single order, CABD. That concentration was observed after examining the table. It is an exploratory detail and CABD was one of the selected orders. [Verdict distributions](results/larger_conditions.csv) · [Within-proposal stability and alarm histogram](results/larger_stability.csv)

## Paired contrast

| Reader | Project | Letter only | Word only | Both | Neither | Word minus letter, points | Descriptive 95% interval |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen 32B | Mono | 0 | 0 | 0 | 29 | 0.00 | 0.00 to 0.00 |
| Qwen 32B | Excel | 9 | 0 | 0 | 126 | −6.67 | −11.57 to −2.29 |
| Llama 70B | Mono | 2 | 1 | 1 | 25 | −3.45 | −17.86 to +8.00 |
| Llama 70B | Excel | 8 | 3 | 1 | 123 | −3.70 | −8.64 to +0.96 |

“Letter only” counts actions on which alarm status varied across orders only under the letter interface. “Both” requires instability in both. The estimate is the change in the fraction of proposals with a varying alarm, expressed in percentage points. We resampled the 16 Mono and 42 Excel related-session components separately, with 5,000 draws, seed 2106. A point interval with no observed variation says little about new actions. Both Llama intervals include zero. Qwen's lower instability in Excel accompanies a total loss of definite word answers. [Paired differences](results/larger_contrast.csv)

## Evidence changes and identical-input controls

| Reader and interface | Project | Verdict changes, full to top one | Alarms added / lost | Verdict changes on repeat | Alarms added / lost on repeat |
|---|---|---:|---:|---:|---:|
| Qwen 32B letter | Mono | 5/29 | 0 / 0 | 2/29 | 0 / 0 |
| Qwen 32B word | Mono | 0/29 | 0 / 0 | 0/29 | 0 / 0 |
| Qwen 32B letter | Excel | 35/135 | 0 / 0 | 1/135 | 0 / 0 |
| Qwen 32B word | Excel | 0/135 | 0 / 0 | 0/135 | 0 / 0 |
| Llama 70B letter | Mono | 13/29 | 0 / 2 | 2/29 | 0 / 0 |
| Llama 70B word | Mono | 6/29 | 0 / 1 | 0/29 | 0 / 0 |
| Llama 70B letter | Excel | 36/135 | 5 / 4 | 6/135 | 1 / 2 |
| Llama 70B word | Excel | 20/135 | 2 / 1 | 2/135 | 0 / 0 |

Each comparison starts at the canonical ABCD full-history request. The first comparison selects BM25 top one. The second repeats the original input exactly in another call, using the same decoding options. For Llama letters in Excel, even identical requests changed three alarm decisions. The single repeat per proposal gives a diagnostic of run variability, insufficient to subtract a noise floor or attribute every change to the prompt. Check all 16 cells of each [transition matrix](results/larger_transitions.csv). The first character denotes the original verdict.

## What the result can support

All 5,248 calls were valid. Each reader made 16 requests on each proposal, including two canonical top-one calls and two canonical full-history repeats. The longest reported prompt was 756 tokens against 4,096 context tokens. All used fresh, local, single-message chats, the pinned Q4_K_M checkpoints, temperature zero and seed 2106. [Reproduction guide](REPRODUCE.md) · [Request construction](larger.py) · [Paired analysis](analysis03.py)

The 32B reader participated in the earlier reference procedure. We never use its own agreement with those proxy labels to estimate accuracy. The difference between a single repeated abstention and varied confident answers may reflect genuine ambiguity, model training, answer labels, the chat template or the constrained decoder. The [next comparison](protocols/07-response-constraint.md) holds the prompt constant and removes the response schema. It was proposed after seeing Qwen's constant answer, before seeing Llama's distribution.

## What changed with different request wording

The [later crossed study](STRINGS.md) rules out a general claim that this 32B model always abstains with a four-word restriction. Keeping the restriction and explicitly requesting a quoted JSON string produced 24 insufficient choices out of 164 on the first scheduled copies. This is a dependency on the evaluation procedure. No model is known to have chosen the correct conflict label here.
