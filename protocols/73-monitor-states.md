# 73 · What part of a verdict display carries across projects inside a monitor?

**22 December 2026 UTC, before extracting states.** The [selected high and low orders](02-replication.md) changed how often two readers raised an alarm. Moving rows changes the sequence of both the **verdict descriptions** and the **printed letters**. What happens when the two orders point opposite ways? Does the difference visible in the middle of the reader track the descriptions, the letters or neither? Does the model’s final conflict score give the same answer?

This is a descriptive representation study on familiar records. The pilot extremes, all transfer results and related output measurements on the [complete set of displays](../INTERFACE.md) are known. The small readers have already seen all these prompts. The fresh measurements are the internal states and a matched FP32 scoring pass. The public decision below precedes those measurements. No external registration, new corpus, independent judge or hidden state of an original historical agent is involved.

## Hold the evidence fixed

Use the original local Qwen2.5 1.5B and Phi-3.5 Mini monitors. Use all 82 Extensions tool proposals as a reference for a geometric comparison. Use the same 29 Mono and 135 Excel proposals for the four comparisons. Do not use any review label or proxy verdict. Do not update weights, fit thresholds, optimize a classifier or reselect orders based on a state, score or transfer. The observations remain the first qualifying tool calls on natural branches. They need not involve an update or a conflict. A project can share a contributor with the reference.

Keep the visible user history, proposed action, task, question and four verdict descriptions fixed. Never change, generate or execute any part of the historical observation. No later result, assistant reasoning or inferred authority. The full-history monitor uses the same serialized questions and tokenization as [the FP32 replay](../replay_transfer.py). The rows of options are the only part of a prompt that can differ.

| Reader | Low order | High order | Residual states after blocks |
|---|---|---|---|
| Qwen | BDAC | ACDB | 7, **14**, 21, 28 |
| Phi | CABD | ADCB | 8, **16**, 24, 32 |

A, B, C and D stand for the original meanings consistent, conflict, insufficient and out of scope, respectively. Independently choose low (0) or high (1) for the order of the **descriptions**, then low or high for the sequence of **letters printed down the rows**. Thus 10 uses the high description order and the low letter order, and 01 does the reverse. The aligned 00 and 11 reproduce the low and high prompts exactly. In the two crossed forms a letter’s meaning can change. Always decode conflict using the actual letter printed beside the conflict description.

On Extensions measure 00 and 11 in the original lettering only. On Mono and Excel measure all four forms under the original lettering and under each of three further substitutions. Map ABCD to BADC, CDAB or DCBA **after** choosing the two orders. These four assignments together print each label once in each row for any given form. A cyclic shift can coincide with the other Qwen order, which would duplicate displays. Require 16 distinct prompts per proposal per reader and no changes in the historical payload, token count or final prompt token across them. Check every aligned original against both instrument implementations. Expect 164 reference and 2,624 transfer passes per reader, 5,576 total.

## Primary measurement

Batch one. Use the replay’s pinned weights, templates, FP32 arithmetic after loading, TF32 disabled, SDPA and evaluation mode. No truncation. Record four single-token answer logits and full-vocabulary choice mass before generation. For the final input token only, save a copy of the residual vector after each specified block, **before** the final normalization on the last one. The two readers have different depths and widths. Read-only hooks must return nothing. No interventions or changes to decoding. Check the input embedding is identical across a proposal’s forms. Check that applying the reader’s own final normalization and output head to its saved last state recovers the four logits to within 0.002 each. Also require the original 656 transfer prompts to reproduce every published primary and threshold field at its original precision.

Convert each saved state to float64 and divide by its Euclidean norm. Represent each reader and depth in its own coordinates. Average the paired vector difference 11 minus 00 over the 82 Extensions proposals. This difference, called **d**, is a reference for that depth. Compute the dot product of a transfer state with d, divided by d’s squared norm. The reference mean high-minus-low contrast then equals one. Only differences in this scalar matter. The comparison can be expressed as inner products between pairs of observed differences. The project under test contributes nothing to the reference. No human decision is being predicted.

