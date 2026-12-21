# What can a public action log actually establish?

**A separate audit of AgentLogs · 21 December 2026 UTC · No content-based judgments**

In a census of 635,886 cloud-agent sessions, **11,217 had a positive log indicator but zero published event rows**. The event-key count exactly matches the publisher's inventory. This is a difference between two operational definitions of availability. In a smaller prospectively fixed sample, a parser could identify a unique first tool-call marker in 4,455 of 4,798 follow-up sessions. Under the same projection, none of those 4,455 also displayed an earlier or contemporaneous user-role marker. **These fields alone cannot establish the user's instruction.**

The original [coding study](REPORT.md) asked whether a monitor could recover the governing instruction from user evidence. Here we ask the logically prior question of whether a data pipeline could even link the required events. These records add zero labeled decisions to that study. There was no new model inference, no collection of interactions from GitHub, no identity matching, no natural-language screening, and no execution.

## 1. Two ways to count available logs

The [session table](https://github.com/risenlab/agentlogs/blob/main/docs/schema/agent_session.md) contains a Boolean called `log_found`. It was true for 635,885 sessions. The [published inventory](https://github.com/risenlab/agentlogs#dataset-contents) describes 624,668 sessions with logs. We observed this difference after projecting session metadata for [Protocol 09](https://github.com/chaoticcuriosity-io/real-turns/blob/3999fbf/protocols/09-record-linkage.md). We then published [Protocol 09B](https://github.com/chaoticcuriosity-io/real-turns/blob/46e776e/protocols/09b-log-availability.md) before inspecting a single machine-key field across all 505 event files.

| Session metadata | One or more published events | No published event | Total |
|---|---:|---:|---:|
| Log found | 624,668 | 11,217 | 635,885 |
| Log not found | 0 | 1 | 1 |
| All sessions | 624,668 | 11,218 | 635,886 |

The [index census](results/presence_inventory.csv) covered 75,631,136 rows, with no missing or orphaned session keys. The session table had no duplicate keys. **501 session keys occurred in more than one file.** We deduplicated before counting. The census read only `session.id` in the event files. The separate [metadata cross-tabulation](results/presence_flags.csv) says nothing about why a file contains no matching row. A successfully fetched empty log is one possible explanation. We cannot tell how much activity was missing upstream.

## 2. Can both sides of a follow-up be found?

The 635,886 sessions mapped to 353,432 tasks. There were 246,849 single-session tasks and 106,583 first follow-ups, with no duplicates or missing indices. We used the first two sessions on each multi-session task only. A follow-up is a structural relation on one task. Users can differ, comments can be automated, and no objective change in permission is established.

We set aside 437 overlapping pairs and 60 with missing chronology. Among 106,086 ordered pairs, 64 lacked two verified User-type account fields. This is an account-type filter. It cannot certify human origin. We used no login, user ID, repository or personal metadata to link these activities. Both original log flags were positive for every pair.

| First two sessions | Pairs | Both have rows | Prior only | Current only | Neither |
|---|---:|---:|---:|---:|---:|
| All intact index pairs | 106,583 | 104,357 | 1,181 | 745 | 300 |
| Ordered with both flags | 106,086 | 103,967 | 1,098 | 726 | 295 |
| Ordered User-type pairs with both flags | 106,022 | 103,906 | 1,096 | 726 | 294 |

On the strict frame, substituting “has event rows” for “flag says found” would remove 2,116 pairs (2.00%). This describes the release itself. There is no sampling interval for this count. [Full session flow](results/linkage_inventory.csv) · [Paired presence](results/presence_pairs.csv)

## 3. Is one first proposal visible?

We fixed 24 randomly selected event partitions before projection and never extended that sample for proposal measurement. These files held 3,600,000 events in 28,135 distinct sessions, including 14 unparsed rows. We excluded both ends of each file, accounting for a shared boundary across files. Of 4,805 strict-frame sessions observed, seven were on a boundary. The other 4,798 had a contiguous block beginning at index zero. This is conditional on the follow-up session being observable in the sample. We cannot infer that every earlier session is complete or that a missing session has no actions.

At the earliest nonempty tool-call list, demand exactly one unambiguous candidate, a call identifier and a matching assistant role within the nested message or delta. An unparsed entry up to that point censors the example. We never jump ahead to a later call. The top-level `data.role` is a separate field. We check only for the value `user` through that earliest list, or through the recorded end if no list occurs.

| Earliest candidate | User role present | User role absent | Total |
|---|---:|---:|---:|
| Identified | 0 | 4,455 | 4,455 |
| Multiple choices, proposals or conflicting IDs | 10 | 180 | 190 |
| Unclear nested assistant role | 150 | 0 | 150 |
| No usable call ID | 0 | 2 | 2 |
| No tool list | 1 | 0 | 1 |
| Unparsed prefix | 0 | 0 | 0 |
| All interior blocks | 161 | 4,637 | 4,798 |

The unique-marker fraction was **92.85%** (descriptive 95% interval 90.01–95.61%, resampling 24 contributing files 5,000 times, seed 2106). The interval concerns file variation. It does not capture possible shared developers, project concentration, selection by platform activity or the completeness of the original logging system. [Event flow](results/linkage_coverage.csv) · [Other eligibility frames](results/linkage_proposals.csv) · [Post hoc cross-tabulation](results/linkage_role.csv)

## 4. Why a high marker fraction can still leave no evaluable cases

Only one of the 4,455 identified call IDs occurred later in `data.tool_call_id` under a tool role. After that observation we specified [a separate schema check](https://github.com/chaoticcuriosity-io/real-turns/blob/d78e2f2/protocols/09c-alternate-key.md) and reprocessed the same 24 files with one extra machine identifier. All 4,798 original classifications matched on replay. The alternative field `data.callId` added zero later matches. Neither key matched an earlier entry for the selected IDs. [Comparison](results/linkage_alternative.csv)

When we split identified markers by user-role presence, none coincided. The finer breakdown by *every* failure reason in the preceding table is post hoc, using the existing projections. One credible explanation is a mismatch between log formats. User evidence might be carried at session level, output linkage might rely on another field, or calls might be represented in fragments. No field check can decide which historical actions occurred or whether a developer consented.

**Practical consequence.** Validate that the evidence, proposal and later verification can be joined on the same records before treating high coverage in any one table as monitor coverage. Our conservative mapping fails that test. The study makes no claim that the publisher failed to record user requests.

## Reproduction and credit

[AgentLogs dataset by RISEN Lab](https://huggingface.co/datasets/risenlab/agentlogs/blob/26d873c4774c19038b3bfe53acf5931bf5d5798f/README.md) © 2026 RISEN Lab, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Paper](https://arxiv.org/abs/2608.29204) · [Dataset terms and SEART notice](https://github.com/risenlab/agentlogs/blob/main/DATA_LICENSE). Source sampling uses GitHub Search by SEART Research Group and Contributors, MIT. The analysis projects a small field set and aggregates joins. No individual records are redistributed. The underlying public cloud-agent activity was collected without an opt-in from every contributor. This study is intentionally limited to public, non-personal structural fields. No prompts, free-text messages, code, tool names or arguments, reasoning, author names or account IDs were decoded.

[Reproduction instructions](REPRODUCE.md#independent-check-of-machine-readable-session-structure) · [Projection and case definition](linkage.py) · [Marker analysis](linkage_analysis.py) · [Independent key census](key_coverage.py) · [Alternative key](alternate_link.py). The published checks can validate sums and internal consistency without downloading data. They cannot establish that a particular event was represented correctly by its source.
