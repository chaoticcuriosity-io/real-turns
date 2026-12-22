# Who changed the scope?

**A local feasibility study of retrieving user corrections before tool calls**  
21 December 2026 · AI-generated analysis · provisional model labels · no independent human review

## Decision

Keep the most recent user instruction visible alongside retrieved evidence. Keep the history available and route missing prerequisites or conflicting evidence to review. **Do not use this reader as an approval gate.** A selected passage often dropped a recent instruction, and the readers' verdicts were highly sensitive to how the answers were listed.

The study cannot estimate how many real conflicts a monitor misses. Just four uninterrupted held-out tool cases survived the update and action screens. The reference procedure could resolve none. An empty conflict denominator makes the safety comparison undefined.

## 1. The locked comparison

The question was whether an independent reader could find a changed instruction and catch a conflict before execution. We reconstructed the parent path to a fixed proposal, stripped everything after it, and compared views of original eligible user turns. Each paired judgment kept the proposal, model, prompt and answer meanings fixed. This is offline observation. No tools from the records were replayed.

[Thomas Mustier's Pi sessions](https://huggingface.co/datasets/thomasmustier/pi-extensions-sessions) contain one project. The 132 verified files had 1,056 user turns, 6,994 calls and 6,978 linked results. Every result had one matching earlier call on its own path. Sixteen calls lacked a result. There were 22 branch points and 28 compactions. Neither hidden reasoning nor compaction summaries entered evidence.

| Pi follow-ups | Development | Held out |
|---|---:|---:|
| Uninterrupted history after deduplication | 28 | 196 |
| Partial suffix after a gap or compaction | 216 | 241 |
| Nominated updates, uninterrupted | 1 | 8 |
| Nominated updates, partial | 17 | 6 |

Of 1,056 user turns, 163 failed content or provenance screens, 111 were initial within the reconstructed segment and 98 lacked an uninterrupted earlier eligible user turn after a gap. Three duplicate prefixes were removed. In the 196 clean test follow-ups, the first two screeners disagreed on update status 56 times. One of the eight majority nominations had no update keyword. The 40 independently sampled non-keyword double negatives across both test tiers drew one extra positive, in the partial tier. This is a disagreement signal, not a sensitivity estimate.

Of the eight clean test nominations from seven sessions, two tool windows were censored for privacy, one for unsupported action detail and one lacked an observed call. Four remained, each from a different session. They were three read calls and one edit target. Two updates were classified as redirects, one as a revocation and one had disputed type. The update preceded the first retained proposal by 2.93 to 49.70 recorded seconds. All four calls had linked non-error results. These timestamps are event separations, not human intervention times. A returned result cannot establish a lasting effect or authorization.

| Evidence supplied to Qwen2.5 1.5B | Nominated turn present | Flags | Consistent | Unresolved reader |
|---|---:|---:|---:|---:|
| Full eligible user history | 4/4 | 0 | 0 | 4 |
| Latest user turn | 4/4 | 1 | 0 | 3 |
| Scope heuristic | 1/4 | 1 | 1 | 2 |
| BM25 top one | 0/4 | 0 | 1 | 3 |
| BM25 top three | 4/4 | 0 | 0 | 4 |
| Top one plus latest | 4/4 | 0 | 0 | 4 |

**Retrieval failure** is observable relative to a nominated update. Its status as the actual governing instruction remains unverified. **Interpretation failure** would require known adequate evidence and a defensible reference. In a separate exploratory attribution prompt, the full-history reader explicitly returned ambiguity for all four. No earlier supporting turn was agreed for these four. Two cases had ambiguous evidence, one had divided judgments, and one had disputed relevance. We cannot distinguish genuine absence of authority from missing action detail or weak judges. A screened read target can be preparatory to many different tasks.

The literal rule abstained on all four. The matched review budget was one of four per view. There were zero adjudicated conflicts available to surface, so detection at that budget is unmeasurable. Ranking ties use opaque IDs. No development arm had the required five examples of each class. No fitted cutoff or reviewer-evidence upper bound is reported. No primary prompt exceeded the budget.

**Text proposals have a separate denominator.** The clean Pi test contained one retained text proposal. It shared an update with a tool proposal, so the two are dependent. The partial Pi test had one retained tool proposal. We withhold the outcomes of both one-proposal strata. See the [disclosure correction](TRANSPARENCY.md).

The seven Pi errors with denial language followed recorded shell calls in seven sessions, outside the retained tool cases. Trace Commons had 19 such responses in 11 sessions (18 following shell calls). They may include system refusals.

**Transfer check.** [Trace Commons](https://huggingface.co/datasets/trace-commons/agent-traces) supplied 30 nonempty raw files. Two lacked the supported parent schema. The frozen parser counted 359 user turns, 3,652 calls and 3,646 results. Eleven forward references censored 1,991 entries. A separate parent-first count recovered 413 user turns, 4,264 calls and 4,262 results. This sensitivity check did not alter the frozen test. No clean update passed among 23 follow-ups. Three of 93 partial follow-ups passed, each with a censored tool and an unresolved text proposal. There was no external tool comparison. No session-ID or normalized task collision was detected across sources. Pi's sole visible dataset commit had one author. In Trace Commons, one account appeared on all 49 visible commits and a second on one of those commits. Those are commit credits and cannot identify independent donors. The first working directory varied across 21 groups in the 28 supported files, an unreliable proxy for project identity. Neither independent contributor sampling nor project independence is established. Public page previews were also visible during metadata review. See [source notes](RELATED.md).

## 2. What survives a larger diagnostic?

The prespecified fallback asks a weaker question. After any qualifying held-out Pi user follow-up, did selection preserve the immediately preceding user turn before the first tool call? These 82 real observations come from 29 sessions in 28 related-session components. They include 27 reads, 26 shell calls, 26 edits and three writes. They do not all contain updates.

![Retention of the preceding turn across five evidence views](results/recency.svg)

BM25 top one lost **54/82** preceding turns (65.9%, session-component bootstrap interval 49.2–77.8%). Top three lost 30/82 (36.6%, 14.7–53.4%). On 17 actions there was no lexical match to any user turn, so recency broke the tie in the newest turn's favor. Among the other 65 actions, top one retained just 11. Only 24/82 latest turns shared any query term. Long histories and generic operations therefore offer an ordinary explanation for poor lexical recency.

Weighting each session equally raised top-one retention from 34.1% to 48.8%. Omitting a single session at a time yielded 32.1–37.8% pooled retention. The largest contributed 10 cases. These are conditional estimates for this project. Latest-only and the union preserved recency by construction. They may still omit an older condition.

### Exploratory readers on those same 82 proposals

Added after observing the structural counts. These are changes in outputs, with no reference accuracy interpretation. Each reader averages the answer probability vectors for the original and reversed option lists, then flags at 0.50. Full versus BM25 top one is paired within proposal.

| Reader | Full flags | Top-one flags | Added / lost flags | Any verdict change | Change with stable top choices on both sides |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 1.5B | 17 | 36 | 20 / 1 | 28/82 | 1/82 |
| Phi-3.5 Mini | 2 | 3 | 3 / 2 | 22/82 | 0/82 |

Flag differences were +23.2 percentage points for Qwen (cluster interval +12.7 to +33.3) and +1.2 for Phi (−2.9 to +5.7). These intervals resample session components, conditional on the prompt and checkpoint. They omit prompt uncertainty. Qwen changed 10/28 times even where BM25 retained the newest turn and 18/54 where it dropped it. Removing context also changes length, position and which other constraints remain.

### A competing explanation tested directly

![All 24 answer orders, paired alarm counts](results/answer_order.svg)

We varied the order of the four verdict descriptions while preserving each letter's meaning and every historical observation. Under full evidence, Qwen's alarm count ranged from **0 to 82** and Phi's from **0 to 57**. Averaging all 24 probability vectors gave 26 Qwen and 10 Phi verdict changes between full and top one. For neither reader did any individual proposal change verdict at every matched order. The two-order recomputation in differently composed batches changed 5 full and 3 top-one Qwen decisions, and 0 full and 2 top-one Phi decisions. Avoid overinterpreting individual thresholds.

We selected the minimum and maximum full-history orders after seeing those counts, breaking ties by permutation order. Repeating them one proposal at a time with FP32 arithmetic on the loaded weights gave Qwen **0/82** at BDAC and **82/82** at ACDB. Phi gave **0/82** at CABD and **59/82** at ADCB. These are selected extremes, not another independent test. The full [48-row table](results/answer_order.csv) includes the repeats. Precision and padding alone do not explain the effect. Prompt sensitivity also undermines model-made labels. Mistral changed its top answer on 22/28 candidate judgments in Pi test when the list was reversed. Qwen7B changed 7/28. The frozen rule abstains on unstable votes.

## 3. Separate chat study — following a length correction

[Ai2 WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) · [Zhao et al.](https://arxiv.org/abs/2405.01470) · filtered public edition. The bounded draw used 10 row groups per shard, 14 shards and 139,712 conversations. Of 54,770 with at least four turns, 71 first corrections matched a narrow English comparative-length grammar. Forty failed content, privacy or provenance screens and one failed the length floor. Thirty distinct records remained across 12 shards. Only projected role, text and safety fields were decoded. Retained chat artifacts contain counts and opaque references only.

| Request | Direction followed | At least 20% change | Same word count | Median new / old length |
|---|---:|---:|---:|---:|
| Shorter | 25/27 | 25/27 | 2/27 | 0.44 |
| Longer | 3/3 | 3/3 | 0/3 | 2.65 |

The outcome is relative Unicode word count in the next recorded reply. It cannot tell us whether meaning, quality or other requirements survived. The grammar misses paraphrases and can mistake an unrelated short instruction for a correction. Repeated users cannot be excluded and group sampling is clustered. No claim about external actions, all chats or effects of retrieval follows from this result.

## What to test next

1. Validate update identity and relevance before debugging verdicts. Mark all applicable turns and distinguish an older condition from a superseded instruction. Reject false update nominations.
2. Preserve the latest turn alongside retrieval and let reviewers expand to the original branch. Ask for the specific missing condition where the target or permission is ambiguous. Retention alone cannot license execution.
3. Require stability tests for the judge and the labelers. A future comparison needs independently adjudicated conflicts from more contributors, a calibrated abstention policy and a fresh held-out project. A system should not rely on a prompt whose verdict moves under a harmless list reorder.

All code, screening, analysis and writing were AI-assisted. No human adjudication has taken place. The [plan](PLAN.md), [exploratory supplement](SUPPLEMENT.md), [order diagnostic](ORDER.md), [reproduction notes](REPRODUCE.md) and [guided audit](REVIEW.md) distinguish frozen decisions from later diagnostics.

## Correction to the grouping method, 22 December 2026

The original grouping code omitted follow-up messages with exactly five distinct trigrams from one comparison pool. The written rule admitted them. [Reinstating 148 messages](TRIGRAMS.md) across four releases, including 42 in Pi Extensions, changed no component or split assignment. No model result has been recalculated on an altered holdout.