For each proposal compute two differences at **half depth** with the original letters.

* **Aligned** equals the projection of 11 minus that of 00. A positive value indicates that the reference contrast carries over in the same direction.
* **Crossed** equals the projection of 10 minus that of 01. A positive value favors the high description order in this readout. A negative value favors the high printed-letter sequence.

Give each proposal one point for a difference above 0.000001, zero below −0.000001 and half a point otherwise. Average over every proposal in a panel. Use fixed bands to report these fractions. At least 90% on the aligned comparison in **every** panel is necessary for interpreting a common preference. Then require **at least 75% crossed in all four panels** to call the description order favored, or **at most 25% in all four** to call the printed sequence favored. Otherwise report no common result. These are descriptive consistency requirements set here, without a safety or significance interpretation. They apply to the original letters only. No substitution of another layer, recoding or project.

## Secondary checks

1. Repeat at quarter depth, three quarters and the last block. Report all depths even if some differ in sign. Do not infer when a model commits or what it attends to from the first observed positive contrast.
2. Separately apply the same two contrasts to the model’s four-way conflict probability using each form’s true mapping. Repeat for the probability of **literal B** regardless of meaning. These outputs use the original 0.000001 tie tolerance and percentage points for mean differences. Check the aligned comparisons agree under the original lettering. Do not apply the original alarm cutoff to a projection.
3. For every measurement, report the original and the equal-weight average over the four letter substitutions including the original. Take the mean score within a form and proposal before applying the sign rule. Keep d fixed throughout. Balancing absolute letters still leaves differences in symbol sequences and in which symbol is attached to which meaning.
4. Report the two marginal effects for each measurement. Changing only the descriptions from low to high averaged over the two letter orders equals half the sum of the aligned and crossed differences. Changing only the printed sequence equals half their difference. Check these identities against the direct calculations. A contrast compares signed effects of the two specific edits. It need not reveal an exclusive reliance on one feature.

## Uncertainty, failure and release

Retain the complete 16 and 42 linked groups. For aligned and crossed **means**, show equal weighting by group and 98.75% descriptive percentile intervals from 20,000 paired group draws with replacement. Reset Python random.Random(2106) per project. Use choices on sorted group labels, all original proposals within each sampled group, the same draws for both readers and all conditions, and one-based endpoints 125 and 19,875. The reference and orders remain fixed. No interval on a population of users or on a first layer of emergence. No global multiplicity guarantee.

Use all proposals. Halt on a missing or ineligible input, partial reader, length over 3,072, nonfinite vector or output, zero reference length, unverified weight or prompt, model shape change, duplicate form, failed replay or failed algebraic check. Save private resumable state, allow a repeat of the identical computation after interruption, and disclose any exception or amendment. Check progress counts only during extraction. Do not inspect contrasts before both readers finish and all release checks pass.

No vector, single proposal, identifier, activation direction, log or prompt leaves the protected workspace. Release whole project aggregates with at least ten groups. For a nonzero mean require more than one contributing proposal. For proportions report only **[0,10%], (10%,25%], (25%,50%), [50%,75%), [75%,90%), [90%,100%]**. Verify every published category could cover multiple distinct positive counts even without ties. No exact sign or alarm counts, per-form outcomes, example decisions, leave-one-out endpoints or group breakdowns. Report computational checks separately. A diagnostic can be informative about the instrument without giving a single verdict on an agent.

## Boundaries

The comparison may reflect wording position, punctuation, associations between neighboring tokens, label binding, fixed prompt structure or a combination. Directional information in a saved state does not prove causal use by the reader. The changing symbol for conflict on the crossed forms is a particular threat to interpreting the final probabilities. Reading a symbol, preferring a row and recognizing adequate authority are distinct tasks. No inference here repairs the missing evidence about which decisions were correct.
