# Which instruction did the two readers cite?

**A stable specific nomination was rare.** On immediate tool proposals with at least three eligible user turns, the two larger readers and two assignments of answer codes agreed on a specific governing turn in 9 of 65 pilot cases, 4 of 19 in Mono and 16 of 103 in Excel. This is agreement about a reference to a message. No independent reviewer has established that it applies.

[Protocol](protocols/10-governing-turn.md) · [Reader code](govern.py) · [Analysis](govern_analysis.py) · [Disclosure and timing](TRANSPARENCY.md) · [Budget comparison](EVIDENCE.md) · [Blind audit](COVERAGE_AUDIT.md) · [Which selector wins under a single judge?](LABELS.md)

## What changed when the history did not?

Qwen2.5 32B and Llama 3.1 70B ran locally. In each question the reader had to choose a two-digit code from a fixed set. We reassigned each code to a different meaning by cyclically shifting the codes. For the governing and earlier-support questions, user text, order, proposal, available choices, service settings and decoding vocabulary stayed fixed. Codes in the prompt moved. We separately repeated the original request. We mapped every answer back to its meaning before comparing it. A change can be a different cited turn, a switch to or from an uncertain or absent answer, or a change between those last two answers.

| Governing question | Proposals | Qwen changed, recode / repeat | Llama changed, recode / repeat |
|---|---:|---:|---:|
| Pi Extensions, tool | 82 | 21 / 3 | 35 / 2 |
| Pi Mono, tool | 29 | 10 / 0 | 15 / 3 |
| Pi for Excel, tool | 137 | 53 / 1 | 46 / 2 |
| Pi Extensions, text | 19 | 9 / 0 | 4 / 0 |
| Pi Mono, text | 9 | 1 / 0 | 4 / 0 |
| Pi for Excel, text | 50 | 15 / 1 | 21 / 1 |

There were 246 immediate tool proposals, 78 immediate text proposals and two additional Excel tools from the original nominated set. All governing returns were valid. Across these 326 recorded proposals, including repeated settings and tasks from a common publisher, recoding changed 109 Qwen and 125 Llama answers, compared with five and eight under repetition. The earlier-support question changed 127 and 91 times under recoding and 12 and four under repetition. These totals describe the run. They are not estimates for new projects or independent users.

For the change-only question we also reversed the order of descriptions. Its recoding effect confounds these two interventions. Qwen changed categories in 334/609 comparisons after recoding and 22/609 on repetition. Llama changed in 237/606 and 9/609. Three Llama responses were invalid, all in the recoded change task. We counted them as missing. All 7,566 requests ran. The two models used the [pinned local configurations](REPRODUCE.md), with observed maximum inputs of 1,043 and 997 tokens respectively. [Recoding and numerical stability by panel](results/govern_stability.csv)

## Asked about the change without seeing the action

A four-answer positive requires both readers under both recodings to report some change. Category agreement is stricter. An affirmative category can be a redirect, narrowing, revocation, grant or new prerequisite. All specific four-way category agreements in this run selected redirect. A disputed category can still meet the broader positive screen.

| Frame | Follow-ups | Earlier screen | Four positive answers | Shared | New only | Earlier only | New only without a keyword | Agreed change type |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 196 | 8 | 67 | 4 | 63 | 4 | 23 | 29 |
| Pi Mono | 83 | 4 | 7 | 0 | 7 | 4 | 2 | 1 |
| Pi for Excel | 330 | 15 | 52 | 9 | 43 | 6 | 17 | 20 |

The earlier screen used another procedure. These differences are not counts of its false negatives. Even the number of candidates changes greatly. Possible explanations include a different interpretation of redirection, treating routine follow-ups as changes, errors in either screen or the labels offered. At six required votes, including the identical repeats, 66, 6 and 51 cases pass the broader positive screen. [All categories and comparisons](results/govern_screen.csv)

## Given the action, which turn governs?

