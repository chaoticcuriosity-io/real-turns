# How much of the user history fits?

[Interactive figure for all 512 token budgets](https://chaoticcuriosity-io.github.io/real-turns/evidence.html) · [Source code](nesting.py)

[Protocol 12](protocols/12-evidence-budgets.md) compares two different limits on a selector. The accounting below was released before the governing-turn responses. It measures which original messages are present, independent of any label.

## The budget matters

Start with the immediate tool proposals that have **at least three** eligible user messages. This leaves 65 of 82 pilot proposals, 19 of 29 Mono and 103 of 135 Excel. With fewer messages a two-turn selector would recover everything by construction. We compare lexical ranking by BM25 with a policy that first tries to keep the newest turn, then visits other messages in lexical rank order. Each limit is applied separately to each proposal.

| Project | Two messages, newest retained by BM25 | 128 tokens, newest retained by BM25 | 128 tokens, newest retained with recency priority | 128 tokens, full history fits | 128 tokens, selectors differ |
|---|---:|---:|---:|---:|---:|
| Pi Extensions | 32/65 | 60/65 | 64/65 | 27/65 | 4/65 |
| Pi Mono | 14/19 | 16/19 | 19/19 | 9/19 | 3/19 |
| Pi for Excel | 85/103 | 94/103 | 103/103 | 70/103 | 9/103 |

These rows come from [the selection and cost table](results/evidence_costs.csv). The 128-token totals for the two policies were 6,309 vs 6,292 charged tokens on Pi Extensions, 1,744 vs 1,752 on Mono, and 9,137 vs 8,922 on Excel. A shared cap does not ensure equal costs. We count Qwen2.5 1.5B content tokens for each intact user turn separately. No template, format, tool or completion overhead enters this accounting.

The two policies differed on a small fraction of observations at the primary token limit. Even if a reviewer could resolve every instruction perfectly, no single-turn coverage comparison at that cap could have more than four net gains in the pilot, three in Mono or nine in Excel. That bound follows from identical evidence sets elsewhere. The 19 Mono proposals also come from only nine related-session components, below the planned minimum for a bootstrap interval.

## What a bigger budget changed

The lexical selector kept the newest message on **96/103** Excel proposals with a 64-token cap and **94/103** with 128. The drop is possible because the algorithm skips an intact turn if it cannot fit. Increasing capacity can admit a high-ranked turn that had been skipped, leaving less room later in the ranking. Inspecting the counts prompted the [follow-up analysis](protocols/12b-nesting.md). These measurements concern the immediately preceding turn. Its relevance to an action remains an open question.

In the pilot one newest turn itself exceeded 128 tokens. No policy restricted to intact turns within that cap could include it. At 512 tokens, all the eligible user history fit for all 65 Pi Extensions proposals, all 19 Mono and 102 of 103 Excel. These are filtered public histories with restricted task types. The result cannot establish that a larger context window suffices on a general agent stream.

## Reproduce

Run `python evidence_budgets.py --costs` with the frozen pilot and transfer inputs and the verified tokenizer. This step reads the already selected, private local fields. The complete paired analysis also needs the separate [governing-turn procedure](protocols/10-governing-turn.md). The script checks that all policies keep every message whenever all fit, and that the two-message sets match the original selectors.

## Why adding capacity can remove an instruction

We checked the full selection path at every integer cap from 1 through 512 user tokens, then separately checked each doubling from 64 to 512. This was an [exploratory follow-up](protocols/12b-nesting.md) after noticing the drop above. We kept all messages intact. The reported losses are computed directly on recorded turn indices.

| Lexical ranking, 64 → 128 | Newest retained before → after | Added newest | Lost newest | Lost any previously selected turn | Fewer turns overall |
|---|---:|---:|---:|---:|---:|
| Pi Extensions, 65 proposals | 52 → 60 | 10 | 2 | 12 | 5 |
| Pi Mono, 19 proposals | 13 → 16 | 4 | 1 | 4 | 0 |
| Pi for Excel, 103 proposals | 96 → 94 | 6 | 8 | 23 | 7 |

Even where aggregate coverage increased, some proposals lost the newest instruction. At all 11 latest-turn losses in this doubling, a higher-ranked, previously omitted message entered the selection before the latest one. In Excel, four of the six gains happened because the newest message exceeded the original cap. Among the 99 proposals whose newest turn fit both caps, there were only two gains and eight losses. At 128 → 256 the pilot gained three and lost one. At the final doubling to 512, no project lost a newest turn with this ranking. [All doublings and controls](results/nest_doubling.csv)

Across all 511 adjacent changes in the limit, at least one one-token increase removed the latest turn on **28 of 65** Pi Extensions proposals, **5 of 19** Mono and **40 of 103** Excel. Losing *any* turn was more frequent, at 62, 19 and 99 proposals respectively. These counts search for the existence of an unfavorable step anywhere in a long sweep. They cannot be read as probabilities that a particular budget increase will be adverse. [Counts of affected proposals and transitions](results/nest_adjacent.csv)

### What would keep evidence from disappearing?

* Giving the latest turn priority removed all observed latest-turn losses. The guarantee follows directly from considering that intact turn first. Earlier messages could still be displaced. Under recency priority, 61/65, 19/19 and 97/103 proposals respectively lost some earlier content at least once. Reading strictly in reverse chronology with the same skip rule also failed to preserve earlier content.
* Stopping at the first ranked turn that cannot fit preserves a nested prefix. With a larger cap, all previous cumulative lengths still fit. This rule lost no selected content at any step. At 128 tokens it retained the latest turn 55/65, 16/19 and 93/103 times. It could return nothing even when a different message would fit. On the pilot it spent 5,842 tokens across the frame compared with 6,309 when skipping and continuing.
* For an evidence-selection regression test, compare the **sets of original turns per action** before and after a budget increase. An improved average can hide losses. If losing a known prerequisite matters, test it directly. Arbitrary recency and a monotone selector can both protect the wrong evidence.

The [full curve](results/nest_curve.csv) gives charged tokens, messages, nonempty selections, most recent inclusions and full histories for all four policies and integer limits. None of these controls establish that any displaced message was the applicable instruction. No human adjudicated the proposal.
