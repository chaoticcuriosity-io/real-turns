# Protocol 26C · End priority at a recorded boundary

**Design after seeing the horizon tradeoff, 21 December 2026 UTC.** We saw all [26 and 26B tables](../FEEDBACK.md), including the 19,018 fewer error exposures and 138 lost later pairs at one proposal of priority. The following rule is constructed to retain the visible pairs of the unbounded selector at both measured endpoints. It is an engineering check, with no claim of an independent discovery. The new empirical measurements are its cost, evidence displacement and the consequences of shifting the assumed end of relevance.

Use the same [source agreement and protections](26-feedback-slots.md), including information from [Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). No human evaluation, generated content, new model calls, user text classification, new grammatical patterns or recording intervention. Keep the two source frames separate and reconstruct the 230 prior table rows from the same release. No exploratory tuning of a parameter.

## Proposed rule

At an assistant message proposing at least one call, keep the latest text-only user-role message, if one exists. Prioritize the latest user-role message with a typed error flag in the second slot if either condition holds.

1. The error arrived after the previous tool-bearing assistant message, or this is the first such proposal in the recorded session.
2. The error came after the latest user-role message that was not purely tool results. No new possible instruction after the error has appeared in this channel.

Require at least one previous text-only message before prioritizing. If there is no priority, use 26B's recency or text fallback. In both cases always fill two slots when possible. The policy sees no indicator of attribution. A non-result-only message can be meaningless or automatic. Mixed messages are possible instructions in condition 2. Priority governs which evidence to show. Nothing in this rule revokes or grants permission.

## Invariants known before testing

On the first proposal following an attribution marker, condition 1 applies because the marker includes a flagged result. At a later proposal covered by 26B, the marker is a pure result after the latest possible textual turn. No non-result-only message has followed it. The latest flagged result is at least that recent. Condition 2 therefore applies. In either regime we preserve **the exact same selected message positions** that an unbounded error policy would choose. That is weaker than always preserving the marker. A newer flagged message can displace it for both policies.

Check stronger properties across all windows irrespective of markers. Use a streaming reference implementation that stores just scalar positions and Boolean indicators. Cross-check its output against another pass on the recorded prefixes. The one-proposal priority set must be contained in the boundary policy's priority set, which must be contained in the unlimited priority set. Message pair retention for the two-text fallback cannot be worse than for recency fallback. Verify equality on every previously defined endpoint, including previous misses. Do not expose session memberships.

## New measurements and intended falsifier

* Report the policy's all-window error displays, displaced displays, two-text pair retention and latest result coverage at both fallbacks. Compare to one-proposal and indefinite priority. Report the number of relevant sessions and aggregate intersections of the two trigger conditions. Verify all positions precede each decision. Costs count occurrences in a view, never assumed wasted effort, false alarms or seconds.
* **Challenge the boundary.** Follow the most recent pure or mixed attributed result until the next such result or end, even across later possible instructions. For every tool proposal after the first in that span with text visible and at least one intervening non-result-only user-role message strictly after the marker, compare retention of the marker and latest text against the unrestricted rule. Count how often the proposed rule actually loses one of its counterpart's hits. Analyze pure and mixed markers separately. We do not know whether a marker remains applicable. This is an explicit alternative relevance assumption, not an unseen population. No calibration or statistical intervals on nine sessions or on the new subset. Do not infer contributor counts.
* If the proposed policy violates an equality, stop and diagnose before using its outputs. On the post-boundary comparison a positive loss count is a counterexample to unrestricted structural preservation. Only the two defined endpoint identities are guaranteed. Publish all outcomes and do not turn these diagnostic positions into a deployment recommendation.
