# Do two selected messages preserve the full-history judgment?

**Reserving a slot for the newest user message brought the reader closer to its full-history scores in only one of four primary transfer comparisons.** On the other three it moved farther away. The proposed common direction failed. On Pi for Excel both small readers moved farther away, but the Phi interval spans zero. A faithful copy of the full-history reader could still be wrong.

[Protocol 22](protocols/22-reader-fidelity.md) · [Scoring](fidelity.py) · [Analysis](fidelity_analysis.py) · [Disclosure controls](release_cells.py) · [All paired comparisons](results/fidelity_primary.csv)

## The comparison

We used all 187 uninterrupted tool proposals with three or more eligible user messages. The newest message can be an ordinary follow-up. Two selectors had exactly two slots. Lexical used the highest BM25 scores against the proposed action. The other kept the newest message and the best different lexical match. Each showed whole original messages in chronological order with the same proposal. The two choices coincided on 131 proposals.

For each policy compare the reader’s four verdict scores with those from the same reader on all eligible user turns. The distance is half the sum of the four absolute probability differences, also called total variation distance. It is zero for two identical distributions and at most one. First remap the letters to meanings and average over 16 balanced displays. The table uses distance × 100. **A negative gap means the newest-first policy was closer.** The result is about a reader’s response. A reader that ignores evidence altogether can attain zero distance.

| Project and reader | Proposals | Lexical | Newest first | Gap [95% interval] | Closer / farther / tied |
|---|---:|---:|---:|---|---:|
| Extensions · Qwen 1.5B | 65 | 11.13 | 10.56 | −0.57 [−1.93, +0.75] | 17 / 16 / 32 |
| Extensions · Phi Mini | 65 | 15.78 | 16.88 | +1.10 [−1.29, +3.41] | 10 / 23 / 32 |
| Mono · Qwen 1.5B | 19 | 8.94 | 9.10 | +0.16 | 2 / 3 / 14 |
| Mono · Phi Mini | 19 | 9.08 | 8.32 | −0.76 | 3 / 2 / 14 |
| Excel · Qwen 1.5B | 103 | 11.37 | 12.03 | +0.67 [+0.10, +1.35] | 5 / 13 / 85 |
| Excel · Phi Mini | 103 | 12.65 | 13.40 | +0.75 [−0.36, +1.99] | 6 / 12 / 85 |

The 95% intervals are descriptive, based on 5,000 paired resamples of linked components within project. There are 17, 9 and 33 components respectively. We omit intervals below ten. The test required four negative mean gaps on Mono and Excel. It is a sign check. We have no basis for a population claim or a claim of statistical superiority based on one of several intervals.

### The denominator matters

Only 18 of the 103 Excel tool proposals actually show different messages under the two selectors. Among those 18, the mean increase in distance was 3.82 points for Qwen and 4.28 for Phi. Switching the policy changed a discrete verdict on just one and two proposals respectively. For Qwen, the two-message rule raised four conflict alarms under lexical and five under newest first. Phi raised two under both. Equal alarm totals cannot tell us whether the same proposals were flagged.

A fixed number of messages does not imply a fixed number of tokens. On Excel the average Qwen prompts used 240 and 234 tokens respectively. Phi used 239 and 233. [All views, lengths and alarm flows](results/fidelity_views.csv) · [Separate fixed token caps](EVIDENCE.md)

## Attempts to explain it

* **Different display.** With the canonical display alone and with a pair of opposite lists, both small readers favored newest first on Mono and lexical on Excel in each alternative display. In particular, Qwen on Mono moved from −0.72 points in the canonical display to +0.16 under the balanced average. No presentation established a common direction.
* **Two other readers.** With 16 displays, the gaps for Qwen 7B were −3.14, +0.84 and −0.01 points in Extensions, Mono and Excel. Mistral 7B gave +1.41, −0.31 and +0.45. Counts and magnitudes need not agree. Mistral on the pilot moved closer on 19 and farther on 14 proposals, yet the increases outweighed the reductions.
* **Agreed governing message.** On just those proposals with a [four-answer nomination](GOVERNING.md), we replaced the single highest lexical match by that one original message. Qwen 1.5B moved closer in all three projects by 1.28, 4.78 and 2.58 points. Phi moved farther away by 3.50, 0.23 and 4.26. Mistral moved closer in all three and Qwen 7B farther in all three. The denominators are only 9, 4 and 16. None of the four tested readers selected its own reference in this experiment. Some models still share a family.
* **When a citation is recovered.** The two Mono proposals where newest first restored the four-answer citation split evenly on Qwen 1.5B. Both moved closer on Phi and farther on Qwen 7B. Mistral split evenly. We withhold the other changes that could reveal one proposal’s result. A recovered citation alone cannot determine the direction of the score change. [By citation status](results/fidelity_coverage.csv) · [Four- and six-answer selection comparisons](results/fidelity_selection.csv)

## Accounting

Each reader evaluated 836 distinct inputs under 17 displays, or 14,212 requests. Identical inputs shared a score within a display. All 187 proposals remained eligible on all four readers. Across the seven nonconditional views there were 22,253 logical presentations per reader. In the order Qwen 1.5B, Phi, Qwen 7B and Mistral, exact leading-letter ties occurred 1,296, 1,418, 357 and 185 times. The minimum observed next-token mass on the four letters was 99.78%, 99.99%, 76.34% and 98.93% respectively, rounded. The longest input had 807 tokens. [Input quality and tie checks](results/fidelity_quality.csv)

The main comparison uses the probability vectors even on a leading tie. For discrete verdicts the locked rule chooses conflict at half the normalized probability, otherwise consistency at half, otherwise outside at half, otherwise insufficient. We never observe a human intervention. A [blind comparison of all 56 consequential choices](COVERAGE_AUDIT.md) would ask a different question about the applicability of the selected evidence.
