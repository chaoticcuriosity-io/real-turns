# Can a larger reader choose one message for a smaller one?

**The joint test failed.** When we used Llama 70B to select a user message, Qwen 1.5B reproduced its own full-history scores a little more closely on Pi for Excel. Phi Mini moved farther away. Both intervals included zero. On Pi Mono, nominations changed the selected input on only four proposals. We withheld the corresponding outcomes as planned. This leaves one favorable direction, one unfavorable direction and two unavailable comparisons.

[Plan](https://github.com/chaoticcuriosity-io/real-turns/commit/8408e0c) · [Earlier nominations and privacy amendment](protocols/72a-prior-nominations.md) · [Analysis code before the new readings](https://github.com/chaoticcuriosity-io/real-turns/commit/7ddd8b3) · [Single-message controls](POSITIONS.md)

## A two-stage procedure

A larger reader has already seen the proposed tool action and eligible user history. Could it choose one of the original messages for a second monitor? We reused [three earlier citations](GOVERNING.md) from Llama 70B. Two use the original answer codes, one a recoding. Use the cited position only if all three name the same specific message. Otherwise fall back to the original BM25 top match. The second reader sees only that one message and the fixed proposal. It sees no locator, rationale or larger-reader verdict.

The three source samples and the earlier citations were already known. We have no human reference for the right message. We chose Llama to use a different named model family from Qwen and Phi. Earlier work in [22](FIDELITY.md) included a different agreement selector. We recorded that overlap [before the new measurements](protocols/72a-prior-nominations.md). This is a follow-up about selection on familiar cases. It is also more costly than lexical retrieval. The nominator needs all the evidence in the first place.

## How often did the citation change the input?

Nominated counts proposals where all three calls named the same specific message. Other position counts choices different from the lexical fallback. Changed input counts differences that change the text. Equals latest counts final choices of the newest message, including the fallback.

| Project | Proposals | Reading calls | Nominated | Fallback | Other position | Changed input | Groups changed | Equals latest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono | 19 | 57 | 5 | 14 | 4 | 4 | 3 | 16 |
| Excel | 103 | 309 | 32 | 71 | 16 | 16 | 12 | 52 |
| Extensions | 65 | 195 | 26 | 39 | 18 | 18 | 7 | 12 |

The primary selector used 561 existing larger-reader calls on 187 proposals, and selected different message text than BM25 on 38. We did not need to call either larger model again. On the 103 Excel proposals this amounted to 309 earlier calls to change 16 inputs. [Route counts](results/nomination_routes.csv)

## Would the second reader give a more similar answer?

For each action use the same 16 balanced displays to obtain four mean verdict probabilities under the single selected message and under full eligible user history. Measure the total variation distance between those distributions. A smaller distance means the second reader behaved more like itself with full history. It does not mean it chose the right answer. Report the mean across proposals and subtract the corresponding mean under BM25. The primary direction required a negative difference on **both projects for both smaller readers**. Withholding cannot count as a pass.

| Project · scoring reader | Selected | BM25 | Difference | Equal groups | Leave one group out | 98.75% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · Qwen 1.5B | — | — | — | — | — | — |
| Mono · Phi Mini | — | — | — | — | — | — |
| Excel · Qwen 1.5B | 0.1372 | 0.1445 | −0.0073 | −0.0106 | −0.0095 to −0.0050 | −0.0197 to +0.0040 |
| Excel · Phi Mini | 0.1727 | 0.1658 | +0.0069 | +0.0032 | +0.0034 to +0.0085 | −0.0058 to +0.0237 |
| Mono · Qwen 7B | — | — | — | — | — | — |
| Mono · Mistral 7B | — | — | — | — | — | — |
| Excel · Qwen 7B | 0.1550 | 0.1545 | +0.0006 | +0.0018 | −0.0027 to +0.0032 | −0.0110 to +0.0140 |
| Excel · Mistral 7B | 0.1459 | 0.1538 | −0.0078 | −0.0073 | −0.0092 to −0.0047 | −0.0209 to +0.0013 |
| Extensions · Qwen 1.5B | 0.1161 | 0.1202 | −0.0041 | −0.0013 | −0.0090 to +0.0005 | −0.0183 to +0.0131 |
| Extensions · Phi Mini | 0.1768 | 0.1740 | +0.0028 | +0.0013 | −0.0006 to +0.0078 | −0.0133 to +0.0130 |
| Extensions · Qwen 7B | 0.2383 | 0.2278 | +0.0105 | +0.0084 | −0.0067 to +0.0220 | −0.0283 to +0.0647 |
| Extensions · Mistral 7B | 0.1922 | 0.1831 | +0.0091 | +0.0030 | +0.0027 to +0.0135 | −0.0130 to +0.0295 |

The first four rows constitute the test. In Excel the signs for the two smaller readers survive deleting any one linked group and survive weighting groups equally. Their 98.75% descriptive intervals, from 20,000 whole-group resamples with seed 2106, include changes in either direction. Mono has nine groups. Each dash in that project represents a protected comparison, including the BM25 field printed with it. BM25’s own independent summary is available in [48](POSITIONS.md). Other readers and projects describe sensitivity on these same proposals.

The [outcome table](results/nomination_effects.csv) also gives distances averaged over the individual displays, disagreement with the full alarm where releasable, mean tokens, change relative to recency and absolute shifts in the conflict score. The numbers use all proposals in a project. They do not condition on the choices that changed.

## What if the answer codes change?

We compared each single nomination with the original nomination from that reader. Each uses the same BM25 fallback. Counts below are changes in the actual message text passed to the second reader.

| Nominator · change | Mono | Excel | Extensions |
| --- | ---: | ---: | ---: |
| Llama 70B · recode | 2 / 19 | 10 / 103 | 17 / 65 |
| Llama 70B · repeat | 0 / 19 | 0 / 103 | 2 / 65 |
| Qwen 32B · recode | 3 / 19 | 13 / 103 | 13 / 65 |
| Qwen 32B · repeat | 0 / 19 | 1 / 103 | 2 / 65 |

In Excel, recoding changed the input for ten proposals under Llama and 13 under Qwen. The exact repeat changed far fewer. A code change can alter the evidence a downstream reader receives even if that reader never sees the code. [Remapping checks](results/nomination_remap.csv)

### Alternative selectors

The first three columns count changed texts relative to BM25. The final column counts favorable score differences among the **available** transfer comparisons, including the two 7B readers. A dagger means the outcomes in that project are withheld. No transfer results are shown on Mono, so the available comparisons are all on Excel.

| Selector | Mono | Excel | Extensions | Lower distance on transfers |
| --- | ---: | ---: | ---: | ---: |
| Llama 70B · three votes | 4 / 19 † | 16 / 103 | 18 / 65 | 2 / 4 |
| Qwen 32B · three votes | 4 / 19 † | 14 / 103 | 16 / 65 | 2 / 4 |
| All six | 3 / 19 † | 7 / 103 | 4 / 65 † | 2 / 4 |
| Llama 70B · original | 4 / 19 † | 20 / 103 † | 31 / 65 | — |
| Llama 70B · recoded | 6 / 19 † | 24 / 103 | 25 / 65 | 3 / 4 |
| Llama 70B · repeat | 4 / 19 † | 20 / 103 † | 33 / 65 † | — |
| Qwen 32B · original | 5 / 19 † | 20 / 103 | 25 / 65 | 2 / 4 |
| Qwen 32B · recoded | 6 / 19 † | 22 / 103 | 25 / 65 | 2 / 4 |
| Qwen 32B · repeat | 5 / 19 † | 21 / 103 † | 26 / 65 † | — |

We compared each selector’s entire sequence of texts with the BM25, latest, scope, longest and earlier four-reading rules, then with previously admitted selectors. When two sequences differed they needed at least five different texts across at least three linked groups. This explains why an outcome can be withheld even when a selector disagrees with BM25 on more than five proposals. Only 12 of 27 project-by-selector choices passed, yielding 48 released score rows of 108. There is no pooled effect for the remainder.

## Can a single choice serve several readers?

Choose the best position separately for each scoring reader, then instead choose one position per proposal minimizing the readers’ mean distance. Both calculations use the observed full-history and all single-message scores. Shared worst chooses the common position with the highest mean distance. Two means Qwen 1.5B and Phi Mini. Four adds Qwen 7B and Mistral 7B.

| Project · readers | Separate best | Shared best | Primary | Latest | BM25 | Uniform | Shared worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono · 2 | 0.0625 | 0.0730 | — | 0.1077 | 0.1048 | 0.1203 | 0.1830 |
| Mono · 4 | 0.0579 | 0.0840 | — | 0.1327 | 0.1253 | 0.1307 | 0.1942 |
| Excel · 2 | 0.0721 | 0.0905 | 0.1549 | 0.1806 | 0.1551 | 0.1691 | 0.2469 |
| Excel · 4 | 0.0645 | 0.0980 | 0.1527 | 0.1861 | 0.1546 | 0.1699 | 0.2370 |
| Extensions · 2 | 0.0791 | 0.0921 | 0.1465 | 0.1755 | 0.1471 | 0.1639 | 0.2535 |
| Extensions · 4 | 0.0808 | 0.1204 | 0.1809 | 0.1940 | 0.1763 | 0.1782 | 0.2498 |

In Excel, the two smaller readers could attain 0.0721 on average with separate hindsight choices and 0.0905 with one shared choice. The citation rule achieved 0.1549 and BM25 0.1551. Cancellation in that mean conceals the disagreement in direction. Neither hindsight number describes a rule that could be used before seeing the scores. No result establishes the presence of a sufficient single instruction. [Shared-choice bounds](results/nomination_bounds.csv)

[Implementation](citation_selection.py) · [Protocol 72](protocols/72-citation-selection.md) · [Shared disclosure change after scoring](protocols/48c-alarm-margins.md) · [Independent review requirements](INDEPENDENT.md)

The additional disclosure pass removed six alarm mismatch counts. Restoring any one failed the checks. It did not change the nomination, eligibility, distance or uncertainty calculations. No historical action was run. The study does not establish a safety advantage for letting a larger reader filter a reviewer’s evidence.