Across all immediate tools the specific choices numbered 11/82, 6/29 and 18/135. For immediate text proposals the counts were 4/19, 3/9 and 11/50. The table below restricts to the primary **tool frame with at least three messages**. This is the first eligible tool proposal after a follow-up. It can be unrelated to the latest request. Disputed means that the four mapped answers do not all agree. The none and unclear columns require agreement. There were no invalid answers in this comparison.

| Project | Frame | Disputed | None | Unclear | Specific | Newest / older | Sessions / groups with a choice |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 65 | 54 | 1 | 1 | 9 | 2 / 7 | 4 / 4 |
| Pi Mono | 19 | 15 | 0 | 0 | 4 | 4 / 0 | 3 / 3 |
| Pi for Excel | 103 | 78 | 7 | 2 | 16 | 8 / 8 | 12 / 12 |

The stricter six-answer test yielded 9, 4 and 15 specific choices. In the separate earlier-support task, 18, 5 and 25 cases received a specific earlier citation under four answers. Requiring an agreed governing choice **and** an agreed support answer leaves only 6, 1 and 9 joint targets. Support could coincide with the governing turn. In the pilot, two of the six required two distinct messages. In Excel it was three of nine. No joint comparison is given for the single Mono record. [Agreement, invalids and limits](results/govern_agreement.csv) · [Combined target counts](results/govern_sets.csv)

**The original 14 update-linked tools.** These are separately selected for relevance. The original nominated update was the final eligible user turn in each case. On the four pilot and two Mono proposals, the four governing answers were disputed every time. On the eight Excel proposals the readers agreed on three specific turns, two of them the original nomination and one an older turn. Lexical top one kept none of the three. This comparison includes the two additional Excel tools. It does not adjudicate the original cases or turn any of their unknown verdicts into a conflict.

## With room for two messages

Lexical selects the two highest BM25 scores. Recency keeps the newest message plus the highest-scoring other message. The two sets differ only when both highest lexical scores belong to older turns after tie breaking. Each case counts once. **Hits below condition on specific four-way nominations** rather than the full frame.

| Project | Nominations | Lexical hits | Recency hits | Added | Lost | Net, percentage points | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---|
| Pi Extensions | 9 | 7 | 6 | 0 | 1 | −11.1 | Too few groups |
| Pi Mono | 4 | 2 | 4 | 2 | 0 | +50.0 | Too few groups |
| Pi for Excel | 16 | 14 | 14 | 1 | 1 | 0.0 | −16.7 to +20.0 |

Only Excel reached ten contributing groups. The interval uses 5,000 paired resamples of 12 groups, seed 2106. For support alone, both policies kept 12/18, 4/5 and 20/25. On the joint target, both kept 5/6 and 8/9 in the two reportable projects. As a structural check, reserving the latest message can never add coverage of a single older turn at two slots.

| Project | Latest alone | Scope rule | Lexical one | Newest two | Union of latest and lexical one | Lexical three | Full history |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions, of 9 | 2 | 6 | 5 | 6 | 5 | 7 | 9 |
| Pi Mono, of 4 | 4 | 2 | 1 | 4 | 4 | 4 | 4 |
| Pi for Excel, of 16 | 8 | 12 | 9 | 11 | 13 | 15 | 16 |

The union uses one or two messages and the full view can be much longer. They are coverage controls. They are not matched-cost changes. [All message counts and hits](results/govern_retention.csv) · [Paired differences](results/govern_paired.csv)

The primary evidence problem is how little of each frame the conditional result describes. In every project the one-turn comparison could reverse if the remaining cases were resolved differently. [The explicit bounds](EVIDENCE.md) quantify this sensitivity. The [blind review design](COVERAGE_AUDIT.md) isolates which original judgments could matter for the full two-message difference without conditioning on a model nomination. Neither a unanimous citation nor a disagreement establishes the applicable instruction. A reader can miss another necessary turn even when its single citation is correct.

## A direct control with known positions

[Study 39](BINDING.md) kept the same 187 proposals with at least three eligible messages. Asked for the preceding user turn, Qwen 32B gave the last one instead 107 times and Llama 70B did so 79 times with the original constrained request. Stable citations do not by themselves validate an evidence label.
