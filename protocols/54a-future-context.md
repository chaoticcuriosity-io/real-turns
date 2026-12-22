# Protocol 54A · Could a different item reveal future context?

**22 December 2026 UTC. Before the new score run and before receiving any human ratings.** We have compiled and structurally checked [54](54-blind-transfer.md)’s original 41-proposal shuffle. We know group totals, so some items can be related. We have not counted chronological exposure in this packet. A proposal can be properly blinded in isolation yet a person could see later user instructions by reading a different case first. This is a design risk even if the user never describes the earlier result.

## Audit before opening a packet

For the retained 41, inspect event **keys and ancestry only**. Count ordered pairs on the same session, same linked group, same user-turn prefix and actual proposal-to-later-user ancestry. An exposure opportunity occurs when the reviewed action in one case is an ancestor of a user message shown in another. Count both qualifying pairs and distinct earlier proposals. Compare the original seeded display order with a second order that always places ancestors before descendants. Do this separately by source frame. Count no outcomes, labels or participants. Shared content across forks or unlinked sessions can still cue a reviewer even when there is no such ancestry.

We will keep the first shuffle as a validation control and publish the procedural change. Use the revised order for the recommended census. First select one early proposal per linked group, then its next one, until every proposal is present. Within a group, respect the original user-depth order with ties resolved by the original shuffled rank. Across groups in each pass use the original shuffled rank of the next member. No extra weighting or new cases. The initial pass will cover all 23 linked groups once. Selection by earliest depth is a diagnostic and cannot estimate the full eligible frame by itself.

## Local handling

Each proposal remains gated behind a change judgment. The revised packet should block forward access to a descendant while its ancestor's assessment is unfinished. An explicit privacy exclusion must hide later records repeating the excluded user message within the linked history. Retain these as missing due to privacy. Allow navigation among independent unfinished items, private offline export and validated resumption. The predecessor information comes only from local history keys. It is absent from public files. Never attempt to infer a response to an unassessed record.

This is an interface safeguard for following the blinded sequence. Source inspection, other versions, unrelated memory or progress on the other packets can defeat it. Any later report should state whether either reviewer had previous exposure. Preserve the original verdict, evidence and paired decision rules in 54. No real review is claimed. Test only structural relationships and inert rendering of the real records. Do not fabricate a human assessment to exercise a user interface branch.
