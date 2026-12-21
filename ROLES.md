# Four recent user-role messages often contain only tool results

**27,342 of 45,811 proposal points (59.7%)** had only tool-result blocks in the last four messages labeled `user`. A prior message with something other than a tool result existed in all 45,811 histories. Giving each session equal weight reduces the fraction to **35.4%**. This difference matters when estimating how often a busy system would present the problem versus how often it appears in an average recorded session.

[Explore the nine window sizes and three weighting rules](https://chaoticcuriosity-io.github.io/real-turns/roles.html#alternating-possible-4)

This is a test of what a selector could see. A tool result might itself include feedback from a person. The presence of another message cannot prove human authorship, relevance, permission or a violation. We did not inspect text to produce this result or test any deployed product's selection policy.

[Protocol 21B](protocols/21b-role-windows.md) was committed at [136aa85](https://github.com/chaoticcuriosity-io/real-turns/commit/136aa85) after seeing how often the user role carried results and before counting distances at proposed actions. [Code](role_windows.py) was public at [a5ca1cb](https://github.com/chaoticcuriosity-io/real-turns/commit/a5ca1cb) before the second pass. The original [absence of detailed transfer cases](protocols/21a-source-totals.md) is unchanged.

## What the count represents

The release contains 2,000 message arrays. In 1,433 of them, the user and assistant roles alternated from the start. They contained 54,582 proposed calls, grouped into 45,811 assistant messages with at least one call. We took one decision per such message. Of those messages, 5,376 contained multiple calls. Counting every call separately would have given these decisions extra weight.

At each decision, we walked back over the available user-role messages to the first one containing anything besides a nonempty list of tool results. The resulting **distance** counts that message too. This is deliberately permissive. A mixed message, an empty record or an opaque attachment could count as a possible input. The median distance was six user-role messages and the 95th percentile was 41. The maximum was 145. The longest session contributed 817 decision points.

| User-role messages kept | Possible input retained | Only results selected | Fraction with only results |
|---:|---:|---:|---:|
| 1 | 6,509 | 39,302 | 85.8% |
| 2 | 11,384 | 34,427 | 75.2% |
| **4** | **18,469** | **27,342** | **59.7%** |
| 8 | 27,026 | 18,785 | 41.0% |
| 16 | 35,463 | 10,348 | 22.6% |
| 32 | 42,117 | 3,694 | 8.1% |
| 64 | 45,235 | 576 | 1.3% |
| 128 | 45,791 | 20 | 0.04% |
| All | 45,811 | 0 | 0% |

## Why the denominator changes the answer

Each proposed step in a long unbroken run of tools contributes another opportunity to lose the earlier message. The same missing input can affect many consecutive decisions. At four slots, three weighting rules answer different questions.

| Unit given equal weight | Units | Mean fraction missing |
|---|---:|---:|
| A message proposing at least one tool call | 45,811 | 59.7% |
| A recorded session | 1,433 | 35.4% |
| A possible input followed by at least one proposal before the next possible input | 6,509 | 23.0% |

The last two estimates average within-unit fractions. They are neither the percentage of sessions ever affected nor the percentage of affected users. Removing any one session gives a pooled fraction from 59.34% to 59.81%. This is a sensitivity range. It has no population confidence level. Published source selection, contributor concentration and recording choices still matter.

## Two checks on the interpretation

* Require a text-only message or a text string. In the alternating sample, 576 proposal points then have no such earlier message. Among the remaining 45,235, a four-slot window misses the latest text-only message at 28,787 (63.6%). A mixed message can include useful input. Skipping it could miss a change.
* The 567 excluded arrays contain 3,634 additional system-role messages. Ignoring other roles to count user positions in that separate sample, a four-slot window loses the most recent possible input on 13,203 of 20,675 proposal points (63.9%). Do not pool these with the main result. The source may omit or reorganize context and there is no independent branch graph.

## Implication for monitor builders

Index the kind of each message block when receiving it. Keep an explicit reference to the latest candidate instruction, separately preserve any tool evidence the reader needs, and pass mixed or ambiguous material through a distinct check. Record whether a selected view lost every non-result message. A forward index needs only a position for this particular presence test. Searching back beyond the four messages independently at each decision would require inspecting another 383,556 user-role positions across these histories.

Filtering result-only entries before taking one possible message would recover the last candidate whenever one exists, by construction. It could still omit an earlier prerequisite, accept an automated message or discard feedback inside a result. It says nothing about how often a deployed monitor uses such a window. A threshold on a conflict score cannot certify that the necessary evidence was present.

## Verify without model weights

From a clean checkout, inspect [the handling requirements](protocols/21-trajector.md) and upstream notices. With Python 3.12 and internet access, run

```sh
python -S role_windows.py --verify-source
```

This command checks the current public revision and discussion state, verifies the four compressed files (212,132,043 bytes) in memory, compares a forward pointer with an independent backward traversal at each decision and verifies all 102 published aggregate rows. It does not save the sessions or require a key, model or earlier analysis. An equality digest of message arrays checks duplicates. Both traversals use the same typed projection and thus cannot rule out an error in that projection. Use `python verify_public.py` for package-only verification without a download.

Inspect [inventory](results/role_inventory.csv), [distances](results/role_distance.csv), [histogram](results/role_histogram.csv) and [all budgets and weightings](results/role_budget.csv). The published analysis uses information from [Trajector-SWE-20K (open sample), PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample), available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). [Contributor terms](https://trajector.publicai.io/terms) also describe [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for released materials. [Wang et al.](https://arxiv.org/abs/2612.02919) describe the original collection. No upstream examples are republished.
