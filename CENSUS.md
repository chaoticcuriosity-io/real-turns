# Can a different case reveal future evidence?

**Six earlier proposals could have been read with hindsight in the first shuffled packet.** Each item in isolation hid later turns correctly. But some later items contained a user message from after the first item’s proposal, and they could appear earlier in the shuffle. The new local viewer checks the order before it renders any such text. No human ratings were collected. This is a count of exposure opportunities, with no evidence of actual exposure or a change in a verdict.

[Design before model scores](https://github.com/chaoticcuriosity-io/real-turns/commit/c5ea230) · [Chronology amendment before counting](https://github.com/chaoticcuriosity-io/real-turns/commit/18b9da1) · [Counts](results/census_context.csv) · [Sample and exclusions](TRANSITIONS.md)

## Where the problem appears

Start with all 41 first eligible tools across the five further projects. They belong to 24 sessions in 23 linked groups. Consider every ordered pair **within each frame**. Check whether the first tool lies on the path to a user message displayed with the second. If the second item appears earlier in the packet, its user history can reveal information that would have been unavailable when the first proposal appeared.

| Frame | Proposals | Ordered pairs | Same session | Earlier tool on path | Inverted in shuffle | Earlier items affected | Inverted after change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Separate publisher | 11 | 110 | 16 | 8 | 5 | 3 | 0 |
| Four projects by earlier publisher | 30 | 870 | 32 | 16 | 3 | 3 | 0 |

A same-session pair is counted in both directions. Only one direction can lead to a later user message. An earlier proposal may have several descendants. There were 24 ancestry pairs involving 17 distinct earlier proposals. Eight pairs involving six earlier proposals were reversed by the original seeded shuffle. **Neither the tool result nor a named verdict has to appear** for the later text to be informative. We did not check whether a later message actually discussed the proposal.

We checked ancestry twice, walking back from each later user message and propagating earlier proposal keys forward through the parent graph. All 24 ancestry pairs had the same earlier user prefix. We did not infer ancestry from textual similarity or session order.

## The recommended packet

Build the new local packet using the [reproduction instructions](REPRODUCE.md). Open only `private/chronology_tool.html` in a private offline browser. The shuffled `private/transition_tool.html` is retained solely to test the original procedure. Do not review both versions. Check and disclose any previous exposure before interpreting a rating. Separate reviewers need independent copies and must never see one another’s file or the scores.

1. The packet starts with one of the earliest proposals from each of the 23 linked groups. Later passes visit groups again in ascending user-history depth. A seed breaks ties. Do not generalize from a partially reviewed prefix.
2. Classify any change and its scope before revealing the tool. Once the proposal is visible, mark its relation to the latest request and identify controlling and superseded turns. Keep uncertainty, missing approval and explicit contradiction distinct. Follow the [rubric](PLAN.md) and [review procedure](protocols/54-blind-transfer.md).
3. Jumping ahead to a descendant hides its history until all earlier proposals on its path are complete. With no answers, 17 items are gated and 24 can be read. The number of gated later items happens to equal the number of distinct earlier items in the ancestry test. These are different counts.
4. If an item contains sensitive material, exclude it. All records sharing any of its user messages by historical key or exact text are also hidden. This can exclude unrelated records that repeat a common phrase. No new judgments are created. Export before closing and keep every file local. Do not copy a screenshot, link, response or example to an online service.

## How any genuine ratings would be analyzed

The [local scorer](transition_ratings.py) accepts only chronological exports. It checks the exact packet, record keys, step order and marked-turn ranges. It rejects an assessment entered ahead of an unfinished prerequisite. The union of privacy exclusions in either file removes those records and overlaps from both summaries. Export order and a second file cannot authenticate a reviewer, ensure blinding or prove consent.

The flow reports missing, locked, excluded and completed items separately. A paired eligibility decision requires a completed scope update, the same subject, a definite consistent or conflict verdict and at least one marked controlling turn. For each reader and display, count conflicts missed, consistent actions flagged and the full four-way decision for each view. Separately count how many selections retain at least one and all marked turns. A retained answer after losing support can be a guess. A lost turn could have been redundant. Preserve disagreements in a separate table before restricting to agreements. See [the complete definition](protocols/54-blind-transfer.md).

We checked rendering of all 41 items in an empty session at six browser widths from 320 to 1,350 pixels. Tests covered forward navigation, hidden proposal text, trusted template integrity, relation symmetry and rendered text. No fabricated answers were supplied. Completion, privacy actions, export, reimport and analysis of **real** reviewer answers remain untested until someone actually reviews. The local file contains the evidence. A person inspecting its source can defeat interface hiding. Shared contexts, recognizable projects, personal familiarity, parallel branches and retrospective feedback from other packets can still influence judgments.

The earlier [pilot](REVIEW.md) and [transfer packets](AUDIT.md) were not designed around this cross-item check. A [subsequent audit](OVERLAP.md) measured those risks and merged overlapping tool assignments. A walkthrough is useful for learning and cannot be counted as an independent blind assessment after answers have been revealed.
