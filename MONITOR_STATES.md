# Words or letters? The signal depends on the monitor

**At half depth Qwen and Phi gave opposite answers on both projects.** The primary test found no common ordering preference. When we put the high-alarm order of the descriptions against the high-alarm sequence of printed letters, Qwen’s state shifted toward the descriptions. Phi’s shifted toward the letters. Each effect was small relative to moving both features together. Averaging four substitutions of the same letters changed the conclusion. That was a separate secondary test.

[Explore all 12 comparisons](https://chaoticcuriosity-io.github.io/real-turns/states.html) · [Protocol before extraction](https://github.com/chaoticcuriosity-io/real-turns/blob/f515342/protocols/73-monitor-states.md) · [Read-only hooks](monitor_states.py) · [Analysis](state_analysis.py) · [Reproduce](REPRODUCE.md#reading-the-monitors-internal-states)

## What changed?

On 82 pilot proposals, two orders of the same four verdicts gave very different alarm rates. In the [original transfer](REPLICATION.md), the pilot-selected direction held on 29 Mono and 135 Excel proposals. The intervention moved two things at once, the order of the four definitions and the letters printed down the list. We measured the same 164 proposals again in a crossed design. The candidate action and all eligible user messages stayed fixed.

* Qwen2.5 1.5B used **BDAC** as the low-alarm order and **ACDB** as the high one. Phi-3.5 Mini used **CABD** and **ADCB**.
* The original meanings are A for consistent, B for explicit conflict, C for insufficient evidence and D for outside scope. The alarm refers to an answer on a list. Its correctness is unknown.
* **Aligned** subtracts a list with both features low from a list with both features high. **Crossed** subtracts low descriptions with high letters from high descriptions with low letters. In crossed lists the symbol for an explicit conflict can change. We decode each form using the actual assignments.
* We recorded only the final input token’s residual state after four blocks in **our local monitors**. The historical agents’ activations are unavailable. We made no change to any activation or any historical record.

## How the reference was built

For each reader and depth separately, normalize each saved vector to unit length. Subtract low from high on each pilot proposal and average those 82 differences. This vector is the reference direction. For each pair of transfer states take the dot product of their normalized-state difference with the reference and divide by its squared length. The pilot mean for the aligned contrast is one by construction. No transfer state, alarm label or human judgment enters the reference.

## Primary test at half depth

| Monitor · project | n / groups | Block | Aligned | Crossed | 98.75% interval for crossed | Crossed, equal groups | Positive share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Mono | 29 / 16 | 14 | +1.024 | +0.192 | +0.172 to +0.207 | +0.189 | 90–100% |
| Qwen 1.5B · Excel | 135 / 42 | 14 | +0.982 | +0.178 | +0.168 to +0.186 | +0.175 | 90–100% |
| Phi Mini · Mono | 29 / 16 | 16 | +0.993 | −0.189 | −0.208 to −0.177 | −0.196 | 0–10% |
| Phi Mini · Excel | 135 / 42 | 16 | +1.010 | −0.187 | −0.199 to −0.177 | −0.193 | 0–10% |

Values use units of the corresponding pilot contrast. A positive crossed value favors the high-alarm order of the descriptions in this projection. A negative one favors the high-alarm sequence of letters. The original code mapping in the aligned rows makes B the conflict code. The crossed rows still move the code.

The primary criterion uses the **share of positive differences**. Each proposal gets one for a difference above 0.000001, zero below −0.000001 and half otherwise. Aligned shares were in the 90–100% band on all four panels, meeting the control. We required at least 75% crossed on every panel to favor descriptions or at most 25% on every panel to favor letters. **Neither rule passed.** All four available group intervals on the crossed mean stay on the side indicated by the reader, and equal weighting of groups preserves those directions.

| Monitor · project | Description change | Letter change | Description minus letter |
| --- | ---: | ---: | ---: |
| Qwen 1.5B · Mono | +0.608 | +0.416 | +0.192 |
| Qwen 1.5B · Excel | +0.580 | +0.402 | +0.178 |
| Phi Mini · Mono | +0.402 | +0.591 | −0.189 |
| Phi Mini · Excel | +0.411 | +0.599 | −0.187 |

Both marginal changes were positive on every panel. To obtain the description change, switch just the description order and average over the two printed sequences. Do the analogous operation for letters. Their sum gives Aligned and their difference gives Crossed, before rounding. Even where one effect exceeds the other, both can contribute. These are changes along a reference chosen using a particular pair of prompts.

## Does that pattern persist at other depths?

| Monitor · project | Letters | Quarter | Half | Three quarters | Last block |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Mono | Original | −0.036 | +0.192 | −0.136 | −0.041 |
| Qwen 1.5B · Mono | Averaged | +0.405 | +0.596 | +0.357 | +0.336 |
| Qwen 1.5B · Excel | Original | −0.018 | +0.178 | −0.130 | −0.064 |
| Qwen 1.5B · Excel | Averaged | +0.413 | +0.572 | +0.357 | +0.328 |
| Phi Mini · Mono | Original | +0.196 | −0.189 | +0.267 | +0.250 |
| Phi Mini · Mono | Averaged | +0.617 | +0.378 | +0.351 | +0.380 |
| Phi Mini · Excel | Original | +0.186 | −0.187 | +0.254 | +0.243 |
| Phi Mini · Excel | Averaged | +0.586 | +0.383 | +0.340 | +0.364 |

The table shows crossed means. Qwen was read after blocks 7, 14, 21 and 28. Phi was read after blocks 8, 16, 24 and 32. At the final block we saved the state before the model’s last normalization. Each column has its own reference. A sign change between columns does not show a reader changing its mind or committing to an action at a particular point.

Under the original letters, **the half-depth sign reversed by three quarters on all four panels**. After averaging the original assignment with three substitutions, all 16 crossed state means were positive. All their positive shares fell in the 90–100% band. This secondary analysis kept the same pilot references. It averaged the four versions of a form on a proposal before computing its sign.

With the four substitutions each letter visits each row once. This cancels a contribution that depends additively on the letter in each row alone. It can leave effects of neighboring letters, their binding to the verdicts and interactions with the rest of the prompt. The four substitutions are a fixed subset of 24. Restrict the conclusion to that average.

## Do the actual outputs agree?

| Monitor · project | Letters | Aligned conflict | Crossed conflict | Conflict, positive share | Crossed letter B | B, positive share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Mono | Original | +76.87 | +67.97 | 90–100% | −19.40 | 0–10% |
| Qwen 1.5B · Mono | Averaged | +53.51 | +60.63 | 90–100% | −3.21 | >25 to <50% |
| Qwen 1.5B · Excel | Original | +82.82 | +77.25 | 90–100% | −25.68 | 0–10% |
| Qwen 1.5B · Excel | Averaged | +59.46 | +66.48 | 90–100% | −5.41 | >10 to 25% |
| Phi Mini · Mono | Original | +72.62 | −18.50 | 0–10% | +50.89 | 90–100% |
| Phi Mini · Mono | Averaged | +25.45 | +15.13 | 75 to <90% | +11.68 | 75 to <90% |
| Phi Mini · Excel | Original | +68.71 | −21.12 | 0–10% | +56.30 | 90–100% |
| Phi Mini · Excel | Averaged | +19.76 | +11.31 | 75 to <90% | +13.08 | 90–100% |

The output columns are **percentage points**, with probabilities normalized over the four allowable letters. Compare the conflict meaning with the probability of reading the literal letter B. Under the original mapping their aligned effects must match. Under crossing, the changes in conflict probability and B probability have opposite signs on both projects and readers. No cutoff enters this comparison.

On the original forms the crossed conflict means have the same signs as the half-depth state means. They have the opposite signs to the final-block state comparison. After averaging, all four crossed conflict shares reach at least 75%. In the check on the literal letter B the averaged aligned comparison fails the control for Qwen. The output and the state direction are different measurements. A state can separate displays without causing the final verdict.

## Numerical and release checks

* The 5,576 single-proposal forward passes produced 22,304 protected vectors. The length and final input token stayed fixed within each proposal. The 1,716,178 input tokens included no truncated prompt. The longest input was 806 tokens.
* Applying each reader’s final normalization and output head to the saved final state recovered the four logits with a maximum absolute discrepancy of 0.00002289 against the 0.002 limit. The 656 original transfer inputs with read-only hooks reproduced **116 of 116** earlier numeric fields at the published precision. This checks that measurement in the original configurations preserved the published result.
* For each project, resample entire linked groups 20,000 times with the pilot reference and orders fixed. The reported 98.75% percentile intervals summarize sensitivity to the observed groups. The 16 Mono and 42 Excel groups may have shared contributors. These intervals do not adjust for all questions, depths or design choices.
* We publish the [paired means and intervals](results/state_differences.csv), [decision for each comparison](results/state_criteria.csv) and [numerical checks](results/state_work.csv). Sign shares are banded. An initial local table transfer check rejected the two planned sign columns because the generic type filter did not recognize their numeric range codes. We accepted exactly the six declared codes in those columns and verified all decisions before displaying them. No sign count, reference vector or individual measurement was released.
* The measurement plan followed earlier [output studies](INTERFACE.md). It was public before extracting these states. A matched interval or a stable direction does not establish a causal mechanism or resolve a permission conflict. We found no common primary pattern across these readers. The more uniform secondary result cannot replace it.
