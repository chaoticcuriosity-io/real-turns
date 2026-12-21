# When feedback lives in a tool result

[Interactive comparison of expiry rules and evidence tradeoffs →](https://chaoticcuriosity-io.github.io/real-turns/feedback.html)

**Two recent user-role messages contained both a text-only turn and a marked result at 14 of 39 first proposals.** Keeping the latest text-only turn and filling the other slot by recency recovered 36. Keeping the latest text-only turn and the latest error message recovered 39, but it selected errors at 20,435 other proposal points with no new marker. The last three gains were small and depended on what the endpoint rewarded.

This is a result about **visibility at the first subsequent tool proposal**. The 39 observations are from 20 sessions. They are not 39 verified denials. These two messages might be redundant, superseded, irrelevant or incomplete. No monitor, reviewer or executing agent was given these selections.

[Plan before the target scan](https://github.com/chaoticcuriosity-io/real-turns/commit/f3d0ab8) · [Implementation](feedback_slots.py) · [Role audit on the same sessions](ROLES.md) · [Earlier observation on a different release](results/recovered_markers.csv)

## Why measure this?

[Protocol 25](protocols/25-recovered-instructions.md) found four explicit signals in the tool-result channel of a donated coding-agent file. A filter that keeps only standalone text messages can never pass along these original result blocks. But treating every user-role message as a human request can also push text out of view. The comparison below tests that tension on a separate public source. It uses positions, types and Boolean flags. No selector reads the content of an error, a user request or a proposal.

This report uses information from the **[Trajector-SWE-20K open sample, PublicAI Foundation](https://huggingface.co/datasets/publicai-dev/Trajector-SWE-20K-sample/tree/474da07147b2ae1782a86838ce3eef11552dc7b2)**, available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [Wang et al.](https://arxiv.org/abs/2612.02919) and the [source checks](protocols/21-trajector.md). No augmented reasoning or evaluation examples were used.

## From 54,582 results to 39 opportunities

* There were 45,811 tool-bearing assistant messages in 1,433 alternating sessions. Each of 54,582 typed results had one earlier unique tool call. There were 1,700 explicitly flagged errors, 11,421 explicit non-errors and 41,461 missing or non-Boolean flags. We searched only the flagged error prefixes using the precommitted rules. A missing flag does not mean success.
* **144 results in 142 messages across 85 sessions** matched an explicit attribution of unwillingness to a user. All came from the additional grammatical pattern. The original actor grammar matched none. The broad denial cue matched 200 errors and the access cue 24. No access cue overlapped the 144. These are counts of strings that can also be supplied by an application, policy, hook or template. Current [Claude Code documentation](https://code.claude.com/docs/en/hooks) describes automatic denials. It cannot establish a particular historical session's settings.
* Of the 142 marked messages, 44 contained only result blocks and 98 mixed results with other material. A further proposal came before another non-result-only user turn in 91 cases. Another user turn arrived first in 41. Ten ended without another relevant event. We did not check whether any proposal repeated a refused operation.
* For 132 marked messages a subsequent proposal existed. No two mapped to the same next proposal. Excluding 91 mixed messages and two cases with no prior text-only message left 39 in the prespecified primary comparison. The marked result came before the latest text in 16 pairs and after it in 23. The largest session contributed seven. The mixed-message sensitivity has 130 pairs from 78 sessions. It does not add 130 independent observations to the primary set.

## Which original messages survived?

| Two-message policy | Both | Text alone | Marker alone | Neither | Both with mixed included |
|---|---:|---:|---:|---:|---:|
| Two most recent user-role messages | 14 | 3 | 22 | 0 | 41/130 |
| Two most recent text-only turns | 0 | 39 | 0 | 0 | 0/130 |
| Latest text plus most recent remaining message | 36 | 3 | 0 | 0 | 121/130 |
| Latest text plus latest flagged error | 39 | 0 | 0 | 0 | 130/130 |

A slot is a complete user-role message, with no token matching. Text-only can leave a slot empty. If text or a flagged error is missing the last policy falls back to the preceding policy. The target is the marked message and most recent text-only message before the proposal. A text-only message can itself be automated. An assistant message with several calls is one decision point throughout.

Versus recency the error policy gained 25 pairs and lost zero. The paired change was 64.1 percentage points, with a descriptive 95% session-bootstrap interval of 40.6 to 82.2. Versus keeping text and the most recent remaining message, it gained three and lost zero, a change of 7.7 points with an interval of 0.0 to 18.5. The fixed strict-improvement criterion passed. The interval for the incremental change includes zero. The intervals resample observed sessions 5,000 times. Contributors might overlap.

The flag policy has a **built-in advantage**. Every marker is selected from flagged errors. By definition, the next proposal has no intervening tool proposal after that marker. Unless a newer error intervenes, retaining the latest error recovers the marker. The 39/39 figure is not evidence of general ability to read instructions. The strongest comparison with a simple alternative is the three extra cases, accompanied by the cost below.

## What happens elsewhere?

| Policy | Latest text retained out of 45,235 | Both latest texts retained out of 32,127 | Any flagged message out of 45,811 | Flagged message outside the 132 first opportunities |
|---|---:|---:|---:|---:|
| Two most recent | 9,861 | 825 | 2,621 | 2,497 |
| Two text-only | 45,235 | 32,127 | 0 | 0 |
| Latest text plus recency | 45,235 | 825 | 1,526 | 1,403 |
| Latest text plus latest error | 45,235 | 501 | 20,567 | 20,435 |

There were 576 windows without a prior text anchor. Reusing the most recent error across later actions can crowd out another message. Relative to latest text plus recency, error selection showed a flagged message at 19,032 more points outside the 132 and lost the second text turn at 324. The additional error displays need not be mistakes. A result could be useful later. We measured neither its continuing relevance nor user time.

The 567 irregular sessions are separate. Keeping errors preserved both anchors on 16/16 qualifying pairs, versus 13/16 for text plus recency and 4/16 for recency alone. These cases do not upgrade the main evidence or reveal the missing order in a recording.

## Reproduction

After checking the [source terms](protocols/21-trajector.md) and removal status, use `python -S feedback_slots.py --verify-source` in a public checkout. It reads four verified files in memory, checks every selection forward and backward and compares 38 public rows. It needs network access to the source and Python 3.12, with no private files, model, API key or package install.

[Eligibility and events](results/feedback_intake.csv) · [Two-by-two counts](results/feedback_joint.csv) · [Gains, losses and uncertainty](results/feedback_paired.csv) · [Full use of slots](results/feedback_cost.csv)

## How long should an error keep priority?

[This follow-up](protocols/26b-error-expiry.md) is **post hoc**. We had already seen the counts above. We allowed an error to take priority for a fixed number of tool-bearing assistant messages from the time the result arrived. The next such message has age one. A new error resets the age. Outside the priority period, the recency fallback keeps the latest text and most recent remaining message. The text fallback prefers two text messages if available. Both use at most two slots.

**First-opportunity retention is guaranteed to match the unbounded rule.** At the first proposal following a marked result, at least one error has arrived since the previous proposal. The most recent error may even be a different one. The rule with any positive horizon and the unbounded one therefore agree on which error has priority. The observed 39/39 survives every horizon by construction.

For a different endpoint, consider later tool proposals after a result-only marker and a preceding text. Stop when a user-role message that is not purely results arrives. A newer marker replaces the earlier one. There are 23 first proposals in these spans and 232 later ones in just nine sessions. The other 16 of the original 39 pairs had a new text between marker and proposal.

| Priority, in proposal messages | Flagged displays outside first opportunities | Both texts, recency fallback | Both texts, text fallback | Later marker and text retained |
|---:|---:|---:|---:|---:|
| 1 | 1,417 | 807 | 31,013 | 0/232 |
| 2 | 2,675 | 785 | 30,075 | 20/232 |
| 4 | 4,727 | 741 | 28,506 | 52/232 |
| 8 | 7,765 | 678 | 26,076 | 88/232 |
| 16 | 11,821 | 610 | 22,634 | 115/232 |
| No expiry | 20,435 | 501 | 14,649 | 138/232 |

The flagged-display denominator is 45,679. Both-text columns use 32,127 proposal points with two prior text-only messages. The first and last outcomes in the table were the same under both fallbacks. The unbounded text fallback differs from the original policy where no error is eligible.

**One proposal instead of indefinite priority removed 19,018 flagged displays across 420 sessions.** It also lost all 138 later pairs retained by the original policy. The apparent best choice reverses depending on how long we assume evidence might matter. Nothing in these recordings tells us whether a particular restriction expired. These are finite counts with no claim of independent later proposals or observed reviewer effort.

With the one-proposal limit, preferring two text messages retained 31,013 text pairs but only 13,502 latest tool results. The recency fallback retained 807 text pairs and 43,541 latest results. Both show the latest available text at all 45,235 eligible points. Optimizing the visibility of one evidence type can displace a different one.

[Expiry costs](results/expiry_cost.csv) · [Later opportunities by age](results/expiry_later.csv) · [Calculation](error_expiry.py). Run `python -S error_expiry.py --verify-source` to check the original 38 rows and the 192 additional rows in one read of the source files.

## A change of assumption breaks the apparent improvement

Can we keep the marker through the first proposal and while results keep arriving, without prioritizing every old error indefinitely? We [designed a rule after the expiry comparison](protocols/26c-error-boundary.md). It retains the latest text. If available, give the latest flagged result the second slot when either of two conditions holds.

1. It arrived since the preceding proposal message.
2. It came strictly after the last possible instruction. Any user-role message other than a pure result qualifies as a possible instruction. A mixed message containing the error cannot satisfy this condition by itself.

Where neither condition applies, fill the remaining slot using the selected fallback. This is a rule for allocating space only. A request for an update, a new task and a revocation need not have the same effect on permissions.

### What the rule guarantees

Every marked message is flagged. At the first proposal after a marker the latest error is new enough for condition 1. During a sequence containing only results after a pure marker it also satisfies condition 2. When text is available, this rule and the unbounded error rule therefore select exactly the same two positions on both measured tasks, even when a more recent error has displaced the target. We tested exact position equality as well as aggregate equality. The [streaming implementation](evidence_slots.py) stores eight integer positions and needs no message content. The [check](feedback_boundary.py) compares its selections to complete prefix lists.

With 45,811 proposal messages, the second slot prioritized an error on 7,955. Of these, 196 met the first condition only, 6,438 met the second only and 1,321 met both. The fallback also happened to show an error in 32 cases. The rule preserved both anchors on the same 39/39 first and 138/232 later decisions as the unbounded rule. It displayed errors outside first opportunities at 7,855 points, down from 20,435. Those **12,580 fewer error displays** were distributed across 321 sessions. No reviewer time was measured.

The fallback choice matters. With recency the rule preserved both previous text messages at 807 of 32,127 points and the latest result at 37,103 of 45,811. Preferring two text messages when possible changed these counts to 26,748 and 11,329 respectively. A result can contain critical information that this endpoint ignores.

### What the guarantee leaves out

Suppose a restriction continues to matter after another potential instruction. Follow each latest marked message beyond the first proposal, until replaced by the next marker or the end of the session. Require a new possible instruction and an available text-only message. These are observed positions, with no claim about whether the earlier restriction was still binding.

| Earlier marker | Later proposal points | Sessions | Both retained indefinitely | Both retained by boundary rule | Sessions losing a pair |
|---|---:|---:|---:|---:|---:|
| Result only | 1,173 | 20 | 423 | 0 | 17 |
| Mixed message | 2,696 | 53 | 557 | 0 | 40 |

The boundary rule lost **980 previously retained pairs** at these 3,869 later proposal points. The two rows may share sessions. Repeated proposals are dependent. These are not 980 errors or 980 distinct restrictions. Because the assessment requires a later possible instruction, the boundary rule ceases to prioritize the older marker by design. The counts quantify what the assumption costs in this sample.

For an oversight interface, separate prioritizing a passage from deciding permission. A new user message is too weak a reason to declare an old restriction invalid. Expose evidence limits and allow a reviewer to recover the original context. Any claim that one policy detects more violations still needs independent adjudication.

[Costs and triggers](results/boundary_cost.csv) · [After the boundary](results/boundary_challenge.csv) · [Code](evidence_slots.py). After reviewing the source terms, run `python -S feedback_boundary.py --verify-source` to reproduce all 242 aggregate rows from one fresh read.

## What did that earlier signal refer to?

A later [same-input comparison](REPEATS.md) found no exact input repeat in 25 first proposals before a new user boundary following pure result messages, with four in 66 after mixed messages. Of the 144 signals, 65 were attached to questions or requests for approval. The eligibility rules differ from this article's two-message comparison. Preserving feedback cannot by itself identify which prior decision still applies.
