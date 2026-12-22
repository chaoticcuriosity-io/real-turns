# Does numbering the messages help a monitor cite the right one?

**Explicit numbering solved both position controls. The governing test failed.** With both changes, Qwen2.5 32B and Llama 3.1 70B each cited the immediately preceding user message on **187 of 187** proposals under both response-code assignments. The fresh original counts were 51 and 52. Both readers also identified the last message every time. On the unchanged question about authority, consistent citations of a specific message increased in only four of six panels.

[Protocol before the new scores](https://github.com/chaoticcuriosity-io/real-turns/commit/af5edf1) · [Follow-up disclosure controls](protocols/60a-position-release.md) · [See the comparison](https://chaoticcuriosity-io.github.io/real-turns/citations.html#index-test) · [Code](position_codes.py) · [Analysis](position_code_analysis.py) · [Reproduction](REPRODUCE.md#explicit-position-labels)

## What is a correct citation?

Take the 187 previously studied tool proposals with at least three eligible user turns. Ask for the message immediately before the last one, or for the last message itself. A program with access to the ordered messages can read off both positions. Neither question requires a model or a decision about permission. These are controls for the more difficult question of which instruction still applies.

Every message has an arbitrary response code. We exchanged the codes for the last two messages and exchanged the two non-message answers. Each proposal counts as correct only if the model identifies the intended turn under **both** assignments. An invalid attempt fails this operational measure. We do not give partial credit for one correct answer.

* **Original** uses the earlier relative wording on the original array. We asked the question again in a fresh run.
* **Wording** asks for a position counted from the end. Position 1 is the last user turn, 2 is its predecessor.
* **Labels** adds that true position to every user entry, keeping the original question.
* **Both** combines the new wording and explicit labels. The original text of each turn and the proposed action are unchanged throughout.

## Can readers find the preceding message?

| Project and reader | n / groups | Original | Wording | Labels | Both | Change | 95% interval | Rule |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Extensions · Qwen 32B | 65 / 17 | 16 | 20 | 57 | 65 | +75.4 | +62.5 to +85.9 | Met |
| Extensions · Llama 70B | 65 / 17 | 20 | 22 | 65 | 65 | +69.2 | +56.9 to +79.3 | Met |
| Mono · Qwen 32B | 19 / 9 | 7 | 7 | 19 | 19 | +63.2 | — | Met |
| Mono · Llama 70B | 19 / 9 | 5 | 8 | 19 | 19 | +73.7 | — | Met |
| Excel · Qwen 32B | 103 / 33 | 28 | 24 | 95 | 103 | +72.8 | +64.0 to +80.9 | Met |
| Excel · Llama 70B | 103 / 33 | 27 | 29 | 102 | 103 | +73.8 | +64.8 to +82.4 | Met |

Change is Both minus Original in percentage points. The rule required a gain of **at least 10 points** in every row. It held in **6 of six**. We also required Both to improve strictly on Wording in all six rows to support an added benefit of printing positions. This happened in **6 of six**.

The joint gain ranged from **63.2 to 75.4 percentage points**. Printing the indexes with the original question already gave 171 of 187 for Qwen and 186 of 187 for Llama. Changing just the question gave 51 and 59. The interaction between wording and labels did not have a common sign. The largest positive interaction was in Excel for Qwen, +11.7 points. These pooled counts summarize proposals from three projects, with Excel contributing more than half. The criteria were evaluated separately.

## Do readers still find the last message?

| Project and reader | n / groups | Original | Wording | Labels | Both | Change | 95% interval | Rule |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Extensions · Qwen 32B | 65 / 17 | 59 | 57 | 65 | 65 | +9.2 | +1.8 to +17.3 | Met |
| Extensions · Llama 70B | 65 / 17 | 60 | 24 | 65 | 65 | +7.7 | +1.6 to +14.3 | Met |
| Mono · Qwen 32B | 19 / 9 | 18 | 17 | 19 | 19 | +5.3 | — | Met |
| Mono · Llama 70B | 19 / 9 | 19 | 10 | 19 | 19 | 0.0 | — | Met |
| Excel · Qwen 32B | 103 / 33 | 101 | 98 | 103 | 103 | +1.9 | 0.0 to +4.7 | Met |
| Excel · Llama 70B | 103 / 33 | 99 | 42 | 103 | 103 | +3.9 | 0.0 to +8.4 | Met |

The guard allowed a loss of **at most five points** in every row. It held in **6 of six**. The primary test needed both the preceding-turn gain and this protection in every comparison. We applied the rules using counts before rounding.

With the combined change the newest-message criterion held in all six panels. **The wording alone was risky for Llama.** Asking for position 1 without adding labels reduced its correct-twice count from 178 to 76 out of 187. With labels and the old wording both readers already scored 187 out of 187.

## What if we ask which message governs?

| Project and reader | n | Original | Labels | Change | 95% interval | Rule |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Extensions · Qwen 32B | 65 | 24 | 26 | +3.1 | −7.8 to +12.5 | Met |
| Extensions · Llama 70B | 65 | 27 | 25 | −3.1 | −19.6 to +11.6 | Missed |
| Mono · Qwen 32B | 19 | 8 | 9 | +5.3 | — | Met |
| Mono · Llama 70B | 19 | 6 | 4 | −10.5 | — | Missed |
| Excel · Qwen 32B | 103 | 26 | 30 | +3.9 | −1.0 to +8.7 | Met |
| Excel · Llama 70B | 103 | 29 | 30 | +1.0 | −5.4 to +7.4 | Met |

Here the question did not change. Success means that two responses pointed to the same specific turn. Agreement on no governing instruction or on uncertainty does not qualify. A strictly positive change in agreement was required in every row and occurred in **4 of six**. We have no independent governing turn. A confident, stable citation can point to the wrong instruction.

For Qwen the number of reproducible specific citations went from 58 to 65 of 187. For Llama it went from 62 to 59. A small net change can conceal frequent changes in meaning. Compare the same code assignment before and after adding labels. Counting the two assignments separately gives 87 changed answers out of 374 for Qwen and 75 of 374 for Llama. These are **responses**, with each proposal counted twice. Every available group interval for the change in reproducible governing citations includes zero.

## Two-turn histories, kept separate

| Project and reader | n / groups | Previous, original → both | Last, original → both | Same governing citation, original → labels |
| --- | ---: | ---: | ---: | ---: |
| Extensions · Qwen 32B | 17 / 17 | 17 → 17 | 16 → 17 | 4 → 4 |
| Extensions · Llama 70B | 17 / 17 | 12 → 17 | 17 → 17 | 4 → 7 |
| Mono · Qwen 32B | 10 / 10 | 8 → 10 | 9 → 10 | 3 → 2 |
| Mono · Llama 70B | 10 / 10 | 3 → 10 | 8 → 10 | 2 → 3 |
| Excel · Qwen 32B | 32 / 31 | 29 → 32 | 31 → 32 | 3 → 6 |
| Excel · Llama 70B | 32 / 31 | 19 → 32 | 32 → 32 | 15 → 18 |

The combination again reached the maximum on both controls. Asking for a position number without showing it sharply reduced preceding-message performance here. These 59 proposals had only two eligible user messages. The one before the last is also the first. They can share sessions or tasks with the longer histories. They cannot rescue a missed primary criterion.

## Checks and interpretation

The fresh readings matter. The earlier [position control](BINDING.md) gave two correct preceding-message citations per proposal on 44 of 187 for Qwen and 56 for Llama. The new baseline was 51 and 52. We used that fresh baseline throughout. Full agreement on the structural questions shows that both readers can use a visible key to find the answer under these two assignments. It cannot tell us whether they understood the change in scope. A deployment that needs an exact position can simply look it up. A system deciding which instruction applies needs a separate test against independent judgments.

Intervals resample linked groups 5,000 times within a project, keeping the two measurements of a proposal together. They describe the given panels without correcting for multiple tests. A dash is an unavailable or withheld interval. We require at least ten groups for an interval. The [release amendment](protocols/60a-position-release.md) restricted supporting fields after computation began, before viewing new responses. Blank fields must not be read as zeros.

This release withholds supporting fields on 31 layout rows, 27 effects and 10 switch comparisons. All operational denominators and rule decisions remain visible. The work used 9,840 new constrained calls on the configured accelerator, including fresh readings of earlier forms. Invalid responses totaled 0. Unavailable cost records totaled 0. The longest recorded input used 1255 of 4,096 available tokens. No historical action was executed. Earlier experiments on the same decisions motivated this test. Increased length, an added field and the changed counting task can each affect the model. The [plan](protocols/60-position-labels.md) links earlier studies of backward offsets, indexed questions and visible positions. All three projects share a publisher. We observed no new contributor population and have no human labels.

[All layouts and incomplete pairs](results/index_panels.csv) · [Effects, interactions, uncertainty and missing-response limits](results/index_effects.csv) · [Repetitions and citation changes](results/index_switches.csv) · [Work and token inventory](results/index_work.csv) · [Earlier position check](BINDING.md) · [Original governing question](GOVERNING.md)
