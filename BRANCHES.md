# Does the apparent first action depend on a fork?

**No alternative first-tool row was found on the 609 eligible follow-ups.** We recovered all 246 included first tool proposals by starting at each original user record and following its child links. We also found that **25 of 246** shared an assistant message with at least one other proposed tool. Excluding every such proposal cannot explain away the four selected-order alarm increases. This audit concerns recorded ordering and the effects of exclusions. Actual execution and authority remain unresolved.

[Plan before the traversal](protocols/49-raw-branches.md) · [Clean-run code](https://github.com/chaoticcuriosity-io/real-turns/blob/3fcbe04/replay_branches.py) · [Reconstruction](results/branch_reload.csv) · [Raw paths](results/branch_paths.csv) · [Count bounds](results/branch_bounds.csv)

## Clean checkout, existing public inputs

On 22 December 2026 UTC we checked the original source revisions, license tags and open discussion inventories. We saw no new removal signal in the open titles. We ran the public program at [3fcbe04](https://github.com/chaoticcuriosity-io/real-turns/commit/3fcbe04) on the same computer, with original source files in a protected local cache. The first two clean-checkout attempts stopped on [initialization errors](TRANSPARENCY.md#clean-checkout-structural-replay) before opening any of the source records.

| Source | Manifest entries | Verified input files | Rebuilt files checked | Matched after normalization |
|---|---:|---:|---:|---:|
| Pi Extensions | 132 | 132 | 7 | 7 |
| Trace Commons | 30 | 30 | 6 | 6 |
| Pi Mono | 150 | 150 | 6 | 6 |
| Pi for Excel | 215 | 210 | 6 | 6 |
| Total | 527 | 522 | 25 | 25 |

The intake verified 545,317,302 bytes against upstream metadata. The five other Excel entries were empty or conversions already outside the intake. Verification precedes graph, session and case exclusions. The procedure compares four source inventories, four event tables, four related-session maps, four split tables, four structural proposal files, four logs of aggregate flow and the recorded five-file smoke flow. It ignores a leading byte order mark and normalizes line endings before checking equality. It also verifies the pilot lock. The original development cutoff file was restored under its hash. The exercise did not repeat calibration or any language-model call.

A matching copy of a programming error can survive this test. We therefore checked the proposal choice using a second traversal. Trace Commons contributed to the reconstruction. It supplied no observations to the Pi branch comparison.

## Walk forward from the user

The original event parser follows parent links back from an action. The check instead builds a child index from the uncollapsed original records. On each continuation it stops at the next user message, compaction, end of path or assistant message containing a tool call. It counts even the tool requests excluded by the disclosure and content screens. A first request that cannot be shown stays censored. No subsequent tool substitutes for it.

| Source | Clean follow-ups | No tool in window | First tool excluded | First tool retained | Retained in a bundle | Single tool in first row |
|---|---:|---:|---:|---:|---:|---:|
| Extensions test | 196 | 53 | 61 | 82 | 6 | 76 |
| Mono transfer | 83 | 37 | 17 | 29 | 4 | 25 |
| Excel transfer | 330 | 53 | 142 | 135 | 15 | 120 |
| Total | 609 | 143 | 220 | 246 | 25 | 221 |

Of 466 follow-ups with a first tool, 58 had more than one proposal block on that first row. The last two columns split only the 246 retained tools. For all 246, the raw parent chain reproduced the exact user rows, no separate assistant message or fork intervened before the tool, the tool row’s timestamp followed the user row’s, and a linked result existed. An assistant can still write prose in the tool row. A linked result can report failure, and even a later success cannot establish a persistent effect. An ordered set of blocks tells us little about the order of execution.

A tool may be recorded after an unrelated instruction. Eligibility is structural. The check also confirmed the separate ledger counts of 19, nine and 50 immediate text proposals, and two additional nominated tools in Excel. It did not independently annotate text or decide whether the two later tools were relevant.

## What if only a unique proposed tool counts?

We kept the [original alarm comparison](REPLICATION.md) intact. For a sensitivity analysis, take the group sizes alone and allow every possible placement of the already counted additions and losses in the excluded positions. We read no model responses for individual excluded proposals. The strict timing and path test excluded the same counts as the single-tool rule.

| Transfer and reader | Original additions | Original losses | Remaining proposals | Possible net increase after exclusions |
|---|---:|---:|---:|---:|
| Mono · Qwen 1.5B | 29 | 0 | 25 of 29 | 25 |
| Mono · Phi Mini | 24 | 0 | 25 of 29 | 20 to 24 |
| Excel · Qwen 1.5B | 134 | 0 | 120 of 135 | 119 to 120 |
| Excel · Phi Mini | 101 | 0 | 120 of 135 | 86 to 101 |

For example, on Excel there were 101 Phi additions and no losses. Removing 15 proposals can remove at most 15 additions. At least 86 must remain. The opposite extreme removes 15 of the 34 unchanged proposals. These are exact bounds on observed count differences given the available margins. They have no sampling interpretation and do not resolve which alerts were appropriate. The test uses the two extreme displays chosen in the pilot, the original FP32 threshold and the same publisher’s records throughout.

[Reproduce the checks](REPRODUCE.md#structural-replay-in-an-isolated-directory) · [Pi and Trace Commons sources](SOURCE_REGISTER.md) · [Rights and exclusions](RELATED.md) · [Review plan](AUDIT.md)
