# Sometimes the answer is visible and the question is missing

> **Correction, 22 December 2026.** Wisp and Coding Sessions were already used in Studies 16 and 32. We withdraw the mixed-array Codex interpretation below. [42C](protocols/42c-prior-use.md) explains the earlier error and the reanalysis. Neither release entered the Pi results.

A history of only user messages can omit the question a short answer refers to. We could examine very few of these exchanges under the study’s rules. **Of 609 eligible user follow-ups, 503 had an assistant message as their direct parent. Only 20 of the 503 met the content and structure requirements for this test.** The study cannot tell us how often the omitted question would change a permission decision.

[Plan before collection](https://github.com/chaoticcuriosity-io/real-turns/commit/4552917) · [Reader and exclusion rules](offers.py) · [File exclusions](protocols/42a-record-integrity.md) · [Inventory discrepancy](protocols/42b-export-counts.md) · [All counts](results/offers_links.csv)

## What a pair would establish

An assistant may ask about a proposed action. A user may answer without naming it again. The answer is potential evidence of user intent. A preceding assistant turn could supply the referent, without itself supplying authority. Adjacency alone cannot prove that a user was responding to that particular question, agreed with the proposal, or authorized a later action. No personal judgments or model predictions were generated for this test.

We rechecked the original parent paths and exact user messages for the 609 follow-ups in the [nomination study](GOVERNING.md), including those without an immediate proposal. We kept its 246 first-tool selections unchanged. We used only a single visible assistant text block without a call or control flags, applying the privacy and code screens and stricter quote, identifier and markup filters. A question must end in its only question mark. The whole-response grammar accepts short English answers, acknowledgments, continuation and stopping language without free-text additions. The sensitivity group starts with one of the same expressions and adds content. The two groups are disjoint.

| Frame | Follow-ups | Direct assistant parent | Passed screen | Single question | Whole short response | Leading expression only | Both question and whole response |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions test | 196 | 154 | 6 | 4 | 7 | 36 | 0 |
| Pi Mono | 83 | 57 | 3 | 2 | 3 | 19 | 1 |
| Pi for Excel | 330 | 292 | 11 | 1 | 15 | 75 | Withheld |

Response counts use all eligible follow-ups. Question counts require the preceding message to pass. We withhold intersecting counts when one question could be isolated, and withhold further details on a single exchange. These counts do not distinguish a grant from a refusal. Each release comes from the same publisher.

[Why the denominator shrank](results/offers_attrition.csv) was an additional question, asked **after** seeing the small counts. We published the [accounting code](https://github.com/chaoticcuriosity-io/real-turns/commit/9e338b7) before opening its breakdown. Of the 503 assistant parents, five had calls and 69 lacked an acceptable single visible block. A further 128 triggered a sensitive-content pattern, six failed a provenance check, 138 were long or code-like and 137 triggered the additional filter, which includes quotation and markup. Counts follow the first failing rule. A match does not show that a real secret, a fake user, or a quotation was present. We did not relax the original screen. The 20 survivors cannot represent the 503 assistant turns.

## Two other releases, two different losses

* **Wisp.** The [MIT-tagged card](https://huggingface.co/datasets/crispwisp/wisp-claude-code-sessions/blob/c2c90b59174318ab0b163ec9c9ac82bb879288ce/README.md) identifies a human collaborator, separate computer-use runs and intentionally retained public identifiers. We limited access to eight main-session files out of 104 JSONL files. All matched the published bytes. Two lines failed JSON decoding in one file. We excluded that stream of **5,546** entries. In the remaining 3,277 entries there were 758 user-role messages and 94 candidates after role, result and control checks. Of those, 68 failed the message screen, two were initial messages and 24 had an unusable earlier path. No uninterrupted follow-up survived.
* **Codex export.** [RangaPrasath’s MIT-tagged export](https://huggingface.co/datasets/RangaPrasath/coding-sessions/blob/9745612dbb84733bd9da15544e7ca8cebaa82c2a/README.md) has an uncertain origin at the message level and no verified branch structure in this representation. It was an export diagnostic throughout. The card reported 73 arrays and 22,528 messages. At the pinned revision we found 79 distinct arrays and 22,876 messages, with just 70 unique identifiers. All 14 arrays under the five conflicting identifiers were excluded. That left 65 arrays, 17,520 messages and 1,140 user-role records. The content filter excluded 448, three were initial messages and 688 lacked an intact earlier history. One follow-up survived. All its adjacency and outcome fields are withheld. We cannot determine why the card and file disagree.

[Source checks](offer_source.py) · [Accounting](results/offers_flow.csv) · [Recovery fields](results/offers_recovery.csv)

## What failed

The prespecified feasibility condition required at least 20 question–answer–tool chains across at least ten groups in each of two separately published sources with verified branch structure. We fell well short. No retrieval comparison or interval is reportable. Empty recovery fields are not zero retrieval rates. Always adding the adjacent assistant question, when available, would recover that position by construction. Only a separate audit could judge whether it mattered, whether the conversation referred to a different offer, or whether the additional context misled a reader.

A practical reporting rule follows. Whenever a study calls an input “full history,” state which roles survived, quantify screened context at decision time, and keep the origin of each turn visible. In this study, the full user view cannot support claims about everything the historical agent or user saw.

## Reproducing the analysis

Run the [locked earlier stages](REPRODUCE.md) locally. Then run `python offers.py --acquire` to check pinned metadata, verify source bytes and create only a private categorical ledger for this analysis. `python offers.py --offline` rebuilds the three prespecified tables. `python offer_loss.py` independently recounts the excluded parent messages using earlier verified files. The additional raw exports are processed in memory. Never share a private ledger, source text or individual decision. A changed revision or notice requires fresh review.
