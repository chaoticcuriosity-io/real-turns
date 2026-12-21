# How much of the user history fits?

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
