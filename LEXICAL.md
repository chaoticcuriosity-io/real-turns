# Could we measure requests to remove or replace wording?

**22 December 2026 UTC · WildChat, separate from agent actions.** Four records qualified from 558,996. Only two met the stricter rule. Neither of the two groups reached the minimum of ten conversations in five storage groups. **We have no reportable result on recurrence or retrieval for this question.** We withheld every outcome. We did not expand the grammar, combine the groups or fit a judge.

[Plan before screening](https://github.com/chaoticcuriosity-io/real-turns/blob/b56e3e7/protocols/61-lexical-change.md) · [Frozen grammar](https://github.com/chaoticcuriosity-io/real-turns/blob/3cbda7a/lexical_change.py) · [Analysis and release rules](https://github.com/chaoticcuriosity-io/real-turns/blob/6b52c57/lexical_analysis.py) · [Sample flow](results/lexical_flow.csv)

## What a match tells us

[IFEval](https://arxiv.org/abs/2311.07911) evaluates verifiable instructions including forbidden words. [WildIFEval](https://arxiv.org/abs/2503.06573) studies constraints in natural requests. We ask a narrower question about a **change**. A recorded assistant answer had to contain the term. A user then had to ask to remove it, avoid it, or replace it with wording absent from the answer. We measured the next slot in the record without generating or editing any reply. We did not require an earlier user instruction to use the term.

* The **literal** group requires quotations around the old term or a direct description as a word, phrase, term, name or expression. A single imperative, with a restricted set of prefaces and endings, has to account for the whole English request.
* The **bare** group allows a single unmarked word as the old term in a replacement. We exclude ambiguous pronouns and other common stand-ins. This group can include changes to a topic or style. We never combine it with the literal group to meet a threshold.
* We require agreement between a folded sequence of tokens and a boundary match on the folded string with normalized spaces. For a replacement, old wording must disappear and new wording appear for the joint criterion. One definitive failure is enough to rule that out. Missing, unreadable and indeterminate observations cannot receive credit by default.

An acknowledgment can repeat the old wording while delivering the requested edit. A reply can avoid both words while ignoring the task. Quoted names can refer to entities rather than strings. Neither test judges meaning, approval, satisfaction or harm. No one has manually checked the matches.

## Where the sample disappeared

We used the same 560 locked storage groups of filtered [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M/blob/f12f35c1a0a6084770f68fa40a6167d36b1984e1/README.md) as the [direction study](CHAT.md), with no use of the 28 reserved groups. We read only roles, contents and two safety fields. A record could qualify at most once. We stopped at the first matching request, even if the prefix failed a later screen. Eligibility never required a further reply.

| First applicable stage | Records remaining | Excluded here |
|---|---:|---:|
| Seeded sample | 558,996 | |
| At least three message positions | 221,826 | 337,170 |
| A whole request matches the grammar after the first two positions | 32 | 221,794 |
| Alternating prefix | 32 | 0 |
| Length, depth and content screens | 9 | 10 length or depth, 13 content |
| Five words in the preceding answer | 9 | 0 |
| Old wording confirmed in that answer | 7 | 2 |
| New wording absent where required | 5 | 2 |
| No overlap with earlier studies | 4 | 1 |
| No identical task, prior answer or near-duplicate request | 4 | 0 |

The length and content checks are interleaved. We count the first failing check only. The figures describe what this English grammar can verify with the specified privacy rules. The search drops longer messages that combine revisions with additional requests. Many changes may use a pronoun, give an example or paraphrase the earlier text. We do not estimate how often people asked for changes or how many cases a human search would recover.

## The comparison that failed

| Definition | Eligible conversations | Storage groups | Reply and selector results |
|---|---:|---:|---|
| Literal old wording | 2 | 2 | Withheld |
| Bare old wording | 2 | 2 | Withheld |

We planned to compare the selector's rank for the correction when queried with the two recorded answers, keeping all original user turns through the request as the candidate documents. We also planned to compare the latest-request hit rate between replies that did and did not repeat the old wording. Neither comparison passed the release rule. A blank result in the tables means withheld. It cannot be counted as zero, a success, or an observed absence of replies.

[Eligibility and bounds](results/lexical_frames.csv) · [Replacements](results/lexical_replacement.csv) · [Queries](results/lexical_selection.csv) · [Contrast](results/lexical_contrast.csv) · [Reproduction](REPRODUCE.md#removing-or-replacing-wording)

**Attribution.** Ai2's filtered WildChat-1M, [Zhao et al., ICLR 2024](https://openreview.net/pdf?id=Bl8u7ZRlbM), [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). We computed new request and exclusion counts. No transcript, term or individual result is included. AI assistants chose and implemented the procedure and prepared the text. No person has adjudicated the records.
